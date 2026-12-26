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
import com.megacrit.cardcrawl.potions.*;
import com.megacrit.cardcrawl.powers.*;
import com.megacrit.cardcrawl.actions.GameActionManager;
import com.megacrit.cardcrawl.ui.panels.EnergyPanel;
import java.lang.reflect.Method;
import com.megacrit.cardcrawl.relics.*;
import com.megacrit.cardcrawl.rooms.*;
import com.megacrit.cardcrawl.neow.NeowRoom;
import java.util.ArrayList;

@SpirePatch(clz=AbstractDungeon.class,method="update")
public class NativeCultists {
    static int stage=0;static Path root;static JsonObject pos;static JsonObject uuids=new JsonObject();
    static void restore(CardGroup group,JsonArray rows){
        group.clear();for(JsonElement el:rows){JsonArray x=el.getAsJsonArray();
            AbstractCard c=CardLibrary.getCopy(x.get(0).getAsString(),x.get(2).getAsInt(),x.get(6).getAsInt());
            c.costForTurn=x.get(4).getAsInt();c.freeToPlayOnce=x.get(5).getAsInt()!=0;
            group.group.add(c);uuids.addProperty(c.uuid.toString(),x.get(1).getAsInt());
        }
    }
    static void powers(AbstractPlayer p, AbstractMonster m, JsonObject values)throws Exception{
        AbstractCreature body=m==null?p:m;body.powers.clear();
        for(java.util.Map.Entry<String,JsonElement> entry:values.entrySet()){
            String key=entry.getKey().toUpperCase();int amount=entry.getValue().getAsInt();
            AbstractPower power;
            switch(key){
                case "DEXTERITY":power=new DexterityPower(body,amount);break;
                case "THORNS":power=new ThornsPower(body,amount);break;
                case "NOXIOUS_FUMES":power=new NoxiousFumesPower(body,amount);break;
                case "RETAIN_CARDS":power=new RetainCardPower(body,amount);break;
                case "WRAITH_FORM":power=new WraithFormPower(body,-amount);break;
                case "WEAK":power=new WeakPower(body,amount,false);break;
                case "STRENGTH":power=new StrengthPower(body,amount);break;
                case "RITUAL":power=new RitualPower(body,amount,false);
                    java.lang.reflect.Field ritual=RitualPower.class.getDeclaredField("skipFirst");
                    ritual.setAccessible(true);ritual.setBoolean(power,false);break;
                case "POISON":power=new PoisonPower(body,p,amount);break;
                case "REGEN":power=new RegenerateMonsterPower(m,amount);break;
                case "CURIOSITY":power=new CuriosityPower(body,amount);break;
                default:throw new IllegalStateException("Unknown original power "+key);
            }
            body.addPower(power);
        }
        java.util.Collections.sort(body.powers);
    }
    public static void Postfix(AbstractDungeon ignored)throws Exception{
        if(stage==2||Settings.seed==null||AbstractDungeon.getCurrMapNode()==null)return;
        if(pos==null){root=Paths.get(System.getProperty("spire.r7.cultist"));pos=new JsonParser().parse(new String(Files.readAllBytes(root.resolve("position")),"UTF-8")).getAsJsonObject();}
        AbstractPlayer p=AbstractDungeon.player;
        if(p==null||p.chosenClass!=AbstractPlayer.PlayerClass.THE_SILENT||AbstractDungeon.ascensionLevel!=20||!Long.toUnsignedString(Settings.seed).equals(pos.get("seed").getAsString()))return;
        if(stage==0&&AbstractDungeon.getCurrRoom() instanceof NeowRoom){
            stage=1;AbstractDungeon.actNum=2;CardCrawlGame.dungeon=new TheBeyond(p,new ArrayList<String>());
            p.relics.clear();for(JsonElement el:pos.getAsJsonArray("relics")){JsonArray r=el.getAsJsonArray();
                AbstractRelic rel=RelicLibrary.getRelic(r.get(0).getAsString()).makeCopy();
                if(!rel.relicId.equals(r.get(0).getAsString()))throw new IllegalStateException("Unknown relic "+r);
                rel.instantObtain(p,p.relics.size(),false);rel.counter=r.get(1).getAsInt();
            }
            p.potions.clear();p.potionSlots=2;p.potions.add(new PotionSlot(0));p.potions.add(new PotionSlot(1));p.obtainPotion(0,new FairyPotion());p.obtainPotion(1,new DexterityPotion());
            p.masterDeck.clear();for(JsonElement el:pos.getAsJsonArray("master")){JsonArray c=el.getAsJsonArray();p.masterDeck.group.add(CardLibrary.getCopy(c.get(0).getAsString(),c.get(1).getAsInt(),0));}
            p.energy.energyMaster=4;p.maxHealth=pos.getAsJsonArray("hp").get(1).getAsInt();p.currentHealth=pos.getAsJsonArray("hp").get(0).getAsInt();p.gold=pos.getAsJsonArray("hp").get(2).getAsInt();p.healthBarUpdatedEvent();
            Settings.hasRubyKey=true;Settings.hasEmeraldKey=true;Settings.hasSapphireKey=true;
            AbstractDungeon.floorNum=49;AbstractDungeon.actNum=3;AbstractDungeon.bossKey="Awakened One";
            AbstractDungeon.bossList.clear();AbstractDungeon.bossList.add("Awakened One");
            MapRoomNode node=new MapRoomNode(3,15);node.room=new MonsterRoomBoss();
            AbstractDungeon.closeCurrentScreen();AbstractDungeon.previousScreen=AbstractDungeon.CurrentScreen.NONE;AbstractDungeon.screen=AbstractDungeon.CurrentScreen.NONE;AbstractDungeon.isScreenUp=false;
            AbstractDungeon.nextRoom=node;CardCrawlGame.dungeon.nextRoomTransition();return;
        }
        if(stage!=1||AbstractDungeon.getCurrRoom().phase!=AbstractRoom.RoomPhase.COMBAT||p.hand.size()!=7||AbstractDungeon.getMonsters().monsters.size()!=3)return;
        stage=2;
        p.currentBlock=pos.getAsJsonArray("resources").get(0).getAsInt();EnergyPanel.setEnergy(pos.getAsJsonArray("resources").get(1).getAsInt());
        powers(p,null,pos.getAsJsonObject("powers"));GameActionManager.turn=pos.get("turn").getAsInt()+1;
        GameActionManager.totalDiscardedThisTurn=pos.getAsJsonArray("counters").get(0).getAsInt();
        for(int i=0;i<3;i++){
            AbstractMonster m=AbstractDungeon.getMonsters().monsters.get(i);
            JsonObject z=pos.getAsJsonArray("monsters").get(i).getAsJsonObject();
            m.maxHealth=z.get("max").getAsInt();m.currentHealth=z.get("hp").getAsInt();m.currentBlock=z.get("block").getAsInt();
            powers(p,m,z.getAsJsonObject("powers"));
            Method move=AbstractMonster.class.getDeclaredMethod("setMove",byte.class,AbstractMonster.Intent.class,int.class,int.class,boolean.class);
            move.setAccessible(true);move.invoke(m,(byte)(i<2?1:2),AbstractMonster.Intent.ATTACK,6,i<2?1:4,i==2);
            if(i==2){java.lang.reflect.Field flag=m.getClass().getDeclaredField("firstTurn");flag.setAccessible(true);flag.setBoolean(m,false);}
            m.createIntent();m.applyPowers();m.healthBarUpdatedEvent();
        }
        restore(p.hand,pos.getAsJsonArray("slots"));restore(p.drawPile,pos.getAsJsonArray("draw"));restore(p.discardPile,pos.getAsJsonArray("discard"));restore(p.exhaustPile,pos.getAsJsonArray("exhaust"));
        p.hand.refreshHandLayout();p.hand.applyPowers();
        Files.write(root.resolve("uuid-map"),uuids.toString().getBytes("UTF-8"));
    }
}
