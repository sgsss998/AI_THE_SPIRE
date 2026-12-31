import java.util.ArrayList;
import java.lang.reflect.Field;
import sun.misc.Unsafe;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.relics.*;

public class RetailFish {
    static class QuietEcto extends Ectoplasm { public void flash() {} }
    public static void main(String[] args) throws Exception {
        Field u=Unsafe.class.getDeclaredField("theUnsafe");
        u.setAccessible(true);RetailBox.memory=(Unsafe)u.get(null);
        for (boolean ecto:new boolean[]{false,true}) {
            TheSilent player=RetailBox.shell(TheSilent.class);
            player.relics=new ArrayList<>(); AbstractDungeon.player=player; player.gold=270;
            CeramicFish fish=RetailBox.shell(CeramicFish.class);
            if (ecto) {
                QuietEcto blocked=RetailBox.shell(QuietEcto.class);
                Field id=AbstractRelic.class.getDeclaredField("relicId");
                RetailBox.memory.putObject(blocked,RetailBox.memory.objectFieldOffset(id),"Ectoplasm");
                player.relics.add(blocked);
            }
            int initial=player.gold;
            player.gainGold(71);
            int purse=player.gold;
            fish.onObtainCard(null);
            int after=player.gold;
            if(purse!=initial+(ecto?0:71) || after!=purse+(ecto?0:9))throw new AssertionError();
            System.out.println("PAYMENT\t"+ecto+"\t"+initial+"\t"+purse+"\t"+after);
        }
    }
}
