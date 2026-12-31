package r7.fixedhand;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import java.nio.file.Files;

/** The in-progress original attack has already refreshed DamageInfo after Weak was applied. */
@SpirePatch(clz=AbstractDungeon.class,method="update")
public class PendingWeakAttack {
    static boolean restored=false;
    public static void Postfix(AbstractDungeon dungeon)throws Exception{
        if(restored||PickerPosition.stage!=2)return;
        AbstractMonster enemy=AbstractDungeon.getMonsters().monsters.get(0);
        enemy.applyPowers();enemy.createIntent();
        int expected=PickerPosition.plan.get("expected_intent").getAsInt();
        if(enemy.getIntentDmg()!=expected || enemy.damage.get(0).output!=expected)throw new IllegalStateException("Restored enemy intent/damage differs");
        Files.write(PickerPosition.root.resolve("attack"),Integer.toString(expected).getBytes("UTF-8"));restored=true;
    }
}
