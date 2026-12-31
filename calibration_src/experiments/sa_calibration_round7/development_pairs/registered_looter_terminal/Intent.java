package r7.looterintent;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.actions.GameActionManager;
import com.megacrit.cardcrawl.core.CardCrawlGame;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import com.megacrit.cardcrawl.powers.AbstractPower;
import com.megacrit.cardcrawl.random.Random;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;

@SpirePatch(clz=CardCrawlGame.class,method="update")
public class Intent {
    static int ticks;
    static boolean ready;
    static String prev="";
    public static void Postfix() throws Exception {
        if(AbstractDungeon.floorNum!=7 || AbstractDungeon.player==null || AbstractDungeon.currMapNode==null
            || AbstractDungeon.getCurrRoom()==null || AbstractDungeon.getCurrRoom().monsters==null
            || AbstractDungeon.getCurrRoom().monsters.monsters.size()!=1)return;
        AbstractMonster m=AbstractDungeon.getCurrRoom().monsters.monsters.get(0);
        if(!m.id.equals("Looter"))return;
        Path root=Paths.get(System.getProperty("r7.looterRoot"));
        if(!ready && Files.isRegularFile(root.resolve("hold"))){
            if(AbstractDungeon.player.currentHealth!=1 || AbstractDungeon.player.currentBlock!=10 || GameActionManager.turn!=2
                || m.currentHealth!=37 || m.nextMove!=1 || m.getIntentDmg()!=11)return;
            int delta=Integer.getInteger("r7.looterControl",0);
            if(delta!=0 && delta!=1)throw new IllegalArgumentException("Unexpected test HP");
            if(delta!=0)AbstractDungeon.player.currentHealth+=delta;
            ready=true;Files.write(root.resolve("accepted"),new byte[]{1});
        }
        if(!ready)return;
        JsonObject q=new JsonObject();q.addProperty("turn",GameActionManager.turn);
        q.addProperty("hp",AbstractDungeon.player.currentHealth);q.addProperty("block",AbstractDungeon.player.currentBlock);
        q.addProperty("gold",AbstractDungeon.player.gold);q.addProperty("enemy_hp",m.currentHealth);q.addProperty("enemy_block",m.currentBlock);
        q.addProperty("intent",m.intent.name());q.addProperty("move",m.nextMove);q.addProperty("damage",m.getIntentDmg());q.addProperty("moves",m.moveHistory.toString());
        AbstractPower p=m.getPower("Poison");q.addProperty("poison",p==null?0:p.amount);
        Random r=AbstractDungeon.aiRng;JsonArray words=new JsonArray();words.add(Long.toUnsignedString(r.random.getState(0)));words.add(Long.toUnsignedString(r.random.getState(1)));words.add(r.counter);q.add("ai",words);
        String data=q.toString();ticks++;
        if(!prev.equals(data)){prev=data;q.addProperty("tick",ticks);Files.write(root.resolve("observed"),(q.toString()+"\n").getBytes(StandardCharsets.UTF_8),StandardOpenOption.CREATE,StandardOpenOption.APPEND);}
    }
}
