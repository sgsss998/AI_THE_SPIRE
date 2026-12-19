package r7.nightmaredoubt;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.actions.*;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import com.megacrit.cardcrawl.powers.AbstractPower;
import java.nio.file.*;

/** Record the same end turn with original HP or with eight extra HP for a survival control. */
@SpirePatch(clz=AbstractDungeon.class,method="update")
public class DoubtWatch {
    static boolean started;static String previous="";
    public static void Postfix(AbstractDungeon d) throws Exception {
        if(AbstractDungeon.floorNum!=5 || AbstractDungeon.currMapNode==null)return;
        Path root=Paths.get(System.getProperty("r7.doubtwatch"));
        if(!Files.exists(root.resolve("armed")))return;
        AbstractPlayer p=AbstractDungeon.player;
        if(!started) {
            if(GameActionManager.turn!=5||p.currentHealth!=4||p.currentBlock!=14||p.hand.size()!=2||!p.hand.group.get(0).cardID.equals("Doubt"))return;
            int delta=Integer.getInteger("r7.doubtHp",0);
            if(delta!=0 && delta!=8)throw new IllegalArgumentException();
            p.currentHealth+=delta;started=true;
        }
        JsonObject row=new JsonObject();row.addProperty("hp",p.currentHealth);row.addProperty("block",p.currentBlock);
        row.addProperty("turn",GameActionManager.turn);row.addProperty("ui",AbstractDungeon.screen.name());
        JsonObject powers=new JsonObject();for(AbstractPower power:p.powers)powers.addProperty(power.ID,power.amount);row.add("powers",powers);
        JsonArray hand=new JsonArray();for(AbstractCard c:p.hand.group)hand.add(c.uuid.toString());row.add("hand",hand);
        JsonArray queue=new JsonArray();for(AbstractGameAction a:AbstractDungeon.actionManager.actions)queue.add(a.getClass().getSimpleName());row.add("queue",queue);
        AbstractGameAction a=AbstractDungeon.actionManager.currentAction;row.addProperty("action",a==null?"":a.getClass().getSimpleName());
        AbstractMonster m=AbstractDungeon.getCurrRoom().monsters.monsters.get(0);row.addProperty("enemy",m.id);row.addProperty("damage",m.getIntentDmg());
        if(!previous.equals(row.toString())){
            Files.write(root.resolve("updates"),(row.toString()+"\n").getBytes("UTF-8"),StandardOpenOption.CREATE,StandardOpenOption.APPEND);
            previous=row.toString();
        }
    }
}
