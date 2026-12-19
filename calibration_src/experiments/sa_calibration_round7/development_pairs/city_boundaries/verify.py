from hashlib import sha256
from . import capture,edition
from ..following_combat.verify import physical_bindings,details
from ... import episode,process_room_and_chest as baseline
from ...wall.verify import legal

def run():
    rows=[]
    for seed,extra in [(seed,False) for seed in capture.SEEDS]+[(capture.SEEDS[1],True)]:
        case=capture.campaign.read(capture.HERE/f'{seed}.json')
        j=case['job'];actions=case['actions']
        if extra:
            trace=capture.campaign.read(capture.HERE/'F29_SECOND.json')
            actions=actions[:trace['prefix']]+trace['actions']
            assert trace['frames'][-1]['public']==[]
        else:
            old,_,old_frame=capture.replay(baseline,j,actions)
            assert old_frame.action_gaps==('death_boundary_unknown',) and not legal(old_frame)
        e,s,f=capture.replay(edition,j,actions)
        assert legal(f) and f.policy_mask==f.supported_actions and not f.action_gaps
        if not extra:assert e._raw.raw_base==old._raw.raw_base
        source=details(e,f);mapping=physical_bindings(e,f);branches=[]
        for a,raw in mapping.items():
            engine,s,frame=capture.replay(edition,j,actions)
            kernel=engine._source._env.clone()
            assert kernel.is_valid(raw) and kernel.step(raw)
            new=capture.step(s,frame,a)
            vec=tuple(kernel.observe())
            assert vec==engine._raw.raw_base
            branches.append(dict(action=a,physical_action=raw,physical_state_sha256=sha256(episode.state_bytes(vec)).hexdigest(),after=details(engine,new)))
        rows.append(dict(seed=seed,length=len(actions),old=['death_boundary_unknown'],source=source,branches=branches))
        print(seed,len(branches),flush=True)
    capture.campaign.write(capture.HERE/'BRANCHES.json',dict(signature=edition.interface_signature().state_sha256,rows=rows))
if __name__=='__main__':run()
