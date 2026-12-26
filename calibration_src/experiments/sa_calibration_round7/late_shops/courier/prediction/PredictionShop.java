import com.badlogic.gdx.math.*;
import r7.couriertrace.CourierSnapshot;
import com.google.gson.Gson;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.core.*;
import com.megacrit.cardcrawl.dungeons.*;
import com.megacrit.cardcrawl.helpers.*;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.metrics.MetricData;
import com.megacrit.cardcrawl.random.Random;
import com.megacrit.cardcrawl.rooms.*;
import com.megacrit.cardcrawl.relics.*;
import com.megacrit.cardcrawl.shop.ShopScreen;
import java.util.*;
import java.nio.file.*;
import java.lang.reflect.*;
import java.io.*;
import org.apache.logging.log4j.LogManager;
import sun.misc.Unsafe;

public class PredictionShop {
    static final String PREFIX="R7_COURIER_";
    static void set(Class<?> cls,Object obj,String key,Object value)throws Exception {
        Field f=cls.getDeclaredField(key);f.setAccessible(true);f.set(obj,value);
    }
    static class QuietShop extends ShopScreen {
        public void playBuySfx() {}
        public void createSpeech(String s) {}
    }
    public static void main(String[] args)throws Exception {
        Field f=Unsafe.class.getDeclaredField("theUnsafe");f.setAccessible(true);RetailBox.memory=(Unsafe)f.get(null);
        AbstractDungeon.commonCardPool=RetailBox.group();AbstractDungeon.uncommonCardPool=RetailBox.group();AbstractDungeon.rareCardPool=RetailBox.group();
        CardLibrary.cards=new HashMap<>();
        for(String line:Files.readAllLines(Paths.get(args[0]))){
            String[] parts=line.split("\t");String cat=parts[0];AbstractCard.CardRarity rare=AbstractCard.CardRarity.valueOf(cat.toUpperCase());
            RetailTypedGifts.types.put(parts[1],AbstractCard.CardType.valueOf(parts[2]));CardGroup target=cat.equals("common")?AbstractDungeon.commonCardPool:cat.equals("uncommon")?AbstractDungeon.uncommonCardPool:AbstractDungeon.rareCardPool;
            AbstractCard card=RetailTypedGifts.face(parts[1],rare);CardLibrary.cards.put(card.cardID,card);if(cat.equals("common"))target.group.add(card);else target.addToBottom(card);
        }
        ModHelper.enabledMods=new ArrayList<>();AbstractDungeon.player=RetailBox.shell(TheSilent.class);
        AbstractDungeon.player.relics=new ArrayList<>();Courier courier=RetailBox.shell(Courier.class);
        set(AbstractRelic.class,courier,"relicId","The Courier");AbstractDungeon.player.relics.add(courier);
        AbstractDungeon.currMapNode=RetailBox.shell(MapRoomNode.class);ShopRoom room=RetailBox.shell(ShopRoom.class);set(MapRoomNode.class,AbstractDungeon.currMapNode,"room",room);
        set(AbstractRoom.class,room,"baseRareCardChance",9);set(AbstractRoom.class,room,"baseUncommonCardChance",37);
        RetailBox.set(CardHelper.class,"obtainedCards",new HashMap<>());RetailBox.set(CardHelper.class,"logger",LogManager.getLogger("R7"));
        RetailBox.set(CardGroup.class,"logger",LogManager.getLogger("R7"));RetailBox.set(AbstractDungeon.class,"logger",LogManager.getLogger("R7"));
        AbstractDungeon.ascensionLevel=20;AbstractDungeon.actNum=1;AbstractDungeon.floorNum=10;
        CardCrawlGame.metricData=RetailBox.shell(MetricData.class);CardCrawlGame.metricData.items_purchased=new ArrayList<>();CardCrawlGame.metricData.item_purchase_floors=new ArrayList<>();
        CardCrawlGame.sound=RetailBox.shell(RetailShelves.QuietSound.class);String[] words=new String[50];Arrays.fill(words,"");RetailBox.set(ShopScreen.class,"NAMES",words);
        QuietShop shop=RetailBox.shell(QuietShop.class);shop.coloredCards=new ArrayList<>();shop.colorlessCards=new ArrayList<>();AbstractDungeon.shopScreen=shop;
        Method buy=ShopScreen.class.getDeclaredMethod("purchaseCard",AbstractCard.class);buy.setAccessible(true);
        BufferedReader control=new BufferedReader(new InputStreamReader(System.in));Gson json=new Gson();
        String[] faces={"All Out Attack","Footwork","Leg Sweep"};
        for(int i=0;i<24;i++){
            int draw=i/8;Settings.seed=839034428576072931L+draw;
            AbstractDungeon.player.gold=150;AbstractDungeon.cardRng=new Random(Settings.seed);AbstractDungeon.merchantRng=new Random(Settings.seed);
            set(AbstractDungeon.class,null,"cardBlizzRandomizer",5);MathUtils.random=new RandomXS128(1+(i%8));
            AbstractDungeon.topLevelEffects=new ArrayList<>();shop.coloredCards.clear();AbstractCard chosen=RetailTypedGifts.face(faces[draw],AbstractCard.CardRarity.UNCOMMON);
            chosen.price=75;shop.coloredCards.add(chosen);
            System.out.println(PREFIX+"BEFORE\t"+json.toJson(CourierSnapshot.capture(chosen)));System.out.flush();
            String commitment=control.readLine();if(commitment==null||!commitment.matches("[a-f0-9]{64}"))throw new IllegalArgumentException("Prediction must be committed first");
            buy.invoke(shop,chosen);
            AbstractCard res=shop.coloredCards.get(0);
            System.out.println(PREFIX+"AFTER\t"+json.toJson(Arrays.asList(commitment,res.cardID,res.price,AbstractDungeon.player.gold,CourierSnapshot.seeded(AbstractDungeon.cardRng),CourierSnapshot.seeded(AbstractDungeon.merchantRng))));System.out.flush();
        }
    }
}
