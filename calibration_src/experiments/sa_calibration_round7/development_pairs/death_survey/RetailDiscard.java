import java.lang.reflect.*;
import java.util.*;
import com.megacrit.cardcrawl.actions.*;
import com.megacrit.cardcrawl.actions.common.*;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.cards.green.*;
import com.megacrit.cardcrawl.cards.curses.Pain;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.monsters.*;
import com.megacrit.cardcrawl.monsters.exordium.*;
import com.megacrit.cardcrawl.potions.DistilledChaosPotion;
import com.megacrit.cardcrawl.rooms.*;
import sun.misc.Unsafe;

public class RetailDiscard {
    static List<AbstractGameAction> queue=new ArrayList<>();
    static class Actions extends GameActionManager{
        public void addToBottom(AbstractGameAction a){queue.add(a);}
        public void addToTop(AbstractGameAction a){queue.add(0,a);}
    }
    static void check(boolean b){if(!b)throw new AssertionError("Original action mismatch");}
    public static void main(String[] args)throws Exception{
        Field m=Unsafe.class.getDeclaredField("theUnsafe");m.setAccessible(true);RetailBox.memory=(Unsafe)m.get(null);
        TheSilent p=RetailBox.shell(TheSilent.class);p.isPlayer=true;p.relics=new ArrayList<>();p.powers=new ArrayList<>();
        AbstractDungeon.player=p;AbstractDungeon.actionManager=RetailBox.shell(Actions.class);
        DaggerThrow throwCard=RetailBox.shell(DaggerThrow.class);throwCard.damage=9;throwCard.damageTypeForTurn=DamageInfo.DamageType.NORMAL;
        throwCard.use(p,null);
        check(queue.size()==3&&queue.get(0) instanceof DamageAction&&queue.get(1) instanceof DrawCardAction&&queue.get(1).amount==1&&queue.get(2) instanceof DiscardAction&&queue.get(2).amount==1);
        System.out.println("DAGGER\t1\t1");
        for(int n:new int[]{3,4}){
            queue.clear();Acrobatics acro=RetailBox.shell(Acrobatics.class);acro.magicNumber=n;acro.use(p,null);
            check(queue.size()==2&&queue.get(0) instanceof DrawCardAction&&queue.get(0).amount==n&&queue.get(1) instanceof DiscardAction&&queue.get(1).amount==1);
            System.out.println("ACRO\t"+n+"\t1");
        }
        queue.clear();RetailBox.shell(Pain.class).triggerOnOtherCardPlayed(throwCard);
        check(queue.size()==1&&queue.get(0) instanceof LoseHPAction&&queue.get(0).target==p&&queue.get(0).amount==1);
        System.out.println("PAIN\t1");
        Field node=AbstractDungeon.class.getDeclaredField("currMapNode");node.setAccessible(true);node.set(null,RetailBox.shell(MapRoomNode.class));
        AbstractRoom room=RetailBox.shell(MonsterRoom.class);room.phase=AbstractRoom.RoomPhase.COMBAT;AbstractDungeon.getCurrMapNode().setRoom(room);
        SpikeSlime_M living=RetailBox.shell(SpikeSlime_M.class);living.currentHealth=30;
        AcidSlime_S dead=RetailBox.shell(AcidSlime_S.class);dead.currentHealth=0;dead.isDying=true;
        room.monsters=new MonsterGroup(new AbstractMonster[]{dead,living});
        AbstractDungeon.cardRandomRng=new com.megacrit.cardcrawl.random.Random(8741L);
        DistilledChaosPotion pot=RetailBox.shell(DistilledChaosPotion.class);check(pot.getPotency(20)==3);
        for(int n:new int[]{3,6}){
            queue.clear();Field potAmount=com.megacrit.cardcrawl.potions.AbstractPotion.class.getDeclaredField("potency");potAmount.setAccessible(true);potAmount.setInt(pot,n);pot.use(p);
            check(queue.size()==n);
            for(AbstractGameAction a:queue)check(a instanceof PlayTopCardAction&&a.target==living);
            System.out.println("CHAOS\t"+n);
        }
    }
}
