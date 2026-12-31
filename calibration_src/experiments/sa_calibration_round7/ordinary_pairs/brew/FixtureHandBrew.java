package r7.handbrew;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.helpers.PotionHelper;
import com.megacrit.cardcrawl.potions.PotionSlot;
import com.megacrit.cardcrawl.screens.select.HandCardSelectScreen;

@SpirePatch(clz=HandCardSelectScreen.class, method="update")
public final class FixtureHandBrew {
    private static boolean installed;
    public static void Postfix(HandCardSelectScreen screen) {
        if (installed || !Boolean.getBoolean("spire.r7.handFixture") || Settings.seed == null ||
            Settings.seed.longValue() != 15L || AbstractDungeon.floorNum != 3 ||
            AbstractDungeon.screen != AbstractDungeon.CurrentScreen.HAND_SELECT ||
            screen.selectedCards == null || screen.selectedCards.size() != 1) return;
        AbstractPlayer player = AbstractDungeon.player;
        if (!screen.selectedCards.group.get(0).cardID.equals("Strike_G") || player.potionSlots != 2 ||
            !player.potions.get(0).ID.equals("Explosive Potion")) return;
        installed = true;
        player.potions.set(0, new PotionSlot(0));
        player.obtainPotion(0, PotionHelper.getPotion("EntropicBrew"));
    }
}
