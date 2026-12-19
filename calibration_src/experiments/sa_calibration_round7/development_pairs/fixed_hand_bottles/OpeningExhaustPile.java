package r7.fixedhand;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;

/** Restore the Ascender's Bane already exhausted one turn before the sampled position. */
@SpirePatch(clz=AbstractDungeon.class,method="update")
public class OpeningExhaustPile {
    static boolean loaded=false;
    public static void Postfix(AbstractDungeon dungeon){
        if(loaded||PickerPosition.stage!=2)return;
        PickerPosition.restore(AbstractDungeon.player.exhaustPile,PickerPosition.plan.getAsJsonObject("position").getAsJsonArray("exhaust"));
        loaded=true;
    }
}
