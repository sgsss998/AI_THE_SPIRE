package r7.couriertrace;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.Gson;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.shop.ShopScreen;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.Map;

public class CourierTrace {
    @SpirePatch(clz=ShopScreen.class,method="purchaseCard",paramtypez={AbstractCard.class})
    public static class BeforeSale {
        public static void Prefix(AbstractCard __0) {
            String target=System.getProperty("r7.courier.trace");
            if(target==null||AbstractDungeon.player==null||!AbstractDungeon.player.hasRelic("The Courier")||
               __0==null||__0.color!=AbstractCard.CardColor.GREEN||AbstractDungeon.player.gold<__0.price)return;
            try {
                Map<String,Object> input=CourierSnapshot.capture(__0);
                byte[] line=(new Gson().toJson(input)+"\n").getBytes(StandardCharsets.UTF_8);
                Files.write(Paths.get(target),line,StandardOpenOption.CREATE,StandardOpenOption.APPEND);
            } catch(Exception error) {
                System.err.println("R7 courier capture failed: "+error);
            }
        }
    }
}
