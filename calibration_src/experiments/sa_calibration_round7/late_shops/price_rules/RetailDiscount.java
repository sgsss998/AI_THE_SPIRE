import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.relics.*;
import com.megacrit.cardcrawl.shop.*;
import java.util.*;
import java.lang.reflect.*;
import sun.misc.Unsafe;
public class RetailDiscount{
    public static void main(String[] args)throws Exception{
        Field u=Unsafe.class.getDeclaredField("theUnsafe");u.setAccessible(true);RetailBox.memory=(Unsafe)u.get(null);
        TheSilent p=RetailBox.shell(TheSilent.class);p.relics=new ArrayList<>();AbstractDungeon.player=p;
        ShopScreen shop=RetailBox.shell(ShopScreen.class);
        ArrayList<StoreRelic> rs=new ArrayList<>();ArrayList<StorePotion> ps=new ArrayList<>();
        for(String name:new String[]{"relics","potions"}){
            Field field=ShopScreen.class.getDeclaredField(name);field.setAccessible(true);field.set(shop,name.equals("relics")?rs:ps);
        }
        shop.coloredCards=new ArrayList<>();shop.colorlessCards=new ArrayList<>();
        StoreRelic r=RetailBox.shell(StoreRelic.class);rs.add(r);StorePotion bottle=RetailBox.shell(StorePotion.class);ps.add(bottle);
        AbstractCard green=RetailBox.shell(RetailBox.Face.class);shop.coloredCards.add(green);
        AbstractCard colorless=RetailBox.shell(RetailBox.Face.class);shop.colorlessCards.add(colorless);
        for(boolean mask:new boolean[]{false,true})for(int cost:new int[]{1,49,50,51,76,148,171,268}){
            p.relics.clear();
            if(mask){SmilingMask m=RetailBox.shell(SmilingMask.class);Field id=AbstractRelic.class.getDeclaredField("relicId");id.setAccessible(true);id.set(m,"Smiling Mask");p.relics.add(m);}
            green.price=cost; colorless.price=cost+1; r.price=cost+2; bottle.price=cost+3;
            Field pc=ShopScreen.class.getDeclaredField("purgeCost");pc.setAccessible(true);pc.setInt(null,75);
            ShopScreen.actualPurgeCost=75;shop.applyDiscount(0.5f,true);
            int[] got={green.price,colorless.price,r.price,bottle.price,ShopScreen.actualPurgeCost};
            for(int i=0;i<4;i++)if(got[i]!=(cost+i+1)/2)throw new AssertionError();
            if(got[4]!=(mask?50:38))throw new AssertionError();
            System.out.println("CHECK\t"+mask+"\t"+cost+"\t"+Arrays.toString(got));
        }
    }
}
