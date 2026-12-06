import com.megacrit.cardcrawl.cards.DamageInfo;
import com.megacrit.cardcrawl.monsters.beyond.Exploder;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import com.megacrit.cardcrawl.powers.ThornsPower;
import java.lang.reflect.*;
import java.util.*;
import sun.misc.Unsafe;
public class RetailTimer {
    public static void main(String[] args)throws Exception {
        Field u=Unsafe.class.getDeclaredField("theUnsafe");u.setAccessible(true);RetailBox.memory=(Unsafe)u.get(null);
        Exploder e=RetailBox.shell(Exploder.class);e.damage=new ArrayList<>();e.moveHistory=new ArrayList<>();
        DamageInfo hit=RetailBox.shell(DamageInfo.class);hit.base=11;e.damage.add(hit);
        Field counter=Exploder.class.getDeclaredField("turnCount");counter.setAccessible(true);
        Method move=Exploder.class.getDeclaredMethod("getMove",int.class);move.setAccessible(true);
        for(int n=0;n<3;n++){counter.setInt(e,n);move.invoke(e,50);if(e.moveHistory.get(n)!=(n<2?1:2))throw new AssertionError("wrong turn");}
        hit.type=DamageInfo.DamageType.HP_LOSS;hit.owner=e;
        if(RetailBox.shell(ThornsPower.class).onAttacked(hit,11)!=11)throw new AssertionError("poison changed or triggered retaliation");
        System.out.println("SHAPES\tattacks 1,1; self-destruct 2; HP loss did not trigger Thorns");
    }
}
