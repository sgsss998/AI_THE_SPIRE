"""Recover the real second Colosseum offer, its pools and the poisoned Taskmaster's last hit."""
from pathlib import Path
from ..registered_343_reward_origins import capture as cases
from ..registered_bandit_mask_loot.source import EVENT
from ..registered_elite_generation import source as elite
from ..registered_combat_and_merchant_gifts import edition
from ..registered_louse_choke.session import battle

HERE=Path(__file__).resolve().parent
files=elite.files
def run():
    inp=cases.HERE/'CASE_3401.json';d=files.read(inp);job=d['job'];seq=d['route_actions']
    e,s,f=elite.loot.replay(edition,job,seq[:-150]);starts=[]
    def snap():
        v=e._raw.raw_base;env=e._source._env;assets=cases.prior.bell.earlier.snap(e,f)
        return dict(stats=list(v[:26]),keys=list(map(bool,assets['keys'])),deck=assets['deck'],held=assets['held'],
                    pools={k:assets['pools'][k] for k in ('common','uncommon','rare')},
                    belt=[None if z=='Potion Slot' else z for z in assets['belt']],
                    streams=dict(elite.reader().read(env,v[6]==9),relic=assets['rng']))
    for n,a in enumerate(seq[-150:],len(seq)-150):
        v=e._raw.raw_base;event=v[9]==EVENT['COLOSSEUM']
        if event:opening=dict(step=n,action=a,page=f.page,prior=snap())
        if n==len(seq)-1:
            assert e._raw.packet_sha256==d['entry']['physics']
            before=snap();h=1253+6*(a%10)
            last=dict(action=a,card=e._source._backend.CARD_IDS[int(v[h])-1],rank=v[h+1],
                      enemies=battle.r3.ordinary.observer().inspect(e._source._env)['rows'])
        f=elite.loot.step(s,f,a)
        if event and e._raw.raw_base[6]==9:starts.append(opening)
    assert starts and f.page=='REWARD_UNVERIFIED' and e._raw.packet_sha256==d['after']['physics']
    out=dict(index=3401,job=job,inputs=seq,old_signature=d['signature'],source=files.sha(inp),starts=starts,
             before=before,post_state=snap(),last=last,physical=d['undecided'])
    out['post_streams']=out['post_state']['streams']
    files.write(HERE/'INPUT_3401.json',out)
    print([(x['step'],x['page'],x['action']) for x in starts],last,flush=True)
if __name__=='__main__':run()
