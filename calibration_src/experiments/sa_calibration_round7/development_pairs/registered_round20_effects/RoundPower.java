package r7.roundpower;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.actions.GameActionManager;
import com.megacrit.cardcrawl.actions.common.DrawCardAction;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.core.CardCrawlGame;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import com.megacrit.cardcrawl.powers.AbstractPower;
import com.megacrit.cardcrawl.random.Random;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;

@SpirePatch(clz=CardCrawlGame.class,method="update")
public class RoundPower {
    static int stage=0,ticks=0;
    static Path root;
    static JsonArray pile(CardGroup g){JsonArray a=new JsonArray();for(AbstractCard c:g.group){JsonArray r=new JsonArray();r.add(c.uuid.toString());r.add(c.cardID);r.add(c.costForTurn);a.add(r);}return a;}
    static JsonObject powers(java.util.List<AbstractPower> ps){JsonObject a=new JsonObject();for(AbstractPower p:ps)a.addProperty(p.ID,p.amount);return a;}
    static JsonArray random(Random x){JsonArray r=new JsonArray();r.add(Long.toUnsignedString(x.random.getState(0)));r.add(Long.toUnsignedString(x.random.getState(1)));r.add(x.counter);return r;}
    static void save(String label)throws Exception{
        AbstractPlayer p=AbstractDungeon.player;JsonObject r=new JsonObject();r.addProperty("phase",label);r.addProperty("tick",ticks);
        r.addProperty("hp",p.currentHealth);r.addProperty("block",p.currentBlock);r.addProperty("energy",com.megacrit.cardcrawl.ui.panels.EnergyPanel.totalCount);r.addProperty("turn",GameActionManager.turn);
        r.add("powers",powers(p.powers));r.add("hand",pile(p.hand));r.add("draw",pile(p.drawPile));r.add("discard",pile(p.discardPile));r.add("exhaust",pile(p.exhaustPile));
        r.add("ai",random(AbstractDungeon.aiRng));r.add("shuffle",random(AbstractDungeon.shuffleRng));r.add("card",random(AbstractDungeon.cardRandomRng));
        JsonArray monsters=new JsonArray();for(AbstractMonster m:AbstractDungeon.getCurrRoom().monsters.monsters){
            JsonObject z=new JsonObject();z.addProperty("id",m.id);z.addProperty("identity",System.identityHashCode(m));z.addProperty("hp",m.currentHealth);z.addProperty("maximum",m.maxHealth);
            z.addProperty("block",m.currentBlock);z.addProperty("intent",m.intent.name());z.addProperty("gone",m.isDeadOrEscaped());z.add("powers",powers(m.powers));monsters.add(z);
        }r.add("actors",monsters);Files.write(root.resolve("phases"),(r.toString()+"\n").getBytes(StandardCharsets.UTF_8),StandardOpenOption.CREATE,StandardOpenOption.APPEND);
    }
    public static void Postfix()throws Exception{
        if(root==null)root=Paths.get(System.getProperty("r7.roundPower"));
        if(!Files.isRegularFile(root.resolve("armed")) || AbstractDungeon.player==null || AbstractDungeon.currMapNode==null || AbstractDungeon.getCurrRoom().monsters==null)return;
        ticks++;AbstractPlayer p=AbstractDungeon.player;String mode=System.getProperty("r7.roundMode");
        GameActionManager manager=AbstractDungeon.actionManager;if(manager==null)return;
        boolean idle=manager.actions.isEmpty()&&manager.currentAction==null&&manager.cardQueue.isEmpty();
        if(mode.equals("draw")){
            if(AbstractDungeon.floorNum!=1 || p.currentHealth!=59 || GameActionManager.turn!=5 || !idle)return;
            if(stage==0){
                if(p.hand.size()!=4 || p.drawPile.size()!=8 || !p.hasPower("No Draw") || p.getPower("No Draw").amount!=-1)return;
                save("before_draw");manager.addToBottom(new DrawCardAction(p,1));stage=1;return;
            }
            if(stage==1){
                save("after_blocked_draw");p.powers.remove(p.getPower("No Draw"));save("without_power");manager.addToBottom(new DrawCardAction(p,1));stage=2;return;
            }
            if(stage==2){save("after_real_draw");Files.write(root.resolve("done"),new byte[]{1});stage=3;}
        }else if(AbstractDungeon.floorNum==7){
            java.util.List<AbstractMonster> ms=AbstractDungeon.getCurrRoom().monsters.monsters;
            if(ms.size()!=3)return;
            if(stage==0){
                AbstractMonster victim=ms.get(1);
                if(!idle || GameActionManager.turn!=6 || p.currentHealth!=8 || p.currentBlock!=10 || victim.currentHealth!=1 ||
                    !victim.id.equals("FungiBeast")|| !victim.hasPower("Poison") || victim.getPower("Poison").amount!=2 || victim.getPower("Spore Cloud").amount!=2)return;
                save("before");if(mode.equals("remove_spores"))victim.powers.remove(victim.getPower("Spore Cloud"));
                save("fixed");Files.write(root.resolve("accepted"),new byte[]{1});stage=1;return;
            }
            if(stage==1 && GameActionManager.turn==7 && idle && p.hand.size()==5){save("settled");Files.write(root.resolve("done"),new byte[]{1});stage=2;}
        }
    }
}
