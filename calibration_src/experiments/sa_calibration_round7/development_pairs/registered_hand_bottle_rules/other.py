"""Probe remaining bottle types at registered inputs with ordinary retail actions."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys
from . import original as smoke
from .source import HERE,campaign,replay,parent
from ...ordinary_pairs.brew.session import reader as potion_reader
from ..registered_three_shapes.position import read as physical
from ..registered_setup_optional import original as fixture


def room():
    s=smoke.room().replace('case "RED_LOUSE":','''
        case "JAW_WORM":return new JawWorm(offset,0);
        case "CULTIST":return new Cultist(offset,0);
        case "GREMLIN_NOB":return new GremlinNob(offset,0);
        case "LAGAVULIN":return new Lagavulin(true);
        case "SLAVER_RED": case "RED_SLAVER":return new SlaverRed(offset,0);
        case "SPIKE_SLIME_S":return new SpikeSlime_S(offset,0,0);
        case "SNAKE_PLANT":return new com.megacrit.cardcrawl.monsters.city.SnakePlant(offset,0);
        case "SHELLED_PARASITE":return new com.megacrit.cardcrawl.monsters.city.ShelledParasite(offset,0);
        case "RED_LOUSE":''').replace('case "THIEVERY":','''
        case "METALLICIZE":return new MetallicizePower(owner,amount);
        case "BUFFER":return new BufferPower(owner,amount);
        case "PLATED_ARMOR":return new PlatedArmorPower(owner,amount);
        case "MALLEABLE":return new MalleablePower(owner,amount);
        case "ENRAGE":return new AngerPower(owner,amount);
        case "THIEVERY":''')
    s=s.replace('m.powers.add(power(m,kv.getKey(),kv.getValue().getAsInt()));','''if(kv.getKey().equals("ASLEEP")){
                java.lang.reflect.Field asleep=m.getClass().getDeclaredField("asleep");asleep.setAccessible(true);asleep.setBoolean(m,true);
            }else m.powers.add(power(m,kv.getKey(),kv.getValue().getAsInt()));''')
    s=s.replace('p.hand.refreshHandLayout();','''for(String key:new String[]{"potion","card","shuffle"}){
            com.megacrit.cardcrawl.random.Random rng=new com.megacrit.cardcrawl.random.Random(1L);
            JsonArray words=plan.getAsJsonArray(key+"_rng");rng.random.setState(Long.parseUnsignedLong(words.get(0).getAsString()),Long.parseUnsignedLong(words.get(1).getAsString()));
            rng.counter=words.get(2).getAsInt();if(key.equals("potion"))AbstractDungeon.potionRng=rng;else if(key.equals("card"))AbstractDungeon.cardRandomRng=rng;else AbstractDungeon.shuffleRng=rng;
            }p.hand.refreshHandLayout();''')
    return s.replace('}else node.room=new MonsterRoom();','''}else if(plan.get("room").getAsString().equals("ELITE")){
        AbstractDungeon.eliteMonsterList.clear();AbstractDungeon.eliteMonsterList.add("Gremlin Nob");node.room=new MonsterRoomElite();
        }else node.room=new MonsterRoom();''')


def inputs(c,slot,operation):
    # Start from identical cards, belt, HP, powers and enemy objects. Use a real opening input.
    cfg=smoke.inputs(c,'dropped')
    b=c['before'];a=c['action'];menu=c['menu']
    pots=fixture.exits.paired.source.POTIONS
    cfg['belt']=[pots.get(int(w)) for w in b['belt'][:2]]
    e,_,_=replay(parent,c['job'],c['prefix'][:-1])
    rng=physical(e)
    cfg['potion_rng']=list(potion_reader().stream(e._source._env))
    for k in ('card','shuffle'):cfg[k+'_rng']=rng[k]
    cfg['room']={4:'ELITE',5:'MONSTER',7:'BOSS'}[int(b['source_phase'][2])]
    cfg['actors']=b['rows']['rows']
    opening='potion use '+str(a-70) if 70<=a<75 else fixture.exits.command(a)
    potion=menu['belt'][slot]
    if not potion:raise ValueError('Expected a filled picker slot')
    name=None if 70<=a<75 else b['names'][b['piles'][0][a%10][0]-1]
    n=1
    if name=='Concentrate':
        n=2 if b['piles'][0][a%10][2] else 3
    cmd=f'potion {operation} {slot}'+(' 0' if operation=='use' and potion=='Weak Potion' else '')
    cfg['commands']=[opening]+['choose 0']+ [cmd]+['choose 0']*(n-1)+['confirm']
    if operation=='use' and potion=='GamblersBrew':cfg['commands']+=['choose 0','confirm']
    cfg['commands']+=['stop_after']
    return cfg


def peer():
    return (HERE/'peer.py').read_text().replace("""if mode=='stop':""","""if mode=='stop_after':
                if ui=='NONE' and 'end' not in rights:continue
            elif mode=='stop':""").replace("""elif mode=='play':""","""elif mode=='play' or (mode=='potion' and not rows):
                if ui!='NONE' or mode not in rights:continue
            elif mode=='unused':""").replace("""if mode in ('stop','reward'):""","""if mode in ('stop','stop_after','reward'):""")


def run(i,slot,operation):
    path=HERE/f'CASE_{i}.json';cfg=inputs(campaign.read(path),slot,operation)
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.curl='+str(root),'-Dspire.r7.picker='+str(root)]
    with TemporaryDirectory() as tmp:
        folder=Path(tmp);rf=folder/'CurlRoom.java';wf=folder/'FixtureHand.java';p=folder/'peer.py'
        rf.write_text(room());wf.write_text(smoke.witness().replace('out.add("enemies",enemies);','''out.add("enemies",enemies);
            com.megacrit.cardcrawl.random.Random rr=AbstractDungeon.potionRng;JsonArray rng=new JsonArray();rng.add(Long.toUnsignedString(rr.random.getState(0)));rng.add(Long.toUnsignedString(rr.random.getState(1)));rng.add(Integer.toString(rr.counter));out.add("potion_rng",rng);'''));p.write_text(peer())
        classes=[rf,wf,fixture.exits.source.HERE/'PriorCasualty.java',fixture.hand.HERE.parent/'act_four_edits/rebirth/PickerClick.java']
        result=fixture.live.run(cfg['seed'],f'hand-bottle-{i}-{slot}-{operation}',classes,p,prepare)
        result['peer']=campaign.sha(p)
    result.pop('last',None);result.update(cfg=cfg,case=campaign.sha(path))
    report=HERE/f'OTHER_{i}_{slot}_{operation}.json';campaign.write(report,result)
    print(i,slot,operation,[(r['command'],r['screen'],r['witness']['hp']) for r in result['rows']],flush=True)

if __name__=='__main__':
    for item in sys.argv[1:]:
        i,slot,op=item.split(':');run(int(i),int(slot),op)
