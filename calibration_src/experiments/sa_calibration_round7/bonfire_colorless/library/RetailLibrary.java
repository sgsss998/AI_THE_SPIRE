import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.core.*;
import com.megacrit.cardcrawl.ui.buttons.*;
import com.megacrit.cardcrawl.ui.panels.TopPanel;
import com.badlogic.gdx.graphics.Color;
import com.megacrit.cardcrawl.characters.*;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.events.city.TheLibrary;
import com.megacrit.cardcrawl.events.GenericEventDialog;
import com.megacrit.cardcrawl.helpers.*;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.random.Random;
import com.megacrit.cardcrawl.rooms.*;
import com.megacrit.cardcrawl.screens.select.GridCardSelectScreen;
import com.megacrit.cardcrawl.unlock.UnlockTracker;
import java.nio.file.*;
import java.util.*;
import java.lang.reflect.*;
import sun.misc.Unsafe;
import org.apache.logging.log4j.LogManager;

public class RetailLibrary {
    static class Dialog extends GenericEventDialog {
        public void updateBodyText(String text){}
        public void updateDialogOption(int i,String text){}
        public void clearRemainingOptions(){}
    }
    static class Panels extends TopPanel {
        public void unhoverHitboxes(){}
    }
    static class Face extends RetailShopCards.Face {
        public AbstractCard makeCopy(){return face(cardID,rarity);}
    }
    static Face face(String id,AbstractCard.CardRarity rarity){
        Face c=RetailBox.shell(Face.class);c.cardID=id;c.rarity=rarity;c.color=AbstractCard.CardColor.GREEN;
        c.type=AbstractCard.CardType.SKILL;c.isSeen=true;
        try { Field t=AbstractCard.class.getDeclaredField("tintColor"); RetailBox.memory.putObject(c,RetailBox.memory.objectFieldOffset(t),new Color()); }
        catch (Exception err){throw new RuntimeException(err);}
        return c;
    }
    static boolean hidden(Object x,Class<?> cls)throws Exception {
        Field h=cls.getDeclaredField("isHidden");h.setAccessible(true);return h.getBoolean(x);
    }
    public static void main(String[] args)throws Exception {
        Field m=Unsafe.class.getDeclaredField("theUnsafe");m.setAccessible(true);RetailBox.memory=(Unsafe)m.get(null);
        CardLibrary.cards=new HashMap<>();
        RetailBox.set(UnlockTracker.class,"logger",LogManager.getLogger("Library"));
        RetailBox.set(TheLibrary.class,"OPTIONS",new String[8]); RetailBox.set(TheLibrary.class,"DESCRIPTIONS",new String[8]);
        AbstractDungeon.commonCardPool=RetailBox.group();AbstractDungeon.uncommonCardPool=RetailBox.group();AbstractDungeon.rareCardPool=RetailBox.group();
        for(String line:Files.readAllLines(Paths.get(args[0]))){
            String[] row=line.split("\t");AbstractCard.CardRarity rarity=AbstractCard.CardRarity.valueOf(row[0].toUpperCase());
            CardGroup group=row[0].equals("common")?AbstractDungeon.commonCardPool:row[0].equals("rare")?AbstractDungeon.rareCardPool:AbstractDungeon.uncommonCardPool;
            AbstractCard face=face(row[1],rarity);
            group.group.add(face);CardLibrary.cards.put(row[1],face);
        }
        ModHelper.enabledMods=new ArrayList<>();TheSilent p=RetailBox.shell(TheSilent.class);p.relics=new ArrayList<>();AbstractDungeon.player=p;
        EventRoom room=RetailBox.shell(EventRoom.class);
        RetailShopCards.value(room,AbstractRoom.class,"baseRareCardChance",3);
        RetailShopCards.value(room,AbstractRoom.class,"baseUncommonCardChance",37);
        MapRoomNode node=RetailBox.shell(MapRoomNode.class);AbstractDungeon.currMapNode=node;
        Field rf=MapRoomNode.class.getDeclaredField("room");rf.setAccessible(true);rf.set(node,room);
        GridCardSelectScreen grid=RetailBox.shell(GridCardSelectScreen.class);AbstractDungeon.gridSelectScreen=grid;
        grid.confirmButton=RetailBox.shell(GridSelectConfirmButton.class);grid.selectedCards=new ArrayList<>();
        Field peek=GridCardSelectScreen.class.getDeclaredField("peekButton");RetailBox.memory.putObject(grid,RetailBox.memory.objectFieldOffset(peek),RetailBox.shell(PeekButton.class));
        AbstractDungeon.topPanel=RetailBox.shell(Panels.class);AbstractDungeon.overlayMenu=RetailBox.shell(OverlayMenu.class);
        AbstractDungeon.overlayMenu.cancelButton=RetailBox.shell(CancelButton.class);AbstractDungeon.overlayMenu.cancelButton.isHidden=true;
        AbstractDungeon.overlayMenu.proceedButton=RetailBox.shell(ProceedButton.class);
        room.phase=AbstractRoom.RoomPhase.EVENT;
        AbstractDungeon.previousScreen=null;
        Method read=TheLibrary.class.getDeclaredMethod("buttonEffect",int.class);read.setAccessible(true);
        for(String line:Files.readAllLines(Paths.get(args[1]))){
            String[] x=line.split("\t");Random rng=new Random(1L);rng.random.setState(Long.parseUnsignedLong(x[1]),Long.parseUnsignedLong(x[2]));
            AbstractDungeon.cardRng=rng;RetailShopCards.value(null,AbstractDungeon.class,"cardBlizzRandomizer",Integer.parseInt(x[4]));
            TheLibrary event=RetailBox.shell(TheLibrary.class);RetailBox.memory.putObject(event,RetailBox.memory.objectFieldOffset(TheLibrary.class.getField("imageEventText")),RetailBox.shell(Dialog.class));
            read.invoke(event,0);
            List<String> faces=RetailBox.ids(grid.targetGroup);
            if(!AbstractDungeon.isScreenUp || AbstractDungeon.screen!=AbstractDungeon.CurrentScreen.GRID || !hidden(grid.confirmButton,GridSelectConfirmButton.class)
                || !AbstractDungeon.overlayMenu.cancelButton.isHidden || !hidden(AbstractDungeon.overlayMenu.proceedButton,ProceedButton.class) || grid.confirmScreenUp
                || grid.forPurge||grid.forUpgrade||grid.forTransform||grid.selectedCards.size()!=0||faces.size()!=20)
                throw new IllegalStateException("Unexpected actual event menu");
            System.out.println("GRID\t"+x[0]+"\t"+String.join(",",faces)+"\t"+Long.toUnsignedString(rng.random.getState(0))+"\t"+Long.toUnsignedString(rng.random.getState(1))+"\t"+rng.counter);
        }
    }
}
