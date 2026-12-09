import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.relics.*;
import com.megacrit.cardcrawl.screens.CombatRewardScreen;
import com.megacrit.cardcrawl.rewards.RewardItem;
import java.lang.reflect.Field;
import java.util.*;
import sun.misc.Unsafe;

public class RetailElites {
    public static void main(String[] args)throws Exception{
        Field f=Unsafe.class.getDeclaredField("theUnsafe");f.setAccessible(true);RetailBox.memory=(Unsafe)f.get(null);
        AbstractDungeon.combatRewardScreen=RetailBox.shell(CombatRewardScreen.class);
        for(AbstractRelic egg:new AbstractRelic[]{RetailBox.shell(FrozenEgg2.class),RetailBox.shell(ToxicEgg2.class),RetailBox.shell(MoltenEgg2.class)}){
            CombatRewardScreen cr=AbstractDungeon.combatRewardScreen;cr.rewards=new ArrayList<>();
            RewardItem offers=RetailBox.shell(RewardItem.class);offers.cards=new ArrayList<>();cr.rewards.add(offers);
            String[] types={"ATTACK","SKILL","POWER"};
            for(int i=0;i<3;i++)offers.cards.add(RetailEquip.card(i,types[i],false));
            egg.onEquip();
            ArrayList<String> previews=new ArrayList<>();for(AbstractCard c:offers.cards)previews.add(""+c.timesUpgraded);
            ArrayList<String> added=new ArrayList<>();for(String t:types){
                AbstractCard c=RetailEquip.card(0,t,false);egg.onPreviewObtainCard(c);egg.onObtainCard(c);added.add(""+c.timesUpgraded);
            }
            System.out.println("EGG\t"+egg.getClass().getSimpleName()+"\t"+String.join(",",previews)+"\t"+String.join(",",added));
        }
    }
}
