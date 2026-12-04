"""Recover the actual Mind Bloom encounter draw, rare relic pool and physical winning card."""
from pathlib import Path
from ..registered_following_reward_origins import collect
from ..registered_rooms_and_boss_gifts import edition
from ..registered_elite_generation import source as elite
from ..registered_bandit_mask_loot.source import EVENT
from ..registered_louse_choke.session import battle,horn
HERE=Path(__file__).resolve().parent
files=elite.files
def run():
    where,=collect.HERE.glob('*_5192.json');d=files.read(where);seq=d['route_actions'];job=d['job']
    e,s,f=elite.loot.replay(edition,job,seq[:-160]);event=None
    def snap():
        v=e._raw.raw_base;env=e._source._env;a=collect.bell.earlier.snap(e,f)
        return dict(stats=list(v[:26]),keys=[bool(k) for k in a['keys']],deck=a['deck'],held=a['held'],
            pools={k:a['pools'][k] for k in ('common','uncommon','rare')},belt=[None if p=='Potion Slot' else p for p in a['belt']],
            streams=dict(elite.reader().read(env,v[6]==9),relic=a['rng']))
    for j,move in enumerate(seq[-160:],len(seq)-160):
        v=e._raw.raw_base
        if v[9]==EVENT['MINDBLOOM']:event=dict(step=j,action=move,snapshot=snap())
        if j==len(seq)-1:
            assert e._raw.packet_sha256==d['entry']['physics'];before=snap()
            final=dict(policy_id=move,slot=move%10,hand=[(e._source._backend.CARD_IDS[int(v[k])-1],*v[k+1:k+6]) for k in range(1253,1313,6) if v[k]],
                       actors=battle.r3.ordinary.observer().inspect(e._source._env),deck_piles=horn.cards(e),battle_raw=list(map(int,v[898:993])))
        f=elite.loot.step(s,f,move)
    assert event and not d['same_physical_as_old47'] and e._raw.packet_sha256==d['after']['physics'] and f.page=='REWARD_UNVERIFIED'
    src=dict(job=job,inputs=seq,old_signature=d['signature'],reference=edition.interface_signature().state_sha256,source=files.sha(where),
        pre=d['entry']['physics'],post=d['after']['physics'],before=before,post_state=snap(),event=event,finish=final,physical=d['undecided'])
    src['post_streams']=src['post_state']['streams']
    files.write(HERE/'INPUT_5192.json',src);print(event['step'],event['action'],final['slot'],final['hand'][final['slot']],before['held'],flush=True)
if __name__=='__main__':run()
