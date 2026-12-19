"""Capture the first later combat obstruction independently of the reward fix."""
from ..gremlin_second_summon import session as seven
from ..gremlin_live_targets import session as occupied
from . import edition,source

def run():
    n=source.campaign.read(source.HERE/'NATURAL.json')
    e,s,f=source.replay(edition,n['job'],n['inputs'][:-1])
    def snapshot(f):
        w=seven.death.r3.ordinary.observer().inspect(e._source._env)
        return dict(floor=f.state.vector[3],step=f.engine_steps,gaps=f.action_gaps,raw=e._raw.packet_sha256,
            physical_order=w['physical_order'],actors=[{k:a.get(k) for k in ('id','hp','max','block','targetable','half_dead','escaping','will_escape')} for a in w['rows']],
            raw_actions=[a for a,on in enumerate(e._raw.backend_mask) if on],seven_shape=list(seven.ORDER),nine_plus_live_compaction=occupied.occupied(w))
    a=n['inputs'][-1];before=snapshot(f);g=source.step(s,f,a);after=snapshot(g)
    assert not source.legal(g) and g.action_gaps==('gremlin_replaced_or_overflowed_rows',)
    source.campaign.write(source.HERE/'SUCCESSOR.json',dict(natural=source.campaign.sha(source.HERE/'NATURAL.json'),action=a,before=before,after=after))
    print(before['physical_order'],after['physical_order'],after['actors'],flush=True)
if __name__=='__main__':run()
