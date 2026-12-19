package r7.handfixture;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.PotionHelper;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.cards.colorless.*;
import com.megacrit.cardcrawl.cards.green.*;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.potions.PotionSlot;
import com.megacrit.cardcrawl.rooms.AbstractRoom;
import com.megacrit.cardcrawl.actions.GameActionManager;

/** Populate only this old development combat. Real card use, grid input, effects, and turns follow. */
@SpirePatch(clz=AbstractPlayer.class,method="update")
public final class FixtureSecret {
    static boolean installed;
    public static void Postfix(AbstractPlayer p){
        if(installed || !Boolean.getBoolean("spire.r7.handFixture") || Settings.seed==null || Settings.seed.longValue()!=15 ||
           AbstractDungeon.floorNum!=1 || AbstractDungeon.screen!=AbstractDungeon.CurrentScreen.NONE ||
           p.potionSlots!=2 || p.hand.size()<5 || AbstractDungeon.getCurrRoom().phase!=AbstractRoom.RoomPhase.COMBAT ||
           AbstractDungeon.actionManager.phase!=GameActionManager.Phase.WAITING_ON_USER) return;
        installed=true;p.hand.clear();p.drawPile.clear();
        p.hand.addToTop(new SecretTechnique());p.hand.addToTop(new SecretWeapon());
        AbstractCard d=new Defend_Green();d.upgrade();p.drawPile.addToTop(d);p.drawPile.addToTop(new Defend_Green());
        AbstractCard a=new Strike_Green();a.upgrade();p.drawPile.addToTop(a);p.drawPile.addToTop(new Strike_Green());
        for(int i=0;i<2;i++)p.potions.set(i,new PotionSlot(i));
        p.obtainPotion(0,PotionHelper.getPotion("Poison Potion"));p.obtainPotion(1,PotionHelper.getPotion("Ancient Potion"));
        p.hand.refreshHandLayout();
    }
}
