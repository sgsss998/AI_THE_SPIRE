package r7.heldtrace;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.actions.AbstractGameAction;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.cards.CardGroup;
import com.megacrit.cardcrawl.core.CardCrawlGame;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.potions.AbstractPotion;
import com.megacrit.cardcrawl.random.Random;
import com.google.gson.*;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;

@SpirePatch(clz=CardCrawlGame.class,method="update")
public class RetailQueue {
    static String previous;
    static JsonArray cards(CardGroup set) {
        JsonArray out=new JsonArray();
        if(set!=null)for(AbstractCard card:set.group){
            JsonArray row=new JsonArray();row.add(new JsonPrimitive(card.uuid.toString()));row.add(new JsonPrimitive(card.cardID));
            row.add(new JsonPrimitive(card.timesUpgraded));row.add(new JsonPrimitive(card.costForTurn));out.add(row);
        }
        return out;
    }
    static JsonArray rng(Random r) {
        JsonArray words=new JsonArray();words.add(new JsonPrimitive(Long.toUnsignedString(r.random.getState(0))));
        words.add(new JsonPrimitive(Long.toUnsignedString(r.random.getState(1))));words.add(new JsonPrimitive(r.counter));return words;
    }
    static JsonArray action(AbstractGameAction a) {
        JsonArray v=new JsonArray();if(a!=null){v.add(new JsonPrimitive(a.getClass().getSimpleName()));v.add(new JsonPrimitive(a.amount));}return v;
    }
    public static void Postfix() throws Exception {
        String file=System.getProperty("r7.held.log");
        if(file==null || AbstractDungeon.floorNum!=Integer.getInteger("r7.held.floor",-1) || AbstractDungeon.player==null ||
                AbstractDungeon.actionManager==null || AbstractDungeon.cardRandomRng==null || AbstractDungeon.handCardSelectScreen==null)return;
        JsonObject q=new JsonObject();q.addProperty("floor",AbstractDungeon.floorNum);q.addProperty("screen",AbstractDungeon.screen.name());
        q.add("current",action(AbstractDungeon.actionManager.currentAction));JsonArray actions=new JsonArray();
        for(AbstractGameAction a:AbstractDungeon.actionManager.actions)actions.add(action(a));q.add("pending",actions);
        q.add("hand",cards(AbstractDungeon.player.hand));q.add("selected",cards(AbstractDungeon.handCardSelectScreen.selectedCards));
        q.add("draw",cards(AbstractDungeon.player.drawPile));q.add("discard",cards(AbstractDungeon.player.discardPile));
        q.add("card_rng",rng(AbstractDungeon.cardRandomRng));JsonArray belt=new JsonArray();for(AbstractPotion i:AbstractDungeon.player.potions)belt.add(new JsonPrimitive(i.ID));q.add("belt",belt);
        String text=q.toString();if(text.equals(previous))return;previous=text;Files.write(Paths.get(file),(text+"\n").getBytes(StandardCharsets.UTF_8),StandardOpenOption.CREATE,StandardOpenOption.APPEND);
    }
}
