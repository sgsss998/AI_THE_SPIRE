import java.lang.reflect.*;
import java.util.*;
import com.megacrit.cardcrawl.actions.*;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.core.*;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.Hitbox;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.relics.*;
import com.megacrit.cardcrawl.rooms.*;
import sun.misc.Unsafe;

public class RetailEntry{
    static class Manager extends GameActionManager{
        public void addToTop(AbstractGameAction a){}
    }
    static class GoldBank extends MawBank {public void flash(){}}
    static void id(AbstractRelic r,String s)throws Exception{
        Field field=AbstractRelic.class.getDeclaredField("relicId");field.setAccessible(true);field.set(r,s);
    }
    static AbstractRelic relic(String name)throws Exception{
        String[][] entries={{"ECTOPLASM","Ectoplasm","Ectoplasm"},{"BLOODY_IDOL","BloodyIdol","Bloody Idol"},
          {"MARK_OF_THE_BLOOM","MarkOfTheBloom","Mark of the Bloom"},{"MEAL_TICKET","MealTicket","MealTicket"},
          {"MAGIC_FLOWER","MagicFlower","Magic Flower"},{"GOLDEN_IDOL","GoldenIdol","Golden Idol"},{"CERAMIC_FISH","CeramicFish","CeramicFish"}};
        for(String[] entry:entries)if(entry[0].equals(name)){
            AbstractRelic r=RetailBox.shell(Class.forName("com.megacrit.cardcrawl.relics."+entry[1]).asSubclass(AbstractRelic.class));id(r,entry[2]);return r;
        }
        throw new IllegalArgumentException(name);
    }
    public static void main(String[] args)throws Exception{
        Field u=Unsafe.class.getDeclaredField("theUnsafe");u.setAccessible(true);RetailBox.memory=(Unsafe)u.get(null);
        TheSilent p=RetailBox.shell(TheSilent.class);p.isPlayer=true;p.powers=new ArrayList<>();p.blights=new ArrayList<>();
        p.relics=new ArrayList<>();p.hb=RetailBox.shell(Hitbox.class);AbstractDungeon.player=p;
        AbstractDungeon.topPanel=RetailBox.shell(com.megacrit.cardcrawl.ui.panels.TopPanel.class);AbstractDungeon.actionManager=RetailBox.shell(Manager.class);AbstractDungeon.effectList=new ArrayList<>();AbstractDungeon.effectsQueue=new ArrayList<>();
        MapRoomNode prev=RetailBox.shell(MapRoomNode.class);AbstractRoom boss=RetailBox.shell(MonsterRoomBoss.class);
        boss.phase=AbstractRoom.RoomPhase.COMPLETE;prev.setRoom(boss);
        MapRoomNode next=RetailBox.shell(MapRoomNode.class);AbstractRoom treasure=RetailBox.shell(TreasureRoomBoss.class);
        treasure.phase=AbstractRoom.RoomPhase.COMPLETE;next.setRoom(treasure);
        for(String line:java.nio.file.Files.readAllLines(java.nio.file.Paths.get(args[0]))){
            String[] r=line.split("\t",-1);int mask=Integer.parseInt(r[1]),active=Integer.parseInt(r[2]);
            Settings.hasRubyKey=(mask&1)>0;Settings.hasEmeraldKey=(mask&2)>0;Settings.hasSapphireKey=(mask&4)>0;
            p.currentHealth=Integer.parseInt(r[4]);p.maxHealth=71;p.gold=139;p.relics.clear();
            if(active>=0){GoldBank b=RetailBox.shell(GoldBank.class);id(b,"MawBank");b.usedUp=active==0;p.relics.add(b);}
            if(!r[3].isEmpty())for(String spec:r[3].split(","))p.relics.add(relic(spec));
            AbstractDungeon.currMapNode=prev;
            for(AbstractRelic item:p.relics)item.onEnterRoom(treasure);
            AbstractDungeon.currMapNode=next;
            for(AbstractRelic item:p.relics)item.justEnteredRoom(treasure);
            int after=(Settings.hasRubyKey?1:0)|(Settings.hasEmeraldKey?2:0)|(Settings.hasSapphireKey?4:0);
            System.out.println("ENTRY\t"+r[0]+"\t"+p.currentHealth+"\t"+p.gold+"\t"+after);
        }
    }
}
