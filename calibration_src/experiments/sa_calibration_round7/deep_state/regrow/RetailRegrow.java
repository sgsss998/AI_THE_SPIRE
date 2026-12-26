import com.megacrit.cardcrawl.actions.*;
import com.megacrit.cardcrawl.actions.common.HealAction;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.monsters.beyond.Darkling;
import sun.misc.Unsafe;
import java.lang.reflect.Field;
public class RetailRegrow {
    static class Captured extends RuntimeException {}
    static Darkling subject;
    public static class Queue extends GameActionManager {
        public void addToBottom(AbstractGameAction a) {
            if (a instanceof HealAction) {
                if(a.target!=subject || a.amount!=subject.maxHealth/2)throw new AssertionError("Original heal amount or target");
                throw new Captured();
            }
        }
    }
    public static void main(String[] args)throws Exception {
        Field f=Unsafe.class.getDeclaredField("theUnsafe");f.setAccessible(true);RetailBox.memory=(Unsafe)f.get(null);
        AbstractDungeon.actionManager=RetailBox.shell(Queue.class);
        for(int hp:new int[]{52,55,56}){
            subject=RetailBox.shell(Darkling.class);subject.maxHealth=hp;subject.currentHealth=0;
            if(subject.isDeadOrEscaped())throw new AssertionError("Alive targeting");
            subject.halfDead=true;if(!subject.isDeadOrEscaped())throw new AssertionError("Reviving target");
            subject.nextMove=5;
            try{subject.takeTurn();throw new AssertionError("Expected original regrowth action");}catch(Captured ok){}
            System.out.println("REGROW\t"+hp+"\t"+(hp/2));
        }
    }
}
