"""Invoke the shipped card-reward, dungeon-chance and egg code for each physical purchase."""
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from experiments.neow_transform_two193.random_audit import load_pools
from experiments.ordinary_reward_hooks193.audit import dump, JAR, RETAIL
from experiments.sa_calibration_round6.reference import read, write, ROOT, sha

HERE = Path(__file__).parent
EGGS = {'FROZEN_EGG':'FrozenEgg2','MOLTEN_EGG':'MoltenEgg2','TOXIC_EGG':'ToxicEgg2'}

def original_types():
    with ZipFile(JAR) as jar:
        classes = tuple(n[23:-6].replace('/','.') for n in jar.namelist()
                        if n.startswith('com/megacrit/cardcrawl/cards/green/') and n.endswith('.class') and '$' not in n)
    types = {}
    for methods in dump(classes).values():
        init = methods.get('<init>()V', [])
        kinds = {re.search(r'\$CardType\.(\w+):', x)[1] for x in init if 'GETSTATIC ' in x and 'AbstractCard$CardType.' in x}
        names = [line.split('LDC ',1)[1] for line in init[:4] if 'LDC ' in line]
        if len(kinds) == 1 and len(names) == 1:
            types[names[0]] = next(iter(kinds))
    return types

def run():
    rows = read(HERE/'BRANCHES.json')
    compiler, = [r for r in read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in r['path']]
    assert sha(JAR) == RETAIL and sha(Path(compiler['path'])) == compiler['sha256']
    java = JAR.parent/'jre/bin/java'
    cp = f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    types = original_types()
    cards, _ = load_pools()
    extra = ('cards.AbstractCard','cards.CardGroup','cards.green.Strike_Green','core.Settings','helpers.CardLibrary','helpers.ModHelper',
             'map.MapRoomNode','rooms.ShopRoom','shop.Merchant','core.OverlayMenu','ui.buttons.DynamicBanner','ui.buttons.CancelButton',
             'ui.buttons.ProceedButton','screens.CombatRewardScreen','unlock.UnlockTracker','relics.PandorasBox','dungeons.Exordium','dungeons.TheCity',
             'relics.FrozenEgg2','relics.MoltenEgg2','relics.ToxicEgg2')
    with TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        boot = tmp/'HeadlessBoot.java'
        boot.write_text((ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text().replace('"characters.AbstractPlayer"',','.join('"'+s+'"' for s in extra)+',"characters.AbstractPlayer"'))
        pool = tmp/'pool'
        pool.write_text(''.join(f'{k}\t{name}\t{types[name]}\n' for k in ('common','uncommon','rare') for name in cards[k]))
        cases = tmp/'cases'
        cases.write_text('\n'.join('\t'.join(map(str,[*r['card_before'][:2],r['card_before'][3],5 if 'groups' in r else 1,
                    int(r['act']),','.join(EGGS[n] for n in r['held'] if n in EGGS)])) for r in rows))
        def execute(args):
            job = subprocess.run(args,capture_output=True,text=True,cwd=tmp)
            if job.returncode: raise RuntimeError(job.stderr[-1400:]+job.stdout[-200:])
            return job.stdout
        execute([java,'-jar',compiler['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',tmp,boot,HERE.parents[1]/'neow/RetailBox.java',HERE/'RetailTypedGifts.java'])
        execute([java,'-cp',f'{tmp}:{cp}','HeadlessBoot',JAR,tmp/'boot'])
        output = execute([java,'-Djava.awt.headless=true','-cp',f"{tmp/'boot'}:{tmp}:{cp}",'RetailTypedGifts',pool,cases])
    data, groups = [], []
    for line in output.splitlines():
        if line.startswith('GROUP\t'): groups.append(line.split('\t')[1].split(','))
        if line.startswith('RNG\t'):
            r=rows[len(data)]
            end=list(map(int,line.split('\t')[1:]))
            assert end==r['card_after'][:2]+[r['card_after'][2]-r['card_before'][2]]
            assert r.get('groups',groups)==groups,(r['seed'],groups,r.get('groups'))
            data.append(dict(seed=r['seed'],step=r['step'],groups=groups,group_was_displayed='groups' in r,end=end));groups=[]
    assert len(data)==len(rows)
    write(HERE/'ORIGINAL.json',dict(jar=RETAIL,tests=data,types={name:types[name] for group in ('common','uncommon','rare') for name in cards[group]}))

if __name__=='__main__':run()
