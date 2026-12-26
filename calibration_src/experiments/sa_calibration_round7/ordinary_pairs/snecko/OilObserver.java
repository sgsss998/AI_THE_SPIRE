package r7.oil;
import com.badlogic.gdx.Gdx;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.actions.*;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.random.Random;
import com.google.gson.*;
import java.nio.file.*;
@SpirePatch(clz=AbstractDungeon.class,method="update")
public final class OilObserver {
    static String prior="";
    static JsonArray group(CardGroup g){JsonArray a=new JsonArray();for(AbstractCard c:g.group){JsonArray r=new JsonArray();r.add(c.cardID);r.add(c.uuid.toString());r.add(c.cost);r.add(c.costForTurn);a.add(r);}return a;}
    public static void Postfix(AbstractDungeon d)throws Exception {
        if(!FixtureOil.installed)return;
        JsonObject z=new JsonObject();z.addProperty("screen",AbstractDungeon.screen.toString());z.add("hand",group(AbstractDungeon.player.hand));
        z.add("discard",group(AbstractDungeon.player.discardPile));z.add("draw",group(AbstractDungeon.player.drawPile));
        JsonArray q=new JsonArray();for(AbstractGameAction a:AbstractDungeon.actionManager.actions)q.add(a.getClass().getSimpleName());z.add("pending",q);
        AbstractGameAction a=AbstractDungeon.actionManager.currentAction;z.addProperty("current",a==null?"":a.getClass().getSimpleName());
        Random r=AbstractDungeon.cardRandomRng;z.addProperty("seed0",Long.toUnsignedString(r.random.getState(0)));z.addProperty("seed1",Long.toUnsignedString(r.random.getState(1)));z.addProperty("calls",r.counter);
        String line=z.toString();if(!line.equals(prior)){prior=line;Files.write(Paths.get(System.getProperty("spire.r7.oillog")),(line+"\n").getBytes("UTF-8"),StandardOpenOption.CREATE,StandardOpenOption.APPEND);}
    }
}
