"""Use genuine combat input on the occupied three-card offer and retain each physical state."""
from pathlib import Path
from tempfile import TemporaryDirectory
from functools import lru_cache
import json,sys
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_permanent_picker_belt.original import room
from ..registered_hand_bottle_rules import other
from ..registered_setup_optional import original as fixture
from . import source

def witness():
    t=other.smoke.witness();pivot='out.add("enemies",enemies);';assert t.count(pivot)==1
    t=t.replace(pivot,pivot+'''for(String key:new String[]{"potion","card","shuffle"}){
        com.megacrit.cardcrawl.random.Random traceRng=key.equals("potion")?AbstractDungeon.potionRng:key.equals("card")?AbstractDungeon.cardRandomRng:AbstractDungeon.shuffleRng;
        JsonArray stream=new JsonArray();stream.add(Long.toUnsignedString(traceRng.random.getState(0)));stream.add(Long.toUnsignedString(traceRng.random.getState(1)));stream.add(Integer.toString(traceRng.counter));out.add(key+"_rng",stream);}''')

    insert="""JsonArray currentOffers=new JsonArray();
        if(AbstractDungeon.screen==AbstractDungeon.CurrentScreen.CARD_REWARD){
            java.lang.reflect.Field cardsField=AbstractDungeon.cardRewardScreen.getClass().getDeclaredField("rewardGroup");cardsField.setAccessible(true);
            for(Object value:(java.util.List<?>)cardsField.get(AbstractDungeon.cardRewardScreen))currentOffers.add(((AbstractCard)value).uuid.toString());
        }
        out.add("displayed_uuids",currentOffers);String transport=currentOffers.toString()+enemies.toString();
        if(!transport.equals(lastTransport)){
            lastTransport=transport;
            communicationmod.GameStateListener.registerStateChange();
        }
        """
    return t.replace('static String old="";','static String old="",lastTransport="";').replace('String text=out.toString();',insert+'String text=out.toString();')

def driver():
    text=other.peer().replace("elif mode=='unused':",'elif mode=="primary":\n                if ui!="NONE" or "potion" not in rights:continue\n            elif mode==\'unused\':').replace("elif mode=='unused':","""elif mode in ('offer','skipoffer'):
                if ui!='CARD_REWARD' or ('choose' if mode=='offer' else 'skip') not in rights:continue
            elif mode in ('potion','reject') and ui=='CARD_REWARD':
                if 'potion' not in rights:continue
            elif mode=='unused':""").replace('print(cmd,flush=True)',"print(cmd.replace('primary','potion use 0').replace('offer ','choose ').replace('skipoffer','skip'),flush=True)")

    # Keep transport and physical witness diagnostics when two CARD_REWARD menus follow one another.
    text=text.replace("if ui=='HAND_SELECT' and any","""if ui=='CARD_REWARD' and 'displayed_uuids' in w and w['displayed_uuids']!=[c['uuid'] for c in g['screen_state'].get('cards',[])]:continue
            if w.get('enemies') and any(x['powers']!={p['id']:p['amount'] for p in m['powers']} for x,m in zip(w['enemies'],g.get('combat_state',{}).get('monsters',[]))):continue
            if ui=='HAND_SELECT' and any""")
    return text.replace("if pending_error or not msg.get('ready_for_command'):continue","""if msg.get('in_game'):
                physical_log=root/'witness'
                if physical_log.is_file():
                    last=dict(raw_screen=msg.get('game_state',{}).get('screen_type'),ready=msg.get('ready_for_command'),physical=json.loads(physical_log.read_bytes()),commands=msg.get('available_commands',[]))
            if pending_error or not msg.get('ready_for_command'):continue""")

@lru_cache
def cfg_for(i):
    c=source.files.read(source.HERE/f'CASE_{i}.json');slot=next(j for j,x in enumerate(c['after']['belt'][:2]) if x)
    belt=[source.old.POTIONS.get(w) for w in c['before']['belt'][:2]]
    case=dict(c,action=c['prefix'][-1],menu=dict(belt=belt,floor=int(c['before']['stats'][3])))
    cfg=bind(other.inputs,parent=source.parent)(case,slot,'use')
    return cfg,slot,belt[slot]

