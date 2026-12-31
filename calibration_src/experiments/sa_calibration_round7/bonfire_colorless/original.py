"""Run original CardGroup filtering/identity, Bonfire offer/reward and preview cancellation."""
from pathlib import Path
import json,subprocess
from tempfile import TemporaryDirectory
from experiments.common_relic193.pools import JAR,ROOT
from experiments.ordinary_reward_hooks193.audit import dump
from experiments.sa_calibration_round6.reference import read,sha,write
from .retail import HERE,catalogue

def run():
    cards=catalogue()['cards']
    extra={'AscendersBane':('cards.curses.AscendersBane','curse'),'CurseOfTheBell':('cards.curses.CurseOfTheBell','curse'),
           'Necronomicurse':('cards.curses.Necronomicurse','curse')}
    for k,(cls,tier) in extra.items():
        cards[k]={'source_class':cls,'tier':tier}
    deck=['AscendersBane',*['Strike_G']*5,*['Defend_G']*4,'Survivor','Neutralize','Slice','Blind']
    cases=[('natural-'+str(i),i,deck,False) for i in range(1,14)]
    cases.extend(('colorless-'+name,1,['AscendersBane',name],False) for name,card in cards.items() if '.colorless.' in card['source_class'])
    cases.append(('excluded-cards',3,['AscendersBane','Necronomicurse','CurseOfTheBell','Blind','Blind'],True))
    java=JAR.parent/'jre/bin/java'
    compiler,=[r for r in read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in r['path']]
    assert sha(Path(compiler['path']))==compiler['sha256']
    cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    classes={'cards.AbstractCard','cards.CardGroup','helpers.CardLibrary','unlock.UnlockTracker','relics.PandorasBox',
             'screens.select.GridCardSelectScreen','core.Settings','events.AbstractEvent','events.AbstractImageEvent',
             'events.GenericEventDialog','events.shrines.Bonfire','ui.buttons.GridSelectConfirmButton',*(card['source_class'] for card in cards.values())}
    boot=(ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text()
    with TemporaryDirectory() as name:
        tmp=Path(name)
        src=tmp/'HeadlessBoot.java';marker='"characters.AbstractPlayer"'
        src.write_text(boot.replace(marker,','.join(json.dumps(s) for s in sorted(classes))+','+marker))
        (tmp/'cards').write_text(''.join(f"{k}\t{v['tier']}\t{v['source_class']}\n" for k,v in cards.items()))
        (tmp/'tests').write_text(''.join(f"{n}\t{slot}\t{','.join(ids)}\t{str(b).lower()}\n" for n,slot,ids,b in cases))
        for command in ([java,'-jar',compiler['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',tmp,src,
                         HERE.parent/'neow/RetailBox.java',HERE.parent/'opening_edges/shrine/SacrificePlayer.java',HERE/'RetailOffers.java'],
                        [java,'-cp',f'{tmp}:{cp}','HeadlessBoot',JAR,tmp/'boot'],
                        [java,'-cp',f'{tmp/"boot"}:{tmp}:{cp}','RetailOffers',tmp/'cards',tmp/'tests']):
            result=subprocess.run(command,capture_output=True,text=True)
            if result.returncode:raise RuntimeError(result.stderr[-3500:]+result.stdout[-500:])
    rows=[]
    for line,case in zip((ln for ln in result.stdout.splitlines() if ln.startswith('OFFER\t')),cases,strict=True):
        _,name,positions,slot,card,tier,hp,mx,heal,add=line.split('\t')
        pos=list(map(int,positions.split(','))); slot=int(slot)
        expected=[i for i,uid in enumerate(case[2]) if uid not in extra and not (case[3] and i==len(case[2])-1)]
        assert pos==expected and slot==case[1] and card==case[2][slot] and tier.lower()==cards[card]['tier']
        rows.append(dict(case=name,offered_positions=pos,confirmed_position=slot,confirmed_card=card,tier=tier.lower(),
                         after_hp=[int(hp),int(mx)],heal_argument=int(heal),max_hp_argument=int(add),cancel_preserved_exact_objects=True))
    methods=dump(('events.shrines.Bonfire',))['events.shrines.Bonfire']['update()V']
    assert next(i for i,x in enumerate(methods) if 'Bonfire.setReward' in x)<next(i for i,x in enumerate(methods) if 'CardGroup.removeCard' in x)
    write(HERE/'ORIGINAL.json',dict(game_jar=sha(JAR),scope='controlled retail Java event methods and real card classes, input deck recreated from development trace',
          original_calls=['Bonfire.buttonEffect','GridCardSelectScreen.cancelUpgrade','Bonfire.setReward','CardGroup.removeCard'],
          stubs=['render grid.open captures arguments','player heal/maxHP callbacks record arguments and update HP','dialogue rendering'],cases=rows))
    print(len(rows))
if __name__=='__main__':run()
