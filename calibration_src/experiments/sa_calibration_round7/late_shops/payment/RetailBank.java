import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.rooms.*;
import com.megacrit.cardcrawl.relics.MawBank;
import java.util.ArrayList;
import java.lang.reflect.Field;
import sun.misc.Unsafe;
public class RetailBank{
    static class Quiet extends com.megacrit.cardcrawl.audio.SoundMaster{public long play(String name){return 0;}}
    static class Bank extends MawBank{public void flash(){} public void initializeTips(){}}
    public static void main(String[] args)throws Exception{
        Field u=Unsafe.class.getDeclaredField("theUnsafe");u.setAccessible(true);RetailBox.memory=(Unsafe)u.get(null);
        TheSilent p=RetailBox.shell(TheSilent.class);p.relics=new ArrayList<>();AbstractDungeon.player=p;
        MapRoomNode node=RetailBox.shell(MapRoomNode.class);AbstractDungeon.currMapNode=node;
        Field room=MapRoomNode.class.getDeclaredField("room");room.setAccessible(true);
        com.megacrit.cardcrawl.core.CardCrawlGame.sound=RetailBox.shell(Quiet.class);
        for(boolean shop:new boolean[]{false,true})for(int price:new int[]{1,75,161,264}){
            AbstractRoom current=shop?RetailBox.shell(ShopRoom.class):RetailBox.shell(EmptyRoom.class);current.phase=AbstractRoom.RoomPhase.COMPLETE;room.set(node,current);
            Bank bank=RetailBox.shell(Bank.class);bank.tips=new ArrayList<>();RetailBox.set(com.megacrit.cardcrawl.relics.AbstractRelic.class,"MSG",new String[]{"","","used"});bank.counter=-1;p.relics.clear();p.relics.add(bank);p.gold=300;
            p.loseGold(price);
            if(bank.usedUp!=shop||bank.counter!=(shop?-2:-1)||p.gold!=300-price)throw new AssertionError();
            p.loseGold(1);
            if(bank.usedUp!=shop||bank.counter!=(shop?-2:-1)||p.gold!=299-price)throw new AssertionError();
            System.out.println("CHECK\t"+shop+"\t"+price+"\t"+p.gold+"\t"+bank.usedUp+"\t"+bank.counter);
        }
    }
}
