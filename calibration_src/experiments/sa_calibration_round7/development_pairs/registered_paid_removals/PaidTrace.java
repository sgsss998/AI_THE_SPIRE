package r7.paid;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.core.CardCrawlGame;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.random.Random;
import java.nio.file.*;

@SpirePatch(clz=CardCrawlGame.class,method="update")
public class PaidTrace {
    static String previous;
    public static void Postfix() throws Exception {
        String file=System.getProperty("r7.paidtrace");
        if(file==null || AbstractDungeon.player==null || AbstractDungeon.currMapNode==null || AbstractDungeon.getCurrRoom()==null ||
            !(AbstractDungeon.getCurrRoom().event instanceof com.megacrit.cardcrawl.events.city.Beggar || AbstractDungeon.getCurrRoom().event instanceof com.megacrit.cardcrawl.events.exordium.Cleric))return;
        Random r=AbstractDungeon.miscRng;
        int prize=-1;
        String state=Long.toUnsignedString(r.random.getState(0))+","+Long.toUnsignedString(r.random.getState(1))+","+r.counter+","+prize+","+AbstractDungeon.screen.name();
        state+=","+(com.megacrit.cardcrawl.core.Settings.hasRubyKey?1:0)+","+(com.megacrit.cardcrawl.core.Settings.hasEmeraldKey?1:0)+","+(com.megacrit.cardcrawl.core.Settings.hasSapphireKey?1:0);
        if(AbstractDungeon.screen==AbstractDungeon.CurrentScreen.GRID){
            Object grid=AbstractDungeon.gridSelectScreen;Class<?> c=grid.getClass();
            java.lang.reflect.Field hovered=c.getDeclaredField("hoveredCard");hovered.setAccessible(true);
            com.megacrit.cardcrawl.cards.AbstractCard card=(com.megacrit.cardcrawl.cards.AbstractCard)hovered.get(grid);
            state+=","+(card==null?"-":card.uuid.toString());
            for(String name:new String[]{"confirmScreenUp","canCancel","forPurge"}){
                java.lang.reflect.Field f=c.getDeclaredField(name);f.setAccessible(true);state+=","+(f.getBoolean(grid)?1:0);
            }
        }
        if(state.equals(previous))return;previous=state;
        Path p=Paths.get(file);Path tmp=p.resolveSibling("paid.tmp");Files.write(tmp,state.getBytes("UTF-8"));Files.move(tmp,p,StandardCopyOption.REPLACE_EXISTING);
    }
}
