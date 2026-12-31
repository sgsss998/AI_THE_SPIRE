import com.megacrit.cardcrawl.actions.*;
import com.megacrit.cardcrawl.actions.common.*;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.cards.colorless.Discovery;
import com.megacrit.cardcrawl.cards.green.AThousandCuts;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.powers.StasisPower;
import com.megacrit.cardcrawl.unlock.UnlockTracker;
import org.apache.logging.log4j.LogManager;
import sun.misc.Unsafe;
import java.lang.reflect.*;
import java.util.*;

public class RetailStasis {
    static AbstractGameAction last;
    public static class Queue extends GameActionManager {
        @Override public void addToBottom(AbstractGameAction a){last=a;}
    }
    public static void main(String[] args)throws Exception{
        Field f=Unsafe.class.getDeclaredField("theUnsafe");f.setAccessible(true);RetailBox.memory=(Unsafe)f.get(null);
        AbstractDungeon.actionManager=RetailBox.shell(Queue.class);
        AbstractDungeon.player=RetailBox.shell(TheSilent.class);
        AbstractDungeon.player.powers=new ArrayList<>();AbstractDungeon.player.relics=new ArrayList<>();
        AbstractDungeon.player.hand=RetailBox.shell(CardGroup.class);AbstractDungeon.player.hand.group=new ArrayList<>();
        RetailBox.set(CardLibrary.class,"cards",new HashMap<>());
        RetailBox.set(UnlockTracker.class,"logger",LogManager.getLogger(RetailStasis.class));
        Discovery discover=RetailBox.shell(Discovery.class);discover.cardID="Discovery";
        AThousandCuts cuts=RetailBox.shell(AThousandCuts.class);cuts.cardID="A Thousand Cuts";
        Field captive=StasisPower.class.getDeclaredField("card");captive.setAccessible(true);
        for(int handSize:new int[]{0,10}){
            AbstractDungeon.player.hand.group.clear();
            for(int i=0;i<handSize;i++)AbstractDungeon.player.hand.group.add(discover);
            for(AbstractCard card:new AbstractCard[]{discover,cuts}){
                StasisPower power=RetailBox.shell(StasisPower.class);captive.set(power,card);last=null;
                power.onDeath();
                Class cls=handSize==10?MakeTempCardInDiscardAction.class:MakeTempCardInHandAction.class;
                if(!cls.isInstance(last))throw new AssertionError("Destination");
                Field selected=cls.getDeclaredField("c");selected.setAccessible(true);
                Field same=cls.getDeclaredField("sameUUID");same.setAccessible(true);
                if(selected.get(last)!=card || !same.getBoolean(last))throw new AssertionError("Entity");
                System.out.println("RETURN\t"+handSize+"\t"+card.cardID+"\t"+cls.getSimpleName());
            }
        }
    }
}
