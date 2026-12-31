"""Cross every physical attack choice with keeping, using, or discarding the same speed bottle."""
import json
from . import capture, edition, speed_edition as current, session
from ...selection_inventory.queued_drinks import session as speed
from ...late_shops.courier.training import admission, campaign


def run():
    seed = 4963285894029671703
    case = capture.campaign.read(capture.HERE/f'{seed}.json')
    job = case['job']
    prefix = case['actions'][:74]
    _,_,old = capture.replay(edition, job, prefix)
    assert capture.legal(old)==list(range(110,115)) and old.action_gaps==('combat_selection_inventory_unverified',)
    result=[]
    wire=next(k for k,v in speed.POT.items() if v=='SPEED_POTION')
    for option in (None,70,105):
        for i in range(5):
            e,s,f=capture.replay(current,job,prefix)
            assert capture.legal(f)==[70,105,*range(110,115)] and not f.action_gaps
            rng,original,slots=e._r7_skill_grid
            identity=original[2][slots[i]]
            if option is not None:
                f=capture.step(s,f,option)
                assert capture.legal(f)==list(range(110,115)) and not f.action_gaps and e._raw.raw_base[17]==0
                assert session.horn.cards(e)==original and e._r7_skill_grid[2]==slots
            pending=tuple(i for i in speed.Kernel.queue(e._source._env) if i)
            assert pending==((wire*6,wire*6+1) if option==70 else ())
            public=f.state.vector
            if option==70:
                offset=next(j for j in range(3122,len(public)-1) if tuple(public[j:j+2])==pending)
            else:
                offset=None
            f=capture.step(s,f,110+i)
            raw=e._raw.raw_base
            assert (raw[990],raw[919])==((5,5) if option==70 else (0,0))
            assert not any(speed.Kernel.queue(e._source._env))
            assert raw[17]==(wire if option is None else 0)
            assert session.horn.cards(e)==(original[0]+(identity,),original[1],original[2][:slots[i]]+original[2][slots[i]+1:],*original[3:])
            assert not f.action_gaps and capture.legal(f)
            result.append(dict(belt=option,attack=110+i,physical_draw_index=slots[i],physical_card=identity,pending=pending,
                               public_pending_offset=offset,physical_dexterity=raw[990],physical_turn_end_debit=raw[919]))
    _,data=campaign.worker(job,current.__name__,2000)
    row=json.loads(data);admission.check_process(row,job)
    assert row['reason']=='loss' and row['determinism']['matched'] and not row['incomplete_action_sets'] and not row['semantic_counts']
    original=capture.campaign.HERE/'selection_inventory/queued_drinks/ORIGINAL.json'
    capture.campaign.write(capture.HERE/'SPEED.json',dict(seed=seed,prefix=74,old_controls=capture.legal(old),branches=result,
        signature=current.interface_signature().state_sha256,retail_rules_sha256=capture.campaign.sha(original),
        natural_end=dict(floor=row['engine_floor'],steps=len(row['actions']),partial=row['incomplete_action_sets'],check=row['determinism'],
                         cause=row['reason'],semantic_counts=row['semantic_counts'],actions=row['actions'])))
    print(seed,len(result),row['engine_floor'],len(row['actions']),flush=True)

if __name__=='__main__':
    run()
