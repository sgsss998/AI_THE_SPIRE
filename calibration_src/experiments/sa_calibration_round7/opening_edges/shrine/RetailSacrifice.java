import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.characters.SacrificePlayer;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.events.GenericEventDialog;
import com.megacrit.cardcrawl.events.shrines.Bonfire;
import java.lang.reflect.*;
import sun.misc.Unsafe;

/** The real event computes its reward. Record its requested HP changes and skip text rendering. */
public class RetailSacrifice {
    static class Dialogue extends GenericEventDialog {
        public void updateBodyText(String text){}
    }
    public static void main(String[] args) throws Exception {
        Field m=Unsafe.class.getDeclaredField("theUnsafe");m.setAccessible(true);RetailBox.memory=(Unsafe)m.get(null);
        Bonfire fire=RetailBox.shell(Bonfire.class);
        Field label=Bonfire.class.getField("imageEventText");
        RetailBox.memory.putObject(fire,RetailBox.memory.objectFieldOffset(label),RetailBox.shell(Dialogue.class));
        RetailBox.set(Bonfire.class,"DESCRIPTIONS",new String[20]);
        Method set=Bonfire.class.getDeclaredMethod("setReward",AbstractCard.CardRarity.class);
        set.setAccessible(true);
        for(int j=0;j<args.length;j+=3){
            String tier=args[j].toUpperCase();
            SacrificePlayer player=RetailBox.shell(SacrificePlayer.class);AbstractDungeon.player=player;
            player.currentHealth=Integer.parseInt(args[j+1]);player.maxHealth=Integer.parseInt(args[j+2]);
            set.invoke(fire,AbstractCard.CardRarity.valueOf(tier));
            System.out.println("GAIN\t"+tier+"\t"+player.currentHealth+"\t"+player.maxHealth+"\t"+player.healing+"\t"+player.added);
        }
    }
}
