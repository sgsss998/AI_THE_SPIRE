package r7.witness;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.random.Random;
import com.megacrit.cardcrawl.rewards.RewardItem;
import com.megacrit.cardcrawl.relics.WarPaint;
import java.nio.file.*;

/** Restore only a controlled chest's incoming random stream. Observe the entire Wheel stream untouched. */
@SpirePatch(clz=RewardItem.class,method="claimReward")
public class PaintRandom {
    static JsonArray before;
    static Path path;
    static JsonArray words(Random r) {
        JsonArray result=new JsonArray();
        result.add(new JsonPrimitive(Long.toUnsignedString(r.random.getState(0))));
        result.add(new JsonPrimitive(Long.toUnsignedString(r.random.getState(1))));
        result.add(new JsonPrimitive(Integer.toString(r.counter)));
        return result;
    }
    public static void Prefix(RewardItem __instance) throws Exception {
        if(!(__instance.relic instanceof WarPaint) || System.getProperty("spire.r7.paint")==null)return;
        path=Paths.get(System.getProperty("spire.r7.paint"));
        JsonObject cfg=new JsonParser().parse(new String(Files.readAllBytes(path),"UTF-8")).getAsJsonObject();
        JsonArray state=cfg.getAsJsonArray("paint_rng");
        if(cfg.get("chest").getAsBoolean()) {
            Random r=new Random(1L);r.random.setState(Long.parseUnsignedLong(state.get(0).getAsString()),Long.parseUnsignedLong(state.get(1).getAsString()));
            r.counter=state.get(2).getAsInt();AbstractDungeon.miscRng=r;
        }
        before=words(AbstractDungeon.miscRng);
    }
    public static void Postfix(RewardItem __instance) throws Exception {
        if(before==null || !(__instance.relic instanceof WarPaint))return;
        JsonObject out=new JsonObject();out.add("before",before);out.add("after",words(AbstractDungeon.miscRng));
        Path tmp=path.resolveSibling("paint-receipt.tmp");
        Files.write(tmp,out.toString().getBytes("UTF-8"));Files.move(tmp,path.resolveSibling("paint-receipt"),StandardCopyOption.REPLACE_EXISTING);
        before=null;
    }
}
