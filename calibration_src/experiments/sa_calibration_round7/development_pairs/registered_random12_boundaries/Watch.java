package r7.originaltiming;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.core.CardCrawlGame;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.potions.AbstractPotion;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;

@SpirePatch(clz=CardCrawlGame.class,method="update")
public class Watch {
    static long tick=0;
    public static void Postfix() throws Exception {
        String output=System.getProperty("r7.originaltiming");
        if(output==null || AbstractDungeon.player==null || AbstractDungeon.currMapNode==null || AbstractDungeon.getCurrRoom()==null)return;
        tick++;
        if(AbstractDungeon.floorNum!=Integer.getInteger("r7.watchFloor",4))return;
        JsonObject row=new JsonObject();row.addProperty("tick",tick);row.addProperty("floor",AbstractDungeon.floorNum);
        row.addProperty("screen",AbstractDungeon.screen.name());
        row.addProperty("event",AbstractDungeon.getCurrRoom().event==null?"":AbstractDungeon.getCurrRoom().event.getClass().getSimpleName());
        row.addProperty("emerald",Settings.hasEmeraldKey);row.addProperty("sapphire",Settings.hasSapphireKey);
        row.addProperty("ruby",Settings.hasRubyKey);
        row.addProperty("hp",AbstractDungeon.player.currentHealth);row.addProperty("gold",AbstractDungeon.player.gold);
        JsonArray belt=new JsonArray();
        for(AbstractPotion p:AbstractDungeon.player.potions){
            JsonArray slot=new JsonArray();slot.add(new JsonPrimitive(p.ID));slot.add(new JsonPrimitive(p.canUse()));slot.add(new JsonPrimitive(p.canDiscard()));
            belt.add(slot);
        }
        row.add("belt",belt);
        Path dest=Paths.get(output);Files.write(dest,(row.toString()+"\n").getBytes(StandardCharsets.UTF_8),
                   StandardOpenOption.CREATE,StandardOpenOption.APPEND);
    }
}
