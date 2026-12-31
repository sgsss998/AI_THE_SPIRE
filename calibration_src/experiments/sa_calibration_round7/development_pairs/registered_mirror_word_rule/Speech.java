package r7.shopacquisitions;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.shop.ShopScreen;
import java.nio.file.*;

/** Observe the actual original's purchase message and word splitting setting. */
@SpirePatch(clz=ShopScreen.class,method="getBuyMsg")
public class Speech {
    public static String Postfix(String __result) throws Exception {
        JsonObject j=new JsonObject();
        j.addProperty("text",__result);j.addProperty("language",Settings.language.name());
        j.addProperty("character_split",Settings.lineBreakViaCharacter);
        Files.write(Paths.get(System.getProperty("r7.speechJournal")),j.toString().getBytes("UTF-8"));
        return __result;
    }
}
