package r7.hornlife;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.actions.GameActionManager;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.core.CardCrawlGame;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import com.megacrit.cardcrawl.powers.AbstractPower;
import com.megacrit.cardcrawl.ui.panels.EnergyPanel;
import java.lang.reflect.Field;
import java.nio.file.*;

@SpirePatch(clz=CardCrawlGame.class,method="update")
public class Frames {
    static int tick=0;static Field timer;
    static JsonObject powers(AbstractMonster m){
        JsonObject j=new JsonObject();for(AbstractPower p:m.powers)j.addProperty(p.ID,p.amount);return j;
    }
    public static void Postfix()throws Exception {
        String r=System.getProperty("r7.curl");if(r==null||!Files.exists(Paths.get(r,"prior_stable")))return;
        AbstractMonster m=AbstractDungeon.getMonsters().monsters.get(Integer.getInteger("r7.hornslot"));
        if(!m.isDead&&!m.isDying)return;
        if(timer==null){timer=AbstractMonster.class.getDeclaredField("deathTimer");timer.setAccessible(true);}
        if(tick++>480)return;
        JsonObject v=new JsonObject();v.addProperty("tick",tick);v.addProperty("timer",timer.getFloat(m));v.add("corpse",powers(m));
        v.addProperty("dead",m.isDead);v.addProperty("dying",m.isDying);
        v.addProperty("screen",AbstractDungeon.screen.name());v.addProperty("energy",EnergyPanel.totalCount);
        v.addProperty("hp",AbstractDungeon.player.currentHealth);v.addProperty("block",AbstractDungeon.player.currentBlock);
        v.addProperty("turn",GameActionManager.turn);v.addProperty("queue",AbstractDungeon.actionManager.actions.size());
        v.addProperty("card_queue",AbstractDungeon.actionManager.cardQueue.size());v.addProperty("has_action",AbstractDungeon.actionManager.currentAction!=null);
        JsonArray hand=new JsonArray();for(AbstractCard c:AbstractDungeon.player.hand.group)hand.add(new JsonPrimitive(c.uuid.toString()));v.add("hand",hand);
        JsonArray live=new JsonArray();for(AbstractMonster n:AbstractDungeon.getMonsters().monsters)if(n!=m){JsonArray row=new JsonArray();row.add(new JsonPrimitive(n.id));row.add(new JsonPrimitive(n.currentHealth));row.add(new JsonPrimitive(n.currentBlock));row.add(powers(n));live.add(row);}v.add("others",live);
        Files.write(Paths.get(r,"fade"),(v.toString()+"\n").getBytes("UTF-8"),StandardOpenOption.CREATE,StandardOpenOption.APPEND);
    }
}
