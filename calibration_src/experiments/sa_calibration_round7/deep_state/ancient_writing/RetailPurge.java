import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import java.lang.reflect.Field;
import java.util.*;
import sun.misc.Unsafe;
public class RetailPurge {
    public static void main(String[] args)throws Exception {
        Field field=Unsafe.class.getDeclaredField("theUnsafe");field.setAccessible(true);RetailBox.memory=(Unsafe)field.get(null);
        AbstractDungeon.player=RetailBox.shell(TheSilent.class);
        AbstractDungeon.player.relics=new ArrayList<>();
        for(int selected=0;selected<3;selected++){
            CardGroup deck=new CardGroup(CardGroup.CardGroupType.MASTER_DECK);
            AbstractDungeon.player.masterDeck=deck;
            AbstractCard first=RetailBox.card("Backflip"),middle=RetailBox.card("Neutralize"),last=RetailBox.card("Backflip");
            AbstractCard bottle=RetailBox.card("Strike_G");bottle.inBottleFlame=true;
            deck.group.addAll(Arrays.asList(RetailBox.card("AscendersBane"),first,bottle,middle,RetailBox.card("Necronomicurse"),last,RetailBox.card("CurseOfTheBell")));
            CardGroup menu=CardGroup.getGroupWithoutBottledCards(deck.getPurgeableCards());
            if(!menu.group.equals(Arrays.asList(first,middle,last)))throw new AssertionError("wrong objects or wrong order");
            ArrayList<AbstractCard> reference=new ArrayList<>(deck.group);
            AbstractCard exact=menu.group.get(selected);reference.remove(exact);
            deck.removeCard(exact);
            if(!reference.equals(deck.group))throw new AssertionError("wrong occurrence removed");
        }
        System.out.println("ANCIENT\t3 exact targets including two copies");
    }
}
