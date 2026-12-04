package r7.guardianterminal;

import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.actions.AbstractGameAction;
import com.megacrit.cardcrawl.actions.GameActionManager;
import com.megacrit.cardcrawl.core.CardCrawlGame;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import com.megacrit.cardcrawl.powers.AbstractPower;
import com.megacrit.cardcrawl.random.Random;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;

@SpirePatch(clz=CardCrawlGame.class,method="update")
public class Guardian {
    static boolean ready;static String prev="";static int ticks;
    static JsonObject powers(AbstractMonster m){
        JsonObject result=new JsonObject();for(AbstractPower p:m.powers)result.addProperty(p.ID,p.amount);return result;
    }
    public static void Postfix() throws Exception {
        if(AbstractDungeon.floorNum!=16 || AbstractDungeon.player==null || AbstractDungeon.currMapNode==null ||
            AbstractDungeon.getCurrRoom()==null || AbstractDungeon.getCurrRoom().monsters==null ||
            AbstractDungeon.getCurrRoom().monsters.monsters.size()!=1)return;
        AbstractMonster m=AbstractDungeon.getCurrRoom().monsters.monsters.get(0);
        if(!m.id.equals("TheGuardian"))return;
        Path root=Paths.get(System.getProperty("r7.guardianEnd"));
        if(!ready && Files.isRegularFile(root.resolve("hold"))){
            if(AbstractDungeon.player.currentHealth!=3 || AbstractDungeon.player.currentBlock!=6 ||
               GameActionManager.turn!=9 || m.currentHealth!=53 || m.nextMove!=4 || !m.hasPower("Sharp Hide"))return;
            int delta=Integer.getInteger("r7.guardianExtraHp",0);
            if(delta!=0 && delta!=4)throw new IllegalArgumentException("Unexpected test HP");
            AbstractDungeon.player.currentHealth+=delta;ready=true;Files.write(root.resolve("accepted"),new byte[]{1});
        }
        if(!ready)return;
        JsonObject q=new JsonObject();
        q.addProperty("turn",GameActionManager.turn);q.addProperty("hp",AbstractDungeon.player.currentHealth);
        q.addProperty("block",AbstractDungeon.player.currentBlock);q.addProperty("gold",AbstractDungeon.player.gold);
        q.addProperty("enemy_hp",m.currentHealth);q.addProperty("enemy_block",m.currentBlock);
        q.addProperty("move",m.nextMove);q.addProperty("intent",m.intent.name());q.addProperty("damage",m.getIntentDmg());
        q.addProperty("moves",m.moveHistory.toString());q.add("powers",powers(m));
        GameActionManager mgr=AbstractDungeon.actionManager;
        q.addProperty("current",mgr.currentAction==null?"":mgr.currentAction.getClass().getSimpleName());
        JsonArray queue=new JsonArray();for(AbstractGameAction a:mgr.actions)queue.add(a.getClass().getSimpleName());q.add("queue",queue);
        Random r=AbstractDungeon.aiRng;JsonArray words=new JsonArray();words.add(Long.toUnsignedString(r.random.getState(0)));words.add(Long.toUnsignedString(r.random.getState(1)));words.add(r.counter);q.add("ai",words);
        ticks++;String d=q.toString();if(!d.equals(prev)){prev=d;q.addProperty("tick",ticks);
            Files.write(root.resolve("observed"),(q.toString()+"\n").getBytes(StandardCharsets.UTF_8),StandardOpenOption.CREATE,StandardOpenOption.APPEND);}
    }
}
