import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.cards.curses.Parasite;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import sun.misc.Unsafe;
import java.lang.reflect.Field;
import java.util.*;
public class RetailPermanent {
    static class Recorded extends RuntimeException {}
    static class Deck extends CardGroup {
        public Deck(){super(CardGroupType.MASTER_DECK);}
        public void addToTop(AbstractCard c){super.addToTop(c);throw new Recorded();}
    }
    public static void main(String[] args)throws Exception {
        Field f=Unsafe.class.getDeclaredField("theUnsafe");f.setAccessible(true);RetailBox.memory=(Unsafe)f.get(null);
        AbstractDungeon.player=RetailBox.shell(TheSilent.class);
        Deck deck=RetailBox.shell(Deck.class);deck.group=new ArrayList<>();AbstractDungeon.player.masterDeck=deck;
        Parasite old=RetailBox.shell(Parasite.class),next=RetailBox.shell(Parasite.class);deck.group.add(old);
        try{RetailBox.shell(Soul.class).obtain(next);}catch(Recorded obtained){}
        if(deck.group.size()!=2||deck.group.get(0)!=old||deck.group.get(1)!=next)throw new AssertionError("original deck order or identity");
        System.out.println("PARASITE\told,new");
    }
}
