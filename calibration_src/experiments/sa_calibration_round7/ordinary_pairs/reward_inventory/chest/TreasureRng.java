package r7.treasure;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.potions.AbstractPotion;
import com.megacrit.cardcrawl.random.Random;
import java.nio.file.*;

@SpirePatch(clz=AbstractDungeon.class,method="update")
public final class TreasureRng {
    static String last="";
    public static void Postfix(AbstractDungeon unused)throws Exception{
        String fn=System.getProperty("spire.readonly.treasure.rng");
        if (fn==null || Settings.seed==null || Settings.seed!=121543227943717030L || AbstractDungeon.floorNum!=9 ||
            AbstractDungeon.screen!=AbstractDungeon.CurrentScreen.COMBAT_REWARD || AbstractDungeon.player==null)return;
        Random r=AbstractDungeon.potionRng;
        String row=Long.toUnsignedString(r.random.getState(0))+"\t"+Long.toUnsignedString(r.random.getState(1))+"\t"+r.counter;
        for(AbstractPotion potion:AbstractDungeon.player.potions)row+="\t"+potion.ID;
        if(!row.equals(last)){
            Files.write(Paths.get(fn),(row+"\n").getBytes("UTF-8"),StandardOpenOption.CREATE,StandardOpenOption.APPEND);
            last=row;
        }
    }
}
