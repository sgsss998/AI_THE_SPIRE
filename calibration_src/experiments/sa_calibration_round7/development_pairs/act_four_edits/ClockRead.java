package r7.actfour;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.actions.common.DiscardAtEndOfTurnAction;
import com.megacrit.cardcrawl.actions.GameActionManager;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.google.gson.*;
import java.util.*;
import java.util.concurrent.atomic.AtomicLong;
import java.nio.file.*;
import java.lang.reflect.Field;
@SpirePatch(clz=DiscardAtEndOfTurnAction.class,method="update")
public class ClockRead {
    private static DiscardAtEndOfTurnAction last;
    public static void Prefix(DiscardAtEndOfTurnAction action)throws Exception{
        if(AbstractDungeon.actNum!=4 || action==last || System.getProperty("spire.r7.fourth")==null)return;
        last=action;
        JsonObject x=new JsonObject();x.addProperty("turn",GameActionManager.turn);
        x.addProperty("installed_fixes",Class.forName("basemod.BaseMod").getField("fixesEnabled").getBoolean(null));
        x.addProperty("floor",AbstractDungeon.floorNum);
        x.addProperty("run_seed",com.megacrit.cardcrawl.core.Settings.seed);
        JsonArray hand=new JsonArray();
        for(AbstractCard c:AbstractDungeon.player.hand.group){
            JsonObject a=new JsonObject();a.addProperty("id",c.cardID);a.addProperty("uuid",c.uuid.toString());a.addProperty("ethereal",c.isEthereal);hand.add(a);
        }
        x.add("hand",hand);
        Field r=Collections.class.getDeclaredField("r");r.setAccessible(true);Random source=(Random)r.get(null);
        if(source!=null){
            Field seed=Random.class.getDeclaredField("seed");seed.setAccessible(true);
            x.addProperty("internal_seed_48",((AtomicLong)seed.get(source)).get());
        }
        Files.write(Paths.get(System.getProperty("spire.r7.fourth"),"collection-trace"),(x.toString()+"\n").getBytes("UTF-8"),StandardOpenOption.CREATE,StandardOpenOption.APPEND);
    }
}
