"""Recover the masked bandits' event RNG before choosing fight and the victory RNG before the last hit."""
from pathlib import Path
from ..registered_following_reward_origins import collect
from ..registered_rooms_and_boss_gifts import edition
from ..registered_elite_generation import source as elite
from ..registered_bandit_mask_loot import source as old
HERE=Path(__file__).resolve().parent
files=elite.files
def source():
    where,=collect.HERE.glob('*_4303.json');d=files.read(where);seq=d['route_actions'];job=d['job']
    e,s,f=elite.loot.replay(edition,job,seq[:-150]);event=None
    for step,aid in enumerate(seq[-150:],len(seq)-150):
        raw=e._raw.raw_base;env=e._source._env
        if raw[9]==old.EVENT['MASKED_BANDITS']:
            event=dict(step=step,action=aid,misc=elite.reader().read(env,False)['misc'])
        if step==len(seq)-1:
            assert f.page=='DELEGATED' and e._raw.packet_sha256==d['entry']['physics']
            stats=list(raw[:26]);streams=elite.reader().read(env,True)
        f=elite.loot.step(s,f,aid)
    assert event and not d['same_physical_as_old47'] and f.page=='REWARD_UNVERIFIED' and e._raw.packet_sha256==d['after']['physics']
    info=d['entry'];out=dict(job=job,inputs=seq,source=files.sha(where),old_signature=d['signature'],reference=edition.interface_signature().state_sha256,
        pre=d['entry']['physics'],post=d['after']['physics'],before=dict(stats=stats,keys=[bool(k) for k in info['keys']],
        deck=info['deck'],held=info['held'],belt=[None if k=='Potion Slot' else k for k in info['belt']]),
        event=event,streams=streams,post_streams=d['after']['streams'])
    files.write(HERE/'INPUT_4303.json',out);print(event,flush=True)
if __name__=='__main__':source()
