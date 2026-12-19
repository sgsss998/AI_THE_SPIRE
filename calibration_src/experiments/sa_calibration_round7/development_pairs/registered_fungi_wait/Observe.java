package r7.fungihold;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.actions.*;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.monsters.*;
import com.megacrit.cardcrawl.powers.AbstractPower;
import com.megacrit.cardcrawl.random.Random;
import com.megacrit.cardcrawl.ui.panels.EnergyPanel;
import com.megacrit.cardcrawl.core.AbstractCreature;
import java.nio.file.*;
import java.lang.reflect.Field;

/** A read-only frame observer. No state or clock in the original game is modified. */
@SpirePatch(clz=AbstractDungeon.class,method="update")
public class Observe {
    static int frame=0;static Field timer;static Path root;
    static JsonArray rng(Random x){JsonArray a=new JsonArray();a.add(Long.toUnsignedString(x.random.getState(0)));a.add(Long.toUnsignedString(x.random.getState(1)));a.add(x.counter);return a;}
    static JsonObject powers(AbstractCreature c){JsonObject a=new JsonObject();for(AbstractPower p:c.powers)a.addProperty(p.ID,p.amount);return a;}
    static JsonArray group(CardGroup g){JsonArray a=new JsonArray();for(AbstractCard c:g.group)a.add(c.uuid.toString());return a;}
    static String action(AbstractGameAction a){return a==null?"":a.getClass().getName()+"/"+System.identityHashCode(a);}
    public static void Postfix(AbstractDungeon d)throws Exception{
        if(AbstractDungeon.floorNum!=7||AbstractDungeon.currMapNode==null||AbstractDungeon.getCurrRoom()==null||AbstractDungeon.player==null||AbstractDungeon.getCurrRoom().monsters==null)return;
        java.util.ArrayList<AbstractMonster> ms=AbstractDungeon.getCurrRoom().monsters.monsters;
        if(ms.size()!=2||!ms.get(0).id.equals("FungiBeast")||!ms.get(1).id.equals("FungiBeast")||ms.get(1).currentHealth>0)return;
        if(root==null){root=Paths.get(System.getProperty("r7.fungihold"));timer=AbstractMonster.class.getDeclaredField("deathTimer");timer.setAccessible(true);}
        frame++;JsonObject q=new JsonObject();
        q.addProperty("frame",frame);q.addProperty("ui",AbstractDungeon.screen.name());q.addProperty("turn",GameActionManager.turn);
        com.megacrit.cardcrawl.characters.AbstractPlayer p=AbstractDungeon.player;
        q.addProperty("hp",p.currentHealth);q.addProperty("block",p.currentBlock);q.addProperty("energy",EnergyPanel.totalCount);q.addProperty("gold",p.gold);
        q.add("powers",powers(p));q.add("hand",group(p.hand));q.add("discard",group(p.discardPile));q.add("draw",group(p.drawPile));q.add("exhaust",group(p.exhaustPile));
        q.add("selected",group(AbstractDungeon.handCardSelectScreen.selectedCards));q.add("ai",rng(AbstractDungeon.aiRng));q.add("card",rng(AbstractDungeon.cardRandomRng));q.add("shuffle",rng(AbstractDungeon.shuffleRng));q.add("misc",rng(AbstractDungeon.miscRng));q.add("hp_rng",rng(AbstractDungeon.monsterHpRng));
        JsonArray rows=new JsonArray();for(AbstractMonster m:ms){JsonObject row=new JsonObject();row.addProperty("object",System.identityHashCode(m));row.addProperty("id",m.id);row.addProperty("hp",m.currentHealth);row.addProperty("maximum",m.maxHealth);row.addProperty("block",m.currentBlock);row.addProperty("gone",m.isDeadOrEscaped());row.addProperty("dead",m.isDead);row.addProperty("dying",m.isDying);row.addProperty("timer",timer.getFloat(m));row.addProperty("intent",m.intent.name());row.add("powers",powers(m));rows.add(row);}q.add("actors",rows);
        GameActionManager mgr=AbstractDungeon.actionManager;q.addProperty("current",action(mgr.currentAction));
        JsonArray queue=new JsonArray();for(AbstractGameAction a:mgr.actions)queue.add(action(a));q.add("queue",queue);q.addProperty("card_queue",mgr.cardQueue.size());
        Files.write(root.resolve("updates"),(q.toString()+"\n").getBytes("UTF-8"),StandardOpenOption.CREATE,StandardOpenOption.APPEND);
    }
}
