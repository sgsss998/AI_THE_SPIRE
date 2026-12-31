"""Play both Colosseum fights in the original and redeem the rare, uncommon, gold and card separately."""
import json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from ..registered_adventurer_rewards import original as base
from .source import HERE,files

def java():
    t=base.java()
    at=t.index('            com.megacrit.cardcrawl.events.exordium.DeadAdventurer')
    end=t.index('            p.currentHealth=saved.',at)
    t=t[:at]+'''            com.megacrit.cardcrawl.events.city.Colosseum event=new com.megacrit.cardcrawl.events.city.Colosseum();
            ev.event=event;JsonObject saved=plan.getAsJsonObject("event");
            field(AbstractDungeon.class,"cardUpgradedChance").setFloat(null,0.125f);
            p.masterDeck.clear();
            for(JsonElement el:saved.getAsJsonArray("deck")){JsonArray c=el.getAsJsonArray();p.masterDeck.group.add(CardLibrary.getCopy(c.get(0).getAsString(),c.get(1).getAsInt(),0));}
'''+t[end:]
    for var in ('c','h'):
        java_id=var+'.get(0).getAsString()'
        t=base.replace(t,'(AbstractRelic)Class.forName("com.megacrit.cardcrawl.relics."+'+java_id+').newInstance()',
                        'RelicLibrary.getRelic('+java_id+').makeCopy()')
    t=base.replace(t,'item.counter=h.get(1).getAsInt()-1','item.counter=h.get(1).getAsInt()')
    t=base.replace(t,'setCounter(c.get(1).getAsInt()-1)','setCounter(c.get(1).getAsInt())')
    pos=t.index('        if(phase==1 &&')
    t=t[:pos]+'''        if(phase==1 && room.phase==AbstractRoom.RoomPhase.COMBAT && room.monsters!=null &&
                !room.monsters.monsters.isEmpty() && room.monsters.monsters.get(0).id.equals("SlaverBlue") && p.hand.size()>=5){
            if(!Files.exists(root.resolve("slavers-ready"))){
                if(!room.rewards.isEmpty())throw new IllegalStateException("First match contains a reward");
                for(com.megacrit.cardcrawl.monsters.AbstractMonster m:room.monsters.monsters){m.currentHealth=1;m.currentBlock=0;m.healthBarUpdatedEvent();}
                p.hand.clear();p.hand.group.add(CardLibrary.getCopy("Dagger Spray"));p.hand.refreshHandLayout();p.hand.applyPowers();
                Files.write(root.resolve("slavers-ready"),new byte[]{1});
            }
            return;
        }
'''+t[pos:]
    t=base.replace(t,'room.monsters!=null && p.hand.size()>=5','room.monsters!=null && !room.monsters.monsters.isEmpty() && room.monsters.monsters.get(0).id.equals("SlaverBoss") && p.hand.size()>=5')
    start=t.index('                if(!m.id.equals(plan.get("monster")')
    finish=t.index('            JsonObject r=plan.getAsJsonObject("streams");',start)
    t=t[:start]+'''                if(m.id.equals("GremlinNob")){m.currentHealth=0;m.isDying=true;m.isDead=true;m.currentBlock=0;}
                else if(m.id.equals("SlaverBoss")){m.currentHealth=14;m.currentBlock=0;m.powers.clear();
                    m.addPower(new com.megacrit.cardcrawl.powers.PoisonPower(m,p,10));
                    m.addPower(new com.megacrit.cardcrawl.powers.StrengthPower(m,5));}
                else throw new IllegalStateException("Unexpected second encounter "+m.id);
                m.healthBarUpdatedEvent();
            }
            if(room.rewards.size()!=3 || !room.eliteTrigger)throw new IllegalStateException("Second choice did not generate two relics and gold");
            p.powers.clear();p.currentBlock=0;p.hand.clear();p.hand.group.add(CardLibrary.getCopy("Bane"));
            p.hand.refreshHandLayout();p.hand.applyPowers();
'''+t[finish:]
    return t

def peer():
    t=base.peer();start=t.index("            if not rows and screen in ('EVENT','NONE')")
    stop=t.index("            if screen not in ",start)
    return t[:start]+'''            if not rows and not (root/'generated').exists():
                item=None
                if screen=='EVENT' and 'choose' in commands and (root/'search-ready').exists():
                    opts=g.get('choice_list',[])
                    if opts:
                        cmd='choose '+str(1 if len(opts)>1 else 0)
                        item=dict(page=screen,options=opts,cmd=cmd)
                elif screen=='NONE' and 'play' in commands:
                    hand=[c['id'] for c in combat.get('hand',[])]
                    names=[m['id'] for m in combat.get('monsters',[])]
                    if 'Dagger Spray' in hand and (root/'slavers-ready').exists() and not (root/'finish-card').exists():item=dict(page=screen,enemies=names,cmd='play '+str(hand.index('Dagger Spray')+1))
                    if 'Bane' in hand and (root/'finish-card').exists():item=dict(page=screen,enemies=names,cmd='play '+str(hand.index('Bane')+1)+' 0')
                elif 'proceed' in commands and (root/'slavers-ready').exists() and not (root/'finish-card').exists():
                    item=dict(page=screen,cmd='proceed')
                if item is not None and item not in event:
                    event.append(item);print(item['cmd'],flush=True);finish('running')
                continue
'''+t[stop:]

def run(branch):
    path=HERE/'INPUT_3401.json';data=files.read(path)
    assert data['last']['card']=='Bane' and data['last']['rank']==0 and len(data['starts'])==2
    choices={'gold':['ordinary','relic:Gambling Chip','relic:StrikeDummy','card','take0'],
             'relic':['card','back','relic:StrikeDummy','card','take0','ordinary','relic:Gambling Chip']}[branch]
    cfg=dict(data['before'],seed=str(data['job']['seed']),event=data['starts'][0]['prior'],enemy_count=2,choices=choices)
    def setup(root,display):
        (root/'start').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.bowlpurse='+str(root)]
    with TemporaryDirectory() as tmp:
        root=Path(tmp);j=root/'ReturnedPurse.java';controller=root/'peer.py';j.write_text(java());controller.write_text(peer())
        r=base.elite.native.run(data['job']['seed'],'colosseum-second-'+branch,[j],controller,setup)
        r.update(input=files.sha(path),fixture=files.sha(j),controller=files.sha(controller))
    files.write(HERE/f'ORIGINAL_3401_{branch}.json',r)
    print(branch,r['event'],r['rows'][0]['rewards'],flush=True)
if __name__=='__main__':
    for branch in sys.argv[1:]:run(branch)
