package r7.observer;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.random.Random;
import com.megacrit.cardcrawl.potions.AbstractPotion;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;
@SpirePatch(clz=AbstractDungeon.class,method="update")
public class ObserveRandom {
    static String last="";
    public static void Postfix(AbstractDungeon dungeon)throws Exception {
        if(AbstractDungeon.floorNum!=6 || AbstractDungeon.player==null || AbstractDungeon.cardRandomRng==null)return;
        Random r=AbstractDungeon.cardRandomRng;
        StringBuilder sb=new StringBuilder().append(AbstractDungeon.screen).append("\t").append(Long.toUnsignedString(r.random.getState(0))).append("\t").append(Long.toUnsignedString(r.random.getState(1))).append("\t").append(r.counter);
        for(AbstractPotion p:AbstractDungeon.player.potions)sb.append("\t").append(p.ID);
        String state=sb.toString();if(state.equals(last))return;
        String where=System.getProperty("spire.r7.offerLog");if(where==null)return;
        Files.write(Paths.get(where), (state+"\n").getBytes(StandardCharsets.UTF_8),StandardOpenOption.CREATE,StandardOpenOption.APPEND);
        last=state;
    }
}
