import javassist.*;
import javassist.bytecode.InstructionPrinter;
public final class Inspect {
    public static void main(String[] args)throws Exception{
        CtClass c=ClassPool.getDefault().get(args[0]);
        for(int i=1;i<args.length;i++)for(CtMethod m:c.getDeclaredMethods(args[i])){
            System.out.println("METHOD "+m.getLongName());InstructionPrinter.print(m,System.out);
        }
    }
}
