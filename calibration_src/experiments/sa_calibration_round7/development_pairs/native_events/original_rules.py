"""Read the original executable rules and run its actual face shuffle and out-of-combat belt permissions."""
import hashlib
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from experiments.common_relic193.pools import JAR,ROOT
from experiments.ordinary_reward_hooks193.audit import RETAIL,dump
from ... import campaign
from ...deep_state.fights.original import EXTRA

HERE=Path(__file__).parent
JAVA=r"""
import java.util.*;
import java.lang.reflect.*;
import sun.misc.Unsafe;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.rooms.*;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.actions.GameActionManager;
import com.megacrit.cardcrawl.events.AbstractEvent;
import com.megacrit.cardcrawl.events.exordium.ScrapOoze;
import com.megacrit.cardcrawl.events.shrines.FaceTrader;
import com.megacrit.cardcrawl.helpers.RelicLibrary;
import com.megacrit.cardcrawl.relics.*;
import com.megacrit.cardcrawl.potions.EntropicBrew;
public class NativeChoices {
 static class Labeled extends Circlet{
   public AbstractRelic makeCopy(){return this;}
 }
 static void send(String line){System.out.println("PROOF\t"+line);}
 public static void main(String[] args)throws Exception{
  Field u=Unsafe.class.getDeclaredField("theUnsafe");u.setAccessible(true);RetailBox.memory=(Unsafe)u.get(null);
  TheSilent p=RetailBox.shell(TheSilent.class);p.relics=new ArrayList<>();AbstractDungeon.player=p;
  MapRoomNode node=RetailBox.shell(MapRoomNode.class);RetailBox.set(AbstractDungeon.class,"currMapNode",node);
  AbstractDungeon.actionManager=RetailBox.shell(GameActionManager.class);
  EntropicBrew brew=RetailBox.shell(EntropicBrew.class);
  AbstractEvent[] events={null,RetailBox.shell(ScrapOoze.class),RetailBox.shell(FaceTrader.class)};
  for(int i=0;i<events.length;i++){
   AbstractRoom room= i==0 ? RetailBox.shell(RestRoom.class) : RetailBox.shell(EventRoom.class);
   room.phase=i==0?AbstractRoom.RoomPhase.COMPLETE:AbstractRoom.RoomPhase.EVENT;room.event=events[i];node.setRoom(room);
   send("BELT\t"+i+"\t"+brew.canUse()+"\t"+brew.canDiscard());
  }
  String[] names={"CultistMask","FaceOfCleric","GremlinMask","NlothsMask","SsserpentHead","Circlet"};
  HashMap<String,AbstractRelic> library=new HashMap<>();
  Field id=AbstractRelic.class.getDeclaredField("relicId");id.setAccessible(true);
  for(String name:names){Labeled item=RetailBox.shell(Labeled.class);id.set(item,name);library.put(name,item);}
  RetailBox.set(RelicLibrary.class,"sharedRelics",library);
  Method pick=FaceTrader.class.getDeclaredMethod("getRandomFace");pick.setAccessible(true);
  for(int held:new int[]{0,1,5}){
   p.relics.clear();for(int i=0;i<held;i++)p.relics.add(library.get(names[i]));
   com.megacrit.cardcrawl.random.Random rng=new com.megacrit.cardcrawl.random.Random(Long.valueOf(args[0])+8);
   AbstractDungeon.miscRng=rng;
   long before0=rng.random.getState(0),before1=rng.random.getState(1);
   AbstractRelic offered=(AbstractRelic)pick.invoke(events[2]);
   send("TRADE\t"+held+"\t"+offered.relicId+"\t"+Long.toUnsignedString(before0)+"\t"+Long.toUnsignedString(before1)+"\t"+
        Long.toUnsignedString(rng.random.getState(0))+"\t"+Long.toUnsignedString(rng.random.getState(1))+"\t"+rng.counter);
  }
 }
}
"""
METHODS={
    'ui.campfire.RestOption#useOption':'CampfireSleepEffect',
    'vfx.campfire.CampfireSleepEffect#update':'heal(IZ)',
    'vfx.campfire.CampfireRecallEffect#update':'COMPLETE',
    'vfx.campfire.CampfireSmithEffect#update':'COMPLETE',
    'rooms.AbstractRoom#update':'ProceedButton.show',
    'events.exordium.ScrapOoze#buttonEffect':'openMap',
    'events.shrines.FaceTrader#<init>':'goldReward',
    'events.shrines.FaceTrader#buttonEffect':'spawnRelicAndObtain',
    'events.shrines.FaceTrader#getRandomFace':'Collections.shuffle',
    'potions.EntropicBrew#canUse':'WeMeetAgain',
    'potions.EntropicBrew#use':'ObtainPotionEffect',
    'potions.AbstractPotion#canDiscard':'WeMeetAgain',
}
def original(seed):
    classes={key.split('#')[0] for key in METHODS}
    bytecode=dump(tuple(sorted(classes))); methods={}
    for key,anchor in METHODS.items():
        cls,name=key.split('#')
        entries=[v for k,v in bytecode[cls].items() if k.split('(')[0]==name and any(anchor in l for l in v)]
        assert len(entries)==1,key
        methods[key]=hashlib.sha256('\n'.join(entries[0]).encode()).hexdigest()
    assert campaign.sha(JAR)==RETAIL
    java=JAR.parent/'jre/bin/java'
    ecj,=[s for s in campaign.read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in s['path']]
    assert campaign.sha(Path(ecj['path']))==ecj['sha256']
    cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    with TemporaryDirectory() as tmp:
        d=Path(tmp);boot=d/'boot'
        source=d/'NativeChoices.java';source.write_text(JAVA)
        loader=d/'HeadlessBoot.java'
        older=(ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text()
        required=(*EXTRA,'events.exordium.ScrapOoze','events.shrines.FaceTrader','relics.Circlet','potions.EntropicBrew','potions.AbstractPotion','rooms.RestRoom','rooms.EventRoom','events.AbstractImageEvent','events.AbstractEvent','helpers.RelicLibrary')
        loader.write_text(older.replace('"characters.AbstractPlayer"',','.join('"'+c+'"' for c in required)+',"characters.AbstractPlayer"'))
        def call(*args):
            proc=subprocess.run([java,*args],cwd=d,text=True,capture_output=True)
            if proc.returncode:raise RuntimeError((proc.stderr+proc.stdout)[-2500:])
            return proc.stdout
        call('-jar',ecj['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',d,source,loader,campaign.HERE/'neow/RetailBox.java')
        call('-cp',f'{d}:{cp}','HeadlessBoot',JAR,boot)
        log=call('-Djava.awt.headless=true','-cp',f'{boot}:{d}:{cp}','NativeChoices',str(seed))
    results=[l.split('\t')[1:] for l in log.splitlines() if l.startswith('PROOF\t')]
    assert len(results)==6 and all(r[-2:]==['true','true'] for r in results[:3])
    assert results[-1][2]=='Circlet'
    return dict(retail_executable_sha256=RETAIL,methods=methods,observations=results,
                seed=seed,stage_floor=8,original_shuffle_input='original dungeon seed plus current floor, zero misc calls')
if __name__=='__main__':
    out=original(121543227943717030);campaign.write(HERE/'RULES.json',out);print(out['observations'])
