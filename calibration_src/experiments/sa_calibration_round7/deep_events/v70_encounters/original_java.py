from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess,json
from hashlib import sha256
from experiments.neow_transform_two193.random_audit import load_pools
from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from ..augmenter import original as old
from . import sample
def run():
    root=old.ROOT;pools,_=load_pools();pools['colorless']=sample.read(old.HERE.parents[1]/'grids/CARD_ORDER.json')['source_colorless']
    source=next(r for r in sample.read(sample.HERE/'INPUTS.json') if r['seed']==sample.AUGMENT);deck=source['deck']
    colors=lambda c:'CURSE' if c in (*pools['curse'],'AscendersBane') else 'COLORLESS' if c in pools['colorless'] else 'GREEN'
    compiler,=[r for r in old.read(root/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in r['path']]
    assert old.sha(Path(compiler['path']))==compiler['sha256'] and old.sha(JAR)==RETAIL
    java=JAR.parent/'jre/bin/java';cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    with TemporaryDirectory() as temp:
        t=Path(temp);mark='"characters.AbstractPlayer"';boot=(root/'experiments/golden_loot193/HeadlessBoot.java').read_text()
        cls=('cards.AbstractCard','cards.CardGroup','cards.green.Strike_Green','helpers.CardLibrary','unlock.UnlockTracker','relics.PandorasBox','screens.select.GridCardSelectScreen','core.Settings','events.AbstractEvent','events.AbstractImageEvent','events.city.DrugDealer')
        (t/'HeadlessBoot.java').write_text(boot.replace(mark,','.join(map(json.dumps,cls))+','+mark))
        (t/'decks').write_text('\t'.join(map(str,[source['seed'],*source['rng'],','.join(c[0]+'~'+colors(c[0]) for c in deck)])))
        (t/'pools').write_text(''.join(k+'\t'+c+'\n' for k in ('common','uncommon','rare','colorless','curse') for c in pools[k]))
        for cmd in ([java,'-jar',compiler['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',t,t/'HeadlessBoot.java',old.HERE.parents[1]/'neow/RetailBox.java',old.HERE/'RetailAugment.java'],[java,'-cp',f'{t}:{cp}','HeadlessBoot',JAR,t/'boot'],[java,'-cp',f'{t/"boot"}:{t}:{cp}','RetailAugment',t/'pools',t/'decks']):
            out=subprocess.run(['/usr/bin/nice','-n','10',*cmd],check=True,text=True,capture_output=True)
    pairs=[]
    for l in out.stdout.splitlines():
        v=l.split('\t')
        if v[0]=='MENU':positions=[int(i) for i in v[2].split(',')]
        if v[0]=='PAIR':
            i,j=map(int,v[2:4]);observed=[int(n) for n in v[8].split(',')]
            assert observed==[k for k in range(len(deck)) if k not in (i,j)]
            pairs.append([i,j,v[4],list(map(int,v[5].split(','))),v[6],list(map(int,v[7].split(',')))])
    assert len(pairs)==len(positions)*(len(positions)-1) and positions==list(range(1,len(deck)))
    classes=('relics.PaperCrane','relics.FusionHammer','relics.Omamori','relics.Strawberry','relics.Boot','relics.BronzeScales','relics.BustedCrown','relics.Whetstone','relics.DreamCatcher','relics.Ectoplasm','events.exordium.GoopPuddle','events.shrines.GremlinMatchGame','potions.GamblersBrew','potions.AbstractPotion','vfx.cardManip.ShowCardAndObtainEffect','characters.AbstractPlayer')
    methods=dump(classes);relevant={}
    for cl in classes:
        keys=[k for k in methods[cl] if k.startswith(('on','buttonEffect','update()','gainGold','wasHPLost','canUse','canDiscard','use('))]
        relevant[cl]={k:sha256('\n'.join(methods[cl][k]).encode()).hexdigest() for k in keys}
    assert 'onObtainCard' not in str(relevant['relics.Strawberry'])+str(relevant['relics.Boot'])+str(relevant['relics.BronzeScales'])
    sample.write(sample.HERE/'ORIGINAL_RULES.json',dict(retail=RETAIL,methods=relevant,existing_matching_report=old.sha(sample.HERE.parents[2]/'match_retail193/RESULT.json'),source='Original game class method evidence and physical Java transform-selector calls',positions=positions,pairs=pairs))
if __name__=='__main__':run()
