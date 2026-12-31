package r7.discovery;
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
import com.megacrit.cardcrawl.random.Random;
import com.megacrit.cardcrawl.rooms.*;
import java.nio.file.*;

/** Set the opening position only. The retail engine handles the kill, potion and card selection. */
@SpirePatch(clz=AbstractDungeon.class,method="update")
public class SlimeOffer {
    static int stage;
    static JsonObject plan;
    public static void Postfix(AbstractDungeon dungeon) throws Exception {
        if(stage==2||Settings.seed==null||AbstractDungeon.currMapNode==null||AbstractDungeon.getCurrRoom()==null)return;
        if(plan==null){
            Path root=Paths.get(System.getProperty("r7.discovery"));
            plan=new JsonParser().parse(new String(Files.readAllBytes(root.resolve("plan")),"UTF-8")).getAsJsonObject();
        }
        AbstractPlayer p=AbstractDungeon.player;
        if(p==null||p.chosenClass!=AbstractPlayer.PlayerClass.THE_SILENT||AbstractDungeon.ascensionLevel!=20||Settings.seed.longValue()!=plan.get("seed").getAsLong())return;
        if(stage==0&&AbstractDungeon.getCurrRoom() instanceof NeowRoom){
            stage=1;AbstractDungeon.floorNum=2;AbstractDungeon.monsterList.clear();AbstractDungeon.monsterList.add("Small Slimes");
            MapRoomNode node=new MapRoomNode(3,2);node.room=new MonsterRoom();
            AbstractDungeon.closeCurrentScreen();AbstractDungeon.previousScreen=AbstractDungeon.CurrentScreen.NONE;
            AbstractDungeon.screen=AbstractDungeon.CurrentScreen.NONE;AbstractDungeon.isScreenUp=false;
            AbstractDungeon.nextRoom=node;CardCrawlGame.dungeon.nextRoomTransition();return;
        }
        AbstractRoom r=AbstractDungeon.getCurrRoom();
        if(stage!=1||r.phase!=AbstractRoom.RoomPhase.COMBAT||r.monsters==null||p.hand.size()<7)return;
        stage=2;
        r.monsters.monsters.clear();AbstractMonster left=new AcidSlime_S(-250,0,0),right=new SpikeSlime_M(40,0);
        r.monsters.monsters.add(left);r.monsters.monsters.add(right);r.monsters.init();
        left.maxHealth=10;left.currentHealth=4;right.maxHealth=33;right.currentHealth=33;
        for(AbstractMonster m:r.monsters.monsters){m.currentBlock=0;m.powers.clear();m.createIntent();m.healthBarUpdatedEvent();}
        p.hand.clear();p.hand.group.add(CardLibrary.getCopy("Strike_G"));p.hand.group.add(CardLibrary.getCopy("Defend_G"));
        p.hand.refreshHandLayout();p.hand.applyPowers();
        p.potions.clear();p.potionSlots=2;p.potions.add(new PotionSlot(0));p.potions.add(new PotionSlot(1));p.obtainPotion(0,new PowerPotion());
        JsonArray words=plan.getAsJsonArray("rng");
        Random rng=new Random(1L);rng.random.setState(Long.parseUnsignedLong(words.get(0).getAsString()),Long.parseUnsignedLong(words.get(1).getAsString()));
        rng.counter=words.get(2).getAsInt();AbstractDungeon.cardRandomRng=rng;
    }
}
