import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;
import sun.misc.Unsafe;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.characters.SacrificePlayer;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.events.shrines.Bonfire;
import com.megacrit.cardcrawl.helpers.RelicLibrary;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.relics.*;
import com.megacrit.cardcrawl.rooms.MonsterRoom;
import com.megacrit.cardcrawl.screens.select.GridCardSelectScreen;
import com.megacrit.cardcrawl.ui.buttons.GridSelectConfirmButton;

public class RetailShrine {
    static class RewardRoom extends MonsterRoom {
        AbstractRelic spawned;
        public void spawnRelicAndObtain(float x,float y,AbstractRelic r){spawned=r;}
    }
    static class RewardObject extends SpiritPoop {
        public AbstractRelic makeCopy(){try{return RetailBox.shell(SpiritPoop.class);}catch(Exception e){throw new RuntimeException(e);}}
    }
    static class Doll extends DuVuDoll { public void initializeTips(){} }
    static void check(boolean b){if(!b)throw new AssertionError("Original offering disagrees");}
    public static void main(String[] args)throws Exception{
        Field access=Unsafe.class.getDeclaredField("theUnsafe");access.setAccessible(true);RetailBox.memory=(Unsafe)access.get(null);
        RetailBox.set(Bonfire.class,"OPTIONS",new String[6]);RetailBox.set(Bonfire.class,"DESCRIPTIONS",new String[24]);
        HashMap<String,AbstractRelic> prizes=new HashMap<>();prizes.put("Spirit Poop",RetailBox.shell(RewardObject.class));
        RetailBox.set(RelicLibrary.class,"sharedRelics",prizes);
        Field node=AbstractDungeon.class.getDeclaredField("currMapNode");node.setAccessible(true);node.set(null,RetailBox.shell(MapRoomNode.class));
        Map<String,String[]> catalogue=new HashMap<>();
        for(String line:Files.readAllLines(Paths.get(args[0]))){String[] a=line.split("\t");catalogue.put(a[0],a);}
        Method pick=Bonfire.class.getDeclaredMethod("buttonEffect",int.class);pick.setAccessible(true);
        Method reward=Bonfire.class.getDeclaredMethod("setReward",AbstractCard.CardRarity.class);reward.setAccessible(true);
        Field stage=Bonfire.class.getDeclaredField("screen");stage.setAccessible(true);
        for(String line:Files.readAllLines(Paths.get(args[1]))){
            String[] test=line.split("\t");int index=Integer.parseInt(test[0]),pos=Integer.parseInt(test[1]);
            SacrificePlayer p=RetailBox.shell(SacrificePlayer.class);AbstractDungeon.player=p;
            p.currentHealth=Integer.parseInt(test[2]);p.maxHealth=Integer.parseInt(test[3]);p.relics=new ArrayList<>();
            p.masterDeck=new CardGroup(CardGroup.CardGroupType.MASTER_DECK);
            boolean needsDoll=Boolean.parseBoolean(test[4]);
            Doll doll=RetailBox.shell(Doll.class);doll.tips=new ArrayList<>();
            RetailOffers.field(doll,AbstractRelic.class.getDeclaredField("DESCRIPTIONS"),new String[]{"a","b","c","d","e"});
            if(needsDoll)p.relics.add(doll);
            RewardRoom room=RetailBox.shell(RewardRoom.class);AbstractDungeon.getCurrMapNode().setRoom(room);
            List<AbstractCard> deck=new ArrayList<>();
            for(String spec:test[5].split(",")){
                String[] cfg=spec.split("~");String[] desc=catalogue.get(cfg[0]);
                AbstractCard c=(AbstractCard)RetailBox.shell(Class.forName("com.megacrit.cardcrawl."+desc[1]));
                c.cardID=cfg[0];c.type=AbstractCard.CardType.valueOf(desc[2]);c.rarity=AbstractCard.CardRarity.valueOf(desc[3]);
                c.timesUpgraded=Integer.parseInt(cfg[1]);c.upgraded=c.timesUpgraded>0;
                if(Boolean.parseBoolean(cfg[2])){
                    if(c.type==AbstractCard.CardType.SKILL)c.inBottleLightning=true;
                    else if(c.type==AbstractCard.CardType.ATTACK)c.inBottleFlame=true;
                    else if(c.type==AbstractCard.CardType.POWER)c.inBottleTornado=true;else throw new AssertionError();
                }
                deck.add(c);p.masterDeck.group.add(c);
            }
            if(needsDoll){doll.onMasterDeckChange();check(doll.counter==1);}
            Bonfire fire=RetailBox.shell(Bonfire.class);
            RetailOffers.field(fire,Bonfire.class.getField("imageEventText"),RetailBox.shell(RetailOffers.Dialog.class));
            stage.set(fire,Enum.valueOf((Class)stage.getType(),"CHOOSE"));
            RetailOffers.GridOutput grid=RetailBox.shell(RetailOffers.GridOutput.class);AbstractDungeon.gridSelectScreen=grid;
            grid.confirmButton=RetailBox.shell(GridSelectConfirmButton.class);
            pick.invoke(fire,0);List<String> rows=new ArrayList<>();
            for(AbstractCard c:grid.targetGroup.group)rows.add(""+deck.indexOf(c));
            AbstractCard card=deck.get(pos);check(grid.targetGroup.group.contains(card)&&!grid.mayCancel);
            grid.confirmScreenUp=true;grid.cancelUpgrade();
            check(!grid.confirmScreenUp&&deck.equals(p.masterDeck.group));
            reward.invoke(fire,card.rarity);p.masterDeck.removeCard(card);
            List<AbstractCard> expected=new ArrayList<>(deck);expected.remove(pos);
            check(p.masterDeck.group.equals(expected));
            List<String> bottled=new ArrayList<>();
            for(int n=0;n<expected.size();n++){AbstractCard c=expected.get(n);
                if(c.inBottleFlame||c.inBottleLightning||c.inBottleTornado)bottled.add(""+n);}
            boolean poop=room.spawned instanceof SpiritPoop;
            check(poop==(card.rarity==AbstractCard.CardRarity.CURSE)&&(!needsDoll||doll.counter==1));
            System.out.println("OFFER\t"+index+"\t"+pos+"\t"+card.cardID+"\t"+p.currentHealth+"\t"+p.maxHealth+"\t"+String.join(",",rows)+"\t"+String.join(",",bottled)+"\t"+poop+"\t"+(needsDoll?doll.counter:-1));
        }
    }
}
