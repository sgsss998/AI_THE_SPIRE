import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.random.Random;
import com.megacrit.cardcrawl.relics.AbstractRelic;
import com.megacrit.cardcrawl.relics.Astrolabe;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.List;

/** Compare the actual boss-floor deck grid and transformation RNG without opening a window. */
public class RetailBossCards {
    public static void main(String[] args) throws Exception {
        RetailAstrolabe.main(new String[]{args[0], args[1]});
        Astrolabe relic = RetailBox.shell(Astrolabe.class);
        long descriptions = RetailBox.memory.objectFieldOffset(AbstractRelic.class.getDeclaredField("DESCRIPTIONS"));
        RetailBox.memory.putObject(relic, descriptions, new String[]{"","choose"});
        RetailAstrolabe.Grid grid = (RetailAstrolabe.Grid) AbstractDungeon.gridSelectScreen;
        for (String line : Files.readAllLines(Paths.get(args[2]))) {
            String[] columns = line.split("\t");
            Random rng = new Random(1L);
            rng.random.setState(Long.parseUnsignedLong(columns[0]), Long.parseUnsignedLong(columns[1]));
            AbstractDungeon.player.masterDeck = RetailBox.group();
            for (String value : columns[2].split(",")) {
                String[] item=value.split(":");
                AbstractCard card=RetailAstrolabe.face(item[0]);
                card.upgraded=item[1].equals("1");
                AbstractDungeon.player.masterDeck.group.add(card);
            }
            relic.onEquip();
            List<String> positions = new ArrayList<>();
            for (AbstractCard card : grid.targetGroup.group)
                positions.add(String.valueOf(AbstractDungeon.player.masterDeck.group.indexOf(card)));
            List<String> cards = new ArrayList<>();
            for (String choice : columns[3].split(",")) {
                AbstractCard input = grid.targetGroup.group.get(Integer.parseInt(choice));
                AbstractDungeon.transformCard(input,true,rng);
                AbstractCard output = AbstractDungeon.getTransformedCard();
                if (!output.upgraded) throw new AssertionError("Missing upgrade");
                cards.add(output.cardID);
            }
            System.out.println("BOSS\t"+String.join(",",positions)+"\t"+String.join(",",cards)+"\t"
                +Long.toUnsignedString(rng.random.getState(0))+"\t"+Long.toUnsignedString(rng.random.getState(1)));
        }
    }
}
