"""Use original game classes for a causal strike with the registered physical enemies, draw order and Horn."""
from concurrent.futures import ProcessPoolExecutor
import json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from .survey import HERE,campaign
from ..registered_liquid_return_family import original as previous
from ..registered_enemy_exits import original as cards

MOVES={'ACID_SLIME_M_TACKLE':'NORMAL_TACKLE','SENTRY_BOLT':'BOLT','SENTRY_BEAM':'BEAM','FUNGI_BEAST_BITE':'BITE','FUNGI_BEAST_GROW':'GROW',
       'SNEAKY_GREMLIN_PUNCTURE':'PUNCTURE','MAD_GREMLIN_SCRATCH':'SCRATCH','FAT_GREMLIN_SMASH':'BLUNT','SHIELD_GREMLIN_PROTECT':'PROTECT',
       'JAW_WORM_CHOMP':'CHOMP','SPIKE_SLIME_M_FLAME_TACKLE':'FLAME_TACKLE','GREEN_LOUSE_BITE':'BITE','RED_LOUSE_BITE':'BITE'}
def room():
    src=previous.room().replace('case "BLUE_SLAVER":','case "SHIELD_GREMLIN":return new GremlinTsundere(offset,0);case "JAW_WORM":return new JawWorm(offset,0);case "BLUE_SLAVER":')
    src=src.replace('case "THIEVERY":','case "METALLICIZE":return new MetallicizePower(owner,amount);case "FRAIL":return new FrailPower(owner,amount,false);case "THIEVERY":')
    src=src.replace('p.potionSlots=2;','p.potionSlots=plan.getAsJsonArray("belt").size();')
    return src.replace('p.hand.refreshHandLayout();','''AbstractDungeon.actNum=plan.get("act").getAsInt();
        for(int j=0;j<actors.size();j++)Moves.restore(room.monsters.monsters.get(j),actors.get(j).getAsJsonObject());
        p.hand.refreshHandLayout();''')

def run(job):
    i,control=job;p=HERE/f'CASE_{i}.json';case=campaign.read(p);b=case['before'];pp=b['player'];ca=case['action']
    def names(group):return [[b['names'][c[0]-1],*c[1:]] for c in group]
    held=[[cards.paired.native_relic({name:code for code,name in cards.REL.items()}[k]),int(n)-1] for k,n in b['relics']]
    if control=='horn_off':held=[x for x in held if x[0]!='Gremlin Horn']
    actors=[]
    from silent_env.observation import schema
    intent_ids={v+1:k for k,v in schema()['enums']['Intent'].items()}
    for a,m,encoded in zip(b['rows']['rows'],b['hidden']['rows'],b['raw_rows']):
        actors.append(dict(a,move=m['move_name'],move_field=MOVES[m['move_name']],misc=m['misc'],intent=intent_ids.get(encoded[7],'NONE'),displayed_damage=int(encoded[8]),hits=int(encoded[9])))
    if control=='nonlethal':
        victim=actors[(ca-10)//10]
        victim['hp']=victim['max']
    cfg=dict(index=i,seed=case['job']['seed'],floor=int(b['stats'][3]),act=int(b['stats'][4]),actors=actors,
             stats=b['cash_hp'],piles=[names(seq) for seq in b['piles'][:3]],exhaust=names(b['exhaust']),held=held,
             belt=[cards.paired.source.POTIONS.get(k) for k in b['belt'][:len(b['belt'])] if k is not None],
             energy=int(pp.get('energy',0)),block=int(pp.get('block',0)),turn=int(pp.get('turn',0))+1,
             powers={k[7:].upper():int(n) for k,n in pp.items() if k.startswith('status_')},
             commands=[cards.command(ca),'stop'],screens=['NONE','NONE'],**{k:b['hidden'][k] for k in ('ai','shuffle','card')})
    if control.startswith('follow-'):
        follow=int(control[7:]);cfg['commands'].insert(1,cards.command(follow));cfg['screens'].insert(1,'NONE')
    # The public observation pads potion coordinates to five; data for the actual slots come from the old full frame.
    cfg['belt']=[cards.paired.source.POTIONS.get(k) for k in b['belt'][:int(b['cash_hp'][16])]] if len(b['cash_hp'])>16 else [cards.paired.source.POTIONS.get(k) for k in b['belt'][:len(next(x['old']['belt'] for x in campaign.read(HERE/'SOURCE_52.json')['cases'] if x['index']==i))]]
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)));return ['-Dr7.curl='+str(root),'-Dr7.hornslot='+str((ca-10)//10)]
    with TemporaryDirectory() as temp:
        t=Path(temp);v=t/'CurlRoom.java';w=t/'FixtureHand.java';v.write_text(room());w.write_text(previous.witness())
        peer=t/'peer.py';peer.write_text((previous.source.HERE/'causal_peer.py').read_text().replace("dict(status=status,rows=rows,last=frame)","dict(status=status,rows=rows,last=frame,horn=[json.loads(x) for x in (root/'horn').read_text().splitlines()] if (root/'horn').exists() else [])"))
        extras=[]
        if control=='fade':
            extras=[HERE/'Frames.java'];text=peer.read_text()
            text=text.replace("            if op=='stop':save('settled',frame);return", """            if op=='stop':
                limit=time.monotonic()+16
                while time.monotonic()<limit:
                    file=root/'fade'
                    traces=[json.loads(x) for x in file.read_text().splitlines() if x.endswith('}')] if file.exists() else []
                    if traces and traces[-1]['tick']>=210:break
                    time.sleep(.1)
                frame['fade_updates']=traces;save('settled',frame);return""")
            peer.write_text(text)
        out=previous.live.run(cfg['seed'],f'death-horn-{i}-{control}',[v,w,previous.previous.exits.source.HERE/'PriorCasualty.java',HERE/'Moves.java',HERE/'HornWatch.java',*extras],peer,prepare)
        out['peer']=campaign.sha(peer)
    out.pop('last',None);out.update(index=i,control=control,setup=cfg,case=campaign.sha(p))
    campaign.write(HERE/f'ORIGINAL_{i}_{control}.json',out);print(i,control,out['horn'],flush=True)
if __name__=='__main__':
    jobs=[(int(x.split('/')[0]),x.split('/')[1] if '/' in x else 'present') for x in sys.argv[1:]]
    with ProcessPoolExecutor(2) as pool:list(pool.map(run,jobs))
