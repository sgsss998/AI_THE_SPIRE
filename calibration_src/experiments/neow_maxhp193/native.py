"""One seed-25 A20 fixture with the previously checked starting-wallet read-only assertion."""
from pathlib import Path
import importlib.util
import subprocess
import sys
from hashlib import sha256
from zipfile import ZipFile
from experiments.neow_direct_frontier193 import fixture as original
from experiments.runtime_death_boundary import live
from experiments.action193_native import stage as wire
from native_runtime import GAME,write,verify,sha
from native_pilot import libraries,bind,read
from native_fixture_control import step_fixture

HERE=Path(__file__).resolve().parent
ID='compact_fixture_neow_maxhp_seed25'
ROOT=original.PROJECT
DEST=ROOT/'native_runtime'/ID
CASES={'maxhp':(ID,'neow_maxhp_timing','Q',25)}
PARENT=Path(original.__file__).parent

def stage():
    source=PARENT/'ReadOnlyWalletFixture.java'
    assert sha(source)==read(PARENT/'build_matched/BUILD.json')['source_sha256'][source.name]
    data=source.read_text()
    before='("coffee_dripper_swap".equals(caseId) && "M".equals(seed)) ||\n                       ("neow_lament".equals(caseId) && "N".equals(seed))'
    assert data.count(before)==1
    (HERE/source.name).write_text(data.replace(before,'("neow_maxhp_timing".equals(caseId) && "Q".equals(seed))'))
    # Invoke retail SeedHelper; both source class files are byte-identical.
    archived=ROOT/'experiments/ordinary_death193/fixture_build_v2/seed_classes'
    klass='com/megacrit/cardcrawl/helpers/SeedHelper.class'
    jar=original.BASE/'desktop-1.0.jar';retail=GAME/'desktop-1.0.jar'
    with ZipFile(jar) as x,ZipFile(retail) as y:
        assert x.read(klass)==y.read(klass)
        h=sha256(y.read(klass)).hexdigest()
    result=subprocess.check_output([original.BASE/'jre/bin/java','-cp',str(archived)+':'+str(retail),'SeedRoundTrip','25'],text=True).strip()
    assert result=='25=Q=25';write(HERE/'SEED.json',dict(result=result,retail_class_sha256=h,retail_archive_sha256=sha(retail)))
    original.HERE=HERE;original.CASES=CASES
    original.build(matched=True);original.stage('maxhp',matched=True)
    cfg=verify(DEST)
    for rel in (*wire.PINNED,'src/core/grid193.py'):
        f=DEST/'transport_snapshot'/rel
        if rel in wire.PINNED:
            assert sha(f)==wire.PINNED[rel];content=wire.rendered(rel)
        else:
            assert not f.exists();content=(wire.HERE/'grid.py').read_bytes()
        f.write_bytes(content);cfg['files'][str(f.relative_to(DEST))]=dict(source='experiments/action193_native/stage.py',sha256=sha(f),legacy_sha256=wire.PINNED.get(rel))
    cfg['native_action_version']=live.ACTION_VERSION;write(DEST/'target.json',cfg);verify(DEST)


def drive():
    # Call the source-verified existing fixture starter with the single new case bound.
    original.CASES=CASES;sys.path.insert(0,str(PARENT))
    from experiments.neow_direct_frontier193 import control
    control.case=original.case
    T,_,_,capture,*_=libraries(DEST);t,s,log,_=bind(DEST,T)
    control.start('maxhp',True,DEST,t,s,log,capture)
    for i,aid in enumerate((110,111,110)):
        current=t.read_current();g=current.raw['game_state']
        assert (g['seed'],g['floor'],g['ascension_level'],g['gold'])==(25,0,20,99)
        if i==0:assert g['choice_list']==['talk'] and (g['current_hp'],g['max_hp'])==(59,66)
        if i==1:assert len(g['choice_list'])==4 and g['choice_list'][1]=='max hp +6' and (g['current_hp'],g['max_hp'])==(59,66)
        if i==2:assert g['screen_type']=='EVENT' and g['choice_list']==['leave']
        step_fixture(DEST,t,s,log,capture,aid,expected_snapshot=(current.session,current.sequence,current.raw_hash))
    status=read(s/'status.json');assert not status['quarantine'] and not status['pending']
    assert t.read_current().raw['game_state']['screen_type']=='MAP'

def run():
    live.ID=ID;live.DEST=DEST;live.drive=drive;live.run()

if __name__=='__main__':{'stage':stage,'run':run}[sys.argv[1]]()
