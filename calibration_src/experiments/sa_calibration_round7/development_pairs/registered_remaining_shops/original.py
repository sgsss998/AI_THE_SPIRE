"""Drive the original merchant, prove which potion was paid for and which exact skill was bottled."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import gzip
import json
import shutil
import sys
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_shop_frontiers import original as shop
from . import source

def run(index, branch):
    path,position,base=bind(shop.setup,HERE=source.HERE)(index,None)
    if index==1004:
        assert branch.isdigit() and int(branch) in range(7)
        plan=['open','relic:Bottled Lightning','grid:'+branch]
    elif index==8735:
        assert branch=='flower' or branch.isdigit() and int(branch) in range(9)
        plan=['open','relic:Happy Flower'] if branch=='flower' else ['open','relic:Bottled Flame','grid:'+branch]
    elif index==2859:
        assert branch in ('use','drop','cancel','pick','use_wait','use_cancel','use_pick','pick_use_confirm','use_fast_cancel',
                          'use_fast_pick','pick_use_fast_confirm','use_drop0','use_drop1','use_ticks')
        final={'use_ticks':['use'],'use_wait':['use'],'use_cancel':['use','cancel'],'use_fast_cancel':['use','cancel'],
               'use_pick':['use','pick','confirm'],'pick':['pick','confirm'],
               'pick_use_confirm':['pick','use','confirm'],'use_fast_pick':['use','pick','confirm'],
               'pick_use_fast_confirm':['pick','use','confirm'],
               'use_drop0':['use','drop0'],'use_drop1':['use','drop1']}.get(branch,[branch])
        plan=['open','last_brew','purge',*final]
    else:raise ValueError(index)
    def setup(i,slot):
        assert i==index and slot is None
        watch=branch in ('use_wait','use_pick','use_cancel','pick_use_confirm','use_drop0','use_drop1','use_ticks')
        attacks=sum(k in ('Strike_G','Dagger Throw','Flying Knee','Neutralize') for k,_ in base['deck']) if i==8735 else None
        return path,position,{**base,'plan':plan,'brew_watch':watch,'expected_attack_count':attacks}
    def live(seed,label,java,peer,prepare):
        java_text=java[0].read_text()
        point='        JsonObject facts=new JsonObject();'
        code="""
        JsonArray bottled=new JsonArray();
        for(com.megacrit.cardcrawl.cards.AbstractCard c:p.masterDeck.group)
            if(c.inBottleLightning)bottled.add(c.uuid.toString());
        facts.add("bottled_skills",bottled);
        JsonArray attacks=new JsonArray();
        for(com.megacrit.cardcrawl.cards.AbstractCard c:p.masterDeck.group)
            if(c.inBottleFlame)attacks.add(c.uuid.toString());
        facts.add("bottled_attacks",attacks);
"""
        assert java_text.count(point)==1
        template=peer.read_text().replace("page not in ('SHOP_SCREEN','SHOP_ROOM')","page not in ('SHOP_SCREEN','SHOP_ROOM','GRID')")
        marker="            if state==previous:continue"
        guards="""
            if len(rows)==2 and cfg['plan'][1] in ('relic:Bottled Lightning','relic:Bottled Flame') and page!='GRID':continue
            if len(rows)==2 and cfg['plan'][1]=='relic:Happy Flower':
                if page!='SHOP_SCREEN' or not any(r[0]=='Happy Flower' for r in state['relics']):continue
            if len(rows)==2 and cfg['plan'][1]=='last_brew' and not any(b[0]=='EntropicBrew' for b in state['belt']):continue
            if len(rows)==3 and cfg['plan'][1]=='last_brew' and page!='GRID':continue
            if len(rows)==3 and cfg['plan'][1] in ('relic:Bottled Lightning','relic:Bottled Flame'):
                expected=rows[2]['shop']['cards'][int(cfg['plan'][2].split(':')[1])]['uuid']
                if page!='SHOP_SCREEN' or facts['bottled_skills' if cfg['plan'][1]=='relic:Bottled Lightning' else 'bottled_attacks']!=[expected]:continue
            if len(rows)>=4 and cfg['plan'][1]=='last_brew':
                last_label=rows[-1]['label']
                if last_label in ('drop','use') and state['belt']==rows[3]['belt']:continue
                if last_label in ('drop0','drop1') and state['belt']==rows[-1]['belt']:continue
                if last_label=='use' and cfg['brew_watch']:
                    if facts.get('watch_updates',0)<180:continue
                if last_label=='cancel' and page!='SHOP_SCREEN':continue
                if last_label=='pick' and (page!='GRID' or 'confirm' not in commands or not state['shop']['confirm_up']):continue
                if last_label=='confirm' and (page!='SHOP_SCREEN' or len(state['deck'])!=len(rows[3]['deck'])-1):continue
