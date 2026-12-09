package r7.registeredcurl;
import com.google.gson.*;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import com.megacrit.cardcrawl.cards.DamageInfo;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import java.lang.reflect.Field;
import java.util.*;

public class Moves {
    static void restore(AbstractMonster m,JsonObject src) throws Exception{
        if(!src.get("targetable").getAsBoolean())return;
        String field=src.get("move_field").getAsString();
        Field f=m.getClass().getDeclaredField(field);f.setAccessible(true);byte move=f.getByte(null);
        AbstractMonster.Intent intent=AbstractMonster.Intent.valueOf(src.get("intent").getAsString());
        int damage=src.get("displayed_damage").getAsInt(),hits=src.get("hits").getAsInt();
        if(!intent.name().contains("ATTACK")){m.setMove(move,intent);m.applyPowers();m.createIntent();return;}
        Set<Integer> choices=new LinkedHashSet<>();
        for(DamageInfo d:m.damage)choices.add(d.base);
        if(src.get("id").getAsString().endsWith("LOUSE")){int bite=src.get("misc").getAsInt();choices.clear();choices.add(bite);}
        for(int base=0;base<=100;base++)choices.add(base);
        for(int base:choices){
            if(hits>1)m.setMove(move,intent,base,hits,true);else m.setMove(move,intent,base);
            m.applyPowers();m.createIntent();
            if(m.getIntentDmg()==damage)return;
        }
        throw new IllegalArgumentException("Could not restore damage on "+m.id+" "+damage);
    }
}
