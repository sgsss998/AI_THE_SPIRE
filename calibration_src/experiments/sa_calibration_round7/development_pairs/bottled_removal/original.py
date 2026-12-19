"""Direct original card-group and relic-object test, plus rule hashes for event and shop callers."""
import json,subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from hashlib import sha256
from ..discovery_boundaries import original as prior
from .session import HERE

def run():
    cards=next(row for row in prior.campaign.read(prior.HERE/'DECKS.json') if row['index']==1053)['permanent']
    names={c['native'] for c in cards};catalog={}
    with ZipFile(prior.JAR) as jar:
        for family in ('cards.green','cards.curses','cards.colorless'):
            for name,code in prior.dump(tuple(prior.classes(jar,family))).items():
                lines=code.get('<init>()V',[]);labels=[l[7:] for l in lines if l.startswith('1: LDC ')]
                if len(labels)==1 and labels[0] in names:
                    typ,=[l.split('$CardType.')[1].split(':')[0] for l in lines if '$CardType.' in l];catalog[labels[0]]=(name,typ)
    assert set(catalog)==names and prior.campaign.sha(prior.JAR)==prior.RETAIL
    ecj,=[item for item in prior.campaign.read(prior.ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in item['path']]
    assert prior.campaign.sha(Path(ecj['path']))==ecj['sha256']
    java=prior.JAR.parent/'jre/bin/java';cp=f"{prior.JAR}:{prior.JAR.parent/'ModTheSpire.jar'}"
    with TemporaryDirectory() as t:
        d=Path(t);boot=d/'boot';loader=d/'HeadlessBoot.java'
        extra={*prior.EXTRA,'core.CardCrawlGame','events.AbstractEvent','events.AbstractImageEvent','events.GenericEventDialog','events.shrines.FountainOfCurseRemoval','vfx.cardManip.PurgeCardEffect','relics.BottledLightning','relics.BottledTornado',*(n for n,k in catalog.values())}
        loader.write_text((prior.ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text().replace('"characters.AbstractPlayer"',','.join(map(json.dumps,sorted(extra)))+',"characters.AbstractPlayer"'))
        faces=d/'CardFaces.java';faces.write_text('public class CardFaces {\n'+'\n'.join('public static class '+n.split('.')[-1]+' extends com.megacrit.cardcrawl.'+n+' {public void initializeTitle(){} public void initializeDescription(){}}' for n,k in catalog.values())+'\n}')
        (d/'input').write_text('\t'.join(['1053']+[','.join((c['native'],*catalog[c['native']],str(c['level']),str(int(c['bottled'])))) for c in cards]))
        def execute(*args):
            p=subprocess.run([java,*args],cwd=d,text=True,capture_output=True)
            if p.returncode:raise RuntimeError(p.stdout[-500:]+p.stderr[-2200:])
            return p.stdout
        execute('-jar',ecj['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',d,loader,faces,prior.HERE/'RetailSmith.java',prior.campaign.HERE/'neow/RetailBox.java',HERE/'RetailRemoval.java')
        execute('-cp',f'{d}:{cp}','HeadlessBoot',prior.JAR,boot)
        out=execute('-Djava.awt.headless=true','-cp',f'{boot}:{d}:{cp}','RetailRemoval',d/'input')
    rows=[]
    for line in out.splitlines():
        if line.startswith('ORIGINAL\t'):
            _,case,old,new,card,uuid,removed,name,uid,size=line.split('\t')
            rows.append(dict(case=case,before_index=int(old),after_index=int(new),card=card,uuid=uuid,removed_index=int(removed),removed=name,removed_uuid=uid,after_size=int(size)))
    wanted={'events.shrines.FountainOfCurseRemoval':('buttonEffect(I)V',),'cards.CardGroup':('removeCard(Lcom/megacrit/cardcrawl/cards/AbstractCard;)V','getGroupWithoutBottledCards','getPurgeableCards'),'shop.ShopScreen':('purgeCard','purchasePurge'),'events.shrines.Bonfire':('buttonEffect','update')}
    code=prior.dump(tuple(wanted));proof={}
    for name,prefs in wanted.items():
        for key,lines in code[name].items():
            if any(key==p or key.split('(')[0]==p for p in prefs):
                proof[name+'#'+key]=dict(sha256=sha256('\n'.join(lines).encode()).hexdigest(),operations=[line for line in lines if any(k in line for k in ('inBottle','LDC AscendersBane','LDC CurseOfTheBell','LDC Necronomicurse','CardGroup.removeCard','ArrayList.remove','getGroupWithoutBottledCards','onMasterDeckChange'))])
    assert len(rows)==5 and proof
    prior.campaign.write(HERE/'ORIGINAL.json',dict(seed=6678010090934033194,origin='retail event.buttonEffect (cleanse and leave) and CardGroup.removeCard on a reconstructed deck; identity UUIDs are assigned by the control',retail_jar=prior.RETAIL,sources=proof,rows=rows))
    print([(r['case'],r['before_index'],r['after_index']) for r in rows])
if __name__=='__main__':run()
