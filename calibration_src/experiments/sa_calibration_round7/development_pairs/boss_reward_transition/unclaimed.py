from . import repro,edition
from ... import campaign
def run():
    j,a=repro.inputs();start=len(a)-8;e,s,f=repro.replay(edition,j,a[:start]);stops=[]
    for idx,aid in enumerate(a[start:],start):
        owner=e._inner.delegate._reward
        if f.page=='COMBAT_REWARD' and 171 in repro.legal(f) and hasattr(owner,'choices'):
            stops.append((idx,dict(owner.choices)))
        f=repro.step(s,f,aid)
    cases=[]
    for idx,choices in stops:
        e,s,f=repro.replay(edition,j,a[:idx]);before=tuple(e._source._env.observe());original=e._inner.delegate._reward.p.base
        next_frame=repro.step(s,f,171);after=tuple(e._source._env.observe())
        assert next_frame.page=='BOSS_CHEST_ROOM' and after[2]==before[2]+12 and after[706:898]==before[706:898]
        cases.append(dict(after_inputs=idx,choices=choices,reward_rows=[list(map(int,original[k:k+6])) for k in range(322,406,6) if original[k]],
                          old_gold=int(before[2]),new_gold=int(after[2]),before_hp=int(before[0]),after_hp=int(after[0])))
    assert cases and any(any(r[0]==4 for r in c['reward_rows']) for c in cases)
    campaign.write(repro.HERE/'UNCLAIMED.json',cases)
    print(len(cases))
if __name__=='__main__':run()
