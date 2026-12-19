from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from ...grids import original
from .session import HERE
def generate(samples):
    values,_=original.load_pools();values['colorless']=original.read(original.HERE/'CARD_ORDER.json')['source_colorless']
    java=original.JAR.parent/'jre/bin/java';root=original.ROOT
    compiler,=[x for x in original.read(root/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in x['path']]
    assert original.sha(Path(compiler['path']))==compiler['sha256']
    cp=f"{original.JAR}:{original.JAR.parent/'ModTheSpire.jar'}";boot=(root/'experiments/golden_loot193/HeadlessBoot.java').read_text()
    extra=('cards.AbstractCard','cards.CardGroup','cards.green.Strike_Green','helpers.CardLibrary','unlock.UnlockTracker','core.Settings','actions.unique.DiscoveryAction','screens.CardRewardScreen')
    token='"characters.AbstractPlayer"';assert boot.count(token)==1
    with TemporaryDirectory() as td:
        dest=Path(td);startup=dest/'HeadlessBoot.java';startup.write_text(boot.replace(token,','.join('"'+i+'"' for i in extra)+','+token))
        pool=dest/'pools';pool.write_text(''.join(f'{k}\t{id}\n' for k in ('common','uncommon','rare','colorless') for id in values[k]))
        table=dest/'input';table.write_text(''.join('\t'.join(map(str,(i,r['kind'],*r['rng_before'])))+'\n' for i,r in enumerate(samples)))
        compile=[java,'-jar',compiler['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',dest,startup,original.HERE.parent/'neow/RetailBox.java',HERE/'RetailHandOffers.java']
        commands=[compile,[java,'-cp',f'{dest}:{cp}','HeadlessBoot',original.JAR,dest/'boot'],[java,'-cp',f"{dest/'boot'}:{dest}:{cp}",'RetailHandOffers',original.JAR,pool,table]]
        for command in commands:
            r=subprocess.run(command,capture_output=True,text=True)
            if r.returncode:raise RuntimeError((r.stderr+r.stdout)[-2300:])
    offers={};skips={}
    for l in r.stdout.splitlines():
        if l.startswith('OFFER\t'):
            _,i,cards,*rng=l.split('\t');offers[int(i)]=(cards.split('|'),list(map(int,rng)))
        if l.startswith('SKIP\t'):
            _,i,hz,updates,*state=l.split('\t');skips[int(i),int(hz)]=(int(updates),list(map(int,state)))
    assert len(offers)==len(samples) and len(skips)==2*len(samples)
    return [(offers[i][0],offers[i][1],dict(sixty=skips[i,60],thirty=skips[i,30])) for i in range(len(samples))]
