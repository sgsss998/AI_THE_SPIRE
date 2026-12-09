import com.megacrit.cardcrawl.cards.DamageInfo;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.monsters.exordium.SpikeSlime_M;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import com.megacrit.cardcrawl.monsters.EnemyMoveInfo;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.util.ArrayList;
import sun.misc.Unsafe;

public class RetailDome {
    public static void main(String[] arguments) throws Exception {
        Field memory = Unsafe.class.getDeclaredField("theUnsafe");
        memory.setAccessible(true);
        RetailBox.memory = (Unsafe)memory.get(null);
        AbstractDungeon.ascensionLevel = 20;
        SpikeSlime_M slime = RetailBox.shell(SpikeSlime_M.class);
        slime.moveHistory = new ArrayList<>();
        slime.damage = new ArrayList<>();
        DamageInfo damage = RetailBox.shell(DamageInfo.class);
        damage.base = 10;
        slime.damage.add(damage);
        Method select = SpikeSlime_M.class.getDeclaredMethod("getMove", int.class);
        select.setAccessible(true);
        Field pending = AbstractMonster.class.getDeclaredField("move");
        pending.setAccessible(true);
        for (int roll=0; roll<100; ++roll) {
            slime.moveHistory.clear();
            select.invoke(slime, roll);
            EnemyMoveInfo move = (EnemyMoveInfo)pending.get(slime);
            System.out.println("MOVE\t"+roll+"\t"+slime.moveHistory.get(0)+"\t"+move.intent);
        }
    }
}