def run(i,mode,first,extra):
    c=source.files.read(source.HERE/f'CASE_{i}.json')
    began_with_lethal=any(z['id']=='FUNGI_BEAST' and not z['targetable'] and z['powers'] for z in c['before']['rows']['rows'])
    tag='FAST' if began_with_lethal else 'RETAIL'
    path=source.HERE/f'{tag}_{i}_{mode}_{first}_{extra}.json'
    if path.exists():return
    cfg0,slot,potion=cfg_for(i);cfg=cfg0.copy()
    cmds=[cfg['commands'][0]]
    if began_with_lethal:
        prefix=c['prefix'][:-1];e,s,f=source.old.hand.replay(source.parent,c['job'],prefix[:-1]);b=source.old.snapshot(e,f);a=prefix[-1]
        assert a<60 and b['rows']['rows'][0]['targetable'] and not c['before']['rows']['rows'][0]['targetable'] and c['prefix'][-1]==70
        cfg=bind(other.inputs,parent=source.parent)(dict(c,prefix=prefix,before=b,action=a,menu=dict(floor=int(b['stats'][3]),belt=[source.old.POTIONS.get(x) for x in b['belt'][:2]])),slot,'use')
        cmds=[fixture.exits.command(a),'primary']
    if mode!='retain':cmds.append(('reject ' if mode=='reject' else '')+'potion '+('discard' if mode=='drop' else 'use')+' '+str(slot))
    cmds.append('skipoffer' if first==3 else 'offer '+str(first))
    if mode=='use' and potion=='ColorlessPotion':cmds.append('offer '+str(extra))
    if mode=='use' and potion=='GamblersBrew':cmds+=([] if extra==-1 else ['choose '+str(extra)])+['confirm']
    cmds+=['stop'];cfg['commands']=cmds
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
        flags=['-Dr7.curl='+str(root),'-Dspire.r7.picker='+str(root)]
        if mode=='use':flags.append('-Dspire.settledstate.enable=true')
        return flags
    with TemporaryDirectory() as d:
        d=Path(d);java=d/'CurlRoom.java';java.write_text(room().replace('case \"THIEVERY\":','case \"ENERGIZED\":return new EnergizedPower(owner,amount);case \"THIEVERY\":'));w=d/'FixtureHand.java';w.write_text(witness());peer=d/'peer.py';peer.write_text(driver())
        native=fixture.live.run(c['job']['seed'],f'occupied-card-offer-{i}-{mode}-{first}-{extra}',[java,w,fixture.exits.source.HERE/'PriorCasualty.java',fixture.hand.HERE.parent/'act_four_edits/rebirth/PickerClick.java'],peer,prepare)
        native['peer']=source.files.sha(peer)
    native.pop('last',None);native.update(began_with_lethal=began_with_lethal,spec=[i,mode,first,extra],case=source.files.sha(source.HERE/f'CASE_{i}.json'),cfg=cfg);source.files.write(path,native)
    print(i,mode,first,extra,[(z['screen'],z['command'],z['rights']) for z in native['rows'][1:2]],flush=True)

def jobs():
    cases=source.cases()
    for c in cases:yield c['index'],'retain',0,-1
    for c in cases:
        i=c['index'];base=source.files.read(source.HERE/f'RETAIL_{i}_retain_0_-1.json');allowed=(0,1,2,3) if 'skip' in base['rows'][1]['rights'] else (0,1,2)
        for first in allowed:
            if first:yield i,'retain',first,-1
        yield i,'drop',allowed[-1],-1
        _,slot,kind=cfg_for(i)
        if kind=='FairyPotion':yield i,'reject',1,-1
        elif kind=='ColorlessPotion':
            for k,first in enumerate(allowed):yield i,'use',first,k%3
        elif kind=='GamblersBrew':
            for k,first in enumerate(allowed):yield i,'use',first,-1 if k%2 else 0
        else:raise AssertionError(kind)
if __name__=='__main__':
    if sys.argv[1:]:run(int(sys.argv[1]),sys.argv[2],int(sys.argv[3]),int(sys.argv[4]))
    else:
        for spec in jobs():run(*spec)
