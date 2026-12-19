import com.megacrit.cardcrawl.actions.common.ExhaustAction;
import com.megacrit.cardcrawl.cards.CardGroup;
import com.megacrit.cardcrawl.cards.green.Neutralize;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.screens.select.HandCardSelectScreen;
import java.lang.reflect.Field;
import sun.misc.Unsafe;

public class RetailEmpty {
    static final class Opened extends RuntimeException {}
    static final class Screen extends HandCardSelectScreen {
        int amount;boolean any,zero;
        public void open(String text,int n,boolean many,boolean none){
            amount=n;any=many;zero=none;throw new Opened();
        }
    }
    public static void main(String[] args)throws Exception{
        Field f=Unsafe.class.getDeclaredField("theUnsafe");f.setAccessible(true);RetailBox.memory=(Unsafe)f.get(null);
        RetailBox.set(ExhaustAction.class,"TEXT",new String[]{"purity"});Settings.ACTION_DUR_FAST=.1f;
        AbstractDungeon.player=RetailBox.shell(TheSilent.class);Screen s=RetailBox.shell(Screen.class);AbstractDungeon.handCardSelectScreen=s;
        for(int n:new int[]{3,5}) for(int size:new int[]{0,1,4}){
            AbstractDungeon.player.hand=new CardGroup(CardGroup.CardGroupType.HAND);
            for(int i=0;i<size;i++)AbstractDungeon.player.hand.group.add(RetailBox.shell(Neutralize.class));
            ExhaustAction a=new ExhaustAction(n,false,true,true);boolean opened=false;
            try{a.update();}catch(Opened wanted){opened=true;}
            if(size==0?(!a.isDone || opened):(a.isDone || !opened || !s.any || !s.zero || s.amount!=n))throw new AssertionError();
            System.out.println("PURITY\t"+n+"\t"+size+"\t"+a.isDone+"\t"+opened+"\t"+(opened&&s.zero)+"\t"+(opened&&s.any));
        }
    }
}
