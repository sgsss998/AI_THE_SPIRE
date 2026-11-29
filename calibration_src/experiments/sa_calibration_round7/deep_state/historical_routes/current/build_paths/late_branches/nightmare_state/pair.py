"""Follow both original runs from identical saved fixture parameters and compare all compressed inputs."""
from hashlib import sha256
import gzip,json
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from experiments.sa_calibration_round7.death_family.thief_rewards.observation.build import build
from experiments.sa_calibration_round7.deep.entry import prepared
from ..collision import digest
from .. import session
from ....first import write
from ......endgame_search.tournament import step
from . import edition

P=edition.HERE
def compare(model=edition,destination=None):
    runtime=SimpleNamespace(make_engine=lambda:model.make_engine(original_sources=()),make_session=model.make_session)
    pairs={};docs=[]
    with TemporaryDirectory() as tmp:
        initial=build(tmp,P/'entry.cpp','_r7_mixed_dagger_entry')
        for amount,source in ((40,'VANILLA_40.json.gz'),(400,'VANILLA_MIXED_400.json.gz')):
            binary=(P/source).read_bytes();rows=json.loads(gzip.decompress(binary))['rows']
            e,s,f=prepared(runtime,35,lambda env:initial.prepare(env,40));f=step(s,f,110)
            out=[]
            for i,row in enumerate(rows):
                old=s.parent_frame;v=f.state.vector
                assert v[:3446]==old.state.vector and f.supported_actions==old.supported_actions
                assert f.policy_mask==s.real_action_mask(frame_id=f.frame_id)
                errors=model.checks.audit_frame(f)
                assert not errors,(amount,i,errors)
                msg=row['snapshot'];g=msg['game_state'];cmd=row['command']
                native=g.get('combat_state',{});hand=native.get('hand',[]);op=None;checks={}
                if i in (8,9):
                    pairs[(amount,i)]=(tuple(old.state.vector),tuple(v),tuple(f.policy_mask))
                if i==8:
                    active=next(x for x in native['player']['powers'] if x['id']=='Night Terror')
                    checks['queued_value']=[g['combat_state']['hand'][-1]['misc'],v[3648]]
                    checks['copies']=[active['amount'],session.picker.cards(e)[-1][0]]
                    assert amount==v[3648] and v[3649:3652]==(0,0,0)
                if i==9:
                    checks['generated_first_three_values']=[[c['misc'] for c in hand[:3]],list(v[3446:3449])]
                    checks['queue_after_generation']=[0,sum(v[3648:3652])]
                    assert v[3446:3449]==(amount,)*3
                if i==10:
                    cleared=g['room_phase']=='COMPLETE'
                    model_advanced=bool(v[3]==51 or v[3]==50 and not v[7])
                    checks['first_boss_actually_defeated']=[cleared,model_advanced]
                    checks['resulting_awakened_hp']=[0 if cleared else native['monsters'][2]['current_hp'],0 if model_advanced else int(v[1098])]
                    assert (checks['resulting_awakened_hp'][0],cleared)==((280,False) if amount==40 else (0,True))
                if cmd:
                    elems=cmd.split()
                    if elems[0]=='play':op=int(elems[1])-1+(10*(int(elems[2])+1) if len(elems)==3 else 0)
                    elif elems[0]=='choose':op=110+int(elems[1])
                    else:op={'potion':105,'key':172,'end':170}[elems[0]]
                    if i==9:assert op==30
                    checks['original_action_available']=[True,bool(f.supported_actions[op])]
                assert all(left==right for left,right in checks.values()),(i,amount,checks)
                out.append(dict(step=i,command=cmd,action=op,fields=checks,state_sha=digest(v),
                                old_state_sha=digest(old.state.vector),mask_sha=digest(f.supported_actions)))
                if op is not None:f=step(s,f,op)
            docs.append(dict(amount=amount,archive=source,original_sha256=sha256(binary).hexdigest(),
                source_initial_master=[(c['id'],c.get('misc',0),c['upgrades']) for c in rows[0]['snapshot']['game_state']['deck']],
                steps=out))
        assert docs[0]['source_initial_master']==docs[1]['source_initial_master']
        assert docs[0]['steps'][0]['state_sha']==docs[1]['steps'][0]['state_sha']
    contrasted={}
    for i in (8,9):
        a,aa,ma=pairs[(40,i)];b,bb,mb=pairs[(400,i)]
        changed=[j for j,(x,y) in enumerate(zip(a,b,strict=True)) if x!=y]
        new=[j for j,(x,y) in enumerate(zip(aa,bb,strict=True)) if x!=y]
        assert ma==mb and not changed,(i,changed)
        assert new==({8:[3446,3449,3648],9:[3446,3447,3448,3452,3453]}[i]),(i,new)
        contrasted[i]=dict(old_changes=changed,new_changes=new,mask_width=len(ma),identical_masks=True)
    write(destination or P/'PAIR.json',dict(candidate=model.interface_signature().metadata(),parent=model.card_parent.interface_signature().metadata(),
         initial_deck_equal=True,legal_original_branches=True,pairs=contrasted,original=docs))
    print('Same physical starting deck, two original choices',contrasted,flush=True)

if __name__=='__main__':compare()
