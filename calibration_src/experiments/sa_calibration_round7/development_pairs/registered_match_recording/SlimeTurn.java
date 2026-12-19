package r7.slimeend;

import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.megacrit.cardcrawl.actions.GameActionManager;
import com.megacrit.cardcrawl.core.CardCrawlGame;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import com.megacrit.cardcrawl.powers.AbstractPower;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.nio.file.StandardOpenOption;
import java.util.List;

@SpirePatch(clz=CardCrawlGame.class,method="update")
public class SlimeTurn {
    static boolean attached;
    static String previous="";
    static final String[] species={"SpikeSlime_M","SpikeSlime_L","SpikeSlime_M","AcidSlime_M","SlimeBoss","AcidSlime_L","AcidSlime_M"};
    static final int[] health={18,0,0,24,0,0,30};

    public static void Postfix() throws Exception {
        if (AbstractDungeon.floorNum!=16 || AbstractDungeon.player==null || AbstractDungeon.currMapNode==null ||
                AbstractDungeon.getCurrRoom().monsters==null) return;
        List<AbstractMonster> group=AbstractDungeon.getCurrRoom().monsters.monsters;
        if (group.size()!=species.length) return;
        Path root=Paths.get(System.getProperty("r7.slimeEnd"));
        if (!attached) {
            if (!Files.isRegularFile(root.resolve("hold")) || AbstractDungeon.player.currentHealth!=1 ||
                    AbstractDungeon.player.currentBlock!=9 || GameActionManager.turn!=11) return;
            for (int i=0;i<group.size();i++)
                if (!group.get(i).id.equals(species[i]) || group.get(i).currentHealth!=health[i]) return;
            int extra=Integer.getInteger("r7.slimeExtraHp",0);
            if (extra!=0 && extra!=14) throw new IllegalArgumentException("Unknown health control");
            AbstractDungeon.player.currentHealth+=extra;
            attached=true;
            Files.write(root.resolve("accepted"),new byte[]{1});
        }
        JsonObject state=new JsonObject();
        state.addProperty("turn",GameActionManager.turn);
        state.addProperty("hp",AbstractDungeon.player.currentHealth);
        state.addProperty("block",AbstractDungeon.player.currentBlock);
        state.addProperty("current_action",AbstractDungeon.actionManager.currentAction==null ? "" :
                AbstractDungeon.actionManager.currentAction.getClass().getSimpleName());
        JsonArray actors=new JsonArray();
        for (AbstractMonster m:group) {
            JsonObject actor=new JsonObject();
            actor.addProperty("id",m.id);actor.addProperty("hp",m.currentHealth);
            actor.addProperty("intent",m.intent.name());actor.addProperty("move",m.nextMove);
            actor.addProperty("damage",m.getIntentDmg());
            JsonObject powers=new JsonObject();
            for (AbstractPower p:m.powers) powers.addProperty(p.ID,p.amount);
            actor.add("powers",powers);actors.add(actor);
        }
        state.add("actors",actors);
        String line=state.toString();
        if (!line.equals(previous)) {
            Files.write(root.resolve("observed"),(line+"\n").getBytes(StandardCharsets.UTF_8),
                    StandardOpenOption.CREATE,StandardOpenOption.APPEND);
            previous=line;
        }
    }
}
