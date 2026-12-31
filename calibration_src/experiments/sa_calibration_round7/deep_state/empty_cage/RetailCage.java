import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.rooms.MonsterRoom;
import com.megacrit.cardcrawl.relics.EmptyCage;
import com.megacrit.cardcrawl.screens.select.GridCardSelectScreen;
import java.lang.reflect.Field;
import java.util.*;
import sun.misc.Unsafe;
public class RetailCage {
    static class Grid extends GridCardSelectScreen{
        public void open(CardGroup group,int count,String tip,boolean upgrade,boolean transform,boolean cancel,boolean purge){
            if(count!=2||upgrade||transform||cancel||!purge)throw new AssertionError("control flags");
            targetGroup=group;
        }
    }
    public static void main(String[] args)throws Exception{
        Field f=Unsafe.class.getDeclaredField("theUnsafe");f.setAccessible(true);RetailBox.memory=(Unsafe)f.get(null);
        f=AbstractDungeon.class.getDeclaredField("currMapNode");f.setAccessible(true);f.set(null,RetailBox.shell(MapRoomNode.class));
        AbstractDungeon.getCurrMapNode().setRoom(RetailBox.shell(MonsterRoom.class));
        AbstractDungeon.player=RetailBox.shell(TheSilent.class);AbstractDungeon.player.relics=new ArrayList<>();
        AbstractDungeon.player.masterDeck=new CardGroup(CardGroup.CardGroupType.MASTER_DECK);
        AbstractCard a=RetailBox.card("Backflip"),b=RetailBox.card("Backflip"),bottle=RetailBox.card("Cloak and Dagger");bottle.inBottleFlame=true;
        AbstractDungeon.player.masterDeck.group.addAll(Arrays.asList(a,RetailBox.card("AscendersBane"),bottle,b,RetailBox.card("Necronomicurse")));
        Grid grid=RetailBox.shell(Grid.class);AbstractDungeon.gridSelectScreen=grid;
        EmptyCage cage=RetailBox.shell(EmptyCage.class);f=com.megacrit.cardcrawl.relics.AbstractRelic.class.getDeclaredField("DESCRIPTIONS");f.setAccessible(true);f.set(cage,new String[]{"0","1"});
        cage.onEquip();
        if(!grid.targetGroup.group.equals(Arrays.asList(a,bottle,b)))throw new AssertionError("physical card order");
        System.out.println("CAGE\t3 choices including the bottled card; 2 same-name cards distinct");
    }
}
