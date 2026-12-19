package r7.actfour;
import java.nio.file.*;
import java.util.ArrayList;
import com.google.gson.*;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.core.*;
import com.megacrit.cardcrawl.dungeons.*;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.rooms.*;

/** Install a common pre-room character once. The original owns combat entry, enemy selection, shuffle and all subsequent inputs. */
@SpirePatch(clz=NeowRoom.class,method="update")
public class NativeFourth {
    private static boolean entered;
    public static void Postfix(NeowRoom ignored)throws Exception {
        if(entered || Settings.seed==null)return;
        Path dir=Paths.get(System.getProperty("spire.r7.fourth"));
        JsonObject cfg=new JsonParser().parse(new String(Files.readAllBytes(dir.resolve("config")),"UTF-8")).getAsJsonObject();
        if(!Long.toString(Settings.seed).equals(cfg.get("seed").getAsString()))return;
        AbstractPlayer p=AbstractDungeon.player;
        if(p.chosenClass!=AbstractPlayer.PlayerClass.THE_SILENT || AbstractDungeon.ascensionLevel!=20)throw new IllegalStateException("Wrong character or ascension");
        entered=true;
        if(cfg.has("fixes"))Class.forName("basemod.BaseMod").getField("fixesEnabled").setBoolean(null,cfg.get("fixes").getAsBoolean());
        AbstractDungeon.actNum=3;CardCrawlGame.dungeon=new TheEnding(p,new ArrayList<String>());
        Settings.hasRubyKey=Settings.hasEmeraldKey=Settings.hasSapphireKey=true;
        if(cfg.has("pyramid") && cfg.get("pyramid").getAsBoolean())new com.megacrit.cardcrawl.relics.RunicPyramid().instantObtain(p,p.relics.size(),true);
        p.masterDeck.clear();
        for(JsonElement item:cfg.getAsJsonArray("deck")){
            JsonArray spec=item.getAsJsonArray();
            AbstractCard c=CardLibrary.getCopy(spec.get(0).getAsString(),spec.get(1).getAsInt(),spec.get(2).getAsInt());
            if(!c.cardID.equals(spec.get(0).getAsString()))throw new IllegalArgumentException("Unknown original card");
            p.masterDeck.group.add(c);
        }
        p.maxHealth=66;p.currentHealth=cfg.get("hp").getAsInt();p.gold=99;p.healthBarUpdatedEvent();
        boolean boss=cfg.get("heart").getAsBoolean();
        AbstractDungeon.actNum=4;AbstractDungeon.floorNum=boss?55:54;
        MapRoomNode node=new MapRoomNode(3,boss?3:2);
        if(boss){AbstractDungeon.bossKey="The Heart";node.room=new MonsterRoomBoss();}
        else node.room=new MonsterRoomElite();
        AbstractDungeon.closeCurrentScreen();AbstractDungeon.previousScreen=AbstractDungeon.CurrentScreen.NONE;AbstractDungeon.screen=AbstractDungeon.CurrentScreen.NONE;AbstractDungeon.isScreenUp=false;
        AbstractDungeon.nextRoom=node;CardCrawlGame.dungeon.nextRoomTransition();
    }
}
