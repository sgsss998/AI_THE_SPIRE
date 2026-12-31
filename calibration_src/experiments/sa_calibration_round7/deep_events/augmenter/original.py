"""Run the unmodified original event selector and per-card transformation inside the game's Java runtime."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json, subprocess
from experiments.common_relic193.pools import JAR,ROOT
from experiments.neow_transform_two193.random_audit import load_pools
from experiments.ordinary_reward_hooks193.audit import dump
from experiments.sa_calibration_round6.reference import read,write,sha
from .sample import HERE

def run():
    rows={r['seed']:r for r in read(HERE/'INPUTS.json')}
    pools,silent=load_pools();pools['colorless']=read(HERE.parents[1]/'grids/CARD_ORDER.json')['source_colorless']
    colors=lambda n:'CURSE' if n in (*pools['curse'],'AscendersBane','Necronomicurse','CurseOfTheBell') else 'COLORLESS' if n in pools['colorless'] else 'GREEN'
    table=[[str(seed),*map(str,r['rng']),','.join(c[0]+'~'+colors(c[0]) for c in r['deck'])] for seed,r in rows.items()]
    table.append(['control',*map(str,next(iter(rows.values()))['rng']),'AscendersBane~CURSE,Necronomicurse~CURSE,CurseOfTheBell~CURSE,Strike_G~GREEN,Strike_G~GREEN~bottled,Injury~CURSE,Blind~COLORLESS'])
    compiler,=[r for r in read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in r['path']]
    assert sha(Path(compiler['path']))==compiler['sha256'];java=JAR.parent/'jre/bin/java';cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    with TemporaryDirectory() as t:
        t=Path(t);mark='"characters.AbstractPlayer"';boot=(ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text()
        cl=('cards.AbstractCard','cards.CardGroup','cards.green.Strike_Green','helpers.CardLibrary','unlock.UnlockTracker','relics.PandorasBox','screens.select.GridCardSelectScreen','core.Settings','events.AbstractEvent','events.AbstractImageEvent','events.city.DrugDealer')
        (t/'HeadlessBoot.java').write_text(boot.replace(mark,','.join(map(json.dumps,cl))+','+mark))
        (t/'decks').write_text('\n'.join('\t'.join(r) for r in table))
        (t/'pools').write_text(''.join(k+'\t'+c+'\n' for k in ('common','uncommon','rare','colorless','curse') for c in pools[k]))
        for command in ([java,'-jar',compiler['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',t,t/'HeadlessBoot.java',HERE.parents[1]/'neow/RetailBox.java',HERE/'RetailAugment.java'],[java,'-cp',f'{t}:{cp}','HeadlessBoot',JAR,t/'boot'],[java,'-cp',f'{t/"boot"}:{t}:{cp}','RetailAugment',t/'pools',t/'decks']):
            out=subprocess.run(command,text=True,capture_output=True)
            if out.returncode:raise RuntimeError(out.stdout[-1000:]+out.stderr[-2000:])
    results={}
    for line in out.stdout.splitlines():
        tag,_,rest=line.partition('\t')
        if tag=='MENU':
            seed,loc=rest.split('\t');results[seed]=dict(positions=list(map(int,loc.split(','))),pairs=[])
        if tag=='PAIR':
            seed,i,j,c1,r1,c2,r2,survivors=rest.split('\t');i=int(i);j=int(j)
            orig=list(range(len(table[-1][-1].split(',')) if seed=='control' else len(rows[int(seed)]['deck'])))
            assert [n for n in orig if n not in (i,j)]==list(map(int,survivors.split(',')))
            results[seed]['pairs'].append([i,j,c1,list(map(int,r1.split(','))),c2,list(map(int,r2.split(',')))])
    assert results['control']['positions']==[3,4,5,6]
    methods=dump(('events.city.DrugDealer','screens.select.GridCardSelectScreen'))
    event=methods['events.city.DrugDealer'];grid=methods['screens.select.GridCardSelectScreen']['update()V']
    write(HERE/'ORIGINAL.json',dict(sha256=sha(JAR),kind='original Java methods; physical development decks, original selector and RNG, no full original game',results=results,
        original_event_update=[x for x in event['update()V'] if any(k in x for k in ('selectedCards','iterator','removeCard(','miscRng','transformCard(','getTransformedCard(','ShowCardAndObtainEffect','logMetricTransformCards'))],
        original_grid=[x for x in grid if any(k in x for k in ('numCards','forTransform','selectedCards','ArrayList.remove(','closeCurrentScreen()'))]))
    write(HERE/'POOLS.json',dict(green=silent,colorless=pools['colorless'],curse=pools['curse']))
if __name__=='__main__':run()
