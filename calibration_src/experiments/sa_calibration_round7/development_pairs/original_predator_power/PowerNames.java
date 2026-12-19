import javassist.ClassPool;
import javassist.CtClass;
import javassist.CtMethod;
import javassist.expr.ExprEditor;
import javassist.expr.NewExpr;

/** Extract public names and the original methods that instantiate the relevant actions. */
public class PowerNames {
    public static void main(String[] args) throws Exception {
        ClassPool pool=ClassPool.getDefault();
        CtClass power=pool.get("com.megacrit.cardcrawl.powers.DrawCardNextTurnPower");
        System.out.println("ID\t"+power.getField("POWER_ID").getConstantValue());
        for (CtClass cls : new CtClass[]{power,pool.get("com.megacrit.cardcrawl.cards.green.Predator")}) {
            for (CtMethod method : cls.getDeclaredMethods()){
                String label=cls.getSimpleName()+"."+method.getName();
                method.instrument(new ExprEditor(){
                    public void edit(NewExpr expr) {
                        String type=expr.getClassName();
                        if(type.endsWith(".DrawCardNextTurnPower") || type.endsWith(".DrawCardAction") ||
                                type.endsWith(".RemoveSpecificPowerAction")) {
                            System.out.println(label+"\t"+type);
                        }
                    }
                });
            }
        }
    }
}
