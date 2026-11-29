package r7.rewardbelt;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.helpers.PotionHelper;
import com.megacrit.cardcrawl.potions.PotionSlot;
import com.megacrit.cardcrawl.random.Random;
import java.nio.file.*;
@SpirePatch(clz=AbstractDungeon.class,method="update")
public class SeededReward {
    static boolean installed=false;
    static String last="";
    public static void Postfix(AbstractDungeon d)throws Exception {
        String mode=System.getProperty("spire.rewardbelt.mode");
        if(mode==null||Settings.seed==null||Settings.seed!=15L||AbstractDungeon.player==null)return;
        AbstractPlayer p=AbstractDungeon.player;
        if(!installed){
            if(AbstractDungeon.floorNum!=1||p.currentHealth!=53||p.gold!=99||AbstractDungeon.screen!=AbstractDungeon.CurrentScreen.COMBAT_REWARD)return;
            if(p.potions.size()!=2||!p.potions.get(0).ID.equals("Potion Slot")||!p.potions.get(1).ID.equals("Potion Slot"))throw new IllegalStateException("unexpected natural reward inventory");
            if(mode.startsWith("brew"))p.obtainPotion(0,PotionHelper.getPotion("EntropicBrew"));
            else if(mode.equals("fairy")){p.obtainPotion(0,PotionHelper.getPotion("FairyPotion"));p.obtainPotion(1,PotionHelper.getPotion("Explosive Potion"));}
            else if(mode.equals("juice")){p.obtainPotion(0,PotionHelper.getPotion("SmokeBomb"));p.obtainPotion(1,PotionHelper.getPotion("Fruit Juice"));}
            else throw new IllegalArgumentException(mode);
            Random r=AbstractDungeon.potionRng;
            r.random.setState(Long.parseUnsignedLong(System.getProperty("spire.rewardbelt.r0")),Long.parseUnsignedLong(System.getProperty("spire.rewardbelt.r1")));
            r.counter=Integer.parseInt(System.getProperty("spire.rewardbelt.n"));
            installed=true;
        }
        Random r=AbstractDungeon.potionRng;
        String out=AbstractDungeon.screen.name()+"\t"+Long.toUnsignedString(r.random.getState(0))+"\t"+Long.toUnsignedString(r.random.getState(1))+"\t"+r.counter;
        for(com.megacrit.cardcrawl.potions.AbstractPotion pot:p.potions)out+="\t"+pot.ID;
        if(!out.equals(last)){
            Files.write(Paths.get(System.getProperty("spire.rewardbelt.file")),(out+"\n").getBytes("UTF-8"),StandardOpenOption.CREATE,StandardOpenOption.APPEND);
            last=out;
        }
    }
}
