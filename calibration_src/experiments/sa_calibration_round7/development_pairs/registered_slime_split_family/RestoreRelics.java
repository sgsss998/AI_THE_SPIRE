package r7.registeredshapes;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.actions.GameActionManager;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.relics.AbstractRelic;
import com.megacrit.cardcrawl.relics.Lantern;
import com.megacrit.cardcrawl.powers.RetainCardPower;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import java.lang.reflect.Field;

/** A middle-of-fight Lantern has already paid its first-turn energy. */
@SpirePatch(clz=GameActionManager.class,method="update")
public class RestoreRelics {
    static boolean restored;
    public static void Prefix(GameActionManager manager)throws Exception{
        if(restored || ShapesRoom.stage!=2 || ShapesRoom.plan.get("turn").getAsInt()<2)return;
        restored=true;
        if(ShapesRoom.plan.has("retain_count")){
            AbstractDungeon.player.addPower(new RetainCardPower(AbstractDungeon.player,ShapesRoom.plan.get("retain_count").getAsInt()));
        }
        if(ShapesRoom.plan.has("cards_played")){
            int count=ShapesRoom.plan.get("cards_played").getAsInt();
            AbstractDungeon.actionManager.cardsPlayedThisTurn.clear();
            for(int i=0;i<count;i++) AbstractDungeon.actionManager.cardsPlayedThisTurn.add(CardLibrary.getCopy("Strike_G"));
            AbstractDungeon.player.hand.applyPowers();
        }
        for (AbstractRelic relic:AbstractDungeon.player.relics){
            if(relic instanceof Lantern){
                Field first=Lantern.class.getDeclaredField("firstTurn");
                first.setAccessible(true);
                first.setBoolean(relic,false);
            }
        }
    }
}
