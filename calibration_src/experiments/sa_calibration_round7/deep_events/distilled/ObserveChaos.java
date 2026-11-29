package r7.chaos;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.actions.*;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.random.Random;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;
/** Exact original piles, played card queue, and RNG without writing game state. */
@SpirePatch(clz=AbstractDungeon.class,method="update")
public final class ObserveChaos {
    static String last="";
    static String state(Random r){return Long.toUnsignedString(r.random.getState(0))+","+Long.toUnsignedString(r.random.getState(1))+","+r.counter;}
    static String group(CardGroup cg){StringBuilder out=new StringBuilder();for(AbstractCard c:cg.group)out.append(c.cardID).append("~").append(c.uuid).append("~").append(c.costForTurn).append("|");return out.toString();}
    public static void Postfix(AbstractDungeon dungeon)throws Exception {
        if(Settings.seed==null||Settings.seed.longValue()!=7649399104861861797L||AbstractDungeon.floorNum!=2||AbstractDungeon.player==null||AbstractDungeon.actionManager==null)return;
        GameActionManager manager=AbstractDungeon.actionManager;CardGroup hand=AbstractDungeon.player.hand;if(hand==null||AbstractDungeon.cardRandomRng==null)return;
        String q="";for(CardQueueItem c:manager.cardQueue)q+=(c.card==null?"end":c.card.cardID)+"|";
        String acts="";for(AbstractGameAction a:manager.actions)acts+=a.getClass().getSimpleName()+"|";
        String v=AbstractDungeon.screen+"\t"+state(AbstractDungeon.cardRandomRng)+"\t"+state(AbstractDungeon.shuffleRng)+"\t"+q+"\t"+(manager.currentAction==null?"none":manager.currentAction.getClass().getSimpleName())+"\t"+acts+"\t"+group(hand)+"\t"+group(AbstractDungeon.player.drawPile)+"\t"+group(AbstractDungeon.player.discardPile)+"\t"+group(AbstractDungeon.player.exhaustPile)+"\t"+group(AbstractDungeon.player.limbo);
        if(v.equals(last))return;Files.write(Paths.get(System.getProperty("spire.r7.chaoslog")),(v+"\n").getBytes(StandardCharsets.UTF_8),StandardOpenOption.CREATE,StandardOpenOption.APPEND);last=v;
    }
}
