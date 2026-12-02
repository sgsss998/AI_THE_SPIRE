"""Three one-shot, 37-gold fixtures. Original encounter, deck, draw order, HP and combat rules."""
from copy import deepcopy
import fcntl
import json
from pathlib import Path
import shutil
import subprocess
import sys
from uuid import uuid4
from zipfile import ZipFile,ZIP_DEFLATED

from experiments.runtime_death_boundary import live
from experiments.combat_entry_settlement import fixture as wallet
from experiments.action193_native import stage as wire
from native_runtime import E7,now,prepare,sha,verify,write
from native_pilot import read

ROOT=live.ROOT
HERE=Path(__file__).resolve().parent
BUILD=HERE/'fixture_build_v2/BUILD.json'
CASES={10:('A','green','FuzzyLouseDefensive'),19:('J','spike','FuzzyLouseNormal'),18:('I','spike','SpikeSlime_S')}
def dest(seed): return ROOT/'native_runtime'/('compact_fixture_ordinary_'+CASES[seed][1]+('_002' if seed==18 else '_001'))
def build():
    old=read(wallet.BUILD)
    assert sha(wallet.SRC)==old['source_sha256'][wallet.SRC.name]
    assert all(sha(Path(p))==h for p,h in old['inputs'].items())
    assert sha(wallet.INITIALIZER)==old['source_sha256'][str(wallet.INITIALIZER.relative_to(ROOT))]
    oldtext=wallet.SRC.read_text()
    substitutions=[('"cultist_entry_stability"','"ordinary_death_stability"'),
        ('!"1".equals(FixtureContract.text(config,"seed"))','!java.util.Arrays.asList("A","K","J","I").contains(FixtureContract.text(config,"seed"))')]
    for a,b in substitutions:
        assert oldtext.count(a)==1
        oldtext=oldtext.replace(a,b)
    BUILD.parent.mkdir();src=BUILD.parent/wallet.SRC.name;src.write_text(oldtext);classes=BUILD.parent/'classes';classes.mkdir()
    compiler=next(Path(p) for p in old['inputs'] if 'ecj-' in p)
    dep=[wallet.BASE/p for p in ('desktop-1.0.jar','ModTheSpire.jar','mods/BaseMod.jar')]
    subprocess.run([str(wallet.BASE/'jre/bin/java'),'-jar',str(compiler),'-1.8','-cp',':'.join(map(str,dep)),'-d',str(classes),str(wallet.INITIALIZER),str(src)],check=True)
    desc=dict(old['descriptor'],name='Compact Native Fixture: ordinary death timing',description='Only starting gold is set to 37 once. Native original encounter and combat.')
    art=BUILD.parent/'CompactNativeFixture.jar'
    with ZipFile(art,'x',ZIP_DEFLATED) as z:
        z.writestr('ModTheSpire.json',json.dumps(desc))
        for f in sorted(classes.rglob('*.class')):z.write(f,str(f.relative_to(classes)))
    write(BUILD,dict(artifact=dict(path=str(art),sha256=sha(art)),original_build_sha256=sha(wallet.BUILD),inputs=old['inputs'],
                    original_source_sha256=sha(wallet.SRC),source_sha256=sha(src),descriptor=desc,gameplay_patches=[],training_eligible=False))


def stage(seed):
    out=dest(seed);key,case,_=CASES[seed];name=out.name
    source=read(BUILD);assert sha(Path(source['artifact']['path']))==source['artifact']['sha256']
    prepare(name);wallet.apply(name);wallet.add_boundaries(out);cfg=verify(out)
    declaration=dict(schema='compact-native-neow-wallet-timing-v1',sample_kind='fixture',training_enabled=False,initialization_id=name,
                     case_id='ordinary_death_stability',ascension=20,character='THE_SILENT',seed=key,fixture_gold=37)
    write(out/'fixture_config.json',declaration)
    r=dict(schema='compact-native-fixture-reservation-v1',status='reserved',budget_kind='fixture_initialization',budget_limit=256,
           reservation_id=str(uuid4()),initialization_id=name,case_id=declaration['case_id'],config_sha256=sha(out/'fixture_config.json'),launch_id=str(uuid4()))
    budget=ROOT/'reports/NATIVE_FIXTURE_BUDGET.json'
    with (budget.parent/'.native_budget.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX);ledger=read(budget);inh=read(E7/'case_ledger.json')
        used=sum(x.get('budget_charge',1) for x in inh['initializations'])
        assert used+len(ledger['reservations'])<inh['fixture_initialization_limit']==256 and not any(x['initialization_id']==name for x in ledger['reservations'])
        ledger['reservations'].append(dict(r,instance=str(out),reserved_utc=now(),inherited_reservations=used,
             inherited_ledger_sha256=sha(E7/'case_ledger.json'),actual_ascension=20,actual_wallet=37,uncertain_initialization_consumes_budget=True))
        tmp=budget.with_suffix('.tmp');write(tmp,ledger);tmp.replace(budget)
    write(out/'fixture_reservation.json',r)
    pinned=out/'input_manifests/native_ordinary_death_fixture_BUILD.json';shutil.copy2(BUILD,pinned)
    art=Path(source['artifact']['path']);local=out/'game/mods/CompactNativeFixture.jar';shutil.copy2(art,local);local.chmod(0o444)
    for f,origin in ((pinned,BUILD),(local,art),(out/'fixture_config.json',Path(__file__)),(out/'fixture_reservation.json',budget)):
        cfg['files'][str(f.relative_to(out))]=dict(source=str(origin),sha256=sha(f))
    cfg['extensions'].append(dict(kind='native_fixture',modid='compactnativefixture',version='0.2.0',
        build_manifest=str(pinned.relative_to(out)),build_sha256=sha(pinned),sha256=sha(local)))
    cfg['mods_requested'].append('compactnativefixture');cfg['expected_loaded_mods'].append('- compactnativefixture (0.2.0)')
    cfg.update(fixture_mode=True,fixture_seed=key,fixture_ascension=20,reserved_launch_id=r['launch_id'])
    for rel in (*wire.PINNED,'src/core/grid193.py'):
        f=out/'transport_snapshot'/rel
        if rel in wire.PINNED:
            assert sha(f)==wire.PINNED[rel]
            b=wire.rendered(rel)
        else:
            assert not f.exists();b=(wire.HERE/'grid.py').read_bytes()
        f.write_bytes(b)
        cfg['files'][str(f.relative_to(out))]=dict(source='experiments/action193_native/stage.py',sha256=sha(f),legacy_sha256=wire.PINNED.get(rel))
    cfg['native_action_version']=live.ACTION_VERSION
    write(out/'target.json',cfg);verify(out)
    print(name,r['launch_id'])

if __name__=='__main__':
    if sys.argv[1]=='build':build()
    else:stage(int(sys.argv[1]))
