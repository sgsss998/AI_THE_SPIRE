from tempfile import TemporaryDirectory
from pathlib import Path
import subprocess
from experiments.common_relic193.pools import JAR,ROOT
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from experiments.sa_calibration_round6.reference import read,write,sha
from .sample import HERE

def run():
    assert sha(JAR)==RETAIL
    native=read(HERE/'INPUTS.json');pools=read(HERE/'SILENT_POOLS.json')
    java=JAR.parent/'jre/bin/java';cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    compiler,=[r for r in read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in r['path']]
    assert sha(Path(compiler['path']))==compiler['sha256']
    extras=('cards.AbstractCard','cards.CardGroup','cards.green.Strike_Green','core.Settings','helpers.CardLibrary','helpers.ModHelper',
            'map.MapRoomNode','rooms.EventRoom','rooms.ShopRoom','events.AbstractEvent','events.AbstractImageEvent','events.GenericEventDialog',
            'ui.buttons.PeekButton','ui.buttons.GridSelectConfirmButton','ui.buttons.ProceedButton','ui.buttons.CancelButton','ui.panels.TopPanel','core.OverlayMenu','events.city.TheLibrary','unlock.UnlockTracker','screens.select.GridCardSelectScreen','relics.PandorasBox')
    with TemporaryDirectory() as td:
        tmp=Path(td);src=tmp/'HeadlessBoot.java';p=tmp/'pools';t=tmp/'inputs'
        marker='"characters.AbstractPlayer"'
        src.write_text((ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text().replace(marker,','.join('"'+x+'"' for x in extras)+','+marker))
        p.write_text(''.join(f'{k}\t{s}\n' for k,names in pools.items() for s in names))
        t.write_text(''.join('\t'.join(map(str,(r['seed'],*r['start'])))+'\n' for r in native))
        for command in ([java,'-jar',compiler['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',tmp,src,
                         HERE.parents[1]/'neow/RetailBox.java',HERE.parents[1]/'shop_orrery/RetailShopCards.java',HERE/'RetailLibrary.java'],
                        [java,'-cp',f'{tmp}:{cp}','HeadlessBoot',JAR,tmp/'boot'],
                        [java,'-Djava.awt.headless=true','-cp',f'{tmp}/boot:{tmp}:{cp}','RetailLibrary',p,t]):
            result=subprocess.run(command,capture_output=True,text=True,cwd=tmp)
            if result.returncode:raise RuntimeError(result.stderr[-2200:]+result.stdout[-200:])
    records=[]
    for r,line in zip(native,(l for l in result.stdout.splitlines() if l.startswith('GRID\t')),strict=True):
        _,seed,faces,a,b,count=line.split('\t');end=[int(a),int(b),int(count)+r['start'][2],r['start'][3]]
        names=faces.split(',');records.append(dict(seed=int(seed),game_cards=names,game_end=end,matches=names==r['offers'],random_matches=end==r['end']))
    cls='events.city.TheLibrary';raw=dump((cls,'rooms.AbstractRoom','relics.BustedCrown','screens.select.GridCardSelectScreen'))
    m=raw[cls]['update()V']
    assert any('AbstractCard.makeCopy' in v for v in m) and any('ShowCardAndObtainEffect.<init>' in v for v in m)
    group=raw[cls]['buttonEffect(I)V'];assert any('BIPUSH 20' in v for v in group)
    rar=raw['rooms.AbstractRoom']['<init>()V']
    assert ('109: ICONST_3' in rar and '114: BIPUSH 37' in rar)
    names=('SnakeRing','WingBoots','Lantern','BustedCrown','CoffeeDripper','MealTicket','PandorasBox','MercuryHourglass','ToyOrnithopter')
    hooks=('onPreviewObtainCard','onObtainCard','onMasterDeckChange','changeRareCardRewardChance','changeUncommonCardRewardChance')
    classes=dump(tuple('relics.'+n for n in names))
    assert not any(method.split('(')[0] in hooks for funcs in classes.values() for method in funcs)
    standard=raw['relics.BustedCrown']
    assert 'changeNumberOfCardsInReward(I)I' in standard
    assert not any('changeNumberOfCardsInReward' in op for op in group)

    write(HERE/'ORIGINAL.json',dict(retail=RETAIL,cases=records,passive_relics_verified=names,checked_hooks=hooks,
          opening_grid='retail gridSelectScreen.open called on an event with hidden overlay cancel; 20 rows, proceed/cancel/confirm hidden',scope='original event read/roll/dedup/order and random-generator endpoint from three naturally reached pre-choice RNG positions; no desktop game runs',
          receipt=[s for s in m if 'makeCopy' in s or 'ShowCardAndObtainEffect.<init>' in s]))
    print([(r['seed'],r['matches'],r['random_matches']) for r in records])
if __name__=='__main__':run()
