package r7.shopacquisitions;

import com.badlogic.gdx.math.MathUtils;
import com.badlogic.gdx.math.RandomXS128;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.megacrit.cardcrawl.shop.StoreRelic;
import java.nio.file.Files;
import java.nio.file.Paths;

@SpirePatch(clz=StoreRelic.class, method="purchaseRelic")
public class Gap {
    static RandomXS128 previous;
    static class Recorder extends RandomXS128 {
        final JsonArray calls=new JsonArray();
        @Override public long nextLong() {
            long value=super.nextLong();
            if(calls!=null) {
                JsonArray stack=new JsonArray();
                for(StackTraceElement s:Thread.currentThread().getStackTrace()) {
                    String name=s.getClassName();
                    if(name.startsWith("com.badlogic.gdx.")||name.startsWith("com.megacrit.cardcrawl.")) {
                        stack.add(name+"."+s.getMethodName());
                        if(stack.size()>=10)break;
                    }
                }
                calls.add(stack);
            }
            return value;
        }
    }
    static JsonArray words(RandomXS128 r) {
        JsonArray out=new JsonArray();
        out.add(Long.toUnsignedString(r.getState(0)));
        out.add(Long.toUnsignedString(r.getState(1)));
        return out;
    }
    static JsonArray start;
    public static void Postfix() {
        if(previous!=null)return;
        previous=(RandomXS128)MathUtils.random;
        start=words(previous);
        Recorder active=new Recorder();
        active.setState(previous.getState(0),previous.getState(1));
        MathUtils.random=active;
    }
    static void end() throws Exception {
        if(previous==null)throw new IllegalStateException("No preceding Mirror purchase");
        Recorder active=(Recorder)MathUtils.random;
        JsonObject record=new JsonObject();
        record.add("before",start);record.add("after",words(active));record.add("calls",active.calls);
        previous.setState(active.getState(0),active.getState(1));MathUtils.random=previous;previous=null;
        Files.write(Paths.get(System.getProperty("r7.gapJournal")),record.toString().getBytes("UTF-8"));
    }
}
