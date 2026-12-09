import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.core.CardCrawlGame;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.events.city.CursedTome;
import com.megacrit.cardcrawl.helpers.RelicLibrary;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.metrics.MetricData;
import com.megacrit.cardcrawl.random.Random;
import com.megacrit.cardcrawl.relics.*;
import com.megacrit.cardcrawl.rewards.RewardItem;
import com.megacrit.cardcrawl.rooms.*;
import com.megacrit.cardcrawl.screens.CombatRewardScreen;
import sun.misc.Unsafe;
import java.util.*;
import java.lang.reflect.*;

public class RetailTome {
    static String[] books={"Necronomicon","Enchiridion","Nilry's Codex","Circlet"};
    static class Book extends Circlet {
        public AbstractRelic makeCopy(){return book(relicId);}
        @Override public void flash(){}
    }
    static Book book(String id){
        Book b=RetailBox.shell(Book.class);
        try{RetailBox.memory.putObject(b,RetailBox.memory.objectFieldOffset(AbstractRelic.class.getDeclaredField("relicId")),id);}
        catch(Exception e){throw new RuntimeException(e);}
        b.hb=RetailBox.shell(com.megacrit.cardcrawl.helpers.Hitbox.class);return b;
    }
    static class Room extends EventRoom {
        @Override public void addRelicToRewards(AbstractRelic relic){
            RewardItem item=RetailBox.shell(RewardItem.class);item.relic=relic;rewards.add(item);
        }
    }
    static class Screen extends CombatRewardScreen {
        int opens;
        @Override public void open(){opens++;}
    }
    public static void main(String[] args)throws Exception{
        Field f=Unsafe.class.getDeclaredField("theUnsafe");f.setAccessible(true);RetailBox.memory=(Unsafe)f.get(null);
        HashMap<String,AbstractRelic> prototypes=new HashMap<>();
        for(String id:books)prototypes.put(id,book(id));
        RetailBox.set(RelicLibrary.class,"sharedRelics",prototypes);
        AbstractDungeon.player=RetailBox.shell(TheSilent.class);AbstractDungeon.player.relics=new ArrayList<>();
        CardCrawlGame.metricData=RetailBox.shell(MetricData.class);CardCrawlGame.metricData.event_choices=new ArrayList<>();
        f=AbstractDungeon.class.getDeclaredField("currMapNode");f.setAccessible(true);f.set(null,RetailBox.shell(MapRoomNode.class));
        Room room=RetailBox.shell(Room.class);room.rewards=new ArrayList<>();AbstractDungeon.getCurrMapNode().setRoom(room);
        Screen screen=RetailBox.shell(Screen.class);AbstractDungeon.combatRewardScreen=screen;
        Method choose=CursedTome.class.getDeclaredMethod("randomBook");choose.setAccessible(true);
        for(long seed:new long[]{1,2,3,4,5,6,7,8,54072728L,54072755L})for(int counter:new int[]{0,2,7})for(int mask=0;mask<8;mask++){
            AbstractDungeon.miscRng=new Random(seed);for(int i=0;i<counter;i++)AbstractDungeon.miscRng.random(999);
            AbstractDungeon.player.relics.clear();
            for(int i=0;i<3;i++)if((mask&(1<<i))!=0)AbstractDungeon.player.relics.add(prototypes.get(books[i]));
            room.phase=AbstractRoom.RoomPhase.INCOMPLETE;room.rewards.clear();room.rewards.add(RetailBox.shell(RewardItem.class));screen.opens=0;
            choose.invoke(RetailBox.shell(CursedTome.class));
            if(room.rewards.size()!=1||screen.opens!=1||room.phase!=AbstractRoom.RoomPhase.COMPLETE||
                    AbstractDungeon.player.relics.size()!=Integer.bitCount(mask))throw new AssertionError("Expected optional single reward");
            System.out.println("BOOK\t"+seed+"\t"+counter+"\t"+mask+"\t"+room.rewards.get(0).relic.relicId+"\t"+AbstractDungeon.miscRng.counter+"\t"+AbstractDungeon.miscRng.random(999));
        }
        AbstractDungeon.player.relics.clear();Book first=book("Circlet");first.counter=1;
        AbstractDungeon.player.relics.add(first);Book duplicate=book("Circlet");duplicate.obtain();
        if(first.counter!=2 || AbstractDungeon.player.relics.size()!=1)throw new AssertionError("Repeated Circlet");
        System.out.println("CIRCLET"+'	'+first.counter);
    }
}
