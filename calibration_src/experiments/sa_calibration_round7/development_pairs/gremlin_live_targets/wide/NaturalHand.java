package r7.secondleader;
import java.util.*;
import java.nio.file.*;
import com.google.gson.*;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.powers.*;
import com.megacrit.cardcrawl.ui.panels.EnergyPanel;
/** Restore the source hand and strength / weak / frail / dexterity for one controlled original input. */
@SpirePatch(clz=AbstractDungeon.class,method="update")
public class NaturalHand {
    static boolean done=false;
    public static void Postfix(AbstractDungeon d)throws Exception {
        if(done||FixtureLeader.stage<2 || FixtureLeader.config==null || AbstractDungeon.getCurrRoom()==null ||
            AbstractDungeon.getCurrRoom().monsters==null || AbstractDungeon.getCurrRoom().monsters.monsters.size()!=9 ||
            !Files.exists(FixtureLeader.config.resolveSibling("install-hand")))return;
        AbstractPlayer p=AbstractDungeon.player;JsonObject cfg=FixtureLeader.cfg.getAsJsonObject("natural");
        p.hand.clear();p.powers.clear();
        for(JsonElement el:cfg.getAsJsonArray("hand")){
            JsonArray card=el.getAsJsonArray();AbstractCard c=CardLibrary.getCopy(card.get(0).getAsString(),card.get(1).getAsInt(),0);p.hand.addToHand(c);
        }
        for(Map.Entry<String,JsonElement> entry:cfg.getAsJsonObject("player_powers").entrySet()){
            String id=entry.getKey();int n=entry.getValue().getAsInt();
            if(id.equals("weakened"))p.powers.add(new WeakPower(p,n,false));
            else if(id.equals("strength"))p.powers.add(new StrengthPower(p,n));
            else if(id.equals("dexterity"))p.powers.add(new DexterityPower(p,n));
            else if(id.equals("frail"))p.powers.add(new FrailPower(p,n,false));
            else if(id.equals("wraithform"))p.powers.add(new WraithFormPower(p,n));
            else throw new IllegalArgumentException("Unknown source power "+id);
        }
        Collections.sort(p.powers);
        p.currentHealth=cfg.getAsJsonArray("player_hp").get(0).getAsInt();p.maxHealth=cfg.getAsJsonArray("player_hp").get(1).getAsInt();
        p.currentBlock=0;EnergyPanel.totalCount=3;p.hand.refreshHandLayout();p.hand.applyPowers();p.healthBarUpdatedEvent();done=true;
    }
}
