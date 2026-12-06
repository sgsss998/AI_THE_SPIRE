"""Observe the physical state before and after a lethal attack on both sides of a one-HP control."""
import json,gzip
from functools import lru_cache
from tempfile import TemporaryDirectory
from ..registered_family_candidate import edition,campaign
from ..following_combat.capture import step,legal
from ...death_family.thief_rewards.observation.build import build
from .original import HERE

@lru_cache
def reader():
    with TemporaryDirectory() as tmp:return build(tmp,HERE/'State.cpp','_r7_looter_terminal_witness')
def run():
    comparison=campaign.HERE/'originals/13.json.gz'
    data=json.load(gzip.open(comparison))
    trace=data['rows']
    assert len(trace)==132 and trace[-1]['public_action']==170
    receipts=[]
    for delta in (0,1):
        e=edition.make_engine();s=edition.make_session(e);f=s.reset(data['seed'])
        for row in trace[:-1]:
            a=row['public_action']
            if a is not None:f=step(s,f,a)
        env=e._source._env;w=reader()
        before=w.read(env)
        assert f.state.vector[:3]==(1,66,81) and f.state.vector[900]==10
        if delta:w.one_extra_hp(env)
        z=step(s,f,170);after=w.read(env)
        receipts.append(dict(delta=delta,before=before,after=after,
                legal_before=legal(f),legal_after=legal(z),original_sha=campaign.files.sha(HERE/f'RETAIL_plus{delta}.json.gz'),
                before_row=f.state.vector[993:1004],after_row=z.state.vector[993:1004],done=z.done,
                coins_hp=(int(z.state.vector[2]),int(z.state.vector[0]))))
    campaign.files.write(HERE/'MODEL.json',dict(signature=edition.interface_signature().state_sha256,source=campaign.files.sha(comparison),rows=receipts))
    print([(r['delta'],r['after']) for r in receipts])
if __name__=='__main__':run()
