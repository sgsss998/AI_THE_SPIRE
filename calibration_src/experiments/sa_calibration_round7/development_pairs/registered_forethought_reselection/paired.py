"""Replay each observed native keyboard or mouse branch through the unchanged public training Gym."""
from copy import deepcopy
from types import SimpleNamespace
import gzip,json
from . import controls,source
from ..act_two_registered_grids.paired import fork_test
from ...combat_edges.last_stops.choices.session import cards

def read(path):
    return json.loads(gzip.decompress(path.read_bytes()))

def apply(gym,a):
    assert gym.action_masks()[a],a
    before=gym.frame
    obs,_,done,cut,_=gym.step(a)
    assert not cut and done==gym.frame.done and tuple(obs)==gym.frame.state.vector
    assert not gym.module.checks.audit_transition(before,a,gym.frame)
    return gym.frame

def parent_methods():
    def unrelated(*args):return 'outside'
    return SimpleNamespace(original_action=unrelated,inspect=unrelated,model_to_original=unrelated)

def run_branch(name,gym):
    path=source.HERE/f'RETAIL_{name}.json.gz';data=read(path);rows=data['rows'];e=gym.engine
    assert data['source']==source.files.sha(source.HERE/'CASE.json') and data['status']=='settled'
    methods=controls.wrap(parent_methods());notes=[];negatives=[]
    start=e._remaining_menu.objects
    # Earlier controlled traces retain the issued play and both real, UUID-tagged hands.
    # Reconstruct the in-flight card from that input only when the minimized wire view omitted it.
    initial=rows[0];assert initial['op']=='play' and rows[1]['ui']=='HAND_SELECT'
    played=int(initial['command'].split()[1])-1
    starting_hand=initial['snap']['raw']['game_state']['combat_state']['hand']
    origin=starting_hand[played]
    assert rows[1]['witness']['hand']==initial['witness']['hand'][:played]+initial['witness']['hand'][played+1:]
    assert origin['id']=='Forethought' and origin['uuid']==initial['witness']['hand'][played][0] and origin['upgrades']==0
    for j,r in enumerate(rows[1:],1):
        w=r['witness'];op=r.get('op')
        if w['ui']!='HAND_SELECT':
            if w['ui']=='SETTINGS':
                assert name=='undo' and w['selected']==rows[-2]['witness']['selected'] and w['hand']==rows[-2]['witness']['hand']
                assert gym.frame.page==controls.single.HAND_PAGE
            else:
                assert w['ui']=='NONE' and op is None and rows[j-1]['op']=='confirm'
                assert gym.frame.page!=controls.single.HAND_PAGE
                selected=rows[j-1]['witness']['selected'][0];hand,discard,draw,_,_=cards(e)
                mapping=dict(e._registered_forethought_comparison[1])
                assert draw[0][1]==mapping[selected[0]] and bool(draw[0][5])==bool(w['draw'][0][4])
                assert draw[1:]==start[2] and [c[1] for c in hand]==[mapping[c[0]] for c in w['hand']]
                assert w['draw'][0][0]==selected[0] and w['draw'][1:]==rows[0]['witness']['draw']
                notes.append(dict(bottom_uuid=selected[0],model_instance=draw[0][1],card=w['draw'][0][1],free=bool(draw[0][5])))
            break
        f=gym.frame;snap=deepcopy(r['snap']);chosen=w['selected'];remaining=w['hand']
        combat=snap['raw']['game_state']['combat_state']
        if 'card_in_play' in combat:
            assert combat['card_in_play']['uuid']==origin['uuid']
        else:combat['card_in_play']=origin
        row=dict(before=snap,aid=None,command=r['command'],legal=list(range(110,110+len(remaining)))+([172] if chosen else []))
        bound=controls.context(snap,f,e)
        assert bound is not None,(name,j,f.page)
        actions={a for a,yes in enumerate(gym.action_masks()) if yes}
        assert actions==set(bound)==set(row['legal'])|({179} if chosen else set())
        result=methods.inspect(f,e,row);assert not any(result[k] for k in ('missing','unbound','unmatched_model_actions'))
        for a,(cmd,info) in bound.items():
            b=methods.original_action(dict(row,aid=a,command=cmd),f,e)
            assert methods.model_to_original(a,row,f,e)==cmd and b==(a,info)
            assert info['uuid']==(remaining[info['display_rank']][0] if info['side']=='remaining' else chosen[0][0])
        if name=='cycle' and j==1:
            assert methods.original_action(dict(row,aid=172,command='key CONFIRM'),f,e)[0] is None
            wrong_menu=deepcopy(snap);wrong_menu['raw']['game_state']['choice_list']=['wrong face']
            assert controls.context(wrong_menu,f,e) is None
            outside=deepcopy(snap);outside['raw']['game_state']['screen_type']='GRID'
            assert methods.original_action(dict(row,before=outside),f,e)=='outside'
            assert methods.model_to_original(110,dict(row,before=outside),f,e)=='outside'
            wrong_origin=deepcopy(snap);wrong_origin['raw']['game_state']['combat_state']['card_in_play']['id']='Nightmare'
            assert controls.context(wrong_origin,f,e) is None
            negatives.extend(['different card in play','empty selection cannot confirm','incorrect native choices','different screen delegates'])
        assert not any(methods.model_to_original(a,row,f,e) for a in (True,False,112.0,-1,173,178,180,224))
        if name=='cycle' and j==2:
            # Swap only two indistinguishable Strike instances on both native views.
            swapped=deepcopy(snap);g=swapped['raw']['game_state'];states=g['screen_state'];objects=list(states['hand'])
            i,k=[i for i,c in enumerate(objects) if c['id']=='Strike_G'];objects[i],objects[k]=objects[k],objects[i]
            states['hand']=g['combat_state']['hand']=objects
            assert controls.context(swapped,f,e) is None and methods.inspect(f,e,dict(row,before=swapped))['unbound']
            negatives.append('swapped same-face UUIDs')
            wrong=deepcopy(snap);wrong['raw']['game_state']['current_hp']+=1
            assert controls.context(wrong,f,e) is None
            assert methods.original_action(dict(row,aid=179,command='key CANCEL'),f,e)[0] is None
            stale=e._registered_forethought_comparison;e._registered_forethought_comparison=None
            assert controls.context(snap,f,e) is None
            e._registered_forethought_comparison=stale
            bad_hit=dict(snap,forethought_selected_hitbox={'uuid':objects[i]['uuid'],'center':[960,380]})
            assert controls.context(bad_hit,f,e) is None
            negatives.extend(['wrong resources','menu missing first UUID binding','hitbox belongs to other object'])
        if op in ('undo','early') or (op.startswith('rank') and not r['changed']):
            a=179 if op=='undo' else 172 if op=='early' else 110+int(op[4:])
            assert methods.original_action(dict(row,aid=a),f,e)[0] is None
            if op=='undo':assert r['interrupted_by']=='SETTINGS'
            else:
                assert a not in actions and r['elapsed_original_updates']>=100
                assert w['hand']==rows[j+1]['witness']['hand'] and w['selected']==rows[j+1]['witness']['selected']
            negatives.append(r['command'])
            continue
        a=179 if op=='mouse' else 172 if op=='confirm' else 110+int(op[4:])
        mapped,why=methods.original_action(dict(row,aid=a),f,e);assert mapped==a,(op,why)
        if op=='mouse':
            assert r['changed'] and rows[j+1]['witness']['selected']==[] and rows[j+1]['witness']['hand']==remaining+chosen
        if op.startswith('rank') and chosen:
            rank=int(op[4:]);next_w=rows[j+1]['witness']
            assert next_w['selected']==[remaining[rank]] and next_w['hand']==remaining[:rank]+remaining[rank+1:]+chosen
        notes.append(dict(command=r['command'],action=a,source=why,menu=sorted(actions)))
        apply(gym,a)
    return dict(original=source.files.sha(path),frames=len(rows),transitions=notes,negatives=negatives)

