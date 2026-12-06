import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.cards.CardGroup;
import com.megacrit.cardcrawl.cards.green.Neutralize;
import java.lang.reflect.Field;
import java.nio.file.*;
import java.util.*;
import sun.misc.Unsafe;

/** Actual getUpgradableCards traverses the supplied physical grid. Suppress only title rendering for the bottled-card upgrade. */
public class RetailSmith {
    public static class BottledNeutralize extends Neutralize {
        public void initializeTitle() {}
    }
    public static void main(String[] args)throws Exception {
        Field memory=Unsafe.class.getDeclaredField("theUnsafe");memory.setAccessible(true);RetailBox.memory=(Unsafe)memory.get(null);
        for(String line:Files.readAllLines(Paths.get(args[0]))){
            String[] cols=line.split("\t");CardGroup permanent=new CardGroup(CardGroup.CardGroupType.MASTER_DECK);
            for(int i=1;i<cols.length;i++){
                String[] r=cols[i].split(",");boolean bottle=r[4].equals("1");
                AbstractCard c=bottle?RetailBox.shell(BottledNeutralize.class):(AbstractCard)RetailBox.shell(Class.forName("com.megacrit.cardcrawl."+r[1]));
                c.cardID=r[0];c.name=c.originalName=c.cardID;c.type=AbstractCard.CardType.valueOf(r[2]);
                c.upgraded=r[3].equals("1");c.timesUpgraded=c.upgraded?1:0;c.inBottleFlame=bottle;
                c.uuid=new UUID(0,i);permanent.group.add(c);
            }
            CardGroup offered=permanent.getUpgradableCards();List<String> positions=new ArrayList<>();
            for(AbstractCard c:offered.group){
                int slot=permanent.group.indexOf(c);if(slot<0)throw new AssertionError();
                positions.add(""+slot);
                if(c.inBottleFlame){
                    c.baseDamage=3;c.baseMagicNumber=1;c.upgrade();
                    if(c.timesUpgraded!=1 || !c.upgraded || c.baseDamage!=4 || c.baseMagicNumber!=2 ||
                       c!=permanent.group.get(slot) || !c.inBottleFlame)throw new AssertionError();
                    System.out.println("BOTTLED\t"+cols[0]+"\t"+slot+"\t"+c.cardID+"\t"+c.baseDamage+"\t"+c.baseMagicNumber);
                }
            }
            System.out.println("SMITH\t"+cols[0]+"\t"+String.join(",",positions));
        }
    }
}
