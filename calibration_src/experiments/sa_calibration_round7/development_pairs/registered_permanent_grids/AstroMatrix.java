package r7.eventcards;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.random.Random;
import java.io.BufferedWriter;
import java.nio.file.*;
import java.util.ArrayList;

@SpirePatch(clz=AbstractDungeon.class,method="update")
public class AstroMatrix {
    static boolean complete;
    public static void Postfix(AbstractDungeon game) throws Exception {
        if(complete || !EventPosition.installed || AbstractDungeon.screen!=AbstractDungeon.CurrentScreen.GRID)return;
        if(AbstractDungeon.gridSelectScreen.targetGroup==null)return;
        Path dir=Paths.get(System.getProperty("spire.r7.eventcards")).getParent();
        if(!Files.exists(dir.resolve("exhaustive")))return;
        complete=true;
        ArrayList<AbstractCard> shown=AbstractDungeon.gridSelectScreen.targetGroup.group;
        ArrayList<AbstractCard> deck=AbstractDungeon.player.masterDeck.group;
        AbstractCard previous=AbstractDungeon.transformedCard;
        Random source=AbstractDungeon.miscRng;
        try(BufferedWriter writer=Files.newBufferedWriter(dir.resolve("matrix.partial"))) {
            for(AbstractCard a:shown)for(AbstractCard b:shown)for(AbstractCard c:shown) {
                if(a==b || a==c || b==c)continue;
                Random rng=new Random(1L);rng.random.setState(source.random.getState(0),source.random.getState(1));rng.counter=source.counter;
                StringBuilder result=new StringBuilder();result.append(deck.indexOf(a)).append(",").append(deck.indexOf(b)).append(",").append(deck.indexOf(c));
                for(AbstractCard x:new AbstractCard[]{a,b,c}){
                    AbstractDungeon.transformCard(x,true,rng);
                    AbstractCard out=AbstractDungeon.getTransformedCard();
                    result.append("\t").append(out.cardID).append("\t").append(out.timesUpgraded);
                }
                result.append("\t").append(Long.toUnsignedString(rng.random.getState(0))).append("\t")
                    .append(Long.toUnsignedString(rng.random.getState(1))).append("\t").append(rng.counter);
                writer.write(result.toString());writer.newLine();
            }
        }
        AbstractDungeon.transformedCard=previous;
        Files.move(dir.resolve("matrix.partial"),dir.resolve("matrix"),StandardCopyOption.REPLACE_EXISTING);
    }
}
