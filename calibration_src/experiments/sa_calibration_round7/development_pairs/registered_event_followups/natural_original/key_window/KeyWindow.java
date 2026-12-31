package r7.fishkey;

import com.evacipated.cardcrawl.modthespire.lib.*;
import com.google.gson.*;
import com.megacrit.cardcrawl.core.*;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.potions.*;
import com.megacrit.cardcrawl.rewards.RewardItem;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;

public class KeyWindow {
    static String last;
    static void record(String kind, String command) throws Exception {
        String trace=System.getProperty("spire.r7.keyTimeline");
        if(trace==null || AbstractDungeon.player==null || AbstractDungeon.floorNum!=9 ||
                AbstractDungeon.combatRewardScreen==null || AbstractDungeon.getCurrMapNode()==null)return;
        JsonObject state=new JsonObject();
        state.addProperty("screen",AbstractDungeon.screen.name());
        state.addProperty("sapphire",Settings.hasSapphireKey);
        JsonArray offers=new JsonArray(),belt=new JsonArray();
        for(RewardItem r:AbstractDungeon.combatRewardScreen.rewards)
            if(!r.isDone&&!r.ignoreReward)offers.add(r.type.name());
        for(AbstractPotion p:AbstractDungeon.player.potions)belt.add(p.ID);
        state.add("offers",offers);state.add("belt",belt);
        state.addProperty("hp",AbstractDungeon.player.currentHealth);
        state.addProperty("gold",AbstractDungeon.player.gold);
        String key=state.toString();
        if(kind.equals("frame")&&key.equals(last))return;
        if(kind.equals("frame"))last=key;
        state.addProperty("kind",kind);state.addProperty("command",command);
        state.addProperty("ms",System.currentTimeMillis());state.addProperty("ns",System.nanoTime());
        Files.write(Paths.get(trace),(state.toString()+"\n").getBytes(StandardCharsets.UTF_8),
                    StandardOpenOption.CREATE,StandardOpenOption.APPEND);
    }
    @SpirePatch(clz=CardCrawlGame.class,method="update")
    public static class Frame {public static void Postfix() throws Exception {record("frame","");}}
    @SpirePatch(cls="communicationmod.CommandExecutor",method="executeCommand",paramtypez={String.class})
    public static class Input {
        public static void Prefix(String __0) throws Exception {
            if(__0!=null&&!__0.equals("state"))record("native_command",__0);
        }
    }
}
