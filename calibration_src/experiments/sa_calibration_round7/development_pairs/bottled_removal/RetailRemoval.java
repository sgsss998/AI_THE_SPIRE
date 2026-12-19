import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.relics.*;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;
import sun.misc.Unsafe;

public class RetailRemoval {
    static class Quiet extends com.megacrit.cardcrawl.audio.SoundMaster{public long play(String k){return 0;}}
    static class Dialog extends com.megacrit.cardcrawl.events.GenericEventDialog {
        public void updateBodyText(String text){}
        public void updateDialogOption(int i,String text){}
        public void clearRemainingOptions(){}
    }
    static void fountain(CardGroup master,int choice)throws Exception{
        Class<?> type=com.megacrit.cardcrawl.events.shrines.FountainOfCurseRemoval.class;
        com.megacrit.cardcrawl.events.shrines.FountainOfCurseRemoval event=RetailBox.shell(com.megacrit.cardcrawl.events.shrines.FountainOfCurseRemoval.class);
        event.imageEventText=RetailBox.shell(Dialog.class);
        RetailBox.set(type,"OPTIONS",new String[]{"Cleanse","Leave"});
        RetailBox.set(type,"DESCRIPTIONS",new String[]{"","",""});
        for(AbstractCard c:master.group){
            c.cardID=c.cardID.intern();
            c.rarity=c.type==AbstractCard.CardType.CURSE?AbstractCard.CardRarity.CURSE:AbstractCard.CardRarity.COMMON;
            c.color=c.type==AbstractCard.CardType.CURSE?AbstractCard.CardColor.CURSE:AbstractCard.CardColor.GREEN;
        }
        AbstractDungeon.effectList=new ArrayList<>();AbstractDungeon.topLevelEffects=new ArrayList<>();
        com.megacrit.cardcrawl.core.CardCrawlGame.sound=RetailBox.shell(Quiet.class);
        com.megacrit.cardcrawl.core.CardCrawlGame.metricData=new com.megacrit.cardcrawl.metrics.MetricData();
        Method m=type.getDeclaredMethod("buttonEffect",int.class);m.setAccessible(true);m.invoke(event,choice);
    }
    static List<String> ids(CardGroup deck) {
        List<String> list=new ArrayList<>();
        for(AbstractCard c:deck.group)list.add(c.uuid.toString());
        return list;
    }
    public static void main(String[] argv)throws Exception{
        Field unsafe=Unsafe.class.getDeclaredField("theUnsafe");unsafe.setAccessible(true);RetailBox.memory=(Unsafe)unsafe.get(null);
        TheSilent player=RetailBox.shell(TheSilent.class);AbstractDungeon.player=player;
        String[] deckInput=Files.readAllLines(Paths.get(argv[0])).get(0).split("\t");
        for(String example:new String[]{"fountain-curse","second-same-id","after-bottle","before-bottle","unchanged"}){
            CardGroup master=RetailSmith.master(deckInput,player);
            BottledLightning relic=(BottledLightning)player.relics.get(0);
            AbstractCard bound=relic.card;
            int at=master.group.indexOf(bound);if(at!=15||!bound.cardID.equals("Blade Dance"))throw new AssertionError(at);
            AbstractCard remove=null;
            if(example.equals("fountain-curse"))remove=master.group.get(14);
            if(example.equals("second-same-id")){
                String cloneSpec=deckInput[at+1];String[] split=Arrays.copyOf(deckInput,deckInput.length+1);
                split[split.length-1]=cloneSpec.substring(0,cloneSpec.length()-1)+"0";
                master=RetailSmith.master(split,player);bound=((BottledLightning)player.relics.get(0)).card;
                remove=master.group.remove(master.size()-1);master.group.add(1,remove);
                if(!remove.cardID.equals(bound.cardID)||remove==bound||remove.uuid.equals(bound.uuid))throw new AssertionError("Duplicate card identity");
            }
            if(example.equals("after-bottle"))remove=master.group.get(16);
            if(example.equals("before-bottle"))remove=master.group.get(4);
            int old=master.group.indexOf(bound),pos=master.group.indexOf(remove);
            List<String> survived=ids(master);if(remove!=null)survived.remove(remove.uuid.toString());
            CardGroup selectable=CardGroup.getGroupWithoutBottledCards(master.getPurgeableCards());
            if(selectable.group.contains(bound)|| (remove!=null && !selectable.group.contains(remove)))throw new AssertionError("Original purge eligibility");
            if(example.equals("fountain-curse")||example.equals("unchanged"))fountain(master,remove!=null?0:1);
            else if(remove!=null)master.removeCard(remove);
            AbstractCard end=((BottledLightning)player.relics.get(0)).card;
            int index=master.group.indexOf(end);
            if(!survived.equals(ids(master))||bound!=end||!end.inBottleLightning||index!=old-(pos>=0&&pos<old?1:0))throw new AssertionError("Lost physical bottle");
            System.out.println("ORIGINAL\t"+example+"\t"+old+"\t"+index+"\t"+bound.cardID+"\t"+end.uuid+"\t"+pos+
                "\t"+(remove==null?"-":remove.cardID)+"\t"+(remove==null?"-":remove.uuid)+"\t"+master.size());
        }
    }
}
