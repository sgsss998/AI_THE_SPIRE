import java.lang.reflect.*;
import java.util.*;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import com.megacrit.cardcrawl.monsters.ending.*;
import com.megacrit.cardcrawl.powers.*;
import com.megacrit.cardcrawl.stances.NeutralStance;
import sun.misc.Unsafe;

/** Real Spire elites, their back-attack check, and actual damage preview including Intangible. */
public final class RetailFacing {
    public static void main(String[] args) throws Exception {
        Field m=Unsafe.class.getDeclaredField("theUnsafe");m.setAccessible(true);RetailBox.memory=(Unsafe)m.get(null);
        TheSilent player=RetailBox.shell(TheSilent.class);
        player.drawX=0;player.powers=new ArrayList<>();player.stance=RetailBox.shell(NeutralStance.class);
        AbstractDungeon.player=player;
        SurroundedPower surrounded=RetailBox.shell(SurroundedPower.class);surrounded.ID="Surrounded";player.powers.add(surrounded);
        IntangiblePlayerPower intangible=RetailBox.shell(IntangiblePlayerPower.class);intangible.ID="IntangiblePlayer";
        AbstractMonster[] enemies={RetailBox.shell(SpireShield.class),RetailBox.shell(SpireSpear.class)};
        enemies[0].drawX=-500;enemies[1].drawX=500;
        for(AbstractMonster enemy:enemies)enemy.powers=new ArrayList<>();
        Method back=AbstractMonster.class.getDeclaredMethod("applyBackAttack");back.setAccessible(true);
        Method damage=AbstractMonster.class.getDeclaredMethod("calculateDamage",int.class);damage.setAccessible(true);
        Field total=AbstractMonster.class.getDeclaredField("intentDmg");total.setAccessible(true);
        for(int face=0;face<2;face++) {
            player.flipHorizontal=face==0;
            for(int cap=0;cap<2;cap++){
                if(cap==1)player.powers.add(intangible);
                for(int i=0;i<2;i++){
                    boolean atBack=(Boolean)back.invoke(enemies[i]);
                    if(atBack!=(face!=i))throw new AssertionError("Wrong original rear target");
                    for(int base:new int[]{6,10,14,38}){
                        damage.invoke(enemies[i],base);
                        System.out.println("DMG\t"+face+"\t"+i+"\t"+cap+"\t"+base+"\t"+total.getInt(enemies[i]));
                    }
                }
                if(cap==1)player.powers.remove(intangible);
            }
        }
    }
}
