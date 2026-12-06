import com.megacrit.cardcrawl.actions.*;
import com.megacrit.cardcrawl.actions.common.*;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.cards.green.Strike_Green;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.monsters.*;
import com.megacrit.cardcrawl.monsters.city.*;
import com.megacrit.cardcrawl.rooms.*;
import sun.misc.Unsafe;
import java.lang.reflect.*;
import java.util.*;
public class RetailCollector {
    public static class Head extends TorchHead {
        public Head(){super(0,0); }
        @Override public void applyPowers(){}
        @Override public void init(){} // Actor move generation is outside this test.
    }
    static class Added extends RuntimeException {}
    public static class Group extends MonsterGroup {
        public Group(AbstractMonster boss){super(boss);}
        @Override public void addMonster(int i, AbstractMonster m){super.addMonster(i,m);throw new Added();}
    }
    static AbstractGameAction last;
    public static class Queue extends GameActionManager {
        @Override public void addToBottom(AbstractGameAction action){last=action;}
    }
    static void place(AbstractMonster orb){
        try {new SpawnMonsterAction(orb,true).update();}
        catch(Added inserted){return;}
        throw new AssertionError("Original spawn never inserted the Torch Head");
    }
    public static void main(String[] args)throws Exception{
        Field f=Unsafe.class.getDeclaredField("theUnsafe");f.setAccessible(true);RetailBox.memory=(Unsafe)f.get(null);
        f=AbstractDungeon.class.getDeclaredField("currMapNode");f.setAccessible(true);f.set(null,RetailBox.shell(MapRoomNode.class));
        AbstractRoom room=RetailBox.shell(MonsterRoom.class);AbstractDungeon.getCurrMapNode().setRoom(room);
        AbstractDungeon.player=RetailBox.shell(TheSilent.class);AbstractDungeon.player.relics=new ArrayList<>();AbstractDungeon.player.powers=new ArrayList<>();
        AbstractDungeon.actionManager=RetailBox.shell(Queue.class);
        TheCollector boss=RetailBox.shell(TheCollector.class);boss.drawX=60;
        Head near=RetailBox.shell(Head.class),far=RetailBox.shell(Head.class);near.drawX=-100;far.drawX=-285;near.powers=new ArrayList<>();far.powers=new ArrayList<>();
        Strike_Green strike=RetailBox.shell(Strike_Green.class);strike.damage=9;strike.damageTypeForTurn=DamageInfo.DamageType.NORMAL;
        Group group=new Group(boss);room.monsters=group;
        if(group.monsters.size()!=1 || group.monsters.get(0)!=boss)throw new AssertionError("Opening");
        strike.use(AbstractDungeon.player,group.monsters.get(0));
        if(!(last instanceof DamageAction)||last.target!=boss)throw new AssertionError("Opening target");
        place(near);place(far);
        if(!group.monsters.equals(Arrays.asList(far,near,boss)))throw new AssertionError("Order after two summons");
        for(AbstractMonster actor:group.monsters){
            strike.use(AbstractDungeon.player,actor);
            if(!(last instanceof DamageAction)||last.target!=actor)throw new AssertionError("Target");
        }
        System.out.println("ORDER\tBoss\tFarHead,NearHead,Boss\t4");
    }
}
