package settledstate;

import java.util.IdentityHashMap;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.relics.AbstractRelic;
import com.megacrit.cardcrawl.vfx.AbstractGameEffect;

/** Passive before-and-after evidence for an already completed curse obtain. */
public final class CharmReceipt {
    private static final class Before {
        final AbstractPlayer player;
        final AbstractRelic relic;
        final int charges;
        final AbstractCard card;
        final Object[] deck;
        Before(AbstractPlayer p, AbstractRelic r, AbstractCard c) {
            player=p; relic=r; charges=r.counter; card=c; deck=p.masterDeck.group.toArray();
        }
    }
    private static final IdentityHashMap<Object, Before> pending = new IdentityHashMap<Object, Before>();

    public static void before(Object effect, AbstractCard card) {
        AbstractPlayer player = AbstractDungeon.player;
        if (!SettledStateExtension.enabled() || player == null || card == null ||
            card.type != AbstractCard.CardType.CURSE || player.masterDeck == null) return;
        AbstractRelic relic = player.getRelic("Omamori");
        if (relic != null && relic.counter > 0) pending.put(effect, new Before(player,relic,card));
    }

    public static boolean completed(Object effect, AbstractCard card) {
        Before b=pending.remove(effect);
        if (b == null || !((AbstractGameEffect)effect).isDone || b.card != card ||
            AbstractDungeon.player != b.player || b.player.getRelic("Omamori") != b.relic ||
            b.relic.counter != b.charges - 1 || b.player.masterDeck.group.size() != b.deck.length) return false;
        for (int i=0; i<b.deck.length; i++) {
            if (b.deck[i] != b.player.masterDeck.group.get(i) || b.deck[i] == card) return false;
        }
        System.out.println("R7_OMAMORI_OBSERVED " + card.cardID + " " + b.charges + " " + b.relic.counter + " deck=" + b.deck.length);
        return true;
    }
}
