import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.relics.*;
import java.lang.reflect.Field;
import sun.misc.Unsafe;

public class RetailEggShelf {
    static class Face extends RetailBox.Face {
        public void upgrade(){if(!upgraded){upgraded=true;timesUpgraded++;}}
    }
    public static void main(String[] args)throws Exception{
        Field f=Unsafe.class.getDeclaredField("theUnsafe");f.setAccessible(true);RetailBox.memory=(Unsafe)f.get(null);
        AbstractRelic[] eggs={RetailBox.shell(MoltenEgg2.class),RetailBox.shell(ToxicEgg2.class),RetailBox.shell(FrozenEgg2.class)};
        AbstractCard.CardType[] types={AbstractCard.CardType.ATTACK,AbstractCard.CardType.SKILL,AbstractCard.CardType.POWER};
        for(int relic=0;relic<3;relic++)for(int type=0;type<3;type++)for(int initial=0;initial<2;initial++){
            Face card=RetailBox.shell(Face.class);card.type=types[type];card.upgraded=initial==1;card.timesUpgraded=initial;
            eggs[relic].onPreviewObtainCard(card);
            int expected=type==relic?1:initial;
            if(card.timesUpgraded!=expected)throw new AssertionError();
            eggs[relic].onObtainCard(card);
            if(card.timesUpgraded!=expected)throw new AssertionError();
            System.out.println("CHECK\t"+eggs[relic].getClass().getSimpleName()+"\t"+types[type]+"\t"+initial+"\t"+expected);
        }
    }
}
