package r7.neow;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.core.CardCrawlGame;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.vfx.AbstractGameEffect;
import com.megacrit.cardcrawl.vfx.cardManip.ShowCardAndObtainEffect;
import java.nio.file.*;
import java.util.*;
import java.lang.reflect.Field;

/** Observe retail game frames without changing the reward, clocks, cards or player inputs. */
@SpirePatch(clz=CardCrawlGame.class,method="update")
public class GiftFrames {
    static String last="";
    static int frame;
    static JsonArray card(AbstractCard c) {
        JsonArray pair=new JsonArray();pair.add(new JsonPrimitive(c.cardID));pair.add(new JsonPrimitive(c.timesUpgraded));
        pair.add(new JsonPrimitive(c.uuid.toString()));return pair;
    }
    static void inspect(Iterable<AbstractGameEffect> list,JsonArray out) throws Exception {
        for(AbstractGameEffect effect:list)if(effect instanceof ShowCardAndObtainEffect) {
            Field field=ShowCardAndObtainEffect.class.getDeclaredField("card");field.setAccessible(true);
            out.add(card((AbstractCard)field.get(effect)));
        }
    }
    public static void Postfix() throws Exception {
        String name=System.getProperty("spire.r7.giftFrames");
        if(name==null || AbstractDungeon.player==null || AbstractDungeon.floorNum!=0 || AbstractDungeon.getCurrMapNode()==null)return;
        ++frame;JsonArray deck=new JsonArray(),pending=new JsonArray();
        for(AbstractCard c:AbstractDungeon.player.masterDeck.group)deck.add(card(c));
        inspect(AbstractDungeon.topLevelEffects,pending);inspect(AbstractDungeon.effectList,pending);inspect(AbstractDungeon.effectsQueue,pending);
        JsonObject row=new JsonObject();row.add("deck",deck);row.add("pending",pending);
        String k=row.toString();if(k.equals(last))return;last=k;row.addProperty("frame",frame);
        Files.write(Paths.get(name),Arrays.asList(row.toString()),StandardOpenOption.CREATE,StandardOpenOption.APPEND);
    }
}
