"""Use original potion and original card grid on each archived decision, retaining UUIDs and RNG state."""
import argparse
import json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from tempfile import TemporaryDirectory
from . import source
from ..registered_setup_optional import original as previous
from ..registered_enemy_exits import original as cards
from ..event_deck_selection import live

def room():
    text=previous.room().replace('if(!c.cardID.equals("AscendersBane"))','if(c.cost!=-2)')
    more={'ACID_SLIME_S':'AcidSlime_S(offset,0,0)','SPIKE_SLIME_S':'SpikeSlime_S(offset,0,0)',
          'FAT_GREMLIN':'GremlinFat(offset,0)','MAD_GREMLIN':'GremlinWarrior(offset,0)',
          'GREMLIN_WIZARD':'GremlinWizard(offset,0)','SNEAKY_GREMLIN':'GremlinThief(offset,0)'}
    text=text.replace('case "BLUE_SLAVER":',''.join('case "'+id+'":return new '+cls+';\n' for id,cls in more.items())+'case "BLUE_SLAVER":')
    text=text.replace('case "THIEVERY":','case "ANGRY":return new AngryPower(owner,amount);case "POISON":return new PoisonPower(owner,AbstractDungeon.player,amount);case "THIEVERY":')
    text=text.replace('m.applyPowers();m.createIntent();','''if(row.get("move").getAsString().equals("SPIKE_SLIME_M_LICK")){
                java.lang.reflect.Field field=SpikeSlime_M.class.getDeclaredField("FRAIL_LICK");field.setAccessible(true);
                m.setMove(field.getByte(null),AbstractMonster.Intent.DEBUFF);
            }
            m.applyPowers();m.createIntent();''')
    text=text.replace('    public static void Postfix','''    static com.megacrit.cardcrawl.random.Random rng(JsonArray words){
        com.megacrit.cardcrawl.random.Random x=new com.megacrit.cardcrawl.random.Random(1L);
        x.random.setState(Long.parseUnsignedLong(words.get(0).getAsString()),Long.parseUnsignedLong(words.get(1).getAsString()));
        x.counter=words.get(2).getAsInt();return x;
    }
    public static void Postfix''').replace('p.hand.refreshHandLayout();','''AbstractDungeon.aiRng=rng(plan.getAsJsonArray("ai"));
        AbstractDungeon.shuffleRng=rng(plan.getAsJsonArray("shuffle"));AbstractDungeon.cardRandomRng=rng(plan.getAsJsonArray("card"));
        p.hand.refreshHandLayout();''')
    return text

def witness():
    text=previous.witness().replace('    static JsonObject powers(','''    static JsonArray words(com.megacrit.cardcrawl.random.Random rng){
        JsonArray a=new JsonArray();a.add(Long.toUnsignedString(rng.random.getState(0)));a.add(Long.toUnsignedString(rng.random.getState(1)));a.add(rng.counter);return a;
    }
    static JsonObject powers(''')
    return text.replace('String text=out.toString();','out.add("ai",words(AbstractDungeon.aiRng));out.add("card",words(AbstractDungeon.cardRandomRng));out.add("shuffle",words(AbstractDungeon.shuffleRng));String text=out.toString();')

def run(task):
    i,j=task;h=source.HERE;p=h/f'CASE_{i}.json';case=source.files.read(p)
    b=case['state'][0];pl=b['player'];ids={name:code for code,name in cards.REL.items()}
    position=case['actions'][1]-110 if j is None else j
    def names(group):return [[b['names'][c[0]-1],*c[1:]] for c in group]
    cfg=dict(index=i,seed=case['job']['seed'],floor=int(b['stats'][3]),actors=[dict(a,move=m['move_name']) for a,m in zip(b['rows']['rows'],b['hidden']['rows'])],
             stats=b['cash_hp'],piles=[names(seq) for seq in b['piles'][:3]],exhaust=names(b['exhaust']),
             held=[[cards.paired.native_relic(ids[k]),int(n)-1] for k,n in b['relics']],
             belt=[cards.paired.source.POTIONS.get(k) for k in b['belt'][:2]],
             energy=int(pl.get('energy',0)),block=int(pl.get('block',0)),turn=int(pl.get('turn',0))+1,
             powers={k[7:].upper():int(n) for k,n in pl.items() if k.startswith('status_')},
             commands=['potion use '+str(case['actions'][0]-70),'choose '+str(position),'stop'],
             **{k:b['hidden'][k] for k in ('ai','shuffle','card')})
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.curl='+str(root)]
    with TemporaryDirectory() as tmp:
        loc=Path(tmp);native=loc/'CurlRoom.java';obs=loc/'FixtureHand.java'
        native.write_text(room());obs.write_text(witness())
        result=live.run(cfg['seed'],f'memory-family-{i}-{position}',[native,obs,previous.exits.source.HERE/'PriorCasualty.java'],h/'peer.py',prepare)
    result.pop('last',None);result.update(case=source.files.sha(p),peer=source.files.sha(h/'peer.py'),inputs=cfg)
    source.files.write(h/f'RETAIL_{i}_{position}.json',result)
    return i,position,result['status'],len(result['rows'])

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('cases',nargs='+');p.add_argument('--workers',type=int,default=2);args=p.parse_args()
    with ProcessPoolExecutor(args.workers) as pool:
        for result in pool.map(run,[(int(k.split(':')[0]),int(k.split(':')[1]) if ':' in k else None) for k in args.cases]):print(result,flush=True)
