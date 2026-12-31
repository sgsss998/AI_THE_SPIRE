import javassist.ClassPool;
import javassist.CtClass;
import javassist.CtMethod;
import javassist.bytecode.InstructionPrinter;

/** Read a class from the original game jar without instantiating the game. */
public final class RetailMoves {
    public static void main(String[] args) throws Exception {
        CtClass actor=ClassPool.getDefault().get(args[0]);
        for(String name:new String[]{"getMove","takeTurn"}) {
            CtMethod method=actor.getDeclaredMethod(name);
            System.out.println("METHOD "+name);
            InstructionPrinter.print(method,System.out);
        }
    }
}
