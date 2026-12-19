import com.megacrit.cardcrawl.actions.*;
import com.megacrit.cardcrawl.actions.common.*;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.cards.green.Strike_Green;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.MonsterHelper;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.monsters.*;
import com.megacrit.cardcrawl.monsters.city.GremlinLeader;
import com.megacrit.cardcrawl.powers.MinionPower;
import com.megacrit.cardcrawl.random.Random;
import com.megacrit.cardcrawl.rooms.*;
import sun.misc.Unsafe;
import java.lang.reflect.*;
import java.util.*;
import java.util.stream.Collectors;
public class RetailGremlins {
    static List<AbstractGameAction> actions=new ArrayList<>();
    public static class Queue extends GameActionManager {
        public void addToBottom(AbstractGameAction a){RetailGremlins.actions.add(a);}
    }
    public static void main(String[] args)throws Exception{
        Field unsafe=Unsafe.class.getDeclaredField("theUnsafe");unsafe.setAccessible(true);RetailBox.memory=(Unsafe)unsafe.get(null);
        RetailBox.set(GremlinLeader.class,"POSX",new float[]{-366f,-170f,-532f});
        RetailBox.set(GremlinLeader.class,"POSY",new float[]{-4f,6f,0f});
        com.megacrit.cardcrawl.localization.PowerStrings labels=new com.megacrit.cardcrawl.localization.PowerStrings();
        labels.DESCRIPTIONS=new String[]{"minion"};
        RetailBox.set(MinionPower.class,"powerStrings",labels);RetailBox.set(MinionPower.class,"DESCRIPTIONS",labels.DESCRIPTIONS);
        AbstractDungeon.player=RetailBox.shell(TheSilent.class);AbstractDungeon.player.relics=new ArrayList<>();
        AbstractDungeon.actionManager=RetailBox.shell(Queue.class);
        Field field=AbstractDungeon.class.getDeclaredField("currMapNode");field.setAccessible(true);
        field.set(null,RetailBox.shell(MapRoomNode.class));AbstractDungeon.getCurrMapNode().setRoom(RetailBox.shell(MonsterRoom.class));
        Field slots=GremlinLeader.class.getDeclaredField("gremlins");slots.setAccessible(true);
        Strike_Green strike=RetailBox.shell(Strike_Green.class);strike.damage=9;strike.damageTypeForTurn=DamageInfo.DamageType.NORMAL;
        for(int seed=0;seed<32;seed++){
            AbstractDungeon.miscRng=new Random((long)seed);
            MonsterGroup group=MonsterHelper.getEncounter("Gremlin Leader");
            AbstractDungeon.getCurrRoom().monsters=group;
            List<AbstractMonster> order=group.monsters;
            if(order.size()!=3||order.get(0)==null||order.get(1)==null||order.get(0)==order.get(1)||!(order.get(2) instanceof GremlinLeader))
                throw new AssertionError("group");
            GremlinLeader leader=(GremlinLeader)order.get(2);
            actions.clear();leader.usePreBattleAction();
            AbstractMonster[] positions=(AbstractMonster[])slots.get(leader);
            if(positions[0]!=order.get(0)||positions[1]!=order.get(1)||positions[2]!=null||actions.size()!=3)
                throw new AssertionError("summon positions");
            for(int i=0;i<3;i++){
                actions.clear();strike.use(AbstractDungeon.player,order.get(i));
                if(actions.size()!=1||!(actions.get(0) instanceof DamageAction)||actions.get(0).target!=order.get(i))
                    throw new AssertionError("target "+i);
            }
            System.out.println("GROUP\t"+seed+"\t"+order.stream().map(a->a.id).collect(Collectors.joining(",")));
        }
    }
}
