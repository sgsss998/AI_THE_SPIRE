import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.cards.CardGroup;
import com.megacrit.cardcrawl.characters.SacrificePlayer;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.events.GenericEventDialog;
import com.megacrit.cardcrawl.events.shrines.Bonfire;
import com.megacrit.cardcrawl.screens.select.GridCardSelectScreen;
import com.megacrit.cardcrawl.ui.buttons.GridSelectConfirmButton;
import java.lang.reflect.*;
import java.util.*;
import java.nio.file.*;
import sun.misc.Unsafe;

/** Exercise the actual event/grid/card rules without booting the desktop game's renderer. */
public class RetailOffers {
    static class Dialog extends GenericEventDialog {
        public void updateBodyText(String text) {}
        public void updateDialogOption(int slot,String text) {}
    }
    static class GridOutput extends GridCardSelectScreen {
        boolean mayCancel;
        public void open(CardGroup group,int n,String message,boolean upgrade,boolean transform,boolean cancel,boolean purge) {
            if (n!=1 || upgrade || transform || cancel || !purge) throw new AssertionError("Unexpected operation");
            targetGroup=group; mayCancel=cancel; forPurge=purge;
        }
    }
    static void field(Object o,Field f,Object v) throws Exception {
        RetailBox.memory.putObject(o,RetailBox.memory.objectFieldOffset(f),v);
    }
    static void check(boolean v){if(!v)throw new AssertionError();}
    public static void main(String[] args)throws Exception {
        Field mem=Unsafe.class.getDeclaredField("theUnsafe"); mem.setAccessible(true);RetailBox.memory=(Unsafe)mem.get(null);
        RetailBox.set(Bonfire.class,"OPTIONS",new String[6]); RetailBox.set(Bonfire.class,"DESCRIPTIONS",new String[24]);
        Method choice=Bonfire.class.getDeclaredMethod("buttonEffect",int.class);choice.setAccessible(true);
        Method reward=Bonfire.class.getDeclaredMethod("setReward",AbstractCard.CardRarity.class);reward.setAccessible(true);
        Field state=Bonfire.class.getDeclaredField("screen");
        Map<String,String[]> catalogue=new LinkedHashMap<>();
        for (String line:Files.readAllLines(Paths.get(args[0]))) {
            String[] row=line.split("\t");catalogue.put(row[0],row);
        }
        for (String line:Files.readAllLines(Paths.get(args[1]))) {
            String[] test=line.split("\t"), names=test[2].split(",");
            int slot=Integer.parseInt(test[1]); boolean bottled=Boolean.parseBoolean(test[3]);
            SacrificePlayer p=RetailBox.shell(SacrificePlayer.class);AbstractDungeon.player=p;
            p.masterDeck=new CardGroup(CardGroup.CardGroupType.MASTER_DECK); p.relics=new ArrayList<>();p.maxHealth=66;p.currentHealth=9;
            List<AbstractCard> original=new ArrayList<>();
            for(int i=0;i<names.length;i++){
                String id=names[i];String[] data=catalogue.get(id);
                AbstractCard c=(AbstractCard)RetailBox.shell(Class.forName("com.megacrit.cardcrawl."+data[2]));
                c.cardID=id;c.rarity=AbstractCard.CardRarity.valueOf(data[1].toUpperCase(Locale.ROOT));
                if (bottled && i==names.length-1)c.inBottleLightning=true;
                p.masterDeck.group.add(c);original.add(c);
            }
            GridOutput grid=RetailBox.shell(GridOutput.class); AbstractDungeon.gridSelectScreen=grid;
            grid.confirmButton=RetailBox.shell(GridSelectConfirmButton.class);
            Bonfire fire=RetailBox.shell(Bonfire.class);
            field(fire,Bonfire.class.getField("imageEventText"),RetailBox.shell(Dialog.class));
            field(fire,state,Enum.valueOf((Class)state.getType(),"CHOOSE"));
            choice.invoke(fire,0);
            List<String> offered=new ArrayList<>();
            for(AbstractCard c:grid.targetGroup.group)offered.add(""+original.indexOf(c));
            check(!grid.mayCancel && grid.forPurge && p.masterDeck.group.equals(original));
            AbstractCard chosen=original.get(slot);check(grid.targetGroup.group.contains(chosen));
            grid.confirmScreenUp=true;
            grid.cancelUpgrade();
            check(!grid.confirmScreenUp && p.masterDeck.group.equals(original) && p.currentHealth==9 && p.maxHealth==66);
            reward.invoke(fire,chosen.rarity);
            p.masterDeck.removeCard(chosen);
            List<AbstractCard> expected=new ArrayList<>(original);expected.remove(slot);
            check(expected.equals(p.masterDeck.group));
            System.out.println("OFFER\t"+test[0]+"\t"+String.join(",",offered)+"\t"+slot+"\t"+chosen.cardID+"\t"+chosen.rarity+
                "\t"+p.currentHealth+"\t"+p.maxHealth+"\t"+p.healing+"\t"+p.added);
        }
    }
}