"""
        assert template.count(marker)==1
        template=template.replace(marker,guards+marker)
        marker="            elif label=='leave':cmd='leave'"
        commands="""
            elif label=='last_brew':
                items=state['shop']['potions']
                if [p['id'] for p in items]!=['EntropicBrew','LiquidBronze','EntropicBrew'] or items[2]['price']!=107:
                    return save('failed',('different potion stock',items))
                if choices[-1]!=items[2]['name'].lower():return save('failed','Last potion changed')
                cmd='choose '+str(len(choices)-1)
            elif label.startswith('grid:'):
                n=int(label.split(':')[1]);cards=state['shop']['cards']
                if len(cards)!=(cfg['expected_attack_count'] if cfg['plan'][1]=='relic:Bottled Flame' else 7) or choices[n]!=cards[n]['name'].lower():return save('failed',('different skill',n,choices,cards))
                cmd='choose '+str(n)
            elif label in ('use','drop'):
                if label=='use' and cfg['brew_watch']:(root/'watch-brew').write_bytes(b'1')
                cmd='potion '+('use' if label=='use' else 'discard')+' 0'
            elif label=='cancel':cmd='key CANCEL'
            elif label=='pick':cmd='choose 0'
            elif label=='confirm':cmd='confirm'
            elif label in ('drop0','drop1'):cmd='potion discard '+label[-1]
"""
        template=template.replace(marker,commands+marker)
        with TemporaryDirectory() as tmp:
            folder=Path(tmp);driver=folder/'peer.py';driver.write_text(template)
            if branch in ('use_wait','use_pick','use_cancel','pick_use_confirm','use_drop0','use_drop1','use_ticks'):
                field='    static String last='
                assert java_text.count(field)==1
                java_text=java_text.replace(field,'    static int watchUpdates; static JsonArray seenBelts=new JsonArray(); static String lastBelt="";\n'+field)
                code+="""
        if(Files.isRegularFile(root.resolve("watch-brew"))){
            watchUpdates++;
            facts.addProperty("watch_updates",Math.min(watchUpdates,200));
            JsonArray bottles=new JsonArray();
            for(com.megacrit.cardcrawl.potions.AbstractPotion b:p.potions)bottles.add(b.ID);
            facts.add("actual_potions",bottles);
            if(!bottles.toString().equals(lastBelt)){
                JsonArray at=new JsonArray();at.add(watchUpdates);at.add(bottles);seenBelts.add(at);lastBelt=bottles.toString();
            }
            facts.add("belt_changes",seenBelts);
        }
"""
            fixture=folder/'ShardShop.java';fixture.write_text(java_text.replace(point,point+code))
            return shop.live.run(seed,f'remaining-{index}-{branch}',[fixture],driver,prepare)
    with TemporaryDirectory() as tmp:
        folder=Path(tmp);shutil.copyfile(shop.HERE/'Inventory.inc',folder/'Inventory.inc')
        bind(shop.run,HERE=folder,setup=setup,live=SimpleNamespace(run=live))(index,None)
        src=folder/f'RETAIL_{index:04}_visit.json.gz'
        with gzip.open(src) as stream:actual=json.load(stream)
        assert actual['status']=='settled' and actual['position']==source.source.files.sha(path)
        dst=source.HERE/f'ORIGINAL_{index}_{branch}.json.gz'
        dst.write_bytes(src.read_bytes())
        print(index,branch,[r['page'] for r in actual['rows']],flush=True)

if __name__=='__main__':
    tasks=[(int(arg.split('/')[0]),arg.split('/')[1]) for arg in sys.argv[1:]]
    with ThreadPoolExecutor(2) as pool:list(pool.map(lambda t:run(*t),tasks))
