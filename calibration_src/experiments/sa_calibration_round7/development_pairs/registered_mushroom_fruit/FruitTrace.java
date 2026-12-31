package r7.fruittrace;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import com.megacrit.cardcrawl.potions.AbstractPotion;
import com.megacrit.cardcrawl.random.Random;
import java.nio.file.*;

@SpirePatch(clz=AbstractDungeon.class,method="update")
public class FruitTrace {
    static JsonArray rng(Random r) {
        JsonArray a=new JsonArray();
        a.add(Long.toUnsignedString(r.random.getState(0)));a.add(Long.toUnsignedString(r.random.getState(1)));a.add(r.counter);
        return a;
    }
    public static void Postfix(AbstractDungeon dungeon) throws Exception {
        if (AbstractDungeon.floorNum!=7 || AbstractDungeon.player==null || AbstractDungeon.getCurrRoom()==null) return;
        Path folder=Paths.get(System.getProperty("r7.fruitTrace"));
        if (!Files.isRegularFile(folder.resolve("hold"))) return;
        JsonObject r=new JsonObject();r.addProperty("hp",AbstractDungeon.player.currentHealth);
        r.addProperty("max",AbstractDungeon.player.maxHealth);r.addProperty("gold",AbstractDungeon.player.gold);
        r.addProperty("room",AbstractDungeon.getCurrRoom().phase.name());
        r.addProperty("event",AbstractDungeon.getCurrRoom().event==null ? "":AbstractDungeon.getCurrRoom().event.getClass().getName());
        JsonArray belt=new JsonArray();for(AbstractPotion p:AbstractDungeon.player.potions){
            JsonObject b=new JsonObject();b.addProperty("id",p.ID);b.addProperty("slot",p.slot);
            b.addProperty("object",System.identityHashCode(p));b.addProperty("class",p.getClass().getName());belt.add(b);
        }
        r.add("belt",belt);r.add("card",rng(AbstractDungeon.cardRandomRng));r.add("ai",rng(AbstractDungeon.aiRng));
        r.add("shuffle",rng(AbstractDungeon.shuffleRng));r.add("misc",rng(AbstractDungeon.miscRng));r.add("hp_rng",rng(AbstractDungeon.monsterHpRng));
        Files.write(folder.resolve("updates"),(r+"\n").getBytes("UTF-8"),StandardOpenOption.CREATE,StandardOpenOption.APPEND);
    }
}
