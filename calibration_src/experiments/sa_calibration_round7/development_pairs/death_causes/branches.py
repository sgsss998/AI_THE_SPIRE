"""Check every exposed branch against its physical binding and independent command outcome."""
from hashlib import sha256
from ...episode import state_bytes
from ...wall.verify import legal
from ..following_combat.capture import replay,step
from ... import campaign
from . import cohort,edition,blast
from pathlib import Path
HERE=cohort.HERE

def verify(i):
    r=campaign.read(HERE/'cases'/f'{i}.json')
    e,s,f=replay(edition,r['job'],r['prefix']);offered=legal(f)
    raw=e._raw;initial=f
    mapping={b.policy_id:b.simulator_id for b in raw.bindings}
    assert set(mapping)==set(offered) and set(mapping.values())=={j for j,a in enumerate(raw.backend_mask) if a}
    assert offered and not f.action_gaps
    bodies=r['last_after']['rows']['rows'];dead={j for j,m in enumerate(bodies) if not m['targetable']}
    outputs=[]
    for a in offered:
        if a!=offered[0]:e,s,f=replay(edition,r['job'],r['prefix'])
        target=(a-10)//10 if 10<=a<60 else (a-75)//5 if 75<=a<100 else None
        assert target not in dead
        kernel=e._source._env;clone=kernel.clone();physical=mapping[a]
        assert clone.is_valid(physical) and clone.step(physical)
        out=step(s,f,a)
        assert tuple(clone.observe())==e._raw.raw_base
        assert blast.counter().same_streams(kernel,clone)
        outputs.append(dict(action=a,physical=physical,target=target,state_sha256=sha256(state_bytes(tuple(clone.observe()))).hexdigest(),next_legal=legal(out),next_gaps=out.action_gaps))
    return dict(index=i,seed=r['seed'],old_inputs=len(r['prefix']),positions=[m['id'] for m in bodies],dead=sorted(dead),branches=outputs,
                public_corpse=[(j,initial.state.vector[993+52*j+3],initial.state.vector[993+52*j+blast.CURL]) for j in sorted(dead)])
def main():
    rows=[]
    folder=HERE/'verified'/ 'branches';folder.mkdir(parents=True,exist_ok=True)
    signature=edition.interface_signature().state_sha256
    for c in campaign.read(HERE/'GROUPS.json')['groups']['corpse_explosion']:
        i=c['index'];path=folder/f'{i}.json'
        if path.exists() and campaign.read(path)['signature']==signature:row=campaign.read(path)
        else:
            row=verify(i);row['signature']=signature;campaign.write(path,row)
        rows.append(row);print(i,len(row['branches']),flush=True)
    campaign.write(HERE/'verified'/ 'BRANCHES.json',dict(signature=signature,cases=rows))
if __name__=='__main__':main()
