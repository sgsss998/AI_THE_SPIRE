"""Use the retail game's real card classes, permanent objects and bottled-card upgrade dispatch."""
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from hashlib import sha256
from pathlib import Path
import subprocess,json
from experiments.common_relic193.pools import JAR,ROOT
from experiments.ordinary_reward_hooks193.audit import RETAIL,dump
from ...bonfire_colorless.smith.original import classes
from ...deep_state.fights.original import EXTRA
from .classify import HERE,campaign


def run():
    samples=campaign.read(HERE/'DECKS.json')
    wanted={c['native'] for row in samples for c in row['permanent']};catalog={}
    with ZipFile(JAR) as jar:
        for package in ('cards.green','cards.curses','cards.colorless','cards.status'):
            for name,definition in dump(tuple(classes(jar,package))).items():
                instructions=definition.get('<init>()V',())
                ids=[l[7:] for l in instructions if l.startswith('1: LDC ')]
                if len(ids)!=1 or ids[0] not in wanted:continue
                kind,=[l.split('$CardType.')[1].split(':')[0] for l in instructions if '$CardType.' in l]
                catalog[ids[0]]=(name,kind)
    assert wanted==set(catalog),wanted-set(catalog)
    assert campaign.sha(JAR)==RETAIL
    java=JAR.parent/'jre/bin/java';ecj,=[r for r in campaign.read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in r['path']]
    assert campaign.sha(Path(ecj['path']))==ecj['sha256']
    cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    with TemporaryDirectory() as tmp:
        d=Path(tmp);boot=d/'boot';loader=d/'HeadlessBoot.java'
        classes_={*EXTRA,'relics.BottledLightning','relics.BottledTornado',*(n for n,_ in catalog.values())}
        text=(ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text()
        loader.write_text(text.replace('"characters.AbstractPlayer"',','.join(map(json.dumps,sorted(classes_)))+',"characters.AbstractPlayer"'))
        (d/'cases').write_text('\n'.join('\t'.join([str(r['index']),*[
            ','.join((c['native'],*catalog[c['native']],str(c['level']),str(int(c['bottled'])))) for c in r['permanent']]]) for r in samples))
        def execute(*args):
            p=subprocess.run([java,*args],cwd=d,text=True,capture_output=True)
            if p.returncode:raise RuntimeError(p.stdout[-350:]+p.stderr[:1450]+p.stderr[-450:])
            return p.stdout
        faces=d/'CardFaces.java'
        faces.write_text('public class CardFaces {\n'+'\n'.join(
            ' public static class '+name.split('.')[-1]+' extends com.megacrit.cardcrawl.'+name+
            ' { public void initializeTitle(){} public void initializeDescription(){} }' for name,kind in catalog.values())+'\n}')
        execute('-jar',ecj['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',d,loader,campaign.HERE/'neow/RetailBox.java',
                HERE/'RetailSmith.java',faces)
        execute('-cp',f'{d}:{cp}','HeadlessBoot',JAR,boot)
        log=execute('-Djava.awt.headless=true','-cp',f'{boot}:{d}:{cp}','RetailSmith',d/'cases')
    rows=[]
    for line in log.splitlines():
        if line.startswith('ROW\t'):
            _,num,j,pos,card,callback=line.split('\t');rows.append(dict(case=int(num),selection=int(j),position=int(pos),native_card=card,bottle_updated=int(callback)))
    for sample in samples:
        native=[r for r in rows if r['case']==sample['index']]
        assert [r['position'] for r in native]==[c[2] for c in sample['physical_choices']]
        assert all(sample['permanent'][r['position']]['native']==r['native_card'] for r in native)
    code=dump(('characters.AbstractPlayer','cards.CardGroup','vfx.campfire.CampfireSmithEffect'))
    names={'characters.AbstractPlayer':'bottledCardUpgradeCheck','cards.CardGroup':'getUpgradableCards','vfx.campfire.CampfireSmithEffect':'update'}
    sources={key+'#'+fn:sha256('\n'.join(next(v for k,v in code[key].items() if k.split('(')[0]==fn)).encode()).hexdigest() for key,fn in names.items()}
    campaign.write(HERE/'ORIGINAL.json',dict(retail=RETAIL,sources=sources,rows=rows))
    print('Physical retail upgrades',len(rows),flush=True)
if __name__=='__main__':run()
