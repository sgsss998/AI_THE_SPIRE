"""Use the game JAR's real card definitions, eligibility filter and bottled Neutralize upgrade."""
import re,json,subprocess
from zipfile import ZipFile
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.common_relic193.pools import JAR,ROOT
from experiments.ordinary_reward_hooks193.audit import dump
from experiments.sa_calibration_round6.reference import read,write,sha
from ...grids.rules import classes
from .sample import HERE
def run():
    samples=read(HERE/'INPUTS.json');wanted={c[0] for d in samples for c in d['permanent']};catalog={}
    with ZipFile(JAR) as jar:
        for group in ('cards.green','cards.curses','cards.colorless'):
            for name,defn in dump(tuple(classes(jar,group))).items():
                ins=defn.get('<init>()V',[]);ids=[x[7:] for x in ins if x.startswith('1: LDC ')]
                if len(ids)==1 and ids[0] in wanted:
                    typ,=[x.split('$CardType.')[1].split(':')[0] for x in ins if '$CardType.' in x];catalog[ids[0]]=(name,typ)
    assert wanted==set(catalog),wanted-set(catalog)
    compiler,=[r for r in read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in r['path']]
    assert sha(Path(compiler['path']))==compiler['sha256'];java=JAR.parent/'jre/bin/java';cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    with TemporaryDirectory() as t:
        t=Path(t);boot=(ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text();marker='"characters.AbstractPlayer"'
        cl={'cards.AbstractCard','cards.CardGroup','cards.green.Strike_Green','helpers.CardLibrary','relics.PandorasBox',*(n for n,_ in catalog.values())}
        (t/'HeadlessBoot.java').write_text(boot.replace(marker,','.join(map(json.dumps,sorted(cl)))+','+marker))
        (t/'cases').write_text('\n'.join('\t'.join([str(s['seed']),*[','.join([c[0],*catalog[c[0]],str(c[2]),str(int(c[-1]))]) for c in s['permanent']]]) for s in samples))
        for command in ([java,'-jar',compiler['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',t,t/'HeadlessBoot.java',HERE.parents[1]/'neow/RetailBox.java',HERE/'RetailSmith.java'],[java,'-cp',f'{t}:{cp}','HeadlessBoot',JAR,t/'boot'],[java,'-cp',f'{t/"boot"}:{t}:{cp}','RetailSmith',t/'cases']):
            out=subprocess.run(command,text=True,capture_output=True)
            if out.returncode:raise RuntimeError(out.stderr[-2000:]+out.stdout[-500:])
    results=[];bottle=[]
    for line in out.stdout.splitlines():
        if line.startswith('BOTTLED\t'):bottle.append(line.split('\t')[1:])
        if line.startswith('SMITH\t'):
            _,seed,positions=line.split('\t');s=next(d for d in samples if str(d['seed'])==seed);loc=[int(v) for v in positions.split(',')]
            assert loc==[i for i,c in enumerate(s['permanent']) if catalog[c[0]][1] not in ('CURSE','STATUS') and c[2]==0]
            results.append(dict(seed=int(seed),positions=loc,faces=[s['permanent'][i][0] for i in loc]))
    assert len(results)==3 and sum(len(row['positions']) for row in results)==49 and bottle==[['5145830990910794758','12','Neutralize','4','2']]
    methods=dump(('vfx.campfire.CampfireSmithEffect','characters.AbstractPlayer'))
    write(HERE/'ORIGINAL.json',dict(jar=sha(JAR),source='retail Java methods with reproduced physical development decks; title rendering suppressed for Neutralize',rows=results,
            bottled=dict(seed=int(bottle[0][0]),slot=12,damage=4,weak=2,object_preserved=True),
            smith_calls=[x for x in methods['vfx.campfire.CampfireSmithEffect']['update()V'] if any(k in x for k in ('.upgrade()','.bottledCardUpgradeCheck(','.getUpgradableCards(','GridCardSelectScreen.open('))],
            bottle_calls=[x for x in methods['characters.AbstractPlayer']['bottledCardUpgradeCheck(Lcom/megacrit/cardcrawl/cards/AbstractCard;)V'] if 'setDescriptionAfterLoading' in x]))
if __name__=='__main__':run()
