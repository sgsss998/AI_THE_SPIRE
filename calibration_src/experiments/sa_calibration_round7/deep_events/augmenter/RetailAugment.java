import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.events.city.DrugDealer;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.random.Random;
import com.megacrit.cardcrawl.screens.select.GridCardSelectScreen;
import com.megacrit.cardcrawl.unlock.UnlockTracker;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;
import org.apache.logging.log4j.LogManager;
import sun.misc.Unsafe;

/** Original transform-selection menu, exact original card object, and the game's per-floor draws. */
public final class RetailAugment {
    static class Menu extends GridCardSelectScreen {
        public void open(CardGroup group,int n,String text,boolean upgrade,boolean transform,boolean cancel,boolean purge) {
            if(n!=2 || upgrade || transform || cancel || purge)throw new AssertionError("unexpected original controls");
            targetGroup=group;
        }
    }
    static String words(Random r){return Long.toUnsignedString(r.random.getState(0))+","+Long.toUnsignedString(r.random.getState(1))+","+r.counter;}
    public static void main(String[] args)throws Exception {
        Field memory=Unsafe.class.getDeclaredField("theUnsafe");memory.setAccessible(true);RetailBox.memory=(Unsafe)memory.get(null);
        RetailBox.set(DrugDealer.class,"OPTIONS",new String[8]);
        RetailBox.set(UnlockTracker.class,"logger",LogManager.getLogger("Augmenter"));
        AbstractDungeon.commonCardPool=RetailBox.group();AbstractDungeon.srcUncommonCardPool=RetailBox.group();
        AbstractDungeon.srcRareCardPool=RetailBox.group();AbstractDungeon.srcColorlessCardPool=RetailBox.group();
        CardLibrary.cards=new LinkedHashMap<>(); LinkedHashMap<String,AbstractCard> curses=new LinkedHashMap<>();
        RetailBox.set(CardLibrary.class,"curses",curses);
        for(String line:Files.readAllLines(Paths.get(args[0]))){
            String[] p=line.split("\t");AbstractCard c=RetailBox.card(p[1]);CardLibrary.cards.put(p[1],c);
            if(p[0].equals("curse"))curses.put(p[1],c);
            else (p[0].equals("common")?AbstractDungeon.commonCardPool:p[0].equals("uncommon")?AbstractDungeon.srcUncommonCardPool:
                  p[0].equals("rare")?AbstractDungeon.srcRareCardPool:AbstractDungeon.srcColorlessCardPool).group.add(c);
        }
        Method transform=DrugDealer.class.getDeclaredMethod("transform");transform.setAccessible(true);
        for(String line:Files.readAllLines(Paths.get(args[1]))){
            String[] p=line.split("\t");TheSilent player=RetailBox.shell(TheSilent.class);AbstractDungeon.player=player;
            player.masterDeck=RetailBox.group();player.relics=new ArrayList<>();
            List<AbstractCard> original=new ArrayList<>();
            for(String name:p[4].split(",")){
                String[] tags=name.split("~"); AbstractCard c=RetailBox.card(tags[0]);
                c.color=AbstractCard.CardColor.valueOf(tags[1]);c.inBottleLightning=tags.length>2;
                original.add(c);player.masterDeck.group.add(c);
            }
            Menu menu=RetailBox.shell(Menu.class);AbstractDungeon.gridSelectScreen=menu;AbstractDungeon.isScreenUp=false;
            transform.invoke(RetailBox.shell(DrugDealer.class));
            List<String> positions=new ArrayList<>();for(AbstractCard c:menu.targetGroup.group)positions.add(""+original.indexOf(c));
            System.out.println("MENU\t"+p[0]+"\t"+String.join(",",positions));
            for(AbstractCard a:menu.targetGroup.group)for(AbstractCard b:menu.targetGroup.group){
                if(a==b)continue;Random rng=new Random(1L);
                rng.random.setState(Long.parseUnsignedLong(p[1]),Long.parseUnsignedLong(p[2]));rng.counter=Integer.parseInt(p[3]);
                player.masterDeck.group.clear();player.masterDeck.group.addAll(original);
                List<String> out=new ArrayList<>();
                for(AbstractCard chosen:Arrays.asList(a,b)){
                    player.masterDeck.removeCard(chosen);
                    AbstractDungeon.transformCard(chosen,false,rng);
                    out.add(AbstractDungeon.getTransformedCard().cardID);out.add(words(rng));
                }
                List<String> remain=new ArrayList<>();
                for(AbstractCard survivor:player.masterDeck.group)remain.add(""+original.indexOf(survivor));
                System.out.println("PAIR\t"+p[0]+"\t"+original.indexOf(a)+"\t"+original.indexOf(b)+"\t"+String.join("\t",out)+"\t"+String.join(",",remain));
            }
        }
    }
}
