"""Use the original event's search button, then its actual combat victory and prize generation."""
import json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from ..registered_elite_generation import original as elite
from .source import HERE,files

replace=elite.replace

def java():
    code=elite.java_text()
    begin=code.index('            phase=1;');end=code.index('        if(phase==1',begin)
    code=code[:begin]+'''            phase=1;
            AbstractDungeon.floorNum=stats.get(3).getAsInt();AbstractDungeon.actNum=stats.get(4).getAsInt();
            EventRoom ev=new EventRoom();AbstractDungeon.getCurrMapNode().room=ev;
            com.megacrit.cardcrawl.events.exordium.DeadAdventurer event=new com.megacrit.cardcrawl.events.exordium.DeadAdventurer();
            ev.event=event;Class<?> cls=event.getClass();JsonObject search=plan.getAsJsonObject("search");
            String enemy=plan.get("encounter").getAsString();java.lang.reflect.Method name=cls.getDeclaredMethod("getMonster");name.setAccessible(true);
            boolean found=false;
            for(int j=0;j<3;j++){field(cls,"enemy").setInt(event,j);if(enemy.equals(name.invoke(event))){found=true;break;}}
            if(!found)throw new IllegalStateException("Unexpected registered event monster");
            java.util.ArrayList<String> items=(java.util.ArrayList<String>)field(cls,"rewards").get(event);items.clear();
            int phaseIndex=search.get("phase").getAsInt();
            for(int j=phaseIndex;j<3;j++)items.add(new String[]{"GOLD","NOTHING","RELIC"}[search.getAsJsonArray("order").get(j).getAsInt()]);
            field(cls,"encounterChance").setInt(event,35+phaseIndex*25);field(cls,"numRewards").setInt(event,phaseIndex);
            JsonObject saved=search.getAsJsonObject("state");
            p.currentHealth=saved.getAsJsonArray("stats").get(0).getAsInt();p.maxHealth=saved.getAsJsonArray("stats").get(1).getAsInt();p.gold=saved.getAsJsonArray("stats").get(2).getAsInt();
            p.relics.clear();
            for(JsonElement value:saved.getAsJsonArray("held")){JsonArray h=value.getAsJsonArray();AbstractRelic item=(AbstractRelic)Class.forName("com.megacrit.cardcrawl.relics."+h.get(0).getAsString()).newInstance();p.relics.add(item);item.counter=h.get(1).getAsInt()-1;}
            JsonObject pools=saved.getAsJsonObject("pools"),r=saved.getAsJsonObject("streams");
            AbstractDungeon.commonRelicPool=pool(pools,"common");AbstractDungeon.uncommonRelicPool=pool(pools,"uncommon");AbstractDungeon.rareRelicPool=pool(pools,"rare");
            AbstractDungeon.relicRng=stream(r.getAsJsonArray("relic"));AbstractDungeon.miscRng=stream(r.getAsJsonArray("misc"));
            AbstractDungeon.overlayMenu.proceedButton.hide();
            if(!ev.rewards.isEmpty())throw new IllegalStateException("No reward may precede the actual search");
            ev.event.onEnterRoom();Files.write(root.resolve("search-ready"),new byte[]{1});return;
        }
'''+code[end:]
    code=replace(code,'p.hand.size()==7','p.hand.size()>=5')
    code=replace(code,'if(!room.rewards.isEmpty())throw new IllegalStateException("Rewards present before victory");',
                 'if(room.rewards.isEmpty())throw new IllegalStateException("Search supplied no battle reward");')
    return replace(code,'AbstractRoom.blizzardPotionMod=r.get("potion_chance").getAsInt();return;',
                   'AbstractRoom.blizzardPotionMod=r.get("potion_chance").getAsInt();Files.write(root.resolve("finish-card"),new byte[]{1});return;')

def peer():
    text=elite.peer_text()
    text=replace(text, "hand!=['Dagger Spray']", "('Dagger Spray' not in hand or not (root/'finish-card').exists())")
    text=replace(text, "cmd='play 1'","cmd='play '+str(hand.index('Dagger Spray')+1)")
    hook="            if not rows and screen in ('EVENT','NONE') and not (root/'generated').exists():"
    return replace(text,hook,hook+'''
                if screen=='EVENT' and 'choose' in commands and (root/'search-ready').exists():
                    options=g.get('choice_list',[])
                    if not options:continue
                    item=dict(page=screen,options=options,cmd='choose 0')
                    if item not in event:event.append(item);print(item['cmd'],flush=True);finish('running')
                    continue''')

def run(i,branch):
    p=HERE/f'INPUT_{i}.json';data=files.read(p)
    monster=data['monsters'][0];name,real=elite.ENCOUNTERS[monster]
    raw=next(r for r in data['physical'] if r['kind']=='RELIC')
    drops=files.read(HERE.parent/'registered_bandit_mask_loot'/'ORIGINAL_HOOKS.json')['relics']
    relic=drops[str(int(raw['parameters'][0]))]['id']
    if branch=='generation':path=['card','back']
    elif branch=='claims':path=['ordinary','relic:'+relic]+(['potion'] if any(r['kind']=='POTION' for r in data['physical']) else [])+['card','take0']
    elif branch=='bowl' and relic=='Singing Bowl':path=['relic:'+relic,'card','bowl']
    else:raise ValueError(branch)
    cfg=dict(data['pre_kill'],seed=str(data['job']['seed']),search=data['search'],encounter=name,
             monster=real,enemy_count=len(data['monsters']),choices=path)
    def setup(root,display):
        (root/'start').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.bowlpurse='+str(root)]
    with TemporaryDirectory() as tmp:
        d=Path(tmp);code=d/'ReturnedPurse.java';script=d/'peer.py';code.write_text(java());script.write_text(peer())
        result=elite.native.run(data['job']['seed'],f'dead-search-{i}-{branch}',[code],script,setup)
        result.update(input=files.sha(p),peer=files.sha(script),fixture=files.sha(code))
    files.write(HERE/f'ORIGINAL_{i}_{branch}.json',result);print(i,branch,result['event'],result['rows'][0]['rewards'],flush=True)
if __name__=='__main__':
    for i in map(int,sys.argv[2:]):run(i,sys.argv[1])
