import java.io.*;
import java.lang.reflect.*;
import java.util.*;
import com.badlogic.gdx.Gdx;
import com.badlogic.gdx.Graphics;
import com.badlogic.gdx.graphics.Color;
import com.megacrit.cardcrawl.actions.*;
import com.megacrit.cardcrawl.actions.common.*;
import com.megacrit.cardcrawl.audio.SoundMaster;
import com.megacrit.cardcrawl.cards.DamageInfo;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.core.*;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.*;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.monsters.*;
import com.megacrit.cardcrawl.powers.*;
import com.megacrit.cardcrawl.rooms.*;
import com.megacrit.cardcrawl.vfx.TintEffect;
import sun.misc.Unsafe;

public class RetailBlast {
    static final List<AbstractGameAction> queue = new ArrayList<>();
    public static class Manager extends GameActionManager {
        public void addToBottom(AbstractGameAction a){queue.add(a);}
        public void addToTop(AbstractGameAction a){queue.add(0,a);}
    }
    static void set(Object obj,String name,Object val)throws Exception{
        for(Class<?> c=obj.getClass();c!=null;c=c.getSuperclass()){
            try { Field f=c.getDeclaredField(name);f.setAccessible(true);f.set(obj,val);return; }
            catch(NoSuchFieldException missing){}
        }
        throw new NoSuchFieldException(name);
    }
    static void init() throws Exception{
        Field u=Unsafe.class.getDeclaredField("theUnsafe");u.setAccessible(true);RetailBox.memory=(Unsafe)u.get(null);
        Gdx.graphics=(Graphics)Proxy.newProxyInstance(Graphics.class.getClassLoader(),new Class[]{Graphics.class},(o,m,a)->{
            if(m.getName().equals("getDeltaTime"))return 1f;
            if(m.getReturnType()==boolean.class)return false;
            if(m.getReturnType()==int.class)return 0;
            return null;
        });
        Settings.FAST_MODE=true;Settings.SHOW_DMG_BLOCK=false;
        CardCrawlGame.screenShake=RetailBox.shell(ScreenShake.class);
        CardCrawlGame.sound=RetailBox.shell(SoundMaster.class);
        AbstractDungeon.effectList=new ArrayList<>();
        TheSilent p=RetailBox.shell(TheSilent.class);p.relics=new ArrayList<>();p.powers=new ArrayList<>();p.isPlayer=true;
        AbstractDungeon.player=p;AbstractDungeon.actionManager=RetailBox.shell(Manager.class);
        Field f=AbstractDungeon.class.getDeclaredField("currMapNode");f.setAccessible(true);
        f.set(null,RetailBox.shell(MapRoomNode.class));AbstractRoom room=RetailBox.shell(MonsterRoom.class);
        room.phase=AbstractRoom.RoomPhase.COMBAT;AbstractDungeon.getCurrMapNode().setRoom(room);
    }
    static AbstractMonster actor(String name,int hp,int max,int block)throws Exception {
        Class<? extends AbstractMonster> cl=Class.forName("com.megacrit.cardcrawl.monsters."+name).asSubclass(AbstractMonster.class);
        AbstractMonster m=RetailBox.shell(cl);m.currentHealth=hp;m.maxHealth=max;m.currentBlock=block;
        m.hb=RetailBox.shell(Hitbox.class);m.hb.cX=100;m.hb.cY=100;m.hb.width=m.hb.height=60;
        m.powers=new ArrayList<>();m.isDying=hp==0;m.tint=RetailBox.shell(TintEffect.class);
        m.tint.color=new Color(1,1,1,1);return m;
    }
    public static void main(String[] args)throws Exception{
        init();
        for(DamageInfo.DamageType t:DamageInfo.DamageType.values())for(int incoming:new int[]{0,3,6,7}){
            AbstractMonster louse=actor("exordium.LouseDefensive",6,12,0);
            CurlUpPower power=RetailBox.shell(CurlUpPower.class);power.owner=louse;power.amount=10;
            queue.clear();int passed=power.onAttacked(new DamageInfo(AbstractDungeon.player,incoming,t),incoming);
            int blocks=0;for(AbstractGameAction a:queue)if(a instanceof GainBlockAction)blocks+=a.amount;
            System.out.println("CURL\t"+t+"\t"+incoming+"\t"+passed+"\t"+blocks);
        }
        for(int stacks:new int[]{1,2}){
            AbstractMonster dead=actor("exordium.AcidSlime_S",0,12,0);
            AbstractMonster other=actor("exordium.SpikeSlime_M",80,80,5);
            AbstractDungeon.getCurrRoom().monsters=new MonsterGroup(new AbstractMonster[]{dead,other});
            CorpseExplosionPower power=RetailBox.shell(CorpseExplosionPower.class);power.owner=dead;power.amount=stacks;
            queue.clear();power.onDeath();DamageAllEnemiesAction action=(DamageAllEnemiesAction)queue.get(0);
            set(action,"firstFrame",false);set(action,"duration",-1f);action.update();
            System.out.println("STACK\t"+stacks+"\t"+action.damage[1]+"\t"+other.currentHealth+"\t"+other.currentBlock);
        }
        for(String line:java.nio.file.Files.readAllLines(java.nio.file.Paths.get(args[0]))){
            String[] fields=line.split("\t");int dead=Integer.parseInt(fields[1]);int stacks=Integer.parseInt(fields[2]);
            AbstractMonster[] party=new AbstractMonster[fields.length-3];
            for(int i=0;i<party.length;i++){
                String[] a=fields[3+i].split(",");party[i]=actor(a[0],Integer.parseInt(a[1]),Integer.parseInt(a[2]),Integer.parseInt(a[3]));
            }
            AbstractDungeon.getCurrRoom().monsters=new MonsterGroup(party);
            CorpseExplosionPower blast=RetailBox.shell(CorpseExplosionPower.class);blast.owner=party[dead];blast.amount=stacks;
            queue.clear();blast.onDeath();if(queue.size()!=1)throw new AssertionError();
            DamageAllEnemiesAction hit=(DamageAllEnemiesAction)queue.get(0);
            if(hit.damageType!=DamageInfo.DamageType.THORNS)throw new AssertionError();
            set(hit,"firstFrame",false);set(hit,"duration",-1f);hit.update();
            StringBuilder out=new StringBuilder("BLAST\t"+fields[0]+"\t"+Arrays.toString(hit.damage));
            for(AbstractMonster m:party)out.append("\t").append(m.currentHealth).append(",").append(m.currentBlock);
            System.out.println(out);
        }
    }
}
