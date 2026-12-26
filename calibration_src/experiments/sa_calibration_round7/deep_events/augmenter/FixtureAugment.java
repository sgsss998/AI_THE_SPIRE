package r7.augment;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.events.city.DrugDealer;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.rooms.EventRoom;
import com.megacrit.cardcrawl.random.Random;
import java.nio.file.*;
import java.util.*;

/** Stage the retained natural simulator deck once. The game then processes the actual event and physical card clicks. */
@SpirePatch(clz=NeowRoom.class,method="update")
public final class FixtureAugment {
    static boolean installed;
    public static void Postfix(NeowRoom __instance)throws Exception {
        if(installed || System.getProperty("spire.r7.augmenter")==null)return;
        Path path=Paths.get(System.getProperty("spire.r7.augmenter"));List<String> lines=Files.readAllLines(path);
        String[] args=lines.get(0).split(",");if(Settings.seed==null || Settings.seed.longValue()!=Long.parseLong(args[0]))throw new IllegalStateException("Different development seed");
        installed=true;AbstractPlayer player=AbstractDungeon.player;
        player.masterDeck.group.clear();
        for(int i=1;i<lines.size();i++){
            String[] c=lines.get(i).split("~");AbstractCard card=CardLibrary.getCopy(c[0],Integer.parseInt(c[1]),0);player.masterDeck.group.add(card);
        }
        AbstractDungeon.miscRng=new Random(1L);AbstractDungeon.miscRng.random.setState(Long.parseUnsignedLong(args[2]),Long.parseUnsignedLong(args[3]));AbstractDungeon.miscRng.counter=Integer.parseInt(args[4]);
        AbstractDungeon.floorNum=Integer.parseInt(args[1]);
        AbstractDungeon.getCurrMapNode().room=new EventRoom();
        AbstractDungeon.overlayMenu.proceedButton.hide();
        AbstractDungeon.getCurrRoom().event=new DrugDealer();AbstractDungeon.getCurrRoom().event.onEnterRoom();
        Files.write(path.resolveSibling("installed"),Arrays.asList(args[0]));
    }
}
