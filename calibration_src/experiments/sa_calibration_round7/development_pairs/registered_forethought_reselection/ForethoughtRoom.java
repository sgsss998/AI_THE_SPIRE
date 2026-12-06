package r7.forethought;
import java.nio.file.*;
import java.util.UUID;
import com.google.gson.*;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.core.*;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import com.megacrit.cardcrawl.monsters.exordium.Sentry;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.potions.PotionSlot;
import com.megacrit.cardcrawl.powers.*;
import com.megacrit.cardcrawl.relics.*;
import com.megacrit.cardcrawl.rooms.*;
import com.megacrit.cardcrawl.ui.panels.EnergyPanel;

@SpirePatch(clz=AbstractDungeon.class,method="update")
public class ForethoughtRoom {
    static Path root;
    static JsonObject plan;
    static int stage, tick;
    static void restore(CardGroup pile,JsonArray src){
        pile.clear();
        for(JsonElement item:src){
            JsonObject v=item.getAsJsonObject();
            AbstractCard c=CardLibrary.getCopy(v.get("id").getAsString(),v.get("upgrades").getAsInt(),0);
            c.uuid=UUID.fromString(v.get("uuid").getAsString());
            c.costForTurn=v.get("cost").getAsInt();pile.group.add(c);
        }
    }
    static JsonArray cards(CardGroup group){
        JsonArray arr=new JsonArray();
        for(AbstractCard c:group.group){
            JsonArray row=new JsonArray();row.add(c.uuid.toString());row.add(c.cardID);row.add(c.timesUpgraded);row.add(c.costForTurn);row.add(c.freeToPlayOnce);arr.add(row);
        }
        return arr;
    }
    static void witness(AbstractPlayer p)throws Exception{
        JsonObject w=new JsonObject();w.addProperty("tick",++tick);w.addProperty("ui",AbstractDungeon.screen.name());
        w.add("hand",cards(p.hand));w.add("draw",cards(p.drawPile));w.add("discard",cards(p.discardPile));w.add("exhaust",cards(p.exhaustPile));
        CardGroup selected=AbstractDungeon.handCardSelectScreen.selectedCards;w.add("selected",cards(selected));
        if(!selected.isEmpty()){AbstractCard c=selected.group.get(0);JsonArray xy=new JsonArray();xy.add(Math.round(c.hb.cX/Settings.scale));xy.add(Math.round((Settings.HEIGHT-c.hb.cY)/Settings.scale));w.add("hit",xy);}
        if(tick%3!=0)return;
        Path dest=root.resolve("witness"),temp=root.resolve("witness.tmp");Files.write(temp,w.toString().getBytes("UTF-8"));Files.move(temp,dest,StandardCopyOption.REPLACE_EXISTING);
    }
    public static void Postfix(AbstractDungeon dungeon)throws Exception{
        String config=System.getProperty("r7.foret");if(config==null || Settings.seed==null || AbstractDungeon.currMapNode==null || AbstractDungeon.getCurrRoom()==null)return;
        if(root==null){root=Paths.get(config);plan=new JsonParser().parse(new String(Files.readAllBytes(root.resolve("plan")),"UTF-8")).getAsJsonObject();}
        AbstractPlayer p=AbstractDungeon.player;if(p==null||p.chosenClass!=AbstractPlayer.PlayerClass.THE_SILENT||AbstractDungeon.ascensionLevel!=20||Settings.seed.longValue()!=plan.get("seed").getAsLong())return;
        JsonObject g=plan.getAsJsonObject("game"),combat=g.getAsJsonObject("combat_state"),player=combat.getAsJsonObject("player");
        if(stage==0 && AbstractDungeon.getCurrRoom() instanceof NeowRoom){
            stage=1;AbstractDungeon.floorNum=g.get("floor").getAsInt()-1;AbstractDungeon.eliteMonsterList.clear();AbstractDungeon.eliteMonsterList.add("3 Sentries");
            MapRoomNode node=new MapRoomNode(3,2);node.room=new MonsterRoomElite();AbstractDungeon.closeCurrentScreen();
            AbstractDungeon.previousScreen=AbstractDungeon.CurrentScreen.NONE;AbstractDungeon.screen=AbstractDungeon.CurrentScreen.NONE;AbstractDungeon.isScreenUp=false;
            AbstractDungeon.nextRoom=node;CardCrawlGame.dungeon.nextRoomTransition();return;
        }
        AbstractRoom room=AbstractDungeon.getCurrRoom();
        if(stage==1 && room.phase==AbstractRoom.RoomPhase.COMBAT && room.monsters!=null && p.hand.size()>=7){
            stage=2;p.currentHealth=g.get("current_hp").getAsInt();p.maxHealth=g.get("max_hp").getAsInt();p.gold=g.get("gold").getAsInt();p.powers.clear();p.relics.clear();
            new SnakeRing().instantObtain(p,0,false);new SneckoSkull().instantObtain(p,1,false);
            p.potions.clear();p.potionSlots=2;p.potions.add(new PotionSlot(0));p.potions.add(new PotionSlot(1));
            p.currentBlock=player.get("block").getAsInt();EnergyPanel.totalCount=player.get("energy").getAsInt();
            AbstractDungeon.actionManager.turn=combat.get("turn").getAsInt();
            for(int k=0;k<room.monsters.monsters.size();k++){
                AbstractMonster m=room.monsters.monsters.get(k);JsonObject x=combat.getAsJsonArray("monsters").get(k).getAsJsonObject();
                if(!(m instanceof Sentry))throw new IllegalStateException("Different room");m.currentHealth=x.get("current_hp").getAsInt();m.maxHealth=x.get("max_hp").getAsInt();m.currentBlock=x.get("block").getAsInt();m.powers.clear();
                for(JsonElement obj:x.getAsJsonArray("powers")){JsonObject power=obj.getAsJsonObject();int n=power.get("amount").getAsInt();String id=power.get("id").getAsString();
                    if(id.equals("Artifact"))m.addPower(new ArtifactPower(m,n));else if(id.equals("Weakened"))m.addPower(new WeakPower(m,n,false));else throw new IllegalStateException(id);}
                m.healthBarUpdatedEvent();
            }
            p.healthBarUpdatedEvent();restore(p.hand,combat.getAsJsonArray("hand"));restore(p.drawPile,combat.getAsJsonArray("draw_pile"));restore(p.discardPile,combat.getAsJsonArray("discard_pile"));restore(p.exhaustPile,combat.getAsJsonArray("exhaust_pile"));
            p.hand.refreshHandLayout();p.hand.applyPowers();
        }
        if(stage==2)witness(p);
    }
}
