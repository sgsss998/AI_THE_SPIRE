import com.megacrit.cardcrawl.actions.unique.SummonGremlinAction;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.monsters.*;
import com.megacrit.cardcrawl.monsters.city.GremlinLeader;
import com.megacrit.cardcrawl.monsters.exordium.*;
import com.megacrit.cardcrawl.rooms.*;
import java.util.*;
import java.lang.reflect.*;
import sun.misc.Unsafe;
public class RetailSummons {
    static Method identify,position;static Field monster;static SummonGremlinAction action;
    static AbstractMonster[] officialSlots;static MonsterGroup group;
    static void insert(AbstractMonster fresh,int expectedSlot)throws Exception{
        int slot=(Integer)identify.invoke(action,(Object)officialSlots);
        if(slot!=expectedSlot)throw new AssertionError("summon slot "+slot);
        officialSlots[slot]=fresh;monster.set(action,fresh);
        group.addMonster((Integer)position.invoke(action),fresh);
    }
    public static void main(String[] args)throws Exception{
        Field f=Unsafe.class.getDeclaredField("theUnsafe");f.setAccessible(true);RetailBox.memory=(Unsafe)f.get(null);
        f=AbstractDungeon.class.getDeclaredField("currMapNode");f.setAccessible(true);f.set(null,RetailBox.shell(MapRoomNode.class));
        AbstractRoom room=RetailBox.shell(MonsterRoom.class);AbstractDungeon.getCurrMapNode().setRoom(room);
        identify=SummonGremlinAction.class.getDeclaredMethod("identifySlot",AbstractMonster[].class);identify.setAccessible(true);
        position=SummonGremlinAction.class.getDeclaredMethod("getSmartPosition");position.setAccessible(true);
        monster=SummonGremlinAction.class.getDeclaredField("m");monster.setAccessible(true);action=RetailBox.shell(SummonGremlinAction.class);
        AbstractMonster fatOld=RetailBox.shell(GremlinFat.class),wizard=RetailBox.shell(GremlinWizard.class),leader=RetailBox.shell(GremlinLeader.class);
        AbstractMonster fatNew=RetailBox.shell(GremlinFat.class),warrior=RetailBox.shell(GremlinWarrior.class);
        // Original slot offsets and the Wizard's constructor x shift; the shared screen translation cancels.
        fatOld.drawX=-366;wizard.drawX=-170-35;leader.drawX=35;fatNew.drawX=-366;warrior.drawX=-170;
        fatOld.isDying=true;wizard.isDying=true;
        officialSlots=new AbstractMonster[]{fatOld,wizard,null};group=new MonsterGroup(new AbstractMonster[]{fatOld,wizard,leader});room.monsters=group;
        insert(fatNew,0);insert(warrior,1);
        if(!group.monsters.equals(Arrays.asList(fatNew,fatOld,wizard,warrior,leader)))throw new AssertionError("retained list");
        System.out.println("ORDER\tnewFat,oldFat,oldWizard,newWarrior,leader\t0,3,4");
    }
}
