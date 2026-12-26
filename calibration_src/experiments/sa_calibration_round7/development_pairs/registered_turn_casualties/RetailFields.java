import javassist.*;
import javassist.bytecode.InstructionPrinter;
public class RetailFields {
  public static void main(String[] args)throws Exception {
    for(String name:args){
      CtClass cls=ClassPool.getDefault().get("com.megacrit.cardcrawl."+name);
      System.out.println("CLASS "+name);
      for(CtField f:cls.getDeclaredFields())System.out.println("FIELD "+f.getName()+" "+f.getConstantValue());
      for(CtConstructor ctor:cls.getDeclaredConstructors())System.out.println("CONSTRUCTOR "+ctor.getSignature());
      for(CtMethod m:cls.getDeclaredMethods())if(m.getName().equals("takeTurn")||m.getName().equals("getMove"))
        {System.out.println("METHOD "+m.getName());InstructionPrinter.print(m,System.out);}
    }
  }
}
