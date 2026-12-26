import com.megacrit.cardcrawl.audio.SoundMaster;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.core.CardCrawlGame;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.Hitbox;
import com.megacrit.cardcrawl.metrics.MetricData;
import com.megacrit.cardcrawl.potions.*;
import com.megacrit.cardcrawl.shop.*;
import communicationmod.ChoiceScreenUtils;
import java.lang.reflect.*;
import java.util.*;
import sun.misc.Unsafe;

public class RetailShelves {
    static class QuietSound extends SoundMaster {
        public long play(String s) {return 0;}
        public long play(String s,float p) {return 0;}
    }
    static class QuietShop extends ShopScreen {
        public void playBuySfx() {}
        public void playCantBuySfx() {}
        public void createSpeech(String s) {}
    }
    static void set(Class<?> type,Object obj,String key,Object value)throws Exception {
        Field f=type.getDeclaredField(key);f.setAccessible(true);f.set(obj,value);
    }
    static Object bridge(String name,Class<?>[] types,Object...args)throws Exception {
        Method m=ChoiceScreenUtils.class.getDeclaredMethod(name,types);m.setAccessible(true);return m.invoke(null,args);
    }
    static StorePotion bottle(int slot, int price, boolean skill, QuietShop shop)throws Exception {
        AbstractPotion p=skill?RetailBox.shell(SkillPotion.class):RetailBox.shell(SteroidPotion.class);
        set(AbstractPotion.class,p,"ID",skill?"SkillPotion":"SteroidPotion");set(AbstractPotion.class,p,"name",skill?"Skill Potion":"Flex Potion");
        p.hb=RetailBox.shell(Hitbox.class);
        StorePotion x=RetailBox.shell(StorePotion.class);x.potion=p;x.price=price;
        set(StorePotion.class,x,"slot",slot);set(StorePotion.class,x,"shopScreen",shop);return x;
    }
    static void test(int gold,int first,boolean both)throws Exception {
        QuietShop shop=RetailBox.shell(QuietShop.class);AbstractDungeon.shopScreen=shop;
        shop.coloredCards=new ArrayList<>();shop.colorlessCards=new ArrayList<>();shop.purgeAvailable=true;ShopScreen.actualPurgeCost=75;
        String[] names={"Unload","Heel Hook","Acrobatics","Piercing Wail","Well-Laid Plans","Deep Breath","Metamorphosis"};
        int[] prices={160,90,52,53,40,102,205};
        for(int i=0;i<prices.length;i++) {
            if(gold==60&&i==3)continue;
            RetailBox.Face c=RetailBox.shell(RetailBox.Face.class);c.name=names[i];c.price=prices[i];
            (i<5?shop.coloredCards:shop.colorlessCards).add(c);
        }
        set(ShopScreen.class,shop,"relics",new ArrayList<>());
        ArrayList<StorePotion> rack=new ArrayList<>();
        StorePotion[] original={bottle(0,55,true,shop),bottle(1,55,true,shop),bottle(2,53,false,shop)};
        Collections.addAll(rack,original);set(ShopScreen.class,shop,"potions",rack);
        AbstractDungeon.player.gold=gold;AbstractDungeon.player.potions=new ArrayList<>();AbstractDungeon.player.potionSlots=2;
        AbstractDungeon.player.potions.add(RetailBox.shell(PotionSlot.class));AbstractDungeon.player.potions.add(RetailBox.shell(PotionSlot.class));
        for(int i=0;i<(both?2:1);i++) {
            int target=i==0?first:1-first;StorePotion obj=original[target];
            List<?> available=(List<?>)bridge("getAvailableShopItems",new Class<?>[]{});
            List<?> labels=(List<?>)bridge("getShopScreenChoices",new Class<?>[]{});
            int index=available.indexOf(obj),before=AbstractDungeon.player.gold;
            if(before<55) {
                if(index!=-1||available.contains(original[1-target]))throw new AssertionError("Unpayable");
                System.out.println("EXCLUDED\t"+before+"\t"+target);return;
            }
            if(index<0 || !labels.get(index).toString().equalsIgnoreCase("Skill Potion"))throw new AssertionError("Missing exact item");
            bridge("makeShopScreenChoice",new Class<?>[]{int.class},index);
            for(StorePotion physical:rack)if(physical.potion.hb.clicked!=(physical==obj))throw new AssertionError("Wrong original hitbox");
            Method buy=StorePotion.class.getDeclaredMethod("purchasePotion");buy.setAccessible(true);buy.invoke(obj);
            if(!obj.isPurchased||AbstractDungeon.player.gold!=before-55 || AbstractDungeon.player.potions.get(i)!=obj.potion ||
               obj.potion.slot!=i || (i==0 && original[1-target].isPurchased))throw new AssertionError("Purchase receipt");
            rack.remove(obj);
            System.out.println("BOUGHT\t"+gold+"\t"+target+"\t"+index+"\t"+before+"\t"+AbstractDungeon.player.gold+"\t"+i+"\t"+rack.size());
        }
    }
    public static void main(String[] args)throws Exception {
        Field f=Unsafe.class.getDeclaredField("theUnsafe");f.setAccessible(true);RetailBox.memory=(Unsafe)f.get(null);
        CardCrawlGame.sound=RetailBox.shell(QuietSound.class);CardCrawlGame.metricData=RetailBox.shell(MetricData.class);
        CardCrawlGame.metricData.items_purchased=new ArrayList<>();CardCrawlGame.metricData.item_purchase_floors=new ArrayList<>();
        AbstractDungeon.player=RetailBox.shell(TheSilent.class);AbstractDungeon.player.relics=new ArrayList<>();AbstractDungeon.floorNum=2;
        AbstractDungeon.currMapNode=RetailBox.shell(com.megacrit.cardcrawl.map.MapRoomNode.class);
        set(com.megacrit.cardcrawl.map.MapRoomNode.class,AbstractDungeon.currMapNode,"room",RetailBox.shell(com.megacrit.cardcrawl.rooms.ShopRoom.class));
        String[] words=new String[50];Arrays.fill(words,"");RetailBox.set(ShopScreen.class,"NAMES",words);
        for(int i=0;i<2;i++){test(113,i,true);test(60,i,false);test(54,i,false);}
    }
}
