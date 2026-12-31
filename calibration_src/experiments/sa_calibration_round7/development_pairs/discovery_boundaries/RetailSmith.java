import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.relics.*;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;
import sun.misc.Unsafe;

public class RetailSmith {
    static int calls;
    static AbstractCard expected;
    static class Lightning extends BottledLightning {
        public void setDescriptionAfterLoading() { if (card != expected) throw new AssertionError("Wrong skill"); calls++; }
    }
    static class Tornado extends BottledTornado {
        public void setDescriptionAfterLoading() { if (card != expected) throw new AssertionError("Wrong power"); calls++; }
    }
    static void id(AbstractRelic item,String name)throws Exception{
        Field id=AbstractRelic.class.getDeclaredField("relicId");id.setAccessible(true);id.set(item,name);
    }
    static CardGroup master(String[] specs, TheSilent player)throws Exception {
        CardGroup result=new CardGroup(CardGroup.CardGroupType.MASTER_DECK);
        player.relics=new ArrayList<>();
        for(int i=1;i<specs.length;i++){
            String[] parts=specs[i].split(",");
            AbstractCard c=(AbstractCard)RetailBox.shell(Class.forName("CardFaces$"+parts[1].substring(parts[1].lastIndexOf('.')+1)));
            for(Field field:c.getClass().getSuperclass().getDeclaredFields()){
                if(field.getType()==com.megacrit.cardcrawl.localization.CardStrings.class && Modifier.isStatic(field.getModifiers())){
                    com.megacrit.cardcrawl.localization.CardStrings labels=new com.megacrit.cardcrawl.localization.CardStrings();
                    labels.NAME=parts[0];labels.DESCRIPTION="";labels.UPGRADE_DESCRIPTION="";
                    RetailBox.set(c.getClass().getSuperclass(),field.getName(),labels);
                }
            }
            c.cardID=parts[0];c.name=c.originalName=c.cardID;c.type=AbstractCard.CardType.valueOf(parts[2]);
            c.timesUpgraded=Integer.parseInt(parts[3]);c.upgraded=c.timesUpgraded>0;c.uuid=new UUID(1,i-1);
            if(parts[4].equals("1")){
                if (c.type==AbstractCard.CardType.SKILL){
                    Lightning item=RetailBox.shell(Lightning.class);id(item,"Bottled Lightning");
                    c.inBottleLightning=true;item.card=c;player.relics.add(item);
                } else if(c.type==AbstractCard.CardType.POWER){
                    Tornado item=RetailBox.shell(Tornado.class);id(item,"Bottled Tornado");
                    c.inBottleTornado=true;item.card=c;player.relics.add(item);
                } else throw new AssertionError("Unexpected bottle type in these recordings");
            }
            result.group.add(c);
        }
        player.masterDeck=result;return result;
    }
    public static void main(String[] args)throws Exception{
        Field u=Unsafe.class.getDeclaredField("theUnsafe");u.setAccessible(true);RetailBox.memory=(Unsafe)u.get(null);
        TheSilent p=RetailBox.shell(TheSilent.class);
        for(String line:Files.readAllLines(Paths.get(args[0]))){
            String[] columns=line.split("\t");
            int choices=master(columns,p).getUpgradableCards().size();
            for(int j=0;j<choices;j++){
                CardGroup deck=master(columns,p); CardGroup grid=deck.getUpgradableCards();
                AbstractCard selected=grid.group.get(j);
                int where=deck.group.indexOf(selected);
                int[] previous=new int[deck.size()];for(int k=0;k<deck.size();k++)previous[k]=deck.group.get(k).timesUpgraded;
                expected=selected;calls=0;
                selected.upgrade();p.bottledCardUpgradeCheck(selected);
                boolean bound=selected.inBottleLightning||selected.inBottleTornado;
                if(calls!=(bound?1:0)||!selected.upgraded||selected!=deck.group.get(where)||selected.uuid.getLeastSignificantBits()!=where)throw new AssertionError(selected.cardID);
                for(int k=0;k<deck.size();k++)if(deck.group.get(k).timesUpgraded!=previous[k]+(k==where?1:0))throw new AssertionError("Unexpected upgrade");
                System.out.println("ROW\t"+columns[0]+"\t"+j+"\t"+where+"\t"+selected.cardID+"\t"+calls);
            }
        }
    }
}
