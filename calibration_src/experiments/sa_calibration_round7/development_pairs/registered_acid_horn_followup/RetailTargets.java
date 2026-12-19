import com.megacrit.cardcrawl.core.CardCrawlGame;
import com.megacrit.cardcrawl.localization.*;
import com.megacrit.cardcrawl.monsters.*;
import com.megacrit.cardcrawl.monsters.exordium.*;
import com.megacrit.cardcrawl.random.Random;
import sun.misc.Unsafe;
import java.lang.reflect.Field;
import java.util.Arrays;

/** Invoke installed, unchanged monster targeting methods on the three physical actors. */
public class RetailTargets {
    public static class Text extends LocalizedStrings {
        public UIStrings getUIString(String id) {
            UIStrings t=new UIStrings();
            t.TEXT=new String[100]; Arrays.fill(t.TEXT,""); return t;
        }
        public MonsterStrings getMonsterStrings(String id) {
            MonsterStrings t=new MonsterStrings();t.NAME=id;
            t.MOVES=new String[32];Arrays.fill(t.MOVES,"");
            t.DIALOG=new String[32];Arrays.fill(t.DIALOG,"");return t;
        }
    }
    static void check(boolean ok) { if(!ok) throw new AssertionError(); }
    public static void main(String[] args) throws Exception {
        Field fld=Unsafe.class.getDeclaredField("theUnsafe");fld.setAccessible(true);
        Unsafe memory=(Unsafe)fld.get(null);
        CardCrawlGame.languagePack=(Text)memory.allocateInstance(Text.class);
        AcidSlime_M struck=(AcidSlime_M)memory.allocateInstance(AcidSlime_M.class);
        AcidSlime_L parent=(AcidSlime_L)memory.allocateInstance(AcidSlime_L.class);
        AcidSlime_M live=(AcidSlime_M)memory.allocateInstance(AcidSlime_M.class);
        parent.currentHealth=0;parent.isDying=true;parent.isDead=true;
        struck.maxHealth=live.maxHealth=19;struck.currentHealth=0;struck.isDying=true;
        live.currentHealth=1;
        MonsterGroup group=new MonsterGroup(new AbstractMonster[]{struck,parent,live});
        Random rng=new Random(4466766772620698198L);
        check(!group.areMonstersBasicallyDead());
        for(int i=0;i<64;i++)check(group.getRandomMonster(null,true,rng)==live);
        System.out.println("SURVIVOR\t2\t64");
        struck.isDying=false;struck.currentHealth=11;
        boolean zero=false,two=false;
        for(int i=0;i<64;i++) {
            int j=group.monsters.indexOf(group.getRandomMonster(null,true,rng));
            check(j==0||j==2);zero|=j==0;two|=j==2;
        }
        check(zero&&two);System.out.println("BOTH\t0\t2");
        struck.isDying=true;struck.currentHealth=0;live.isDying=true;live.currentHealth=0;
        check(group.areMonstersBasicallyDead() && group.getRandomMonster(null,true,rng)==null);
        System.out.println("LAST\tNO_TARGET");
    }
}
