package r7.bowlpurse;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.core.CardCrawlGame;
import com.megacrit.cardcrawl.core.Settings;
import java.nio.file.*;
@SpirePatch(clz=CardCrawlGame.class,method="update")
public class KeyState {
    public static void Postfix() throws Exception {
        String directory=System.getProperty("r7.bowlpurse");
        if(directory==null || !Settings.hasEmeraldKey)return;
        Path root=Paths.get(directory);
        if(Files.exists(root.resolve("generated")) && !Files.exists(root.resolve("green-claimed"))){
            Files.write(root.resolve("green-claimed"),new byte[]{1});
        }
    }
}
