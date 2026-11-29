from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json,subprocess
from experiments.ordinary_reward_hooks193.audit import JAR,RETAIL,dump
from experiments.common_relic193.pools import ROOT
from ...bonfire_colorless.smith.original import classes
from . import sources

def run():
    here=sources.HERE;campaign=sources.campaign
    assert campaign.sha(JAR)==RETAIL
    decks=campaign.read(here/'DECKS.json');wanted={c['native'] for d in decks for c in d['cards']};catalog={}
    with ZipFile(JAR) as jar:
        for pkg in ('cards.green','cards.curses','cards.colorless'):
            for cls,methods in dump(tuple(classes(jar,pkg))).items():
                ins=methods.get('<init>()V',());ids=[l[7:] for l in ins if l.startswith('1: LDC ')]
                if len(ids)!=1 or ids[0] not in wanted:continue
                kind,=(l.split('$CardType.')[1].split(':')[0] for l in ins if '$CardType.' in l)
                tier,=(l.split('$CardRarity.')[1].split(':')[0] for l in ins if '$CardRarity.' in l)
                catalog[ids[0]]=(cls,kind,tier)
    assert set(catalog)==wanted
    java=JAR.parent/'jre/bin/java';ecj,=[r for r in campaign.read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in r['path']]
    assert campaign.sha(Path(ecj['path']))==ecj['sha256']
    entries=['cards.AbstractCard','cards.CardGroup','helpers.CardLibrary','helpers.RelicLibrary','unlock.UnlockTracker','screens.select.GridCardSelectScreen','core.Settings','events.AbstractEvent','events.AbstractImageEvent','events.GenericEventDialog','events.shrines.Bonfire','ui.buttons.GridSelectConfirmButton','dungeons.AbstractDungeon','relics.DuVuDoll','relics.SpiritPoop','rooms.AbstractRoom','rooms.MonsterRoom','map.MapRoomNode','helpers.PowerTip',*(item[0] for item in catalog.values())]
    cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    with TemporaryDirectory() as t:
        d=Path(t);boot=d/'boot';src=d/'HeadlessBoot.java'
        marker='"characters.AbstractPlayer"';template=(ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text()
        src.write_text(template.replace(marker,','.join(map(json.dumps,sorted(set(entries))))+','+marker))
        (d/'catalog').write_text('\n'.join('\t'.join([name,*data]) for name,data in catalog.items()))
        (d/'decks').write_text('\n'.join('\t'.join([str(case['index']),str(slot),str(int(case['resources'][0])),str(int(case['resources'][1])),str(case['index']==1385).lower(),','.join('~'.join([c['native'],str(c['level']),str(c['bottled']).lower()]) for c in case['cards'])]) for case in decks for slot in case['slots']))
        def call(*args):
            p=subprocess.run([java,*args],cwd=d,text=True,capture_output=True)
            if p.returncode:raise RuntimeError(p.stdout[-220:]+p.stderr[:900]+p.stderr[-650:])
            return p.stdout
        call('-jar',ecj['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',d,src,campaign.HERE/'neow/RetailBox.java',campaign.HERE/'opening_edges/shrine/SacrificePlayer.java',campaign.HERE/'bonfire_colorless/RetailOffers.java',here/'RetailShrine.java')
        call('-cp',f'{d}:{cp}','HeadlessBoot',JAR,boot)
        output=call('-Djava.awt.headless=true','-cp',f'{boot}:{d}:{cp}','RetailShrine',d/'catalog',d/'decks')
    rows=[]
    by_index={c['index']:c for c in decks}
    for line in output.splitlines():
        if line.startswith('OFFER\t'):
            _,i,pos,card,hp,mx,slots,bottle,poop,doll=line.split('\t');case=by_index[int(i)]
            assert list(map(int,slots.split(',')))==case['slots'] and case['cards'][int(pos)]['native']==card
            rows.append(dict(index=int(i),position=int(pos),card=card,hp=int(hp),maximum=int(mx),
                             bottle_positions=[int(x) for x in bottle.split(',') if x],spirit_poop=poop=='true',doll_counter=int(doll)))
    assert len(rows)==sum(len(case['slots']) for case in decks)
    code=dump(('events.shrines.Bonfire','cards.CardGroup','relics.DuVuDoll'))
    methods={k+'#'+fn:sha256('\n'.join(next(v for m,v in code[k].items() if m.startswith(fn+'('))).encode()).hexdigest() for k,fs in {'events.shrines.Bonfire':('buttonEffect','setReward','update'),'cards.CardGroup':('getPurgeableCards','getGroupWithoutBottledCards'),'relics.DuVuDoll':('onMasterDeckChange',)}.items() for fn in fs}
    campaign.write(here/'ORIGINAL.json',dict(retail_sha256=RETAIL,cases=rows,methods=methods,scope='Retails Bonfire, CardGroup and Du-Vu Doll; health callbacks and the graphical item spawn are recorded, no desktop rendering.'))
    print('original offerings',len(rows))
if __name__=='__main__':run()
