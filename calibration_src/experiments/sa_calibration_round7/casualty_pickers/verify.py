"""Replay both retained 704-game failures and independently settle every physical choice."""
import gzip
import json
from pathlib import Path
from .. import campaign,timed_inventory,timed_gifts
from ..death_family.verify import to,step
from ..wall.verify import legal
from ..selection_inventory.card_potions import session as cards,retail
from ..liquid_memories.single import session as memory
from ..shop_range.audit import POT
from . import session

HERE=Path(__file__).resolve().parent
OLD='3720855647b2a051272df534e09bf6198ddf525b90e2bf19bd58cb1b92ee1bff'

def case(row):
    seed=row['seed']
    actions=row['actions']
    _,_,bad=to(timed_inventory,seed,actions)
    assert not any(bad.supported_actions) and 'death_boundary_unknown' in bad.action_gaps
    potion=actions[-1]==172
    allowed=[110,111,112,177] if potion else list(range(110,119))
    result=dict(seed=seed,earlier_inputs=len(actions),old_gaps=bad.action_gaps,branches=[])
    for aid in allowed:
        e,s,f=to(timed_gifts,seed,actions[:-1])
        env=e._source._env
        if potion:
            raw=e._raw
            receipt=session.pending(e,f)
            assert receipt and receipt[0].engine_steps==f.engine_steps
            rng=list(cards.extension().rng(env))
            wire=receipt[2]
        f=step(s,f,actions[-1])
        assert legal(f)==allowed and f.policy_mask==f.supported_actions,(seed,f.page,f.action_gaps,legal(f))
        if potion:
            assert session.offer(e,e._raw,f,wire)
            assert not session.offer(e,e._raw,f,next(w for w,t in session.TYPES.items() if t in ('POWER','ATTACK','SKILL') and t!=session.TYPES[wire]))
            k=cards.extension()
            before=k.cards(env)
            names=[a['card_identity']['native_id'] for a in e._raw.choice_metadata['choices'][:3]]
            faces=[a['card_identity']['observation_id'] for a in e._raw.choice_metadata['choices'][:3]]
            offer_rng=list(k.rng(env))
            f=step(s,f,aid)
            old_ids={c[1] for pile in before for c in pile}
            added=[c for pile in k.cards(env) for c in pile if c[1] not in old_ids]
            assert len(added)==int(aid!=177) and all(c[0]==faces[aid-110] and c[4]==min(0,c[3]) for c in added)
            if aid==110:
                (original,end_rng,timing),=retail.generate([dict(kind=session.TYPES[wire],rng_before=rng)])
                assert original==names and end_rng==offer_rng
                result.update(original_faces=original,rng_before=rng,potion=POT[wire],original_offer_rng=end_rng,original_pick_rng=timing['sixty'][1])
            assert list(k.rng(env))==result['original_pick_rng']
            effect=added
        else:
            hand,pile=memory.objects(env)
            i=aid-110
            chosen=pile[i]
            f=step(s,f,aid)
            after,discard=memory.objects(env)
            assert discard==pile[:i]+pile[i+1:] and after==hand+((*chosen[:4],min(chosen[4],0),*chosen[5:]),)
            effect=dict(card=chosen[0],instance=chosen[1],cost_before=chosen[4],cost_after=after[-1][4])
        following=legal(f)
        assert following or f.done,(seed,aid,f.page,f.action_gaps)
        if following: step(s,f,following[0])
        result['branches'].append(dict(action=aid,effect=effect,following_action=following[:1]))
    return result

def main():
    with gzip.open(campaign.HERE/'regression'/OLD/'games.jsonl.gz','rt') as file:
        rows=[row for line in file if (row:=json.loads(line))['seed'] in (7000059,8000005)]
    assert len(rows)==2
    for r in rows:
        evidence=case(r)
        campaign.write(HERE/(str(r['seed'])+'.json'),evidence)
    campaign.write(HERE/'RESULT.json',dict(live_card_instances=9,original_generated_card_branches=4,
                   cases=[json.loads((HERE/(str(r['seed'])+'.json')).read_text()) for r in rows]))
    print('13 complete physical branches')
if __name__=='__main__':main()
