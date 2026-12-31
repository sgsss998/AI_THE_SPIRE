package r7.frontiershop;

import com.badlogic.gdx.math.MathUtils;
import com.badlogic.gdx.math.RandomXS128;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.Gson;
import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.core.CardCrawlGame;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.shop.ShopScreen;
import java.lang.reflect.Field;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

@SpirePatch(clz=ShopScreen.class,method="purchaseCard",paramtypez={AbstractCard.class})
public class Sale {
    static JsonObject row;
    static RandomXS128 rng(){return (RandomXS128)MathUtils.random;}
    static JsonArray words(){JsonArray a=new JsonArray();a.add(Long.toUnsignedString(rng().getState(0)));a.add(Long.toUnsignedString(rng().getState(1)));return a;}
    public static void Prefix(ShopScreen __instance,AbstractCard __0) throws Exception {
        if(!AbstractDungeon.player.hasRelic("The Courier") || __0.color!=AbstractCard.CardColor.COLORLESS || AbstractDungeon.player.gold<__0.price)return;
        row=new JsonObject();String initial=System.getProperty("r7.saleWords","");
        if(!initial.equals("")){
            String[] pair=initial.split(",");rng().setState(Long.parseUnsignedLong(pair[0]),Long.parseUnsignedLong(pair[1]));
        }
        row.add("before",words());row.addProperty("id",__0.cardID);row.addProperty("paid",__0.price);
        row.addProperty("rare_chance",AbstractDungeon.colorlessRareChance);
        Field f=CardCrawlGame.sound.getClass().getDeclaredField("map");f.setAccessible(true);
        row.addProperty("sound_registered",((Map<?,?>)f.get(CardCrawlGame.sound)).containsKey("SHOP_PURCHASE"));
        row.addProperty("muted_background",CardCrawlGame.MUTE_IF_BG && Settings.isBackgrounded);
        ArrayList<AbstractCard> cards=new ArrayList<>(AbstractDungeon.colorlessCardPool.group);Collections.sort(cards);
        JsonArray pool=new JsonArray();
        for(AbstractCard c:cards){JsonArray entry=new JsonArray();entry.add(c.cardID);entry.add(c.rarity.name());pool.add(entry);}
        row.add("pool",pool);
    }
    public static void Postfix(ShopScreen __instance,AbstractCard __0) throws Exception {
        if(row==null)return;
        row.add("after",words());row.addProperty("gold",AbstractDungeon.player.gold);
        Files.write(Paths.get(System.getProperty("r7.saleLog")),new Gson().toJson(row).getBytes(StandardCharsets.UTF_8));
        row=null;
    }
}