def run():
    parent=source.parent;report=read(parent.HERE/'originals/22.json.gz')
    case=source.files.read(source.HERE/'CASE.json')
    gym=parent.edition.SilentA20(process_master='Forethought-original-branches')
    gym.reset(seed=report['seed']%(1<<64))
    for r in report['rows'][:239]:
        if r['public_action'] is not None:apply(gym,r['public_action'])
    assert controls.scope(case['rows'][1]['before'],gym.frame,gym.engine)
    output={n:fork_test(run_branch,n,gym) for n in ('cycle','undo','mouse','past','strike1','strike2','mouse_strike','early')}
    bottom=[output[n]['transitions'][-1] for n in ('strike1','strike2')]
    assert all(b['card']=='Strike_G' and b['free'] for b in bottom) and len({b['bottom_uuid'] for b in bottom})==len({b['model_instance'] for b in bottom})==2
    for r in report['rows'][239:]:
        if r['public_action'] is not None:apply(gym,r['public_action'])
    end=gym.frame;assert end.done and not gym.action_masks().any()
    source.files.write(source.HERE/'PAIRED.json',dict(edition=parent.edition.interface_signature().state_sha256,branches=output,original_inputs=len(report['rows']),original_journal=case['journal'],gym_terminal=list(end.state.vector[:5]),gym_seed=gym.episode_seed,gym_process=list(gym.words)))
    print([(n,r['frames'],r['negatives']) for n,r in output.items()],list(end.state.vector[:5]),flush=True)
if __name__=='__main__':run()
