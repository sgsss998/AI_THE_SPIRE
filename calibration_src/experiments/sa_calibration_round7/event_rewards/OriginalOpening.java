import java.util.ArrayList;
import java.util.Collections;
import com.megacrit.cardcrawl.random.Random;

public class OriginalOpening {
    public static void main(String[] args) {
        for (String arg : args) {
            String[] fields = arg.split(":");
            Random misc = new Random(Long.valueOf(fields[0]));
            misc.random(1);
            ArrayList<Integer> positions = new ArrayList<Integer>();
            for (String s : fields[1].split(",")) positions.add(Integer.valueOf(s));
            Collections.shuffle(positions, new java.util.Random(misc.randomLong()));
            System.out.println(arg+"="+positions);
        }
    }
}
