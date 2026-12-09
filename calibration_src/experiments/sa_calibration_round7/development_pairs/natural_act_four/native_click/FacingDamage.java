import com.megacrit.cardcrawl.actions.GameActionManager;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.cards.tempCards.Shiv;
import com.megacrit.cardcrawl.characters.*;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.monsters.*;
import com.megacrit.cardcrawl.monsters.ending.*;
import com.megacrit.cardcrawl.powers.*;
import com.megacrit.cardcrawl.stances.NeutralStance;
import java.lang.reflect.*;
import java.util.*;
import sun.misc.Unsafe;

public final class FacingDamage {
    static Field field(Class<?> type, String name) throws Exception {
        Field f=type.getDeclaredField(name); f.setAccessible(true);return f;
    }
    static int damage(AbstractMonster monster,int base) throws Exception {
        Method calc=AbstractMonster.class.getDeclaredMethod("calculateDamage", int.class);calc.setAccessible(true);calc.invoke(monster,base);
        return field(AbstractMonster.class,"intentDmg").getInt(monster);
    }
    public static void main(String[] args) throws Exception {
        RetailBox.memory=(Unsafe)field(Unsafe.class,"theUnsafe").get(null);
        TheSilent hero=RetailBox.shell(TheSilent.class);AbstractDungeon.player=hero;hero.drawX=100;
        hero.powers=new ArrayList<>();hero.stance=RetailBox.shell(NeutralStance.class);
        SurroundedPower surrounded=RetailBox.shell(SurroundedPower.class);surrounded.ID="Surrounded";surrounded.owner=hero;hero.powers.add(surrounded);
        AbstractMonster[] foes={RetailBox.shell(SpireShield.class),RetailBox.shell(SpireSpear.class)};
        foes[0].drawX=20;foes[1].drawX=180;
        for(AbstractMonster foe:foes)foe.powers=new ArrayList<>();
        Shiv card=RetailBox.shell(Shiv.class);card.target=AbstractCard.CardTarget.ENEMY;
        GameActionManager manager=RetailBox.shell(GameActionManager.class);AbstractDungeon.actionManager=manager;manager.cardQueue=new ArrayList<>();
        Method play=AbstractPlayer.class.getDeclaredMethod("playCard");play.setAccessible(true);
        Method back=AbstractMonster.class.getDeclaredMethod("applyBackAttack");back.setAccessible(true);
        for(boolean ghost:new boolean[]{false,true}) {
            if(ghost){IntangiblePlayerPower intangible=RetailBox.shell(IntangiblePlayerPower.class);intangible.ID="IntangiblePlayer";intangible.amount=2;intangible.owner=hero;hero.powers.add(intangible);}
            for(int target:new int[]{0,1}){
                manager.cardQueue.clear();field(AbstractPlayer.class,"hoveredCard").set(hero,card);field(AbstractPlayer.class,"hoveredMonster").set(hero,foes[target]);
                play.invoke(hero);CardQueueItem item=manager.cardQueue.get(0);
                if(item.card!=card || item.monster!=foes[target])throw new AssertionError("Wrong physical selection");
                System.out.println("FACING\t"+ghost+"\t"+target+"\t"+hero.flipHorizontal+"\t"+back.invoke(foes[0])+"\t"+back.invoke(foes[1])+"\t"+damage(foes[0],10)+"\t"+damage(foes[1],10));
            }
        }
    }
}
