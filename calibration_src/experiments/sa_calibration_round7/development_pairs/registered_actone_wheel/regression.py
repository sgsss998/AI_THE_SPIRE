"""Hold the existing Act II wheel's policy inputs fixed for the entire game."""
import json,gzip
from . import source,edition

def run():
    p=source.HERE;io=source.campaign;job,_,_=source.job_trace(2166)
    old_file=p/'OLD_WHEEL_2166.json.gz';new_file=p/'NATURAL_2166.json.gz'
    old_actions=json.loads(gzip.decompress(old_file.read_bytes()))['actions']
    new_actions=json.loads(gzip.decompress(new_file.read_bytes()))['actions']
    assert old_actions==new_actions
    e1,s1,f=source.replay(source.old_wheel,job,[]);e2,s2,g=source.replay(edition,job,[])
    differences=[];total=0
    for n in range(len(old_actions)+1):
        assert f.page==g.page and f.engine_steps==g.engine_steps and f.done==g.done
        delta=[j for j,(u,v) in enumerate(zip(f.state.vector,g.state.vector,strict=True)) if u!=v]
        if delta or (source.legal(f),f.action_gaps)!=(source.legal(g),g.action_gaps):
            differences.append(dict(after=n,page=f.page,indices=delta,old=source.legal(f),new=source.legal(g),old_gaps=f.action_gaps,new_gaps=g.action_gaps))
        total+=1
        if n<len(old_actions):
            f=source.step(s1,f,old_actions[n]);g=source.step(s2,g,old_actions[n])
    assert total==464 and f.done and g.done
    io.write(p/'ACT2_REGRESSION.json',dict(signature=edition.interface_signature().state_sha256,old=io.sha(old_file),
        new=io.sha(new_file),states=total,inputs=len(old_actions),width=len(f.state.vector),differences=differences))
    print(total,len(differences),flush=True)
if __name__=='__main__':run()
