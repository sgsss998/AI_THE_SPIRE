import com.badlogic.gdx.Gdx;
import com.badlogic.gdx.Graphics;
import com.megacrit.cardcrawl.actions.common.BetterDiscardPileToHandAction;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.cards.CardGroup;
import com.megacrit.cardcrawl.cards.green.Strike_Green;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.screens.select.GridCardSelectScreen;
import java.lang.reflect.Field;
import java.lang.reflect.Proxy;
import java.util.ArrayList;
import sun.misc.Unsafe;

/** Run the game's actual selection effect without rendering its grid or card animation. */
public class RetailMemories {
    static class Card extends Strike_Green {
        public void applyPowers() {}
        public void lighten(boolean now) {}
        public void unhover() {}
        public void untip() {}
    }
    static class Hand extends CardGroup {
        Hand() { super(CardGroupType.HAND); }
        public void refreshHandLayout() {}
    }
    static class Grid extends GridCardSelectScreen {
        int pick;
        boolean flag;
        public void open(CardGroup group, int n, String prompt, boolean optional) {
            targetGroup=group;
            pick=n;
            flag=optional;
        }
    }
    public static void main(String[] args) throws Exception {
        Field memory=Unsafe.class.getDeclaredField("theUnsafe");
        memory.setAccessible(true);
        RetailBox.memory=(Unsafe)memory.get(null);
        RetailBox.set(BetterDiscardPileToHandAction.class,"TEXT",new String[]{"select","cards","now"});
        Gdx.graphics=(Graphics)Proxy.newProxyInstance(Graphics.class.getClassLoader(),new Class[]{Graphics.class},
            (o,m,a)-> { if(m.getName().equals("getDeltaTime")) return Float.valueOf(.02f); return null; });
        Settings.ACTION_DUR_FAST=.1f;
        int total=0;
        for(int n=2;n<=16;n++) for(int i=0;i<n;i++) {
            TheSilent p=RetailBox.shell(TheSilent.class);
            p.hand=RetailBox.shell(Hand.class); p.hand.group=new ArrayList<AbstractCard>();
            p.discardPile=new CardGroup(CardGroup.CardGroupType.DISCARD_PILE);
            AbstractDungeon.player=p;
            Grid grid=RetailBox.shell(Grid.class);
            grid.selectedCards=new ArrayList<AbstractCard>();
            AbstractDungeon.gridSelectScreen=grid;
            ArrayList<AbstractCard> physical=new ArrayList<>();
            for(int j=0;j<n;j++) {
                Card c=RetailBox.shell(Card.class);
                c.cost=c.costForTurn=(j%4)-1;
                physical.add(c);
                p.discardPile.group.add(c);
            }
            BetterDiscardPileToHandAction effect=new BetterDiscardPileToHandAction(1,0);
            effect.update();
            if(grid.targetGroup!=p.discardPile || grid.pick!=1 || grid.flag || !grid.targetGroup.group.equals(physical))
                throw new AssertionError("Original grid group or order changed");
            AbstractCard wanted=grid.targetGroup.group.get(i);
            int priorCost=wanted.costForTurn;
            grid.selectedCards.add(wanted);
            effect.update();
            physical.remove(i);
            if(!p.discardPile.group.equals(physical) || p.hand.size()!=1 || p.hand.group.get(0)!=wanted ||
                    wanted.costForTurn!=(priorCost<0 ? priorCost : 0)) throw new AssertionError("Wrong physical card or cost");
            total++;
        }
        System.out.println("MEMORIES "+total);
    }
}
