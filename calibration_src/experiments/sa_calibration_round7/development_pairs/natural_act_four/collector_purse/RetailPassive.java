import java.util.ArrayList;
import java.lang.reflect.Field;
import sun.misc.Unsafe;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.relics.*;
/** Exercise the retail gain-gold and on-obtain callbacks of each carried relic. */
public final class RetailPassive {
    public static void main(String[] args) throws Exception {
        Field u=Unsafe.class.getDeclaredField("theUnsafe");u.setAccessible(true);
        RetailBox.memory=(Unsafe)u.get(null);
        String[] classes={"PandorasBox","Omamori","TinyChest","PenNib","MummifiedHand","Courier"};
        String[] names={"Pandora's Box","Omamori","Tiny Chest","Pen Nib","Mummified Hand","The Courier"};
        int[] counters={-1,0,2,4,-1,-1};
        Field relicId=AbstractRelic.class.getDeclaredField("relicId");
        for(String id:new String[]{"A Thousand Cuts","Doppelganger","Night Terror"})for(boolean goldFirst:new boolean[]{false,true}){
            TheSilent player=RetailBox.shell(TheSilent.class);player.relics=new ArrayList<>();AbstractDungeon.player=player;
            player.gold=95;player.currentHealth=50;player.maxHealth=66;
            for(int i=0;i<classes.length;i++){
                AbstractRelic relic=RetailBox.shell(Class.forName("com.megacrit.cardcrawl.relics."+classes[i]).asSubclass(AbstractRelic.class));
                RetailBox.memory.putObject(relic,RetailBox.memory.objectFieldOffset(relicId),names[i]);relic.counter=counters[i];player.relics.add(relic);
            }
            AbstractCard face=RetailBox.card(id);
            face.type=id.equals("Doppelganger")||id.equals("Night Terror")?AbstractCard.CardType.SKILL:AbstractCard.CardType.POWER;
            face.color=AbstractCard.CardColor.GREEN;face.rarity=AbstractCard.CardRarity.RARE;
            if(goldFirst)player.gainGold(72);
            for(AbstractRelic relic:player.relics)relic.onObtainCard(face);
            if(!goldFirst)player.gainGold(72);
            if(player.gold!=167||player.currentHealth!=50||player.maxHealth!=66)throw new AssertionError("asset changed");
            for(int i=0;i<classes.length;i++)if(player.relics.get(i).counter!=counters[i])throw new AssertionError("counter changed");
            System.out.println("CLAIM\t"+id+"\t"+goldFirst+"\t"+player.gold+"\t"+player.currentHealth);
        }
    }
}
