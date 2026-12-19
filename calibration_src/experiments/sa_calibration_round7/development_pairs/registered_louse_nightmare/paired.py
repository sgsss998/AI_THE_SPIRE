"""Check all twelve branches against the public menu, visible corpse, hand objects and delayed copies."""
import gzip,json
from silent_env.runtime import StaleFrameError
from . import candidate,source,session
from .native_audit import HERE,sha,BRANCHES
from ..registered_round30_nightmare.compare import pending
def branch(prefix,name):
    p=HERE/f'{prefix}_{name}.json.gz';original=json.load(gzip.open(p));k=3 if prefix=='FROM_BOTH_LIVE' else 0
    e,s,f,_,opening=source.start(candidate);ids={};slots=[];checks=0;template=None
    for row in original['rows'][k:]:
        v=f.state.vector;w=row['witness'];hand=session.single.cards(e)[0];ops={i for i,b in enumerate(f.supported_actions) if b}
        assert candidate.checks.audit_frame(f)==[] and f.policy_mask==f.supported_actions and not f.action_gaps
        assert v[:5]==(row['hp'],row['maximum'],row['gold'],row['floor'],row['act']) and row['turn']==int(v[902])+1
        assert list(v[994:1047:52])==[m['hp'] for m in w['enemies']] and not any(v[1003:1045]) and not w['enemies'][0]['powers']
        assert v[1045+session.CURL]==w['enemies'][1]['powers']['Curl Up'] and not any(v[17:22])
        if not ids:
            assert [e._source._backend.CARD_IDS[o[0]-1] for o in hand]==[x[1] for x in w['hand']]
            ids={x[0]:o[1] for x,o in zip(w['hand'],hand,strict=True)}
        if row['screen']=='HAND_SELECT':
            menu=e._remaining_menu;remain,picked=menu.layout.remaining,menu.layout.selected
            assert [hand[i][1] for i in remain]==[ids[c[0]] for c in w['hand']]
            assert [hand[i][1] for i in picked]==[ids[c[0]] for c in w['selected']]
            assert ops==({110+i for i in range(len(remain))}|({172,179} if picked else set()))
            assert v[2683:2684+len(hand)]==(2,*menu.layout.ranks()) and v[27:29]==(1,len(picked))
        else:
            assert [c[1] for c in hand]==[ids[x[0]] for x in w['hand']]
        cmd=row['command'];op=cmd.split()
        if op[0]=='play':a=opening
        elif op[0] in ('choose','replace'):
            a=110+int(op[1]);slots.append(ids[w['hand'][int(op[1])][0]])
        elif op[0]=='undo':a=179
        elif op[0]=='confirm':
            a=172;template=ids[w['selected'][0][0]]
        else:
            assert cmd=='stop' and template is not None and session.single.cards(e)[-2][0][1]==template
            assert row['player']['energy']==0 and 'end' in row['rights'] and 'play' in row['rights']
            free,=[i for i,c in enumerate(w['hand']) if c[1]=='Neutralize' and c[3]==0]
            assert pending(dict(combat_state=dict(player=row['player'])),f,e)==3 and ops=={170,20+free}
            break
        assert a in ops;old=f;f=source.step(s,f,a);checks+=1
        assert not candidate.checks.audit_transition(old,a,f)
        try:source.step(s,old,a)
        except StaleFrameError:pass
        else:raise AssertionError('Expired choice accepted')
    return dict(name=name,native=sha(p),mapped_slots=slots,copy_instance=template,transitions=checks)
def main():
    branches={prefix:[branch(prefix,name) for name in BRANCHES] for prefix in ('ORIGINAL','FROM_BOTH_LIVE')}
    (HERE/'PAIRED.json').write_text(json.dumps(dict(edition=candidate.interface_signature().state_sha256,groups=branches,
        before=source.baseline.interface_signature().state_sha256,proof_source=sha(HERE/'paired.py')),indent=2)+'\n')
    print('Both sets of six original cases matched',flush=True)
if __name__=='__main__':main()
