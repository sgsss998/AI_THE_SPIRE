package r7.shopacquisitions;

import com.badlogic.gdx.math.MathUtils;
import com.badlogic.gdx.math.RandomXS128;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.core.*;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.shop.StoreRelic;
import java.lang.reflect.Field;
import java.nio.file.*;
import java.util.Map;

@SpirePatch(clz=StoreRelic.class,method="purchaseRelic")
public class RelicProcess {
    static JsonObject receipt;
    static RandomXS128 rng(){return (RandomXS128)MathUtils.random;}
    static JsonArray words(){
        JsonArray a=new JsonArray();
        a.add(Long.toUnsignedString(rng().getState(0)));a.add(Long.toUnsignedString(rng().getState(1)));return a;
    }
    static JsonArray misc(){
        com.megacrit.cardcrawl.random.Random r=AbstractDungeon.miscRng;
        JsonArray a=new JsonArray();a.add(Long.toUnsignedString(r.random.getState(0)));
        a.add(Long.toUnsignedString(r.random.getState(1)));a.add(r.counter);return a;
    }
    public static void Prefix(StoreRelic __instance) throws Exception {
        if(AbstractDungeon.player.gold<__instance.price)return;
        receipt=new JsonObject();String[] w=System.getProperty("r7.relicWords").split(",");
        rng().setState(Long.parseUnsignedLong(w[0]),Long.parseUnsignedLong(w[1]));
        receipt.add("before",words());receipt.add("misc_before",misc());
        receipt.addProperty("price",__instance.price);receipt.addProperty("gold_before",AbstractDungeon.player.gold);
        Field f=CardCrawlGame.sound.getClass().getDeclaredField("map");f.setAccessible(true);
        receipt.addProperty("pitch",((Map)f.get(CardCrawlGame.sound)).containsKey("SHOP_PURCHASE")
            && !(CardCrawlGame.MUTE_IF_BG && Settings.isBackgrounded));
    }
    public static void Postfix() throws Exception {
        if(receipt==null)return;
        receipt.add("after",words());receipt.add("misc_after",misc());receipt.addProperty("gold_after",AbstractDungeon.player.gold);
        Files.write(Paths.get(System.getProperty("r7.relicJournal")),receipt.toString().getBytes("UTF-8"));receipt=null;
    }
}
