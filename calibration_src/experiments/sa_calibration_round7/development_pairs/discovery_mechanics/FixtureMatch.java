package r7.witness;
import java.util.*;
import java.nio.file.*;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.relics.*;
import com.megacrit.cardcrawl.potions.AbstractPotion;
import com.megacrit.cardcrawl.random.Random;
import com.megacrit.cardcrawl.events.shrines.GremlinMatchGame;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.rooms.EventRoom;
/** Restore the inventory and card RNG immediately before the original event constructor. */
@SpirePatch(clz=NeowRoom.class,method="update")
public class FixtureMatch {
    static boolean placed;
    public static void Postfix(NeowRoom n) throws Exception {
        String path=System.getProperty("spire.r7.encounter");if(placed||path==null)return;
        List<String> lines=Files.readAllLines(Paths.get(path));String[] c=lines.get(0).split("~");
        if(Settings.seed==null||Settings.seed.longValue()!=Long.parseUnsignedLong(c[0]))throw new IllegalStateException("wrong seed");
        placed=true;AbstractPlayer p=AbstractDungeon.player;
        p.masterDeck.group.clear();
        for(int i=3;i<lines.size();i++){String[] pair=lines.get(i).split("~");p.masterDeck.group.add(CardLibrary.getCopy(pair[0],Integer.parseInt(pair[1]),0));}
        p.relics.clear();
        for(String relic:lines.get(1).split("~"))p.relics.add((AbstractRelic)Class.forName("com.megacrit.cardcrawl.relics."+relic).newInstance());
        String[] belt=lines.get(2).split("~");
        for(int i=0;i<belt.length;i++)if(!belt[i].equals("-"))p.obtainPotion(i,(AbstractPotion)Class.forName("com.megacrit.cardcrawl.potions."+belt[i]).newInstance());
        AbstractDungeon.floorNum=Integer.parseInt(c[1]);p.currentHealth=Integer.parseInt(c[2]);p.maxHealth=Integer.parseInt(c[3]);p.gold=Integer.parseInt(c[4]);
        AbstractDungeon.cardRng=new Random(1L);
        AbstractDungeon.cardRng.random.setState(Long.parseUnsignedLong(c[5]),Long.parseUnsignedLong(c[6]));
        AbstractDungeon.cardRng.counter=Integer.parseInt(c[7]);
        AbstractDungeon.miscRng=new Random(Settings.seed+AbstractDungeon.floorNum);
        AbstractDungeon.overlayMenu.proceedButton.hide();AbstractDungeon.getCurrMapNode().room=new EventRoom();
        AbstractDungeon.getCurrRoom().event=new GremlinMatchGame();AbstractDungeon.getCurrRoom().event.onEnterRoom();
    }
}
