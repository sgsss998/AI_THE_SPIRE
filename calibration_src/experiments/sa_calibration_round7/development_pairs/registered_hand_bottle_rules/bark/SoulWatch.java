package r7.bark;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.badlogic.gdx.Gdx;
import com.badlogic.gdx.math.Vector2;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.rooms.AbstractRoom;
import java.lang.reflect.Field;
import java.nio.file.*;
import java.util.List;

/** Read live original animation objects. The optional latch lets the peer leave the game idle for N updates. */
@SpirePatch(clz=AbstractDungeon.class,method="update")
public class SoulWatch {
    static final JsonParser parser=new JsonParser();
    static long until=-1;
    static int waitingCount=-1;
    static String nextCommand=null;
    static String previous="";
    static Object field(Object value,String key)throws Exception {
        Field f=value.getClass().getDeclaredField(key);f.setAccessible(true);return f.get(value);
    }
    static JsonArray active(AbstractRoom room)throws Exception {
        JsonArray bodies=new JsonArray();
        if(room==null||room.souls==null)return bodies;
        for(Object o:(List<?>)field(room.souls,"souls")){
            AbstractCard card=(AbstractCard)field(o,"card");
            if(card==null||(boolean)field(o,"isReadyForReuse"))continue;
            CardGroup group=(CardGroup)field(o,"group");
            JsonObject row=new JsonObject();row.addProperty("uuid",card.uuid.toString());row.addProperty("name",card.cardID);
            row.addProperty("cost",card.costForTurn);row.addProperty("group",group==null?"none":group.type.name());
            row.addProperty("done",(boolean)field(o,"isDone"));row.addProperty("backup",(float)field(o,"backUpTimer"));
            Vector2 pos=(Vector2)field(o,"pos");row.addProperty("x",pos.x);row.addProperty("y",pos.y);
            bodies.add(row);
        }
        return bodies;
    }
    public static void Postfix(AbstractDungeon dungeon)throws Exception {
        String prop=System.getProperty("r7.curl");if(prop==null || AbstractDungeon.currMapNode==null)return;
        Path dir=Paths.get(prop);if(!Files.exists(dir.resolve("prior_stable")))return;
        JsonArray bodies=active(AbstractDungeon.getCurrRoom());String ui=AbstractDungeon.screen.name();
        long frame=Gdx.graphics.getFrameId();JsonObject row=new JsonObject();row.addProperty("frame",frame);row.addProperty("screen",ui);row.add("bodies",bodies);
        String stable=ui+bodies.toString();
        if(!stable.equals(previous)){
            previous=stable;Path temp=dir.resolve("soul_state.new");Files.write(temp,row.toString().getBytes("UTF-8"));Files.move(temp,dir.resolve("soul_state"),StandardCopyOption.REPLACE_EXISTING);
            Files.write(dir.resolve("soul_history"),(row+"\n").getBytes("UTF-8"),StandardOpenOption.CREATE,StandardOpenOption.APPEND);
        }
        Path ask=dir.resolve("delay_request");
        if(until<0 && Files.exists(ask)){
            String request=new String(Files.readAllBytes(ask),"UTF-8");Files.delete(ask);
            if(request.startsWith("choose ")){
                nextCommand=request;waitingCount=bodies.size();until=Long.MAX_VALUE;
            }else if(request.equals("next")){waitingCount=bodies.size();until=Long.MAX_VALUE;}
            else until=frame+Integer.parseInt(request);
        }
        if(until>=0 && (frame>=until || (waitingCount>=0 && bodies.size()<waitingCount))){
            if(nextCommand!=null){
                if(!ui.equals("GRID") || AbstractDungeon.gridSelectScreen.selectedCards.size()!=1)throw new IllegalStateException("Timed click left original grid");
                Class.forName("communicationmod.CommandExecutor").getDeclaredMethod("executeCommand",String.class).invoke(null,nextCommand);
                Files.write(dir.resolve("timed_pick"),row.toString().getBytes("UTF-8"));nextCommand=null;
            }
            Files.write(dir.resolve("delay_elapsed"),row.toString().getBytes("UTF-8"));until=-1;waitingCount=-1;}
    }
}
