package r7.bark;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import java.nio.file.*;

public class BarkTrace {
    static void log(AbstractCard c,String event,int before,int after)throws Exception {
        String p=System.getProperty("r7.curl");
        if(p==null || !Files.isRegularFile(Paths.get(p,"prior_stable")))return;
        if(!event.equals("set") && before==after)return;
        JsonObject out=new JsonObject();out.addProperty("event",event);
        out.addProperty("id",c.cardID);out.addProperty("uuid",c.uuid.toString());
        out.addProperty("before",before);out.addProperty("after",after);
        out.addProperty("screen",AbstractDungeon.screen.name());out.addProperty("frame",com.badlogic.gdx.Gdx.graphics.getFrameId());
        JsonArray stack=new JsonArray();
        for(StackTraceElement s:Thread.currentThread().getStackTrace()){
            if(s.getClassName().startsWith("com.megacrit.cardcrawl"))stack.add(s.getClassName()+"."+s.getMethodName());
            if(stack.size()==8)break;
        }
        out.add("stack",stack);Files.write(Paths.get(p,"bark_trace"),(out.toString()+"\n").getBytes("UTF-8"),StandardOpenOption.CREATE,StandardOpenOption.APPEND);
    }
    @SpirePatch(clz=AbstractCard.class,method="setCostForTurn")
    public static class Set {
        static int from;
        public static void Prefix(AbstractCard __instance){from=__instance.costForTurn;}
        public static void Postfix(AbstractCard __instance)throws Exception{log(__instance,"set",from,__instance.costForTurn);}
    }
    @SpirePatch(clz=AbstractCard.class,method="resetAttributes")
    public static class Reset {
        static int from;
        public static void Prefix(AbstractCard __instance){from=__instance.costForTurn;}
        public static void Postfix(AbstractCard __instance)throws Exception{log(__instance,"reset",from,__instance.costForTurn);}
    }
}
