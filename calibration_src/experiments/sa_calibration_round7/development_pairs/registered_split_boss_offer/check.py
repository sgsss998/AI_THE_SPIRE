"""Read the original 290-input run before using the captured coordinates, and compare each choice."""
from . import edition,source,session
from ...nested_offers import session as offers
from ...ordinary_pairs.horn import cards
from ..registered_three_shapes.position import read as physical

def run():
    d,journal=source.read();source_ref=source.files.sha(source.NATIVE/'ACTIONS.jsonl');r=journal[260];g=r['before']['raw']['game_state'];expected=[x['id'] for x in g['screen_state']['cards']]
    assert g['screen_state']['skip_available'] and len(expected)==3 and len(set(x['uuid'] for x in g['screen_state']['cards']))==3
    trials=[];proof=False
    for a in (110,111,112,177):
        e,s,f=source.replay(edition,259);b=f;f=source.step(s,f,70);raw=e._raw
        assert source.legal(f)==[110,111,112,177] and f.policy_mask==f.supported_actions and not f.action_gaps,(a,source.legal(f),f.action_gaps)
        assert not edition.checks.audit_frame(f) and not edition.checks.audit_transition(b,70,f)
        assert list(offers.available(e,f,'POWER'))==expected
        v=f.state.vector;board=[list(z[:7]) for z in session.boss.ROWS(v)][:3]
        assert [[x[1],x[2],x[3],bool(x[4]),bool(x[6])] for x in board]==[[m['current_hp'],m['max_hp'],m['block'],m['is_gone'],not m['is_gone']] for m in g['combat_state']['monsters']]
        if not proof:
            initial,internal,blocked,packet,world,receipt,op=e._boss_offer_pages._split_offer_proof
            assert session.compatible(initial,internal,blocked,packet,world,receipt,op,e)
            from dataclasses import replace
            rejected=[]
            for label,values in [('missing corpse receipt',(world,None,op)),('different action',(world,receipt,105)),('additional queue',(dict(world,queue=1),receipt,op)),
                    ('wrong physical target positions',(dict(world,physical_order=[0,1,2]),receipt,op)),('wrong number of alive children',(dict(world,alive=1),receipt,op)),
                    ('different child max HP',(world,((receipt[0][0],64,999),receipt[1]),op))]:
                assert not session.compatible(initial,internal,blocked,packet,*values,e);rejected.append(label)
            assert not session.compatible(initial,internal,replace(blocked,action_gaps=('unrelated',)),packet,world,receipt,op,e);rejected.append('other unresolved gap')
            proof=True
        before=cards(e);prior_rng=physical(e);out=source.step(s,f,a);after=cards(e);new_rng=physical(e)
        assert not edition.checks.audit_transition(f,a,out) and out.state.vector[993:1253]==f.state.vector[993:1253] and all(before[i]==after[i] for i in (1,2))
        if a==177:assert before[0]==after[0]
        else:
            new=after[0][-1];assert before[0]==after[0][:-1] and new[1] not in {c[1] for pile in before[:3] for c in pile} and e._source._backend.CARD_IDS[new[0]-1]==expected[a-110] and new[4]==0
        print('Power choice',a,prior_rng['card'],new_rng['card'],flush=True)
        trials.append(dict(action=a,face=expected[a-110] if a!=177 else None,old_hand=before[0],new_hand=after[0],original_faces=expected,card_rng=prior_rng['card'],after_rng=new_rng['card'],board=board,return_mask=source.legal(out),return_gaps=list(out.action_gaps)))
    source.files.write(source.HERE/'BRANCHES.json',dict(parent=source.base.interface_signature().state_sha256,signature=edition.interface_signature().state_sha256,native=source_ref,old_replay=source.files.sha(source.PREVIOUS),original_inputs=len(journal),full_original_chosen=110,registered=trials,negative=rejected))
    print('Passed:',expected,rejected,flush=True)
if __name__=='__main__':run()
