import com.evacipated.cardcrawl.modthespire.Loader;
import java.lang.reflect.*;
import java.io.File;
import java.util.ArrayList;

/** Run the same local ModTheSpire patch engine without its Swing mod chooser or Steam inventory subprocess. */
public class RetailLoader {
    public static void main(String[] args)throws Exception{
        if(!"true".equals(System.getProperty("java.awt.headless"))||!"true".equals(System.getProperty("spire.offscreen.calibration")))
            throw new IllegalStateException("Isolated only");
        Thread.setDefaultUncaughtExceptionHandler((thread,error)->{
            StackTraceElement[] trace=error.getStackTrace();
            if(thread.getName().startsWith("Timer-") && error instanceof NullPointerException && trace.length>0 &&
               trace[0].getClassName().equals("com.evacipated.cardcrawl.modthespire.Loader$2") &&
               trace[0].getMethodName().equals("run"))return; // A Swing-only window-minimization timer has no target.
            error.printStackTrace();System.exit(1);
        });
        for(String name:new String[]{"loadMTSVersion","findGameVersion"}){
            Method method=Loader.class.getDeclaredMethod(name);method.setAccessible(true);Object ret=method.invoke(null);
            if(ret!=null)System.out.println(name+" "+ret.toString());
        }
        Method all=Loader.class.getDeclaredMethod("getAllMods",java.util.List.class);all.setAccessible(true);
        Field inf=Loader.class.getDeclaredField("ALLMODINFOS");inf.setAccessible(true);inf.set(null,all.invoke(null,new ArrayList<>()));
        Field argv=Loader.class.getDeclaredField("ARGS");argv.setAccessible(true);argv.set(null,new String[0]);
        File[] mods=new File[args.length];for(int i=0;i<mods.length;i++)mods[i]=new File(args[i]);
        Loader.runMods(mods);
    }
}
