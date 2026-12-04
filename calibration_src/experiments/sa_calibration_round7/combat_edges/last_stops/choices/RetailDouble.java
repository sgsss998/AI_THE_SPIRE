import com.badlogic.gdx.Gdx;
import com.badlogic.gdx.Graphics;
import com.megacrit.cardcrawl.actions.common.BetterDiscardPileToHandAction;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.cards.CardGroup;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import java.lang.reflect.Field;
import java.lang.reflect.Proxy;
import java.util.ArrayList;
import sun.misc.Unsafe;

/** Supply the two physical grid clicks, then let the retail action resolve both cards. */
public class RetailDouble extends RetailMemories {
    public static void main(String[] args) throws Exception {
        Field access=Unsafe.class.getDeclaredField("theUnsafe"); access.setAccessible(true);
        RetailBox.memory=(Unsafe)access.get(null);
        RetailBox.set(BetterDiscardPileToHandAction.class,"TEXT",new String[]{"choose","cards","now"});
        Gdx.graphics=(Graphics)Proxy.newProxyInstance(Graphics.class.getClassLoader(),new Class[]{Graphics.class},
            (o,m,a)->m.getName().equals("getDeltaTime")?Float.valueOf(.02f):null);
        Settings.ACTION_DUR_FAST=.1f;
        int cases=0;
        for(int n=3;n<=10;n++) for(int first=0;first<n;first++) for(int second=0;second<n;second++){
            if(first==second) continue;
            TheSilent p=RetailBox.shell(TheSilent.class);
            p.hand=RetailBox.shell(Hand.class);p.hand.group=new ArrayList<AbstractCard>();
            p.discardPile=new CardGroup(CardGroup.CardGroupType.DISCARD_PILE);AbstractDungeon.player=p;
            Grid g=RetailBox.shell(Grid.class);g.selectedCards=new ArrayList<AbstractCard>();AbstractDungeon.gridSelectScreen=g;
            ArrayList<AbstractCard> deck=new ArrayList<AbstractCard>();
            for(int j=0;j<n;j++){Card c=RetailBox.shell(Card.class);c.cost=c.costForTurn=(j%4)-1;deck.add(c);p.discardPile.group.add(c);}
            BetterDiscardPileToHandAction effect=new BetterDiscardPileToHandAction(2,0);
            effect.update();
            if(g.targetGroup!=p.discardPile || g.pick!=2 || g.flag || !g.targetGroup.group.equals(deck))
                throw new AssertionError("Original grid order or required count changed");
            AbstractCard a=deck.get(first),b=deck.get(second);
            int ac=a.costForTurn,bc=b.costForTurn;
            g.selectedCards.add(a);g.selectedCards.add(b);effect.update();
            deck.remove(a);deck.remove(b);
            if(!p.discardPile.group.equals(deck) || p.hand.size()!=2 || p.hand.group.get(0)!=a || p.hand.group.get(1)!=b
                || a.costForTurn!=Math.min(ac,0) || b.costForTurn!=Math.min(bc,0))throw new AssertionError("Wrong physical pair, order or cost");
            cases++;
        }
        System.out.println("DOUBLE "+cases);
    }
}
