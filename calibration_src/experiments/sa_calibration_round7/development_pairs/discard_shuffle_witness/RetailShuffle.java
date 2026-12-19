import java.util.ArrayList;
import java.util.IdentityHashMap;
import java.util.List;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.cards.CardGroup;
import com.megacrit.cardcrawl.cards.green.Strike_Green;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.random.Random;

public class RetailShuffle {
    public static void main(String[] args) throws Exception {
        java.lang.reflect.Field f = sun.misc.Unsafe.class.getDeclaredField("theUnsafe");
        f.setAccessible(true);
        RetailBox.memory = (sun.misc.Unsafe)f.get(null);
        Random stream = new Random(1L);
        stream.random.setState(Long.parseUnsignedLong(args[0]), Long.parseUnsignedLong(args[1]));
        stream.counter = Integer.parseInt(args[2]);
        AbstractDungeon.shuffleRng = stream;
        CardGroup discard = RetailBox.shell(CardGroup.class);
        discard.group = new ArrayList<>();
        IdentityHashMap<AbstractCard,Integer> slots = new IdentityHashMap<>();
        for (int j = 0; j < Integer.parseInt(args[3]); j++) {
            AbstractCard card = RetailBox.shell(Strike_Green.class);
            discard.group.add(card);
            slots.put(card,j);
        }
        discard.shuffle(AbstractDungeon.shuffleRng);
        List<Integer> order = new ArrayList<>();
        for (AbstractCard card : discard.group) order.add(slots.get(card));
        System.out.println("PERM\t"+order+"\t"+Long.toUnsignedString(stream.random.getState(0))
                                   +"\t"+Long.toUnsignedString(stream.random.getState(1))+"\t"+stream.counter);
    }
}
