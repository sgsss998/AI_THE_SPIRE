package r7.v70;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.events.shrines.GremlinMatchGame;
import com.google.gson.*;
import java.util.*;
import java.nio.file.*;
/** Reads physical objects after the retail event update; never generates, reorders or selects a tile. */
@SpirePatch(clz=GremlinMatchGame.class,method="update")
public final class BoardObjects {
    static String prior="";
    static Object value(GremlinMatchGame e,String k)throws Exception {
        java.lang.reflect.Field f=e.getClass().getDeclaredField(k);f.setAccessible(true);return f.get(e);
    }
    public static void Postfix(GremlinMatchGame e)throws Exception {
        String path=System.getProperty("spire.r7.encounter");if(path==null||!value(e,"screen").toString().equals("PLAY"))return;
        CardGroup cg=(CardGroup)value(e,"cards");int[] upgrades=new int[12];String[] ids=new String[12],visible=new String[12],uuids=new String[12];Arrays.fill(visible,"removed");
        for(AbstractCard c:cg.group) {
            int x=Math.round((c.target_x/Settings.xScale-640)/210), y=Math.round((750-c.target_y/Settings.yScale)/230);
            if(x<0||x>=4||y<0||y>=3||ids[y*4+x]!=null)return;
            uuids[y*4+x]=c.uuid.toString();ids[y*4+x]=c.cardID;upgrades[y*4+x]=c.timesUpgraded;visible[y*4+x]=c.isFlipped?"back":c.cardID;
        }
        JsonObject r=new JsonObject();Gson g=new Gson();r.add("actual",g.toJsonTree(ids));r.add("uuids",g.toJsonTree(uuids));r.add("upgrades",g.toJsonTree(upgrades));r.add("visible",g.toJsonTree(visible));r.addProperty("attempts",(Integer)value(e,"attemptCount"));
        String body=r.toString();if(body.equals(prior))return;prior=body;
        Path file=Paths.get(path).resolveSibling("board");Path tmp=file.resolveSibling("board.tmp");
        Files.write(tmp,body.getBytes("UTF-8"));Files.move(tmp,file,StandardCopyOption.REPLACE_EXISTING);
    }
}
