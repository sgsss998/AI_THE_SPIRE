import com.megacrit.cardcrawl.characters.AbstractPlayer.PlayerClass;
import com.megacrit.cardcrawl.helpers.PotionHelper;

/** Read the Silent's original potion pool in the order used by getRandomPotion. */
public class ReadPotionPool {
    public static void main(String[] arguments) {
        for (String id: PotionHelper.getPotions(PlayerClass.THE_SILENT, false)) System.out.println("POTION="+id);
    }
}
