import com.megacrit.cardcrawl.cards.DamageInfo;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import com.megacrit.cardcrawl.monsters.AbstractMonster.Intent;
import com.megacrit.cardcrawl.monsters.EnemyMoveInfo;
import com.megacrit.cardcrawl.monsters.exordium.Sentry;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.util.ArrayList;
import sun.misc.Unsafe;

public class RetailSentries {
    public static void main(String[] args) throws Exception {
        Field address=Unsafe.class.getDeclaredField("theUnsafe");
        address.setAccessible(true);
        RetailBox.memory=(Unsafe)address.get(null);
        Method select=AbstractMonster.class.getDeclaredMethod("setMove",byte.class,Intent.class,int.class);
        Method next=Sentry.class.getDeclaredMethod("getMove",int.class);
        Field queued=AbstractMonster.class.getDeclaredField("move");
        select.setAccessible(true);
        next.setAccessible(true);
        queued.setAccessible(true);
        for(int parity=0;parity<2;parity++) {
            for(int fatal=0;fatal<3;fatal++) {
                int checked=0;
                for(int pos=0;pos<3;pos++) {
                    Sentry actor=RetailBox.shell(Sentry.class);
                    actor.moveHistory=new ArrayList<>();
                    actor.damage=new ArrayList<>();
                    DamageInfo hit=RetailBox.shell(DamageInfo.class);
                    hit.base=10;
                    actor.damage.add(hit);
                    boolean attack=(pos+parity)%2==0;
                    Intent visible=attack?Intent.ATTACK:Intent.DEBUFF;
                    select.invoke(actor,(byte)(attack?4:3),visible,attack?10:-1);
                    actor.intent=visible;
                    if(pos<fatal) next.invoke(actor,50);
                    EnemyMoveInfo pending=(EnemyMoveInfo)queued.get(actor);
                    boolean expected=pos<fatal?!attack:attack;
                    if(actor.intent!=visible || pending.intent!=(expected?Intent.ATTACK:Intent.DEBUFF)
                            || pending.baseDamage!=(expected?10:-1))
                        throw new AssertionError("Original turn cache or new move differed");
                    checked++;
                }
                System.out.println("ORIGINAL\t"+parity+"\t"+fatal+"\t"+checked);
            }
        }
    }
}
