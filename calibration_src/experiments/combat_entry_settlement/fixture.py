"""Build the isolated non-natural wallet fixture and bind one reservation before GUI launch."""
from pathlib import Path
import argparse
import fcntl
import json
import shutil
import subprocess
import sys
from uuid import uuid4
from zipfile import ZipFile, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
sys.path.insert(0,str(PROJECT/'scripts'))
from native_runtime import E7,instance,now,prepare,sha,verify,write
from apply_native_bootstrap_guard import apply
from attach_native_settlement import attach as add_boundaries

ID='compact_fixture_cultist_entry_001'
CASE='cultist_entry_stability'
SRC=HERE/'CombatEntryFixture.java'
INITIALIZER=PROJECT/'native_fixture_work/src/compactfixture/FixtureContract.java'
BASE=PROJECT/'native_runtime/compact_native_004/game'
BUILD=HERE/'build/BUILD.json'


def build():
    previous=json.loads((PROJECT/'native_fixture_work/BUILD.json').read_text())
    sources={SRC.name:sha(SRC),str(INITIALIZER.relative_to(PROJECT)):sha(INITIALIZER)}
    assert sources[str(INITIALIZER.relative_to(PROJECT))]==previous['sources']['src/compactfixture/FixtureContract.java']
    pinned={i['path']:i['sha256'] for i in previous['inputs']}
    compiler=next(Path(p) for p in pinned if 'ecj-' in p)
    deps=[BASE/p for p in ('desktop-1.0.jar','ModTheSpire.jar','mods/BaseMod.jar')]
    assert all(sha(p)==pinned[str(p)] for p in [compiler,*deps])
    target=BUILD.parent;target.mkdir()
    classes=target/'classes';classes.mkdir()
    argv=[str(BASE/'jre/bin/java'),'-jar',str(compiler),'-1.8','-cp',':'.join(map(str,deps)),'-d',str(classes),str(INITIALIZER),str(SRC)]
    subprocess.run(argv,check=True)
    descriptor=json.loads((PROJECT/'native_fixture_work/ModTheSpire.json').read_text())
    descriptor.update(name='Compact Native Fixture: Cultist stable entry',version='0.2.0',description='Set starting gold to 37 in an isolated A20 Neow room, once. No changes to offers, rewards, buttons or map.')
    artifact=target/'CompactNativeFixture.jar'
    with ZipFile(artifact,'x',ZIP_DEFLATED) as jar:
        jar.writestr('ModTheSpire.json',json.dumps(descriptor))
        for f in sorted(classes.rglob('*.class')):
            jar.write(f,str(f.relative_to(classes)))
    result=dict(artifact=dict(path=str(artifact),sha256=sha(artifact)),source_sha256=sources,
                inputs={str(p):sha(p) for p in [compiler,*deps]},descriptor=descriptor,
                class_names=[str(p.relative_to(classes)) for p in sorted(classes.rglob('*.class'))],
                gameplay_patches=[],fixture_initialization='one assignment AbstractDungeon.player.gold=37',training_enabled=False)
    write(BUILD,result)


def stage():
    data=json.loads(BUILD.read_text())
    assert sha(SRC)==data['source_sha256'][SRC.name]
    jar=Path(data['artifact']['path'])
    assert sha(jar)==data['artifact']['sha256']
    d=instance(ID)
    prepare(ID)
    apply(ID)
    add_boundaries(d)
    t=verify(d)
    cfg=dict(schema='compact-native-neow-wallet-timing-v1',sample_kind='fixture',training_enabled=False,
             initialization_id=ID,case_id=CASE,ascension=20,character='THE_SILENT',seed='1',fixture_gold=37)
    write(d/'fixture_config.json',cfg)
    reservation=dict(schema='compact-native-fixture-reservation-v1',status='reserved',budget_kind='fixture_initialization',
        budget_limit=256,reservation_id=str(uuid4()),initialization_id=ID,case_id=CASE,config_sha256=sha(d/'fixture_config.json'),launch_id=str(uuid4()))
    budget=PROJECT/'reports/NATIVE_FIXTURE_BUDGET.json'
    with (PROJECT/'reports/.native_budget.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        ledger=json.loads(budget.read_bytes())
        inherited=json.loads((E7/'case_ledger.json').read_bytes());used=sum(r.get('budget_charge',1) for r in inherited['initializations'])
        assert inherited['fixture_initialization_limit']==256 and used+len(ledger['reservations'])<256
        assert not any(r['initialization_id']==ID for r in ledger['reservations'])
        ledger['reservations'].append(dict(reservation,instance=str(d),reserved_utc=now(),inherited_reservations=used,
            inherited_ledger_sha256=sha(E7/'case_ledger.json'),actual_ascension=20,actual_wallet=37,
            uncertain_initialization_consumes_budget=True))
        temp=budget.with_suffix('.tmp');write(temp,ledger);temp.replace(budget)
    write(d/'fixture_reservation.json',reservation)
    pinned=d/'input_manifests/neow_wallet_BUILD.json'
    shutil.copy2(BUILD,pinned)
    local=d/'game/mods/CompactNativeFixture.jar'
    shutil.copy2(jar,local);local.chmod(0o444)
    for f,orig in ((local,jar),(pinned,BUILD),(d/'fixture_config.json',Path(__file__)),(d/'fixture_reservation.json',budget)):
        t['files'][str(f.relative_to(d))]=dict(source=str(orig),sha256=sha(f))
    t['extensions'].append(dict(kind='native_fixture',modid='compactnativefixture',version='0.2.0',
            build_manifest=str(pinned.relative_to(d)),build_sha256=sha(pinned),sha256=sha(local)))
    t['mods_requested'].append('compactnativefixture')
    t['expected_loaded_mods'].append('- compactnativefixture (0.2.0)')
    t.update(fixture_mode=True,fixture_seed='1',fixture_ascension=20,reserved_launch_id=reservation['launch_id'])
    write(d/'target.json',t)
    verify(d)
    print(ID,reservation['reservation_id'],'fixture-only')


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('op',choices=['build','stage'])
    args=parser.parse_args()
    (build if args.op=='build' else stage)()
