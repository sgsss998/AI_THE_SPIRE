package r7.specimendiscard;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.actions.*;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import com.megacrit.cardcrawl.powers.*;
import com.megacrit.cardcrawl.rooms.AbstractRoom;
import com.megacrit.cardcrawl.ui.panels.EnergyPanel;
import java.nio.file.*;
import java.util.*;

@SpirePatch(clz=AbstractDungeon.class,method="update")
public class DescendantPosition {
    static boolean ready;
    static String prior="";
    static JsonArray called=new JsonArray();
    @SpirePatch(clz=com.megacrit.cardcrawl.relics.TheSpecimen.class,method="onMonsterDeath")
    public static class DeathNotice{
        public static void Prefix(com.megacrit.cardcrawl.relics.TheSpecimen relic, AbstractMonster target){if(ready)called.add(target.id);}
    }
    static com.megacrit.cardcrawl.random.Random rng(JsonArray words){
        com.megacrit.cardcrawl.random.Random r=new com.megacrit.cardcrawl.random.Random(1L);
        r.counter=words.get(0).getAsInt();r.random.setState(Long.parseUnsignedLong(words.get(1).getAsString()),Long.parseUnsignedLong(words.get(2).getAsString()));return r;
    }
    static JsonArray rngState(com.megacrit.cardcrawl.random.Random r){
        JsonArray arr=new JsonArray();arr.add(r.counter);arr.add(Long.toUnsignedString(r.random.getState(0)));arr.add(Long.toUnsignedString(r.random.getState(1)));return arr;
    }
    static Map<UUID,Integer> positions=new HashMap<>();
    static JsonArray cards(CardGroup g){
        JsonArray arr=new JsonArray();
        for(AbstractCard c:g.group){JsonArray row=new JsonArray();
            row.add(c.cardID);row.add(c.timesUpgraded);row.add(c.uuid.toString());
            row.add(positions.containsKey(c.uuid)?positions.get(c.uuid):-1);row.add(c.costForTurn);arr.add(row);}
        return arr;
    }
    static void restore(CardGroup pile,JsonArray rows){
        pile.clear();
        for(JsonElement el:rows){JsonArray row=el.getAsJsonArray();
            AbstractCard c=CardLibrary.getCopy(row.get(0).getAsString(),row.get(2).getAsInt(),0);
            c.costForTurn=row.get(4).getAsInt();c.freeToPlayOnce=row.get(5).getAsInt()!=0;
            positions.put(c.uuid,row.get(1).getAsInt());pile.group.add(c);}
    }
    public static void Postfix(AbstractDungeon dungeon)throws Exception{
        Path root=Paths.get(System.getProperty("r7.split.threshold"));
        if(!Files.exists(root.resolve("restore")))return;
        AbstractRoom room=AbstractDungeon.getCurrRoom();AbstractPlayer p=AbstractDungeon.player;
        if(room.monsters==null||(!ready&&room.monsters.monsters.size()!=3))return;
        if(!ready){
            AbstractMonster left=room.monsters.monsters.get(0),parent=room.monsters.monsters.get(1),right=room.monsters.monsters.get(2);
            if(!left.id.equals("SpikeSlime_L")||!right.id.equals("AcidSlime_L")||!parent.id.equals("SlimeBoss")||!parent.isDeadOrEscaped()||left.maxHealth!=61||right.maxHealth!=61)
                throw new IllegalStateException("Missing original split");
            JsonObject cfg=new JsonParser().parse(new String(Files.readAllBytes(root.resolve("plan")),"UTF-8")).getAsJsonObject();
            JsonArray stats=cfg.getAsJsonArray("stats"),vitals=cfg.getAsJsonArray("vitals");
            p.currentHealth=stats.get(0).getAsInt();p.maxHealth=stats.get(1).getAsInt();p.gold=stats.get(2).getAsInt();
            p.currentBlock=vitals.get(0).getAsInt();EnergyPanel.setEnergy(vitals.get(1).getAsInt());
            AbstractDungeon.actionManager.turn=vitals.get(2).getAsInt()+1;
            p.powers.clear();p.powers.add(new FrailPower(p,cfg.getAsJsonObject("player_flags").get("status_frail").getAsInt(),false));p.healthBarUpdatedEvent();
            for(int i:new int[]{0,2}){
                AbstractMonster m=room.monsters.monsters.get(i);
                JsonObject row=cfg.getAsJsonArray("powers").get(i).getAsJsonObject();
                m.currentHealth=row.get("hp").getAsInt();m.currentBlock=row.get("block").getAsInt();m.powers.clear();
                if(row.getAsJsonObject("powers").has("WEAK"))m.powers.add(new WeakPower(m,row.getAsJsonObject("powers").get("WEAK").getAsInt(),false));
                if(i==0)m.setMove((byte)3,AbstractMonster.Intent.UNKNOWN);
                else m.setMove((byte)4,AbstractMonster.Intent.DEBUFF);
                m.applyPowers();m.createIntent();m.healthBarUpdatedEvent();
            }
            int k=0;for(CardGroup pile:new CardGroup[]{p.hand,p.discardPile,p.drawPile,p.exhaustPile})
                restore(pile,cfg.getAsJsonArray("all_piles").get(k++).getAsJsonArray());
            p.masterDeck.clear();
            for(JsonElement e:cfg.getAsJsonArray("master_deck")){
                JsonArray c=e.getAsJsonArray();
                p.masterDeck.group.add(CardLibrary.getCopy(c.get(0).getAsString(),c.get(1).getAsInt(),0));
            }
            JsonObject w=cfg.getAsJsonObject("rng");
            AbstractDungeon.aiRng=rng(w.getAsJsonArray("ai"));AbstractDungeon.monsterHpRng=rng(w.getAsJsonArray("hp"));
            p.hand.refreshHandLayout();p.hand.applyPowers();ready=true;
        }
        JsonObject obj=new JsonObject();obj.addProperty("screen",AbstractDungeon.screen.name());
        obj.add("hand",cards(p.hand));obj.add("draw",cards(p.drawPile));obj.add("discard",cards(p.discardPile));obj.add("exhaust",cards(p.exhaustPile));
        obj.add("selected",cards(AbstractDungeon.handCardSelectScreen.selectedCards));obj.add("limbo",cards(p.limbo));obj.add("master",cards(p.masterDeck));
        JsonArray queue=new JsonArray();for(AbstractGameAction a:AbstractDungeon.actionManager.actions)queue.add(a.getClass().getSimpleName());
        obj.add("specimen_death",called);obj.add("ai",rngState(AbstractDungeon.aiRng));obj.add("hp_rng",rngState(AbstractDungeon.monsterHpRng));obj.add("queue",queue);obj.addProperty("current",AbstractDungeon.actionManager.currentAction==null?"":AbstractDungeon.actionManager.currentAction.getClass().getSimpleName());
        String str=obj.toString();if(prior.equals(str))return;prior=str;
        Path tmp=root.resolve("object.tmp");Files.write(tmp,str.getBytes("UTF-8"));Files.move(tmp,root.resolve("object"),StandardCopyOption.REPLACE_EXISTING);
    }
}
