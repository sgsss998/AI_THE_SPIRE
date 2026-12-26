package r7.specimendiscard;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.monsters.exordium.*;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import java.nio.file.*;
import java.util.*;
public class RollAudit {
    static void track(String side,String phase,int roll,com.megacrit.cardcrawl.monsters.AbstractMonster m)throws Exception{
        if(!DescendantPosition.ready)return;
        Path root=Paths.get(System.getProperty("r7.split.threshold"));
        String row=side+" "+phase+" "+roll+" "+m.nextMove+" "+AbstractDungeon.aiRng.counter+" "+m.moveHistory+"\n";
        Files.write(root.resolve("rolls"),row.getBytes("UTF-8"),StandardOpenOption.CREATE,StandardOpenOption.APPEND);
    }
    @SpirePatch(clz=SpikeSlime_L.class,method="getMove")
    public static class Spike{
        public static void Prefix(SpikeSlime_L __instance,int num)throws Exception{track("spike","in",num,__instance);}
        public static void Postfix(SpikeSlime_L __instance,int num)throws Exception{track("spike","out",num,__instance);}
    }
    @SpirePatch(clz=SpikeSlime_M.class,method="getMove")
    public static class Medium{
        public static void Prefix(SpikeSlime_M __instance,int num)throws Exception{track("medium","in",num,__instance);}
    }
    @SpirePatch(clz=AcidSlime_L.class,method="getMove")
    public static class Acid{
        public static void Prefix(AcidSlime_L __instance,int num)throws Exception{track("acid","in",num,__instance);}
    }
}
