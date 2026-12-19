package r7.threekeys;
import java.nio.file.*;
import com.google.gson.*;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.core.*;
import com.megacrit.cardcrawl.dungeons.*;
import com.megacrit.cardcrawl.helpers.*;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.monsters.*;
import com.megacrit.cardcrawl.potions.PotionSlot;
import com.megacrit.cardcrawl.relics.*;
import com.megacrit.cardcrawl.rooms.*;
import com.megacrit.cardcrawl.neow.NeowRoom;
import java.util.ArrayList;

@SpirePatch(clz=AbstractDungeon.class,method="update")
public class NativeTwins {
    static int stage=0;static Path root;static JsonObject pos;static JsonObject uuids=new JsonObject();
    static void restore(CardGroup group,JsonArray rows){
        group.clear();for(JsonElement el:rows){JsonArray x=el.getAsJsonArray();
            AbstractCard c=CardLibrary.getCopy(x.get(0).getAsString(),x.get(2).getAsInt(),x.get(6).getAsInt());
            c.costForTurn=x.get(4).getAsInt();c.freeToPlayOnce=x.get(5).getAsInt()!=0;
            group.group.add(c);uuids.addProperty(c.uuid.toString(),x.get(1).getAsInt());
        }
    }
    public static void Postfix(AbstractDungeon ignored)throws Exception{
        if(stage==2||Settings.seed==null||AbstractDungeon.getCurrMapNode()==null)return;
        if(pos==null){root=Paths.get(System.getProperty("spire.r7.endgame"));pos=new JsonParser().parse(new String(Files.readAllBytes(root.resolve("position")),"UTF-8")).getAsJsonObject();}
        AbstractPlayer p=AbstractDungeon.player;
        if(p==null||p.chosenClass!=AbstractPlayer.PlayerClass.THE_SILENT||AbstractDungeon.ascensionLevel!=20||!Long.toUnsignedString(Settings.seed).equals(pos.get("seed").getAsString()))return;
        if(stage==0&&AbstractDungeon.getCurrRoom() instanceof NeowRoom){
            stage=1;AbstractDungeon.actNum=2;CardCrawlGame.dungeon=new TheBeyond(p,new ArrayList<String>());
            p.relics.clear();for(JsonElement el:pos.getAsJsonArray("relics")){JsonArray r=el.getAsJsonArray();
                AbstractRelic rel=RelicLibrary.getRelic(r.get(0).getAsString()).makeCopy();
                if(!rel.relicId.equals(r.get(0).getAsString()))throw new IllegalStateException("Unknown relic "+r);
                rel.instantObtain(p,p.relics.size(),false);rel.counter=r.get(1).getAsInt();
            }
            p.potions.clear();p.potionSlots=2;p.potions.add(new PotionSlot(0));p.potions.add(new PotionSlot(1));
            p.masterDeck.clear();for(JsonElement el:pos.getAsJsonArray("master")){JsonArray c=el.getAsJsonArray();p.masterDeck.group.add(CardLibrary.getCopy(c.get(0).getAsString(),c.get(1).getAsInt(),0));}
            p.energy.energyMaster=4;p.maxHealth=pos.getAsJsonArray("stats").get(1).getAsInt();p.currentHealth=pos.getAsJsonArray("stats").get(0).getAsInt();p.gold=pos.getAsJsonArray("stats").get(2).getAsInt();p.healthBarUpdatedEvent();
            Settings.hasRubyKey=true;Settings.hasEmeraldKey=true;Settings.hasSapphireKey=true;
            AbstractDungeon.floorNum=50;AbstractDungeon.actNum=3;AbstractDungeon.bossKey="Donu and Deca";
            AbstractDungeon.bossList.clear();AbstractDungeon.bossList.add("Donu and Deca");
            MapRoomNode node=new MapRoomNode(3,15);node.room=new MonsterRoomBoss();
            AbstractDungeon.closeCurrentScreen();AbstractDungeon.previousScreen=AbstractDungeon.CurrentScreen.NONE;AbstractDungeon.screen=AbstractDungeon.CurrentScreen.NONE;AbstractDungeon.isScreenUp=false;
            AbstractDungeon.nextRoom=node;CardCrawlGame.dungeon.nextRoomTransition();return;
        }
        if(stage!=1||AbstractDungeon.getCurrRoom().phase!=AbstractRoom.RoomPhase.COMBAT||p.hand.size()!=7||AbstractDungeon.getMonsters().monsters.size()!=2)return;
        stage=2;
        restore(p.hand,pos.getAsJsonArray("hand"));restore(p.drawPile,pos.getAsJsonArray("draw"));restore(p.discardPile,pos.getAsJsonArray("discard"));restore(p.exhaustPile,pos.getAsJsonArray("exhaust"));
        p.hand.refreshHandLayout();p.hand.applyPowers();
        Files.write(root.resolve("uuid-map"),uuids.toString().getBytes("UTF-8"));
    }
}
