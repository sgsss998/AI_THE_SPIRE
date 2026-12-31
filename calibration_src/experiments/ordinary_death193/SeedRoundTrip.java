import com.megacrit.cardcrawl.helpers.SeedHelper;
public class SeedRoundTrip {
    public static void main(String[] args) {
        for (String value: args) {
            long n=Long.parseLong(value);
            String s=SeedHelper.getString(n);
            long re=SeedHelper.getLong(s);
            if (n!=re) throw new IllegalStateException("Seed round trip failed");
            System.out.println(n+"="+s+"="+re);
        }
    }
}
