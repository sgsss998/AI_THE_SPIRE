package r7.discoveryedges;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.core.*;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import com.megacrit.cardcrawl.monsters.exordium.*;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.potions.*;
import com.megacrit.cardcrawl.powers.WeakPower;
import com.megacrit.cardcrawl.random.Random;
import com.megacrit.cardcrawl.relics.ToyOrnithopter;
import com.megacrit.cardcrawl.rooms.*;
import java.nio.file.*;

@SpirePatch(clz=AbstractDungeon.class,method="update")
public class OfferRoom {
    static int stage;
    static JsonObject plan;
    public static void Postfix(AbstractDungeon ignored) throws Exception {
        if(stage==2 || Settings.seed==null || AbstractDungeon.currMapNode==null || AbstractDungeon.getCurrRoom()==null)return;
        if(plan==null)plan=new JsonParser().parse(new String(Files.readAllBytes(Paths.get(System.getProperty("r7.offeredges"),"plan")),"UTF-8")).getAsJsonObject();
        AbstractPlayer player=AbstractDungeon.player;
        if(player==null || player.chosenClass!=AbstractPlayer.PlayerClass.THE_SILENT || AbstractDungeon.ascensionLevel!=20
            || Settings.seed.longValue()!=plan.get("seed").getAsLong())return;
        boolean bronze=plan.get("index").getAsInt()==1008;
        if(stage==0 && AbstractDungeon.getCurrRoom() instanceof NeowRoom){
            stage=1;
            AbstractDungeon.floorNum=bronze?32:2;
            AbstractDungeon.monsterList.clear();AbstractDungeon.monsterList.add(bronze?"Automaton":"Small Slimes");
            MapRoomNode node=new MapRoomNode(3,2);node.room=new MonsterRoom();
            AbstractDungeon.closeCurrentScreen();AbstractDungeon.previousScreen=AbstractDungeon.CurrentScreen.NONE;
            AbstractDungeon.screen=AbstractDungeon.CurrentScreen.NONE;AbstractDungeon.isScreenUp=false;
            AbstractDungeon.nextRoom=node;CardCrawlGame.dungeon.nextRoomTransition();return;
        }
        AbstractRoom room=AbstractDungeon.getCurrRoom();
        if(stage!=1 || room.phase!=AbstractRoom.RoomPhase.COMBAT || room.monsters==null || player.hand.size()<7)return;
        stage=2;
        player.currentHealth=bronze?12:56;player.maxHealth=66;player.healthBarUpdatedEvent();
        if(!bronze){
            new ToyOrnithopter().instantObtain(player,player.relics.size(),false);
            room.monsters.monsters.clear();
            AbstractMonster left=new AcidSlime_S(-250,0,0),right=new SpikeSlime_M(40,0);
            room.monsters.monsters.add(left);room.monsters.monsters.add(right);room.monsters.init();
            left.maxHealth=10;left.currentHealth=4;left.powers.clear();left.powers.add(new WeakPower(left,1,false));
            right.maxHealth=30;right.currentHealth=30;right.powers.clear();
        }else{
            AbstractMonster boss=room.monsters.monsters.get(0);
            if(room.monsters.monsters.size()!=1 || !(boss instanceof com.megacrit.cardcrawl.monsters.city.BronzeAutomaton))throw new IllegalStateException("Unexpected native Bronze opening");
            boss.currentHealth=259;boss.maxHealth=320;
        }
        for(AbstractMonster m:room.monsters.monsters){m.currentBlock=0;m.createIntent();m.healthBarUpdatedEvent();}
        player.hand.clear();if(!bronze)player.hand.group.add(CardLibrary.getCopy("Strike_G"));
        for(JsonElement id:plan.getAsJsonArray("hand"))player.hand.group.add(CardLibrary.getCopy(id.getAsString()));
        player.hand.refreshHandLayout();player.hand.applyPowers();
        player.potions.clear();player.potionSlots=2;player.potions.add(new PotionSlot(0));player.potions.add(new PotionSlot(1));player.obtainPotion(0,new SkillPotion());
        JsonArray words=plan.getAsJsonArray("rng");Random rng=new Random(1L);
        rng.random.setState(Long.parseUnsignedLong(words.get(0).getAsString()),Long.parseUnsignedLong(words.get(1).getAsString()));
        rng.counter=words.get(2).getAsInt();AbstractDungeon.cardRandomRng=rng;
    }
}
