import com.megacrit.cardcrawl.audio.SoundMaster;
import com.megacrit.cardcrawl.characters.*;
import com.megacrit.cardcrawl.core.*;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.*;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.metrics.MetricData;
import com.megacrit.cardcrawl.relics.*;
import com.megacrit.cardcrawl.rooms.*;
import com.megacrit.cardcrawl.shop.*;
import sun.misc.Unsafe;
import java.util.*;
import java.lang.reflect.*;

public class RetailPurchases {
    static class SilentSound extends SoundMaster { public long play(String key,float change){return 0;} }
    static class QuietShop extends ShopScreen {
        public void playBuySfx(){}
        public void playCantBuySfx(){}
        public void createSpeech(String line){}
    }
    static void set(Class<?> owner,Object obj,String k,Object val)throws Exception{
        Field f=owner.getDeclaredField(k);f.setAccessible(true);f.set(obj,val);
    }
    static void test(Class<? extends AbstractRelic> cls,String id,int price,int gold)throws Exception{
        AbstractPlayer p=AbstractDungeon.player;p.gold=gold;p.relics.clear();
        AbstractRoom room=AbstractDungeon.getCurrRoom();room.relics.clear();
        CardCrawlGame.metricData.items_purchased.clear();CardCrawlGame.metricData.item_purchase_floors.clear();
        AbstractRelic target=RetailBox.shell(cls);set(AbstractRelic.class,target,"relicId",id);
        target.hb=RetailBox.shell(Hitbox.class);target.counter=-1;target.isSeen=true;
        HashMap<String,AbstractRelic> lib=new HashMap<>();lib.put(id,target);RetailBox.set(RelicLibrary.class,"sharedRelics",lib);
        String[] words=new String[50];Arrays.fill(words,"");
        set(AbstractRelic.class,target,"DESCRIPTIONS",words);
        StoreRelic offer=RetailBox.shell(StoreRelic.class);
        QuietShop shop=RetailBox.shell(QuietShop.class);shop.coloredCards=new ArrayList<>();shop.colorlessCards=new ArrayList<>();
        set(StoreRelic.class,offer,"shopScreen",shop);offer.relic=target;offer.price=price;
        Method buy=StoreRelic.class.getDeclaredMethod("purchaseRelic");buy.setAccessible(true);buy.invoke(offer);
        boolean acquired=gold>=price;
        if(offer.isPurchased!=acquired || p.gold!=(acquired?gold-price:gold) || room.relics.size()!=(acquired?1:0)
           || p.relics.size()!=(acquired?1:0) || CardCrawlGame.metricData.items_purchased.size()!=(acquired?1:0)
           || acquired&&(p.relics.get(0)!=target||room.relics.get(0)!=target||!CardCrawlGame.metricData.items_purchased.get(0).equals(id)))throw new AssertionError();
        System.out.println("CHECK\t"+id+"\t"+price+"\t"+gold+"\t"+p.gold+"\t"+offer.isPurchased+"\t"+p.relics.size());
    }
    public static void main(String[] args)throws Exception{
        Field u=Unsafe.class.getDeclaredField("theUnsafe");u.setAccessible(true);RetailBox.memory=(Unsafe)u.get(null);
        CardCrawlGame.sound=RetailBox.shell(SilentSound.class);TipTracker.relicCounter=20;
        CardCrawlGame.metricData=RetailBox.shell(MetricData.class);CardCrawlGame.metricData.items_purchased=new ArrayList<>();
        CardCrawlGame.metricData.item_purchase_floors=new ArrayList<>();
        AbstractDungeon.player=RetailBox.shell(TheSilent.class);AbstractDungeon.player.relics=new ArrayList<>();AbstractDungeon.floorNum=8;
        ShopRoom room=RetailBox.shell(ShopRoom.class);room.relics=new ArrayList<>();
        AbstractDungeon.currMapNode=RetailBox.shell(MapRoomNode.class);set(MapRoomNode.class,AbstractDungeon.currMapNode,"room",room);
        String[] words=new String[50];Arrays.fill(words,"");RetailBox.set(ShopScreen.class,"NAMES",words);
        for(int delta:new int[]{-1,0,40}){
            test(Vajra.class,"Vajra",171,171+delta);
            test(BagOfPreparation.class,"Bag of Preparation",163,163+delta);
            test(MealTicket.class,"MealTicket",171,171+delta);
        }
    }
}
