package r7.oil;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.helpers.PotionHelper;
import com.megacrit.cardcrawl.potions.PotionSlot;
@SpirePatch(clz=AbstractDungeon.class,method="update")
public final class OrdinaryFixture {
    public static void Postfix(AbstractDungeon d){
        if(FixtureOil.installed||!Boolean.getBoolean("spire.r7.ordinaryOil")||Settings.seed==null||Settings.seed!=15L||AbstractDungeon.floorNum!=3||AbstractDungeon.player==null)return;
        AbstractPlayer p=AbstractDungeon.player;
        if(p.hand.size()!=7||p.currentHealth!=34||!p.hand.group.get(0).cardID.equals("Backstab")||!p.hand.group.get(2).cardID.equals("Defend_G")||!p.potions.get(0).ID.equals("Explosive Potion"))return;
        // Force the rare equal-base branch on the retained third physical card. Both sides receive these identical test controls.
        AbstractCard c=p.hand.group.get(2);if(c.cost!=1||AbstractDungeon.cardRandomRng.counter!=0)throw new IllegalStateException("Wrong initial cost or stream");
        c.costForTurn=0;c.isCostModifiedForTurn=true;
        for(int i=0;i<6;i++)AbstractDungeon.cardRandomRng.random(3);
        p.potions.set(0,new PotionSlot(0));p.obtainPotion(0,PotionHelper.getPotion("SneckoOil"));FixtureOil.installed=true;
    }
}
