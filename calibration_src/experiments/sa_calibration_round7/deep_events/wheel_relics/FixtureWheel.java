package r7.wheel;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.events.shrines.GremlinWheelGame;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.helpers.RelicLibrary;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.relics.AbstractRelic;
import com.megacrit.cardcrawl.rooms.EventRoom;
import com.megacrit.cardcrawl.random.Random;
import java.nio.file.*;
import java.util.*;

@SpirePatch(clz=NeowRoom.class,method="update")
public final class FixtureWheel {
    static boolean installed;
    static Random random(String text){String[] p=text.split(",");Random r=new Random(1L);r.random.setState(Long.parseUnsignedLong(p[0]),Long.parseUnsignedLong(p[1]));r.counter=Integer.parseInt(p[2]);return r;}
    public static void Postfix(NeowRoom __instance)throws Exception {
        if(installed || System.getProperty("spire.r7.wheel")==null)return;
        Path path=Paths.get(System.getProperty("spire.r7.wheel"));List<String> lines=Files.readAllLines(path);String[] q=lines.get(0).split(",");
        if(Settings.seed==null || Settings.seed.longValue()!=Long.parseLong(q[0]))throw new IllegalStateException("Wrong seed");
        installed=true;AbstractPlayer player=AbstractDungeon.player;
        AbstractDungeon.floorNum=Integer.parseInt(q[1]);player.currentHealth=Integer.parseInt(q[2]);player.maxHealth=Integer.parseInt(q[3]);player.gold=Integer.parseInt(q[4]);
        AbstractDungeon.actNum=2;
        AbstractDungeon.commonRelicPool=new ArrayList<>(Arrays.asList(lines.get(1).split("~")));AbstractDungeon.uncommonRelicPool=new ArrayList<>(Arrays.asList(lines.get(2).split("~")));AbstractDungeon.rareRelicPool=new ArrayList<>(Arrays.asList(lines.get(3).split("~")));
        AbstractDungeon.miscRng=random(lines.get(4));AbstractDungeon.relicRng=random(lines.get(5));
        player.masterDeck.group.clear();for(String item:lines.get(6).split("~")){String[] f=item.split(":");player.masterDeck.group.add(CardLibrary.getCopy(f[0],Integer.parseInt(f[1]),0));}
        player.relics.clear();for(String item:lines.get(7).split("~")){String[] f=item.split(":");AbstractRelic relic=RelicLibrary.getRelic(f[0]).makeCopy();relic.instantObtain(player,player.relics.size(),false);relic.counter=Integer.parseInt(f[1]);}
        AbstractDungeon.getCurrMapNode().room=new EventRoom();AbstractDungeon.overlayMenu.proceedButton.hide();
        AbstractDungeon.getCurrRoom().event=new GremlinWheelGame();AbstractDungeon.getCurrRoom().event.onEnterRoom();
        Files.write(path.resolveSibling("installed"),Arrays.asList(q[0]));
    }
}
