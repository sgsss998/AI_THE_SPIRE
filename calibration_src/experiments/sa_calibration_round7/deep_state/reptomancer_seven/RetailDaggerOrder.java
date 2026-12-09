import java.lang.reflect.Field;
import java.util.ArrayList;
import com.megacrit.cardcrawl.actions.common.SpawnMonsterAction;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import com.megacrit.cardcrawl.monsters.MonsterGroup;
import com.megacrit.cardcrawl.monsters.beyond.SnakeDagger;
import com.megacrit.cardcrawl.rooms.MonsterRoom;
import sun.misc.Unsafe;

public class RetailDaggerOrder {
    static final class Observed extends RuntimeException {}
    public static class Group extends MonsterGroup {
        public Group(){super(new AbstractMonster[0]);}
        @Override public void addMonster(int i, AbstractMonster m) {
            super.addMonster(i,m);
            throw new Observed();
        }
    }
    public static class Body extends SnakeDagger {
        public Body(){super(0f,0f);}
        @Override public void init(){}
        @Override public void applyPowers(){}
    }
    static Body body(String label,int x)throws Exception{
        Body b=RetailBox.shell(Body.class);b.id=label;b.drawX=x;return b;
    }
    static void spawn(Group g,Body b) {
        try {new SpawnMonsterAction(b,true).update();throw new AssertionError("unobserved");}
        catch(Observed inserted){}
    }
    public static void main(String[] args)throws Exception{
        Field unsafe=Unsafe.class.getDeclaredField("theUnsafe");unsafe.setAccessible(true);RetailBox.memory=(Unsafe)unsafe.get(null);
        AbstractDungeon.player=RetailBox.shell(TheSilent.class);AbstractDungeon.player.relics=new ArrayList<>();
        Field field=AbstractDungeon.class.getDeclaredField("currMapNode");field.setAccessible(true);
        field.set(null,RetailBox.shell(MapRoomNode.class));AbstractDungeon.getCurrMapNode().setRoom(RetailBox.shell(MonsterRoom.class));
        Group g=RetailBox.shell(Group.class);g.monsters=new ArrayList<>();AbstractDungeon.getCurrRoom().monsters=g;
        Body left=body("oldLeft",-220),boss=body("boss",-20),right=body("firstRight",210);
        g.monsters.add(left);g.monsters.add(boss);g.monsters.add(right);right.isDead=true;
        Body mid=body("midRight",180),right2=body("nextRight",210);
        spawn(g,right2);spawn(g,mid);left.isDead=true;right2.isDead=true;mid.isDead=true;
        spawn(g,body("liveRight",210));spawn(g,body("liveLeft",-220));
        String[] names={"liveLeft","oldLeft","boss","midRight","liveRight","nextRight","firstRight"};
        if(g.monsters.size()!=names.length)throw new AssertionError("count");
        for(int i=0;i<names.length;i++){
            AbstractMonster actual=g.monsters.get(i);
            if(!names[i].equals(actual.id)||actual.isDead!=(i==1||i==3||i==5||i==6))throw new AssertionError(actual.id);
            System.out.println("BODY\t"+i+"\t"+actual.id+"\t"+actual.isDead);
        }
    }
}
