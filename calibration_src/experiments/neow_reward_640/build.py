"""Build only the curse-paid opening input against a private copy of the known engine archive."""
from pathlib import Path
import json
import shutil
import subprocess
from uuid import uuid4
from experiments.neow_rules_patch.build import digest, ORIGINAL, ORIGINAL_SHA, PINNED_BUILD, PINNED_SHA, ROOT

HERE=Path(__file__).resolve().parent

def build():
    assert digest(ORIGINAL)==ORIGINAL_SHA and digest(PINNED_BUILD)==PINNED_SHA
    parent=json.loads(PINNED_BUILD.read_bytes())
    for path,expected in parent['sources'].items():
        assert digest(ROOT/path)==expected,path
    args=list(parent['modules']['_fixture_setup']['args'])
    original_archive=Path(args[-3])
    dest=HERE/'build'/str(uuid4())
    dest.mkdir(parents=True)
    old='''        case Neow::Bonus::RANDOM_COLORLESS_2:
            regainControlAction(*this); // hack because curse is received first
            regainControlAction = returnToMapAction;
            openCombatRewardScreen(Neow::getColorlessCardReward(neowRng, cardRng, true), false);
            break;'''
    new='''        case Neow::Bonus::RANDOM_COLORLESS_2: {
            // Retail opens the reward using cardRng, then the queued curse update takes its cardRng draw.
            auto cards = Neow::getColorlessCardReward(neowRng, cardRng, true);
            regainControlAction(*this);
            regainControlAction = returnToMapAction;
            openCombatRewardScreen(cards, false);
            break;
        }'''
    content=ORIGINAL.read_text()
    assert content.count(old)==1
    patched=dest/'GameContext.cpp'
    patched.write_text(content.replace(old,new))
    member='GameContext.cpp.o'
    subprocess.run(['/usr/bin/c++','-std=c++17','-O3','-DNDEBUG','-fPIC','-Wno-shift-count-overflow',
                    *[i for i in args if i.startswith('-I')],'-c',str(patched),'-o',member],cwd=dest,check=True)
    local=dest/'libsts_core.a'
    shutil.copyfile(original_archive,local)
    subprocess.run(['/usr/bin/ar','-r',str(local),member],cwd=dest,check=True)
    def archive(command,lib,*names):
        return subprocess.check_output(['/usr/bin/ar',command,str(lib),*names])
    members=archive('-t',local).decode().splitlines()
    assert members==archive('-t',original_archive).decode().splitlines() and members.count(member)==1
    changed=[m for m in members if not m.startswith('__.') and archive('-p',local,m)!=archive('-p',original_archive,m)]
    assert changed==[member]
    name='_neow_curse_card_order'
    out=dest/parent['modules']['_fixture_setup']['file'].replace('_fixture_setup',name)
    args[-4:]=[str(HERE/'kernel.cpp'),str(local),'-o',str(out)]
    subprocess.run(args,check=True)
    files=(PINNED_BUILD,original_archive,ORIGINAL,Path(__file__),HERE/'kernel.cpp',patched,local)
    receipt=dict(name=name,file=out.name,sha256=digest(out),parent_sha256=PINNED_SHA,changed_members=changed,
                 sources={str(f.relative_to(ROOT)):digest(f) for f in files},training_eligible=False)
    manifest=dest/'BUILD.json';manifest.write_text(json.dumps(receipt,indent=2)+'\n')
    print(manifest.relative_to(HERE),digest(manifest))
if __name__=='__main__':
    build()
