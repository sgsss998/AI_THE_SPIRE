package r7.threekeys;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import java.nio.file.*;

/** Restore already-accrued Masterful Stab cost before its next new damage callback. */
@SpirePatch(clz=AbstractPlayer.class,method="update")
public class NativeCultistBaseCosts {
    private static boolean completed;
    public static void Postfix(AbstractPlayer player)throws Exception {
        if(completed || NativeCultists.stage!=2 || !Files.exists(NativeCultists.root.resolve("uuid-map")))return;
        String[] fields={"slots","draw","discard","exhaust"};
        CardGroup[] zones={player.hand,player.drawPile,player.discardPile,player.exhaustPile};
        for(int i=0;i<zones.length;i++){
            JsonArray expected=NativeCultists.pos.getAsJsonArray(fields[i]);
            if(expected.size()!=zones[i].group.size())throw new IllegalStateException("Physical pile moved before restoration");
            for(int j=0;j<expected.size();j++){
                AbstractCard card=zones[i].group.get(j);JsonArray source=expected.get(j).getAsJsonArray();
                if(!card.cardID.equals(source.get(0).getAsString()))throw new IllegalStateException("Unmatched physical card");
                card.cost=source.get(3).getAsInt();card.costForTurn=source.get(4).getAsInt();
            }
        }
        completed=true;
    }
}
