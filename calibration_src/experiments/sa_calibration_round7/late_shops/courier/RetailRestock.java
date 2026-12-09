import com.badlogic.gdx.math.MathUtils;
import com.badlogic.gdx.math.RandomXS128;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.random.Random;
import com.megacrit.cardcrawl.rooms.*;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.relics.*;
import com.megacrit.cardcrawl.helpers.ModHelper;
import java.util.*;
import java.nio.file.*;
import java.lang.reflect.*;
import sun.misc.Unsafe;

/** The exact non-seeded getCardFromPool method called by ShopScreen.purchaseCard for a class card. */
public class RetailRestock {
    static void intValue(Class<?> cls,Object obj,String name,int val)throws Exception {
        Field f=cls.getDeclaredField(name);f.setAccessible(true);f.setInt(obj,val);
    }
    public static void main(String[] args)throws Exception {
        Field u=Unsafe.class.getDeclaredField("theUnsafe");u.setAccessible(true);RetailBox.memory=(Unsafe)u.get(null);
        AbstractDungeon.player=RetailBox.shell(TheSilent.class);AbstractDungeon.player.relics=new ArrayList<>();
        Courier courier=RetailBox.shell(Courier.class);Field id=AbstractRelic.class.getDeclaredField("relicId");id.setAccessible(true);id.set(courier,"The Courier");AbstractDungeon.player.relics.add(courier);
        AbstractDungeon.commonCardPool=RetailBox.group();AbstractDungeon.uncommonCardPool=RetailBox.group();AbstractDungeon.rareCardPool=RetailBox.group();
        for(String line:Files.readAllLines(Paths.get(args[0]))){
            String[] p=line.split("\t");AbstractCard.CardRarity rarity=AbstractCard.CardRarity.valueOf(p[0].toUpperCase());
            RetailTypedGifts.types.put(p[1],AbstractCard.CardType.valueOf(p[2]));
            CardGroup group=p[0].equals("common")?AbstractDungeon.commonCardPool:p[0].equals("uncommon")?AbstractDungeon.uncommonCardPool:AbstractDungeon.rareCardPool;
            if(p[0].equals("common"))group.group.add(RetailTypedGifts.face(p[1],rarity));else group.addToBottom(RetailTypedGifts.face(p[1],rarity));
        }
        ModHelper.enabledMods=new ArrayList<>();Settings.seed=839034428576072931L;
        AbstractDungeon.currMapNode=RetailBox.shell(MapRoomNode.class);ShopRoom room=RetailBox.shell(ShopRoom.class);
        Field roomField=MapRoomNode.class.getDeclaredField("room");roomField.setAccessible(true);roomField.set(AbstractDungeon.currMapNode,room);
        intValue(AbstractRoom.class,room,"baseRareCardChance",9);intValue(AbstractRoom.class,room,"baseUncommonCardChance",37);
        for(long global:new long[]{1,2,3,4,5,6,7,8}){
            AbstractDungeon.cardRng=new Random(Settings.seed);AbstractDungeon.merchantRng=new Random(Settings.seed);
            intValue(AbstractDungeon.class,null,"cardBlizzRandomizer",5);
            MathUtils.random=new RandomXS128(global);
            AbstractCard.CardRarity rarity=AbstractDungeon.rollRarity();
            AbstractCard result=AbstractDungeon.getCardFromPool(rarity,AbstractCard.CardType.ATTACK,false);
            System.out.println("DRAW\t"+Settings.seed+"\t"+global+"\t"+rarity+"\t"+result.cardID+"\t"+AbstractDungeon.cardRng.counter+"\t"+
                  Long.toUnsignedString(AbstractDungeon.cardRng.random.getState(0))+"\t"+Long.toUnsignedString(AbstractDungeon.cardRng.random.getState(1))+"\t"+AbstractDungeon.merchantRng.counter);
        }
    }
}
