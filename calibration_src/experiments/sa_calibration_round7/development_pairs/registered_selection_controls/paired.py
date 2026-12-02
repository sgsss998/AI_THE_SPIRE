"""Bind original UUIDs and compare every displayed row, held card, potion target and resulting power."""
from . import source,edition,session
from ..registered_hand_bottle_rules.deferred.paired import convert
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_setup_optional import paired as physical_pairs

def original_cost(c,names):
    if names[c[0]-1]=='Shame' and c[3:5]==(-3,-3):return -2
    return physical_pairs.retail_cost(c,names)
bind_cards=bind(physical_pairs.bind_cards,retail_cost=original_cost)
from ..fixed_hand_bottles.session import reader as fixed
from ...ordinary_pairs.horn import cards
from ...background_native.offscreen_probe import RETAIL

def run(path):
    d=source.files.read(path);i,j,mode,target=d['spec']
    casepath=next(source.HERE.glob(f'LATER_{i}_*.json')) if mode.startswith('later_') else source.HERE/f'CASE_{i}.json'
    c=source.files.read(casepath);mode=mode.removeprefix('later_').removeprefix('native_')
    assert d['status']=='settled' and d['source']==RETAIL and d['case']==source.files.sha(casepath)
    assert bool(d['errors'])==(mode=='reject')
    e,s,f=source.hand.replay(edition,c['job'],c['prefix'][:-1]);names=e._source._backend.CARD_IDS
    seen={};picked_offer=None;rows=[];orig_cards={}
    for step,r in enumerate(d['rows']):
        v=f.state.vector;w=r['witness'];cmd=r['command'];ui=r['screen'];legal=source.hand.legal(f)
        err=edition.checks.audit_frame(f)
        assert not err,(cmd,err)
        assert not f.action_gaps and f.policy_mask==f.supported_actions and s.real_action_mask(frame_id=f.frame_id)==f.policy_mask,(cmd,f.page,f.action_gaps)
        assert (w['hp'],w['max_hp'],w['energy'],w['block'])==(v[0],v[1],v[901],v[900]),(cmd,w['block'],v[900])
        assert [source.POTIONS.get(z,'Potion Slot') for z in v[17:19]]==w['belt']
        hand,discard,draw=cards(e)[:3]
        selected=()
        if ui=='HAND_SELECT':
            if f.page==session.hand.HAND_PAGE:order=e._remaining_menu.layout
            else:order=e._raw.hand_order
            selected=tuple(hand[k] for k in order.selected)
            hand=tuple(hand[k] for k in order.remaining)
            assert (172 in legal)==('confirm' in r['rights'])
            bind_cards(seen,selected,w['selected'],names,False)
        if ui in ('GRID','HAND_SELECT'):
            if ui=='GRID':
                if f.page in session.secret.GRIDS:
                    slots=e._r7_skill_grid[2]
                    assert [seen[z['uuid']] for z in r['menu']['cards']]==[draw[k][1] for k in slots]
                else:assert [seen[z['uuid']] for z in r['menu']['cards']]==[card[1] for card in discard]
                assert [a for a in legal if 110<=a<170]==list(range(110,110+len(r['menu']['cards'])))
            extra=set()
            for slot,(name,use,drop,aim) in enumerate(r['inventory']):
                if drop:extra.add(105+slot)
                if use:
                    if aim:extra.update(75+5*t+slot for t,actor in enumerate(w['enemies']) if not actor['gone'])
                    else:extra.add(70+slot)
                    if name=='Explosive Potion':extra.add(70+slot)
            assert extra=={a for a in legal if 70<=a<110},(cmd,'belt',extra,legal)
        if ui=='CARD_REWARD':
            orig_cards={z['uuid']:z['id'] for z in r['menu']['cards']}
            assert list(orig_cards.values())==[names[int(x['parameters'][0])-1] for x in e._raw.choice_metadata['choices'] if x['kind_name']=='CARD']
            assert legal==[110,111,112]+([177] if 'skip' in r['rights'] else [])
        if picked_offer is not None and cmd=='stop_after':
            actual=hand[-1];new=w['hand'][-1]
            assert new[0] not in seen and new[0] not in orig_cards and actual[1] not in seen.values() and new[1]==picked_offer==names[actual[0]-1]
            seen[new[0]]=actual[1]
        for kind,pile in [('hand',hand),('discard',discard),('draw',draw),('exhaust',fixed().exhaust(e._source._env))]:
            bind_cards(seen,pile,w[kind],names,step==0)
        for k,actor in enumerate(w['enemies']):
            pos=993+52*k
            assert (actor['hp'],actor['block'],not actor['gone'])==(v[pos+1],v[pos+3],bool(v[pos+6])),(cmd,actor,v[pos:pos+7])
            for native,key in [('Weakened','WEAK'),('Vulnerable','VULNERABLE')]:
                assert actor['powers'].get(native,0)==v[pos+session.hand.ordinary.STATUS[key]],(cmd,actor,key,v[pos+session.hand.ordinary.STATUS[key]])
        pp=source.snapshot(e,f)['player']
        for native,sim in [('Strength','strength'),('Dexterity','dexterity'),('Artifact','artifact'),('Regeneration','regen'),
                           ('Thorns','thorns'),('DuplicationPower','duplication'),('Flex','lose_strength')]:
            assert w['powers'].get(native,0)==pp.get('status_'+sim,0),(cmd,native,w['powers'],pp)
        if cmd.startswith('grid '):a=110+int(cmd.split()[1])
        elif cmd.startswith('offer '):
            k=int(cmd.split()[1]);picked_offer=r['menu']['cards'][k]['id'];a=110+k
        elif cmd=='undo':a=179
        elif cmd=='skip':a=177
        elif cmd.startswith('reject'):
            missing=convert(cmd.removeprefix('reject '))
            assert missing not in legal
            try:s.step(missing,frame_id=f.frame_id,action_version=f.action_version)
            except Exception as exc:assert isinstance(exc,(ValueError,session.UnverifiedSemanticsError))
            else:raise AssertionError('Rejected retail drink was executable')
            a=None
        else:a=convert(cmd)
        rows.append(dict(command=cmd,menu=legal,screen=ui,selected=[x[1] for x in selected],visible_belt=w['belt'],
                         original_queue=w['queue'],model_queue=[z for z in v[session.START:session.START+50] if z]))
        if a is not None:
            before=f;f=source.hand.step(s,f,a);issues=edition.checks.audit_transition(before,a,f)
            assert not issues,(cmd,issues)
    return dict(signature=edition.interface_signature().state_sha256,original=source.files.sha(path),retail=RETAIL,rows=rows,instances=seen)

if __name__=='__main__':
    import traceback
    failures=[]
    for file in sorted(source.HERE.glob('RETAIL_*.json')):
        try:
            data=run(file);source.files.write(source.HERE/file.name.replace('RETAIL','PAIR'),data);print(file.name,'OK',flush=True)
        except Exception:
            exc=traceback.format_exc();failures.append(dict(file=file.name,error=exc));print(file.name,exc.splitlines()[-1][:180],flush=True)
    source.files.write(source.HERE/'COMPARISON_ERRORS.json',failures)
