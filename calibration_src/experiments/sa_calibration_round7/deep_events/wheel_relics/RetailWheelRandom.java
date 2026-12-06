import com.megacrit.cardcrawl.random.Random;
/** Run the same two independent original Java random calls using the captured pre-spin state. */
public class RetailWheelRandom {
    public static void main(String[] a){
        for(int k=0;k<2;k++){
            int i=k*3;Random r=new Random(1L);r.random.setState(Long.parseUnsignedLong(a[i]),Long.parseUnsignedLong(a[i+1]));r.counter=Integer.parseInt(a[i+2]);
            System.out.println(r.random(0,k==0?5:99)+","+Long.toUnsignedString(r.random.getState(0))+","+Long.toUnsignedString(r.random.getState(1))+","+r.counter);
        }
    }
}
