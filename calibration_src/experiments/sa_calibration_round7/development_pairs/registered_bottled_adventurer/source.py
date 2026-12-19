"""Capture the actual search that starts 3934's Sentry ambush and the bound permanent attack."""
from pathlib import Path
from ..registered_following_reward_origins import collect
from ..registered_rooms_and_boss_gifts import edition
from ..registered_elite_generation import source as elite
from ..registered_adventurer_rewards import source as first
from ...linked_loot import bottle
HERE=Path(__file__).resolve().parent
files=elite.files
def run():
    where,=collect.HERE.glob('*_3934.json');d=files.read(where);seq=d['route_actions'];job=d['job']
    e,s,f=elite.loot.replay(edition,job,seq[:-120]);event=None
    def snapshot():
        v=e._raw.raw_base;env=e._source._env;before=collect.bell.earlier.snap(e,f)
        return dict(stats=list(v[:26]),belt=[None if k=='Potion Slot' else k for k in before['belt']],deck=before['deck'],held=before['held'],
            pools={k:before['pools'][k] for k in ('common','uncommon','rare')},
            streams=dict(elite.reader().read(env,v[6]==9),relic=before['rng']),
            bottled=[j for j,c in enumerate(bottle.observer().deck(env)) if c[3]])
    for step,aid in enumerate(seq[-120:],len(seq)-120):
        phase=first.reader().search(e._source._env)
        if phase is not None:pre=snapshot()
        if step==len(seq)-1:
            assert e._raw.packet_sha256==d['entry']['physics'];last=snapshot()
        f=elite.loot.step(s,f,aid)
        if phase is not None and e._raw.raw_base[6]==9:
            event=dict(step=step,action=aid,phase=phase[0],order=list(phase[1]),encounter=phase[2],state=pre)
    assert event and not d['same_physical_as_old47'] and f.page=='REWARD_UNVERIFIED' and e._raw.packet_sha256==d['after']['physics']
    assert last['bottled']==[12] and event['state']['bottled']==[12]
    out=dict(index=3934,source=files.sha(where),job=job,inputs=seq,pre=d['entry']['physics'],post=d['after']['physics'],old_signature=d['signature'],
        reference=edition.interface_signature().state_sha256,search=event,pre_kill=last,post_state=snapshot(),physical=d['undecided'],
        monsters=[r['id'] for r in d['entry']['actors']['rows']])
    out['post_streams']=out['post_state']['streams']
    files.write(HERE/'INPUT_3934.json',out);print(event['step'],event['phase'],event['order'],last['deck'][12],flush=True)
if __name__=='__main__':run()
