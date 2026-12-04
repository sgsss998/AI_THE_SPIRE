package r7.v70;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.events.city.DrugDealer;
import com.megacrit.cardcrawl.events.exordium.GoopPuddle;
import com.megacrit.cardcrawl.events.shrines.GremlinMatchGame;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.relics.*;
import com.megacrit.cardcrawl.rooms.EventRoom;
import com.megacrit.cardcrawl.potions.*;
import com.megacrit.cardcrawl.random.Random;
import java.nio.file.*;
import java.util.*;
@SpirePatch(clz=NeowRoom.class,method="update")
public final class FixtureEncounter {
    static boolean installed;
    public static void Postfix(NeowRoom room)throws Exception {
        String arg=System.getProperty("spire.r7.encounter");if(installed||arg==null)return;
        Path path=Paths.get(arg);List<String> lines=Files.readAllLines(path);String[] cfg=lines.get(0).split(",");
        if(Settings.seed==null||Settings.seed.longValue()!=Long.parseLong(cfg[0]))throw new IllegalStateException("Unexpected trial seed");
        installed=true;AbstractPlayer p=AbstractDungeon.player;
        p.masterDeck.group.clear();for(int i=1;i<lines.size();i++){String[] words=lines.get(i).split("~");p.masterDeck.group.add(CardLibrary.getCopy(words[0],Integer.parseInt(words[1]),0));}
        AbstractDungeon.floorNum=Integer.parseInt(cfg[1]);p.currentHealth=Integer.parseInt(cfg[2]);p.maxHealth=Integer.parseInt(cfg[3]);p.gold=Integer.parseInt(cfg[4]);
        AbstractDungeon.miscRng=new Random(1L);AbstractDungeon.miscRng.random.setState(Long.parseUnsignedLong(cfg[5]),Long.parseUnsignedLong(cfg[6]));AbstractDungeon.miscRng.counter=Integer.parseInt(cfg[7]);
        p.relics.clear();AbstractDungeon.overlayMenu.proceedButton.hide();AbstractDungeon.getCurrMapNode().room=new EventRoom();
        if(cfg[8].equals("augmenter")){
            p.relics.add(new SnakeRing());p.relics.add(new PaperCrane());Omamori charm=new Omamori();charm.counter=2;p.relics.add(charm);p.relics.add(new FusionHammer());
            AbstractDungeon.getCurrRoom().event=new DrugDealer();
        }else if(cfg[8].equals("match")){
            p.relics.add(new SnakeRing());p.relics.add(new Strawberry());p.relics.add(new Boot());p.relics.add(new BustedCrown());p.relics.add(new BronzeScales());
            p.obtainPotion(0,new GamblersBrew());
            AbstractDungeon.cardRng=AbstractDungeon.miscRng;AbstractDungeon.miscRng=new Random(Settings.seed+AbstractDungeon.floorNum);
            AbstractDungeon.getCurrRoom().event=new GremlinMatchGame();
        }else{
            p.relics.add(new Ectoplasm());p.relics.add(new Whetstone());p.relics.add(new DreamCatcher());p.obtainPotion(0,new EssenceOfSteel());
            AbstractDungeon.getCurrRoom().event=new GoopPuddle();
        }
        AbstractDungeon.getCurrRoom().event.onEnterRoom();
    }
}
