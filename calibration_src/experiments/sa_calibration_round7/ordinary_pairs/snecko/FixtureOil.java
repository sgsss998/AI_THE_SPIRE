package r7.oil;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.helpers.PotionHelper;
import com.megacrit.cardcrawl.potions.PotionSlot;
import com.megacrit.cardcrawl.screens.select.HandCardSelectScreen;
@SpirePatch(clz=HandCardSelectScreen.class,method="update")
public final class FixtureOil {
    static boolean installed;
    public static void Postfix(HandCardSelectScreen screen) {
        if(installed||!Boolean.getBoolean("spire.r7.oil")||Settings.seed==null||Settings.seed!=15L||AbstractDungeon.floorNum!=3
           ||AbstractDungeon.screen!=AbstractDungeon.CurrentScreen.HAND_SELECT||screen.selectedCards==null||screen.selectedCards.size()!=1)return;
        AbstractPlayer p=AbstractDungeon.player;
        if(!screen.selectedCards.group.get(0).cardID.equals("Strike_G")||p.potionSlots!=2||!p.potions.get(0).ID.equals("Explosive Potion"))return;
        installed=true;p.potions.set(0,new PotionSlot(0));p.obtainPotion(0,PotionHelper.getPotion("SneckoOil"));
    }
}
