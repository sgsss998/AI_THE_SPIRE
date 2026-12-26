"""Walk the same natural Bonfire fourteen ways and check the physical deck, healing and return to the map."""
import gzip
import json

from experiments.common_relic193.pools import JAR
from experiments.ordinary_reward_hooks193.audit import dump
from experiments.sa_calibration_round6.reference import read, sha, write
from experiments.wing_removal_640.session import current_deck
from .. import bonfire_offerings as candidate
from ..grids.verify import step
from .survey import HERE


def retail():
    basic = ("Strike_Green", "Defend_Green", "Survivor", "Neutralize")
    classes = tuple("cards.green."+n for n in (*basic,"SuckerPunch","Choke"))
    name = "events.shrines.Bonfire"
    actual = dump((*classes, name))
    for key, tier in zip(classes, ("BASIC",)*4+("COMMON","UNCOMMON"),strict=True):
        constructor = "\n".join(next(lines for m,lines in actual[key].items() if m.startswith("<init>")))
        assert "CardRarity."+tier+":" in constructor, key
    method = next(lines for m,lines in actual[name].items() if m.startswith("setReward"))
    rules = "\n".join(method)
    assert "increaseMaxHp(IZ)V" in rules and rules.count("AbstractPlayer.heal(I)V")==3
    update = "\n".join(actual[name]["update()V"])
    assert "CardGroup.removeCard(" in update and "Bonfire.setReward(" in update
    return dict(jar=sha(JAR), rarities=dict(zip(classes,("BASIC",)*4+("COMMON","UNCOMMON"))),
                method=[x for x in method if "heal(I)" in x or "increaseMaxHp" in x])


def main():
    seed = 2951728604711252293
    old = read(HERE/"BASELINE.json")
    point, = [q for case in old["cases"] if case["seed"]==seed for q in case["points"] if q["index"]==35]
    assert point["source"]=="bonfire_basic" and len(point["legal"])==10
    directory = HERE.parent/"runs/discovery-replay-v19"
    case, = [g for path in old["shards"] for g in map(json.loads,gzip.open(directory/path,"rt")) if g["seed"]==seed]
    prefix = case["actions"][:point["index"]]
    rows = []
    for j in range(14):
        e = candidate.make_engine()
        s = candidate.make_session(e)
        f = s.reset(seed)
        for action in prefix:
            f = step(s,f,action)
        assert f.page=="PERMANENT_CARD_SHRINE_INTRO", (f.page,f.action_gaps)
        f = step(s,f,110)
        assert f.page=="PERMANENT_CARD_SHRINE_ACCEPT"
        f = step(s,f,110)
        legal = [i for i, ok in enumerate(f.supported_actions) if ok]
        assert f.page=="PERMANENT_CARD_GRID" and legal==list(range(110,124)) and f.policy_mask==f.supported_actions, (f.page,legal,f.action_gaps)
        slot = e._r7_picker.positions[j]
        old_cards = current_deck(e)
        name = e._source._backend.CARD_IDS[old_cards[slot][0]-1]
        upgrade = old_cards[slot][1]
        hp = f.state.vector[:2]
        expected = {"Sucker Punch":(63,66),"Choke":(66,66)}.get(name,(58,66))
        assert hp==(58,66) and f.state.vector[2684+j]==203+slot
        picked = step(s,f,110+j)
        assert picked.page=="PERMANENT_CARD_PREVIEW" and picked.engine_steps==f.engine_steps
        assert [i for i,ok in enumerate(picked.supported_actions) if ok]==[172,173]
        undone = step(s,picked,173)
        assert undone.state.vector==f.state.vector and current_deck(e)==old_cards
        result = step(s,step(s,undone,110+j),172)
        deck = current_deck(e)
        assert result.page=="PERMANENT_CARD_LEAVE" and result.policy_mask==result.supported_actions and not result.action_gaps
        assert result.engine_steps==f.engine_steps+1 and deck==old_cards[:slot]+old_cards[slot+1:]
        assert result.state.vector[:3]==(*expected,113) and result.state.vector[22]==len(deck)
        leave = step(s,result,110)
        assert leave.state.vector[6]==5 and leave.state.vector[:3]==result.state.vector[:3] and leave.engine_steps==result.engine_steps
        rows.append(dict(public=j+110,permanent_position=slot+1,card=name,upgraded=upgrade,hp_before=hp,hp_after=expected))
    proof = retail()
    write(HERE/"BONFIRE.json",dict(seed=seed,prefix=prefix,prior_menu=point["legal"],source=proof,branches=rows,
                                   signature=candidate.interface_signature().state_sha256))
    print(len(rows),"physical offerings, each cancelled, committed, then advanced to the map")


if __name__=="__main__":
    main()
