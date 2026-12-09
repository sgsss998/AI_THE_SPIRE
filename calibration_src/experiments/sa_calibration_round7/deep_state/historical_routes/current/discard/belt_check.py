"""Verify both bottle commands while Reptomancer's attack queue waits on a discard."""
from pathlib import Path
from .verify import at,step,read,write,candidate,entities,physical,HERE
def run():
    q=read(next(HERE.parent.glob('*-764-resume-boss-relic.json')));cases=[]
    for act in (70,105):
        e,s,f=at(candidate,q['seed'],q['actions']);before=f.state.vector
        old=entities.extension().cards(e._source._env);layout,_=physical.shape(e,f)
        f=step(s,f,act);after=f.state.vector
        assert not after[17] and not after[18] and entities.extension().cards(e._source._env)==old and physical.shape(e,f)[0]==layout
        assert f.supported_actions[110] and f.policy_mask==f.supported_actions and after[983]==before[983]
        f=step(s,f,110);f=step(s,f,172);w=f.state.vector
        assert w[983]==before[983]+3*(act==70) and old[0][0][1] in {x[1] for x in entities.extension().cards(e._source._env)[1]}
        cases.append(dict(action=act,initial_thorns=before[983],waiting_thorns=after[983],final_thorns=w[983],discarded_instance=old[0][0][1]))
    write(HERE/'BELT.json',cases)
if __name__=='__main__':run()
