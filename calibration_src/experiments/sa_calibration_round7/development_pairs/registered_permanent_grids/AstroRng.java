package r7.eventcards;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.random.Random;
import java.nio.file.*;

@SpirePatch(clz=AbstractDungeon.class,method="update")
public class AstroRng {
    private static String last="";
    public static void Postfix(AbstractDungeon game) throws Exception {
        String path=System.getProperty("spire.r7.eventcards");
        Random rng=AbstractDungeon.miscRng;
        if(path==null || rng==null || !EventPosition.installed)return;
        String state="["+Long.toUnsignedString(rng.random.getState(0))+","+Long.toUnsignedString(rng.random.getState(1))+","+rng.counter+"]";
        if(state.equals(last))return;
        Path dest=Paths.get(path).resolveSibling("observed_rng");
        Path pending=dest.resolveSibling("observed_rng.partial");
        Files.write(pending,state.getBytes("UTF-8"));Files.move(pending,dest,StandardCopyOption.REPLACE_EXISTING);last=state;
    }
}
