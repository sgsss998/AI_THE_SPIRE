package r7.round22offer;

import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.actions.*;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.potions.AbstractPotion;
import java.lang.reflect.Field;
import java.nio.file.*;
import java.util.List;

/** Read the physical offer, hand and queued actions on each transition during the two-bottle control. */
@SpirePatch(clz=AbstractDungeon.class,method="update")
public class Watch {
    static String last="";
    static Field reward;
    static JsonObject card(AbstractCard c) {
        JsonObject j=new JsonObject();j.addProperty("id",c.cardID);j.addProperty("uuid",c.uuid.toString());
        j.addProperty("cost",c.costForTurn);return j;
    }
    public static void Postfix(AbstractDungeon dungeon) throws Exception {
        Path root=Paths.get(System.getProperty("r7.offerwatch"));
        if(AbstractDungeon.floorNum!=14||!Files.exists(root.resolve("armed")))return;
        JsonObject j=new JsonObject();
        j.addProperty("screen",AbstractDungeon.screen.name());
        JsonArray offers=new JsonArray(),hand=new JsonArray(),queue=new JsonArray(),belt=new JsonArray();
        if(AbstractDungeon.screen==AbstractDungeon.CurrentScreen.CARD_REWARD) {
            if(reward==null){reward=AbstractDungeon.cardRewardScreen.getClass().getDeclaredField("rewardGroup");reward.setAccessible(true);}
            for(Object c:(List<?>)reward.get(AbstractDungeon.cardRewardScreen))offers.add(card((AbstractCard)c));
        }
        j.add("offers",offers);
        for(AbstractCard c:AbstractDungeon.player.hand.group)hand.add(card(c));
        for(AbstractPotion p:AbstractDungeon.player.potions)belt.add(p.ID);
        GameActionManager mgr=AbstractDungeon.actionManager;
        j.addProperty("action",mgr.currentAction==null?"":mgr.currentAction.getClass().getSimpleName()+"/"+System.identityHashCode(mgr.currentAction));
        for(AbstractGameAction a:mgr.actions)queue.add(a.getClass().getSimpleName()+"/"+System.identityHashCode(a));
        j.add("queue",queue);j.add("hand",hand);j.add("belt",belt);
        String now=j.toString();
        if(!now.equals(last)){
            Files.write(root.resolve("updates"),(now+"\n").getBytes("UTF-8"),StandardOpenOption.CREATE,StandardOpenOption.APPEND);
            last=now;communicationmod.GameStateListener.registerStateChange();
        }
    }
}
