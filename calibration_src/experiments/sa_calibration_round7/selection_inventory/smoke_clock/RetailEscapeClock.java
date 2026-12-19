import java.lang.reflect.*;
import com.badlogic.gdx.Gdx;
import com.badlogic.gdx.Graphics;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.rooms.MonsterRoom;
import sun.misc.Unsafe;

/** Observe the turn at which the unmodified original method asks the room to end combat. */
public final class RetailEscapeClock {
    public static class Room extends MonsterRoom {
        public int requests;
        public void endBattle(){++requests;}
    }
    public static void main(String[] args)throws Exception {
        Field f=Unsafe.class.getDeclaredField("theUnsafe");f.setAccessible(true);Unsafe mem=(Unsafe)f.get(null);
        Gdx.graphics=(Graphics)Proxy.newProxyInstance(Graphics.class.getClassLoader(),new Class[]{Graphics.class},(proxy,m,a)->{
            if(m.getName().equals("getDeltaTime"))return 1f/60f;throw new UnsupportedOperationException(m.getName());
        });
        TheSilent p=(TheSilent)mem.allocateInstance(TheSilent.class);
        AbstractDungeon.player=p;
        Room r=(Room)mem.allocateInstance(Room.class);MapRoomNode node=(MapRoomNode)mem.allocateInstance(MapRoomNode.class);
        node.room=r;AbstractDungeon.currMapNode=node;
        p.isEscaping=true;p.escapeTimer=2.5f;
        Method update=AbstractPlayer.class.getDeclaredMethod("updateEscapeAnimation");update.setAccessible(true);
        for(int i=0;i<=154;i++){
            System.out.println("TICK\t"+i+"\t"+Float.floatToRawIntBits(p.escapeTimer)+"\t"+p.isEscaping+"\t"+r.requests);
            if(!p.isEscaping)return;
            update.invoke(p);
        }
        throw new AssertionError("Original room did not finish");
    }
}
