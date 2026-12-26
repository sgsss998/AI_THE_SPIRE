"""Drive the original Neow common relic in dedicated, seed-checked A20 game profiles."""
from pathlib import Path
import subprocess
import sys

from experiments.neow_maxhp193 import native as base
from experiments.neow_direct_frontier193 import fixture
from experiments.runtime_death_boundary import live
from experiments.action193_native import stage as wire
from native_runtime import GAME, sha, verify, write
from native_pilot import libraries, bind, read
from native_fixture_control import step_fixture

HERE=Path(__file__).resolve().parent
CASES={kind:(f"compact_fixture_neow_common_seed{seed}", "common_relic_"+kind, encoded, seed)
       for kind,seed,encoded in (("whetstone",35,"10"),("nunchaku",36,"11"))}
RELICS={"whetstone":"Whetstone","nunchaku":"Nunchaku"}

def stage():
    path=base.PARENT/"ReadOnlyWalletFixture.java"
    assert sha(path)==read(base.PARENT/"build_matched/BUILD.json")["source_sha256"][path.name]
    before='("coffee_dripper_swap".equals(caseId) && "M".equals(seed)) ||\n                       ("neow_lament".equals(caseId) && "N".equals(seed))'
    source=path.read_text()
    assert source.count(before)==1
    clauses=[f'("{case_id}".equals(caseId) && "{encoded}".equals(seed))' for _,case_id,encoded,_ in CASES.values()]
    (HERE/path.name).write_text(source.replace(before," ||\n                       ".join(clauses)))
    java=fixture.BASE/"jre/bin/java"
    archived=base.ROOT/"experiments/ordinary_death193/fixture_build_v2/seed_classes"
    for _,_,encoded,number in CASES.values():
        answer=subprocess.check_output([java,"-cp",str(archived)+":"+str(GAME/"desktop-1.0.jar"),"SeedRoundTrip",str(number)],text=True)
        assert answer.strip()==f"{number}={encoded}={number}",answer
    fixture.HERE=HERE
    fixture.CASES=CASES
    fixture.build(matched=True)
    for kind,(name,*_) in CASES.items():
        fixture.stage(kind,matched=True)
        dest=base.ROOT/"native_runtime"/name
        cfg=verify(dest)
        for rel in (*wire.PINNED,"src/core/grid193.py"):
            f=dest/"transport_snapshot"/rel
            if rel in wire.PINNED:
                assert sha(f)==wire.PINNED[rel]
                content=wire.rendered(rel)
            else:
                assert not f.exists()
                content=(wire.HERE/"grid.py").read_bytes()
            f.write_bytes(content)
            cfg["files"][str(f.relative_to(dest))]=dict(source="experiments/action193_native/stage.py",sha256=sha(f),legacy_sha256=wire.PINNED.get(rel))
        cfg["native_action_version"]=live.ACTION_VERSION
        write(dest/"target.json",cfg)
        verify(dest)

def drive(kind,dest):
    fixture.CASES=CASES
    sys.path.insert(0,str(base.PARENT))
    from experiments.neow_direct_frontier193 import control
    control.case=fixture.case
    transport_type,_,_,capture,*_=libraries(dest)
    transport,session,log,_=bind(dest,transport_type)
    control.start(kind,True,dest,transport,session,log,capture)
    for index,action in enumerate((110,111,110)):
        frame=transport.read_current()
        g=frame.raw["game_state"]
        assert (g["floor"],g["gold"],g["seed"],g["ascension_level"])==(0,99,CASES[kind][3],20)
        assert g["screen_type"]=="EVENT" and g["screen_state"]["event_id"]=="Neow Event"
        if index==0:
            assert g["choice_list"]==["talk"]
        if index==1:
            title=g["choice_list"][1].lower()
            assert len(g["choice_list"])==4 and "relic" in title and "common" in title, title
            assert [r["id"] for r in g["relics"]]==["Ring of the Snake"]
        if index==2:
            assert g["choice_list"]==["leave"]
        step_fixture(dest,transport,session,log,capture,action,expected_snapshot=(frame.session,frame.sequence,frame.raw_hash))
    g=transport.read_current().raw["game_state"]
    assert g["screen_type"]=="MAP" and [r["id"] for r in g["relics"]]==["Ring of the Snake",RELICS[kind]]
    status=read(session/"status.json")
    assert not status["quarantine"] and not status["pending"]

def run(kind):
    name=CASES[kind][0]
    dest=base.ROOT/"native_runtime"/name
    live.ID=name
    live.DEST=dest
    live.drive=lambda:drive(kind,dest)
    live.run()

if __name__=="__main__":
    if sys.argv[1]=="stage":
        stage()
    elif sys.argv[1]=="run":
        run(sys.argv[2])
