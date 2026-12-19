"""Replay the boss chest branches and run the original Astrolabe grid and card transformation."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from experiments.common_relic193.pools import JAR, ROOT
from experiments.neow_transform_two193.random_audit import load_pools
from experiments.ordinary_reward_hooks193.audit import RETAIL, dump
from experiments.sa_calibration_round6.reference import read, sha, write
from experiments.wing_removal_640.session import current_deck
from silent_env.runtime import StaleFrameError
from ..deep_state.natural.run import HERE as NATURAL
from ..grids.verify import probe, step
from . import transform
from .astrolabe import PAGE
from .chest import PICKER, ROOM

HERE = Path(__file__).resolve().parent


def original(cases):
    assert sha(JAR)==RETAIL
    java = JAR.parent/"jre/bin/java"
    compiler, = [r for r in read(ROOT/"native_fixture_work/BUILD.json")["inputs"] if "ecj-" in r["path"]]
    assert sha(Path(compiler["path"]))==compiler["sha256"]
    cp = f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    pools,_ = load_pools()
    extra = ("cards.AbstractCard","cards.CardGroup","cards.green.Strike_Green","helpers.CardLibrary","unlock.UnlockTracker",
             "relics.Astrolabe","relics.PandorasBox","screens.select.GridCardSelectScreen","core.Settings",
             "ui.buttons.DynamicBanner","localization.LocalizedStrings")
    boot = (ROOT/"experiments/golden_loot193/HeadlessBoot.java").read_text()
    mark = '"characters.AbstractPlayer"'
    with TemporaryDirectory() as tmp:
        d = Path(tmp)
        stage,pool,empty,inputs = [d/f for f in ("HeadlessBoot.java","pools","empty","cases")]
        stage.write_text(boot.replace(mark,",".join('"'+name+'"' for name in extra)+","+mark))
        pool.write_text("".join(f"{k}\t{n}\n" for k in ("common","uncommon","rare") for n in pools[k]))
        empty.write_bytes(b"")
        inputs.write_text("".join("\t".join((str(r["rng_before"][0]),str(r["rng_before"][1]),
            ",".join(f"{name}:{up}" for name,up in r["deck"]),",".join(map(str,r["slots"]))))+"\n" for r in cases))
        def invoke(cmd):
            out = subprocess.run(cmd,cwd=d,text=True,capture_output=True)
            if out.returncode:
                raise RuntimeError(out.stdout[-600:]+out.stderr[-2000:])
            return out.stdout
        invoke([java,"-jar",compiler["path"],"-1.8","-nowarn","-proc:none","-cp",cp,"-d",d,stage,
                HERE.parent/"neow/RetailBox.java",HERE.parent/"opening_edges/RetailAstrolabe.java",HERE/"RetailBossCards.java"])
        invoke([java,"-cp",f"{d}:{cp}","HeadlessBoot",JAR,d/"boot"])
        text = invoke([java,"-Djava.awt.headless=true","-cp",f"{d/'boot'}:{d}:{cp}","RetailBossCards",pool,empty,inputs])
    outputs = [l.split("\t")[1:] for l in text.splitlines() if l.startswith("BOSS\t")]
    for (positions,cards,s0,s1),r in zip(outputs,cases,strict=True):
        assert list(map(int,positions.split(",")))==r["positions"]
        assert cards.split(",")==r["replacements"] and [int(s0),int(s1)]==r["rng_after"]


def reach():
    source = NATURAL/"run-54072728-16--40-0.json"
    record = read(source)
    e = transform.make_engine()
    s = transform.make_session(e)
    f = s.reset(record["seed"],ascension=20,final_act=True)
    for a in record["actions"]:
        f = step(s,f,a)
    assert f.state.vector[:3]==(40,66,233) and f.page=="COMBAT_REWARD"
    for a in (110,110,110,112,171):
        f = step(s,f,a)
    assert f.page==ROOM and f.state.vector[:3]==(40,66,309)
    return e,s,f


def check_chest(actions):
    e,s,f = reach()
    count = int(f.state.vector[23])
    seen=[]
    for a in actions:
        old=f
        f=step(s,f,a)
        if (old.page,a) in ((ROOM,110),(PICKER,177)):
            assert old.engine_steps==f.engine_steps
        seen.append(f.page)
    assert f.state.vector[:7]==(60,66,309,17,2,20,5)
    assert f.state.vector[23]==count+int(any(a in (110,111) and p==PICKER for p,a in zip((ROOM,*seen),actions)))
    return dict(actions=actions,screens=seen,act=2,hp=60,relic_count=int(f.state.vector[23]))


def check_cards(slots):
    e,s,f=reach()
    f=step(s,step(s,f,110),112)
    assert f.page==PAGE
    names=e._source._backend.CARD_IDS
    cards=current_deck(e)
    rng=lambda: [int(n)%(1<<64) for n in probe().audit(e._source._env)["all_rng"][6][1:]]
    start=rng()
    pos=[int(i-203) for i in f.state.vector[2684:2748] if i]
    initial=f
    f=step(s,step(s,f,110+slots[0]),110+slots[0])
    assert f.state.vector==initial.state.vector and f.engine_steps==initial.engine_steps and start==rng()
    try:
        step(s,initial,110+slots[0])
    except StaleFrameError:
        pass
    else:
        raise AssertionError("Stale grid action accepted")
    for n in slots:
        f=step(s,f,110+n)
    after=current_deck(e)
    assert list(after[:-3])==[c for j,c in enumerate(cards) if j not in [pos[k] for k in slots]]
    assert all(c[1]==1 for c in after[-3:]) and f.engine_steps==initial.engine_steps+3 and f.supported_actions[171]
    end_rng=rng()
    f=step(s,f,171)
    assert f.state.vector[:7]==(60,66,309,17,2,20,5)
    return dict(slots=slots,positions=pos,deck=[[names[c[0]-1],c[1]] for c in cards],
                replacements=[names[c[0]-1] for c in after[-3:]],rng_before=start,rng_after=end_rng)


def main():
    rooms=[check_chest(actions) for actions in ((171,),(110,177,171),(110,110,171),(110,177,110,111,171))]
    cases=[check_cards(slots) for slots in ((0,1,2),(2,1,0),(19,8,10),(15,3,18),(1,4,7))]
    original(cases)
    hooks={"rooms.TreasureRoomBoss#onPlayerEntry":"BossChest.<init>","rewards.chests.BossChest#open":"BossRelicSelectScreen.open",
           "screens.select.BossRelicSelectScreen#relicSkipLogic":"AbstractChest.close","ui.buttons.ProceedButton#goToNextDungeon":"noPick"}
    methods=dump(tuple(hooks))
    for key,term in hooks.items():
        cl,m=key.split("#")
        assert term in "\n".join(next(code for name,code in methods[cl].items() if name.startswith(m+"(")))
    write(HERE/"RESULT.json",dict(interface=transform.interface_signature().state_sha256,game_jar=RETAIL,
          source_sha=sha(NATURAL/"run-54072728-16--40-0.json"),rooms=rooms,physical_transformations=cases,
          original_checked="Original chest method references, Astrolabe.onEquip physical grid and transformCard RNG outputs",
          original_probe_sha=sha(HERE/"RetailBossCards.java")))
    print(len(rooms),"chest branches;",len(cases)*3,"original card results and final RNG states agree")


if __name__=="__main__":
    main()
