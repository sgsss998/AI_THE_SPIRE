import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.characters.*;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.rooms.*;
import com.megacrit.cardcrawl.helpers.ModHelper;
import com.megacrit.cardcrawl.random.Random;
import java.nio.file.*;
import java.util.*;
import java.lang.reflect.*;
import sun.misc.Unsafe;

public class RetailTypedGifts {
    static Map<String, AbstractCard.CardType> types = new HashMap<>();
    static class Face extends RetailBox.Face {
        public AbstractCard makeCopy(){return face(cardID,rarity);}
        public void upgrade(){upgraded=true;}
    }
    static Face face(String id,AbstractCard.CardRarity rarity){
        Face card=RetailBox.shell(Face.class);card.cardID=id;card.rarity=rarity;card.color=AbstractCard.CardColor.GREEN;
        card.type=types.get(id);card.isSeen=true;return card;
    }
    static void value(Object obj,Class<?> cls,String key,int n) throws Exception{
        Field field=cls.getDeclaredField(key);field.setAccessible(true);field.setInt(obj,n);
    }
    public static void main(String[] args) throws Exception{
        Field m=Unsafe.class.getDeclaredField("theUnsafe");m.setAccessible(true);RetailBox.memory=(Unsafe)m.get(null);
        AbstractDungeon.commonCardPool=RetailBox.group(); AbstractDungeon.uncommonCardPool=RetailBox.group(); AbstractDungeon.rareCardPool=RetailBox.group();
        for(String line:Files.readAllLines(Paths.get(args[0]))){
            String[] p=line.split("\t");AbstractCard.CardRarity rarity=AbstractCard.CardRarity.valueOf(p[0].toUpperCase());
            types.put(p[1],AbstractCard.CardType.valueOf(p[2]));
            CardGroup group=p[0].equals("common")?AbstractDungeon.commonCardPool:p[0].equals("uncommon")?AbstractDungeon.uncommonCardPool:AbstractDungeon.rareCardPool;
            if(p[0].equals("common"))group.group.add(face(p[1],rarity));else group.addToBottom(face(p[1],rarity));
        }
        ModHelper.enabledMods=new ArrayList<>();TheSilent player=RetailBox.shell(TheSilent.class);
        player.relics=new ArrayList<>();AbstractDungeon.player=player;
        MapRoomNode node=RetailBox.shell(MapRoomNode.class);AbstractDungeon.currMapNode=node;
        ShopRoom room=RetailBox.shell(ShopRoom.class);Field rf=MapRoomNode.class.getDeclaredField("room");rf.setAccessible(true);rf.set(node,room);
        value(room,AbstractRoom.class,"baseRareCardChance",9);value(room,AbstractRoom.class,"baseUncommonCardChance",37);
        value(null,AbstractDungeon.class,"cardBlizzStartOffset",5);value(null,AbstractDungeon.class,"cardBlizzGrowth",1);
        value(null,AbstractDungeon.class,"cardBlizzMaxOffset",-40);
        for(String line:Files.readAllLines(Paths.get(args[1]))){
            String[] x=line.split("\t"); Random rng=new Random(1L);
            AbstractDungeon.ascensionLevel=20;
            Class<?> dungeon=x[4].equals("2")?com.megacrit.cardcrawl.dungeons.TheCity.class:com.megacrit.cardcrawl.dungeons.Exordium.class;
            Method chance=dungeon.getDeclaredMethod("initializeLevelSpecificChances");chance.setAccessible(true);chance.invoke(RetailBox.shell(dungeon));
            player.relics.clear();
            if(x.length>5&&!x[5].isEmpty())for(String egg:x[5].split(",")) {
                Class<?> relic=Class.forName("com.megacrit.cardcrawl.relics."+egg);
                com.megacrit.cardcrawl.relics.AbstractRelic instance=(com.megacrit.cardcrawl.relics.AbstractRelic)RetailBox.shell(relic);
                Field id=com.megacrit.cardcrawl.relics.AbstractRelic.class.getDeclaredField("relicId");id.setAccessible(true);id.set(instance,relic.getDeclaredField("ID").get(null));
                player.relics.add(instance);
            }
            rng.random.setState(Long.parseUnsignedLong(x[0]),Long.parseUnsignedLong(x[1]));AbstractDungeon.cardRng=rng;
            value(null,AbstractDungeon.class,"cardBlizzRandomizer",Integer.parseInt(x[2]));
            for(int j=0;j<Integer.parseInt(x[3]);j++){List<String> cards=new ArrayList<>(); for(AbstractCard c:AbstractDungeon.getRewardCards())cards.add(c.cardID+":"+((c.upgraded)?1:0));System.out.println("GROUP\t"+String.join(",",cards));}
            System.out.println("RNG\t"+Long.toUnsignedString(rng.random.getState(0))+"\t"+Long.toUnsignedString(rng.random.getState(1))+"\t"+rng.counter);
        }
    }
}
