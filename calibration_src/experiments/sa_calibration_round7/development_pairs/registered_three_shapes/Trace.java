package r7.registeredshapes;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.actions.GameActionManager;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import com.megacrit.cardcrawl.powers.AbstractPower;
import com.megacrit.cardcrawl.random.Random;
import java.nio.file.*;
@SpirePatch(clz=GameActionManager.class,method="update")
public class Trace {
    static String old="";
    static JsonArray words(Random r){JsonArray a=new JsonArray();a.add(Long.toUnsignedString(r.random.getState(0)));a.add(Long.toUnsignedString(r.random.getState(1)));a.add(r.counter);return a;}
    public static void Postfix(GameActionManager manager)throws Exception{
        if(ShapesRoom.stage!=2 || AbstractDungeon.getCurrRoom()==null || AbstractDungeon.getCurrRoom().monsters==null)return;
        JsonObject d=new JsonObject();JsonArray actors=new JsonArray();
        for(AbstractMonster m:AbstractDungeon.getCurrRoom().monsters.monsters){
            JsonObject z=new JsonObject();z.addProperty("id",m.id);z.addProperty("hp",m.currentHealth);z.addProperty("block",m.currentBlock);
            z.addProperty("dying",m.isDying);z.addProperty("dead",m.isDead);z.addProperty("move",m.nextMove);
            z.addProperty("intent",m.intent.name());JsonObject p=new JsonObject();for(AbstractPower a:m.powers)p.addProperty(a.ID,a.amount);z.add("powers",p);actors.add(z);
        }
        d.add("actors",actors);d.addProperty("turn",GameActionManager.turn);d.addProperty("hp",AbstractDungeon.player.currentHealth);d.addProperty("block",AbstractDungeon.player.currentBlock);
        d.addProperty("action",manager.currentAction==null?"":manager.currentAction.getClass().getSimpleName());
        d.add("ai",words(AbstractDungeon.aiRng));d.add("shuffle",words(AbstractDungeon.shuffleRng));d.add("card",words(AbstractDungeon.cardRandomRng));
        String encoded=d.toString();if(encoded.equals(old))return;old=encoded;
        Files.write(Paths.get(System.getProperty("r7.shapes"),"timeline"),(encoded+"\n").getBytes("UTF-8"),StandardOpenOption.CREATE,StandardOpenOption.APPEND);
    }
}
