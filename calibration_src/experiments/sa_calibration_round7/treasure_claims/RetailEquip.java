import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.relics.*;
import com.megacrit.cardcrawl.rewards.RewardItem;
import com.megacrit.cardcrawl.screens.CombatRewardScreen;
import com.megacrit.cardcrawl.random.Random;
import java.io.*;
import java.nio.file.*;
import java.lang.reflect.Field;
import java.util.*;
import sun.misc.Unsafe;

public class RetailEquip {
    // The original invokes this only after it has upgraded both physical cards and checked both bottle slots.
    static class DrawingStarts extends RuntimeException {}
    static class Face extends RetailBox.Face {
        public boolean canUpgrade(){return !upgraded;}
        public void upgrade(){upgraded=true;timesUpgraded++;}
        public AbstractCard makeStatEquivalentCopy(){throw new DrawingStarts();}
    }
    static Face card(int pos,String type,boolean up){
        Face c=RetailBox.shell(Face.class);c.cardID=Integer.toString(pos);c.type=AbstractCard.CardType.valueOf(type);
        c.upgraded=up;c.tags=new ArrayList<>();return c;
    }
    public static void main(String[] args)throws Exception{
        Field f=Unsafe.class.getDeclaredField("theUnsafe");f.setAccessible(true);RetailBox.memory=(Unsafe)f.get(null);
        TheSilent p=RetailBox.shell(TheSilent.class);p.masterDeck=RetailBox.group();p.relics=new ArrayList<>();
        AbstractDungeon.player=p;AbstractDungeon.topLevelEffects=new ArrayList<>();
        List<String> rows=Files.readAllLines(Paths.get(args[0]));String[] rng=rows.get(0).split("\t");
        Random stream=new Random(0L);stream.random.setState(Long.parseUnsignedLong(rng[0]),Long.parseUnsignedLong(rng[1]));
        stream.counter=Integer.parseInt(rng[2]);AbstractDungeon.miscRng=stream;
        for(int j=1;j<rows.size();j++){String[] row=rows.get(j).split("\t");p.masterDeck.group.add(card(j-1,row[0],row[1].equals("1")));}
        try{RetailBox.shell(WarPaint.class).onEquip();throw new AssertionError("missing expected visual");}catch(DrawingStarts e){}
        List<String> picks=new ArrayList<>();for(AbstractCard c:p.masterDeck.group)if(c.timesUpgraded>0)picks.add(c.cardID);
        System.out.println("PAINT\t"+String.join(",",picks)+"\t"+Long.toUnsignedString(stream.random.getState(0))+"\t"+Long.toUnsignedString(stream.random.getState(1))+"\t"+stream.counter);
        MoltenEgg2 egg=RetailBox.shell(MoltenEgg2.class);AbstractDungeon.combatRewardScreen=RetailBox.shell(CombatRewardScreen.class);
        CombatRewardScreen cr=AbstractDungeon.combatRewardScreen;cr.rewards=new ArrayList<>();
        RewardItem offer=RetailBox.shell(RewardItem.class);offer.cards=new ArrayList<>();cr.rewards.add(offer);
        Face atk=card(0,"ATTACK",false),skill=card(1,"SKILL",false),already=card(2,"ATTACK",true);
        Collections.addAll(offer.cards,atk,skill,already);egg.onEquip();
        System.out.println("PREVIEW\t"+atk.timesUpgraded+"\t"+skill.timesUpgraded+"\t"+already.timesUpgraded);
        Face another=card(3,"ATTACK",false);egg.onObtainCard(another);egg.onPreviewObtainCard(another);
        System.out.println("PICK\t"+another.timesUpgraded);
        TinyChest tiny=RetailBox.shell(TinyChest.class);tiny.counter=99;tiny.onEquip();System.out.println("TINY\t"+tiny.counter);
    }
}
