import com.megacrit.cardcrawl.actions.*;
import com.megacrit.cardcrawl.actions.common.*;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.cards.green.Strike_Green;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.monsters.*;
import com.megacrit.cardcrawl.monsters.exordium.*;
import com.megacrit.cardcrawl.potions.FirePotion;
import com.megacrit.cardcrawl.rooms.*;
import sun.misc.Unsafe;
import java.lang.reflect.Field;
import java.util.*;
public class RetailSlimes {
    // Suppress spawn animation and randomized move generation only. The spawn itself runs in the retail jar.
    public static class SL extends SpikeSlime_L { public SL(){super(0,0);} public void init(){} public void applyPowers(){} }
    public static class AL extends AcidSlime_L { public AL(){super(0,0);} public void init(){} public void applyPowers(){} }
    public static class SM extends SpikeSlime_M { public SM(){super(0,0);} public void init(){} public void applyPowers(){} }
    public static class AM extends AcidSlime_M { public AM(){super(0,0);} public void init(){} public void applyPowers(){} }
    static class Inserted extends RuntimeException{}
    public static class Group extends MonsterGroup {
        public Group(AbstractMonster boss){super(boss);}
        public void addMonster(int slot,AbstractMonster enemy){super.addMonster(slot,enemy);throw new Inserted();}
    }
    static AbstractGameAction last;
    public static class Queue extends GameActionManager {
        public void addToBottom(AbstractGameAction action){last=action;}
    }
    static void insert(AbstractMonster actor){
        try{new SpawnMonsterAction(actor,false).update();}catch(Inserted finished){return;}
        throw new AssertionError("No original insertion");
    }
    static <T extends AbstractMonster> T shell(Class<T> c,float x)throws Exception{
        T m=RetailBox.shell(c);m.drawX=x;m.powers=new ArrayList<>();return m;
    }
    static void check(boolean spikeFirst)throws Exception{
        AbstractMonster boss=shell(SlimeBoss.class,0),spike=shell(SL.class,-385),acid=shell(AL.class,120);
        AbstractMonster s0=shell(SM.class,-385-134),s1=shell(SM.class,-385+134),a0=shell(AM.class,120-134),a1=shell(AM.class,120+134);
        Group g=new Group(boss);AbstractDungeon.getCurrRoom().monsters=g;insert(spike);insert(acid);
        if(spikeFirst){insert(s0);insert(s1);insert(a0);insert(a1);}
        else{insert(a0);insert(a1);insert(s0);insert(s1);}
        if(!g.monsters.equals(Arrays.asList(s0,spike,s1,a0,boss,acid,a1)))throw new AssertionError("Different original object order");
        Strike_Green card=RetailBox.shell(Strike_Green.class);card.damage=9;card.damageTypeForTurn=DamageInfo.DamageType.NORMAL;
        FirePotion potion=RetailBox.shell(FirePotion.class);Field potency=com.megacrit.cardcrawl.potions.AbstractPotion.class.getDeclaredField("potency");potency.setAccessible(true);potency.setInt(potion,20);
        for(int j:new int[]{0,2,3,6}){
            AbstractMonster m=g.monsters.get(j);card.use(AbstractDungeon.player,m);
            if(!(last instanceof DamageAction)||last.target!=m)throw new AssertionError("Strike target");
            potion.use(m);
            if(!(last instanceof DamageAction)||last.target!=m)throw new AssertionError("Potion target");
        }
        System.out.println("ORDER\t"+spikeFirst+"\tSM0,SL,SM1,AM0,BOSS,AL,AM1\t8");
    }
    public static void main(String[] args)throws Exception{
        Field f=Unsafe.class.getDeclaredField("theUnsafe");f.setAccessible(true);RetailBox.memory=(Unsafe)f.get(null);
        f=AbstractDungeon.class.getDeclaredField("currMapNode");f.setAccessible(true);f.set(null,RetailBox.shell(MapRoomNode.class));
        AbstractDungeon.getCurrMapNode().setRoom(RetailBox.shell(MonsterRoom.class));AbstractDungeon.player=RetailBox.shell(TheSilent.class);
        AbstractDungeon.player.relics=new ArrayList<>();AbstractDungeon.player.powers=new ArrayList<>();AbstractDungeon.actionManager=RetailBox.shell(Queue.class);
        check(true);check(false);
    }
}
