"""Invoke the retail transformation method for every ordered pair in the recorded physical deck."""
import json,subprocess,tempfile
from pathlib import Path
from experiments.common_relic193.pools import JAR,ROOT
from experiments.neow_transform_two193.random_audit import load_pools
from ...deep_events.augmenter import original as retail
from . import source,session

def run():
    case=source.campaign.read(source.HERE/'SOURCE_1052.json');pools,_=load_pools();pools['colorless']=list(session.COLORLESS_ORDER)
    def color(name):
        if name in (*pools['curse'],'AscendersBane'):return 'CURSE'
        if name in (*pools['colorless'],'Ghostly'):return 'COLORLESS'
        if name not in session.aug.GREEN:raise ValueError(name)
        return 'GREEN'
    fixture=retail.HERE/'RetailAugment.java';boot_source=ROOT/'experiments/golden_loot193/HeadlessBoot.java'
    compiler,=[r for r in source.campaign.read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in r['path']]
    assert source.campaign.sha(Path(compiler['path']))==compiler['sha256']
    java=JAR.parent/'jre/bin/java';cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    with tempfile.TemporaryDirectory() as t:
        t=Path(t);classes=('cards.AbstractCard','cards.CardGroup','cards.green.Strike_Green','helpers.CardLibrary','unlock.UnlockTracker','relics.PandorasBox','screens.select.GridCardSelectScreen','core.Settings','events.AbstractEvent','events.AbstractImageEvent','events.city.DrugDealer')
        needle='"characters.AbstractPlayer"';(t/'HeadlessBoot.java').write_text(boot_source.read_text().replace(needle,','.join(map(json.dumps,classes))+','+needle))
        (t/'pools').write_text(''.join(k+'\t'+c+'\n' for k in ('common','uncommon','rare','colorless','curse') for c in pools[k]))
        (t/'deck').write_text('\t'.join(['case',*map(str,case['rng']),','.join(name+'~'+color(name) for name,up in case['deck'])]))
        for cmd in ([java,'-jar',compiler['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',t,t/'HeadlessBoot.java',retail.HERE.parents[1]/'neow/RetailBox.java',fixture],
                    [java,'-cp',f'{t}:{cp}','HeadlessBoot',JAR,t/'boot'],
                    [java,'-cp',f'{t/"boot"}:{t}:{cp}','RetailAugment',t/'pools',t/'deck']):
            out=subprocess.run(cmd,text=True,capture_output=True,check=True)
    rows=[];positions=[]
    for line in out.stdout.splitlines():
        w=line.split('\t')
        if w[0]=='MENU':positions=list(map(int,w[2].split(',')))
        if w[0]!='PAIR':continue
        first,last=int(w[2]),int(w[3]);end1=list(map(int,w[5].split(',')));end2=list(map(int,w[7].split(',')))
        assert list(map(int,w[8].split(',')))==[i for i in range(len(case['deck'])) if i not in (first,last)]
        names=[case['deck'][i][0] for i in (first,last)]
        p1,r1=session.draws(names[:1],case['rng']);p2,r2=session.draws(names,case['rng'])
        assert (w[4],)==p1 and (w[4],w[6])==p2 and tuple(end1)==r1 and tuple(end2)==r2,(first,last,p2,w)
        rows.append([first,last,w[4],w[6],end1,end2])
    assert positions==list(range(1,32)) and {(i,j) for i,j,*x in rows}=={(i,j) for i in positions for j in positions if i!=j}
    source.campaign.write(source.HERE/'RETAIL_PAIRS.json',dict(original=source.campaign.sha(JAR),source=source.campaign.sha(fixture),positions=positions,pairs=rows))
    print(len(rows),'ordered physical pairs match retail RNG and cards',flush=True)
if __name__=='__main__':run()
