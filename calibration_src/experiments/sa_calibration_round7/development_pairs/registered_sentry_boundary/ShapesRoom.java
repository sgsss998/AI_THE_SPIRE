package r7.registeredshapes;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.actions.GameActionManager;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.core.*;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.*;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.monsters.*;
import com.megacrit.cardcrawl.monsters.exordium.*;
import com.megacrit.cardcrawl.monsters.beyond.*;
import java.lang.reflect.*;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.potions.*;
import com.megacrit.cardcrawl.powers.*;
import com.megacrit.cardcrawl.relics.*;
import com.megacrit.cardcrawl.rooms.*;
import com.megacrit.cardcrawl.ui.panels.EnergyPanel;
import java.nio.file.*;

@SpirePatch(clz=AbstractDungeon.class,method="update")
public class ShapesRoom {
    static int stage;static JsonObject plan;
    static void pile(CardGroup pile,JsonArray list){
        pile.clear();
        for(JsonElement e:list){
            JsonArray r=e.getAsJsonArray();AbstractCard c=CardLibrary.getCopy(r.get(0).getAsString(),r.get(2).getAsInt(),0);
            c.cost=r.get(3).getAsInt();c.costForTurn=r.get(4).getAsInt();c.freeToPlayOnce=r.get(5).getAsInt()!=0;pile.group.add(c);
        }
    }
    static AbstractPower power(AbstractCreature owner,String id,int amount){
        switch(id){
        case "ENERGIZED":return new EnergizedPower(owner,amount);
        case "INTANGIBLE":return new IntangiblePlayerPower(owner,amount);
        case "CHOKED":return new ChokePower(owner,amount);
        case "POISON":return new PoisonPower(owner,AbstractDungeon.player,amount);
        case "NOXIOUS_FUMES":return new NoxiousFumesPower(owner,amount);
        case "BUFFER":return new BufferPower(owner,amount);
        case "DEXTERITY":return new DexterityPower(owner,amount);
        case "CURL_UP":return new CurlUpPower(owner,amount);
        case "WEAK":return new WeakPower(owner,amount,false);
        case "VULNERABLE":return new VulnerablePower(owner,amount,false);
        case "STRENGTH":return new StrengthPower(owner,amount);
        case "THORNS":return new ThornsPower(owner,amount);
        case "SPORE_CLOUD":return new SporeCloudPower(owner,amount);
        case "THIEVERY":return new ThieveryPower(owner,amount);
        default:throw new IllegalArgumentException(id);
        }
    }
    static void restoreMove(Sentry monster, JsonObject position) throws Exception {
        boolean attacks = position.get("move_name").getAsString().equals("SENTRY_BEAM");
        monster.moveHistory.clear();
        monster.moveHistory.add((byte)(attacks ? 3 : 4));
        Method set;
        if (attacks) {
            set = AbstractMonster.class.getDeclaredMethod("setMove", byte.class, AbstractMonster.Intent.class, int.class);
            set.setAccessible(true);
            set.invoke(monster, (byte)4, AbstractMonster.Intent.ATTACK, monster.damage.get(0).base);
        } else {
            set = AbstractMonster.class.getDeclaredMethod("setMove", byte.class, AbstractMonster.Intent.class);
            set.setAccessible(true);
            set.invoke(monster, (byte)3, AbstractMonster.Intent.DEBUFF);
        }
    }
    static com.megacrit.cardcrawl.random.Random words(JsonArray w){
        com.megacrit.cardcrawl.random.Random r=new com.megacrit.cardcrawl.random.Random(1L);
        r.random.setState(Long.parseUnsignedLong(w.get(0).getAsString()),Long.parseUnsignedLong(w.get(1).getAsString()));r.counter=w.get(2).getAsInt();return r;
    }
    public static void Postfix(AbstractDungeon dungeon)throws Exception{
        String path=System.getProperty("r7.shapes");
        if(stage==2||path==null||Settings.seed==null||AbstractDungeon.currMapNode==null||AbstractDungeon.getCurrRoom()==null)return;
        Path dir=Paths.get(path);
        if(plan==null)plan=new JsonParser().parse(new String(Files.readAllBytes(dir.resolve("plan")),"UTF-8")).getAsJsonObject();
        AbstractPlayer p=AbstractDungeon.player;
        if(p==null||Settings.seed.longValue()!=Long.parseUnsignedLong(plan.get("seed").getAsString())||AbstractDungeon.ascensionLevel!=20)return;
        if(stage==0&&AbstractDungeon.getCurrRoom() instanceof NeowRoom){
            stage=1;AbstractDungeon.actNum=1;AbstractDungeon.floorNum=plan.get("floor").getAsInt()-1;AbstractDungeon.eliteMonsterList.clear();AbstractDungeon.eliteMonsterList.add("3 Sentries");
            MapRoomNode node=new MapRoomNode(3,2);node.room=new MonsterRoomElite();AbstractDungeon.closeCurrentScreen();
            AbstractDungeon.previousScreen=AbstractDungeon.CurrentScreen.NONE;AbstractDungeon.screen=AbstractDungeon.CurrentScreen.NONE;
            AbstractDungeon.isScreenUp=false;AbstractDungeon.nextRoom=node;CardCrawlGame.dungeon.nextRoomTransition();return;
        }
        AbstractRoom room=AbstractDungeon.getCurrRoom();
        if(stage!=1||room.phase!=AbstractRoom.RoomPhase.COMBAT||room.monsters==null||p.hand.size()<7)return;
        stage=2;JsonArray actors=plan.getAsJsonArray("actors");
        room.monsters.monsters.clear();
        for(int j=0;j<actors.size();j++)room.monsters.monsters.add(new Sentry(-300+180*j,0));
        room.monsters.init();
        for(int j=0;j<actors.size();j++){
            JsonObject row=actors.get(j).getAsJsonObject();AbstractMonster m=room.monsters.monsters.get(j);
            m.maxHealth=row.get("max").getAsInt();m.currentHealth=row.get("hp").getAsInt();m.currentBlock=row.get("block").getAsInt();
            m.powers.clear();for(java.util.Map.Entry<String,JsonElement> kv:row.getAsJsonObject("powers").entrySet())m.powers.add(power(m,kv.getKey(),kv.getValue().getAsInt()));
            if(m.currentHealth==0){m.isDying=true;m.isDead=true;m.powers.clear();m.hideHealthBar();}
            restoreMove((Sentry)m,plan.getAsJsonArray("moves").get(j).getAsJsonObject());m.applyPowers();m.createIntent();m.healthBarUpdatedEvent();
        }
        JsonArray stats=plan.getAsJsonArray("stats");p.currentHealth=stats.get(0).getAsInt();p.maxHealth=stats.get(1).getAsInt();p.gold=stats.get(2).getAsInt();
        p.currentBlock=plan.get("block").getAsInt();p.powers.clear();
        for(java.util.Map.Entry<String,JsonElement> kv:plan.getAsJsonObject("powers").entrySet())p.powers.add(power(p,kv.getKey(),kv.getValue().getAsInt()));
        p.relics.clear();for(JsonElement el:plan.getAsJsonArray("held")){
            JsonArray entry=el.getAsJsonArray();AbstractRelic r=RelicLibrary.getRelic(entry.get(0).getAsString()).makeCopy();
            r.instantObtain(p,p.relics.size(),false);r.counter=entry.get(1).getAsInt();
        }
        p.potions.clear();p.potionSlots=2;int slot=0;
        for(JsonElement el:plan.getAsJsonArray("belt")){p.potions.add(new PotionSlot(slot));if(!el.isJsonNull())p.obtainPotion(slot,PotionHelper.getPotion(el.getAsString()));slot++;}
        JsonArray piles=plan.getAsJsonArray("piles");pile(p.hand,piles.get(0).getAsJsonArray());pile(p.discardPile,piles.get(1).getAsJsonArray());
        pile(p.drawPile,piles.get(2).getAsJsonArray());pile(p.exhaustPile,plan.getAsJsonArray("exhaust"));
        p.energy.energyMaster=plan.get("base_energy").getAsInt();p.energy.prep();GameActionManager.turn=plan.get("turn").getAsInt();EnergyPanel.totalCount=plan.get("energy").getAsInt();
        JsonArray sw=plan.getAsJsonArray("shuffle");com.megacrit.cardcrawl.random.Random sr=new com.megacrit.cardcrawl.random.Random(1L);
        sr.random.setState(Long.parseUnsignedLong(sw.get(0).getAsString()),Long.parseUnsignedLong(sw.get(1).getAsString()));
        sr.counter=sw.get(2).getAsInt();AbstractDungeon.shuffleRng=sr;
        AbstractDungeon.aiRng=words(plan.getAsJsonArray("ai"));AbstractDungeon.cardRandomRng=words(plan.getAsJsonArray("card"));p.hand.refreshHandLayout();p.hand.applyPowers();p.healthBarUpdatedEvent();Files.write(dir.resolve("ready"),new byte[]{1});
    }
}
