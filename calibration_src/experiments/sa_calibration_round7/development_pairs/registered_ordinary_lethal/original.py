"""Play the recorded lethal input with the original creature classes, relics and physical deck."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json,sys
from silent_env.observation import schema
from ..registered_death_queue_families import original as louse,survey
from ..registered_death_lifecycle import original as old
from . import capture
MOVES=dict(louse.MOVES,TASKMASTER_SCOURING_WHIP='SCOURING_WHIP',GREMLIN_NOB_SKULL_BASH='SKULL_BASH',CULTIST_INCANTATION='INCANTATION',
           CHOSEN_HEX='HEX',CULTIST_DARK_STRIKE='DARK_STRIKE',CHOSEN_DRAIN='DRAIN',BYRD_STUNNED='STUNNED',BYRD_PECK='PECK',BYRD_SWOOP='SWOOP',
           ACID_SLIME_S_TACKLE='TACKLE',SPIKE_SLIME_S_TACKLE='TACKLE',GREMLIN_WIZARD_CHARGING='CHARGE')
def room():
    s=louse.room()
    kinds={'TASKMASTER':'com.megacrit.cardcrawl.monsters.city.Taskmaster(offset,0)','CHOSEN':'com.megacrit.cardcrawl.monsters.city.Chosen(offset,0)',
          'BYRD':'com.megacrit.cardcrawl.monsters.city.Byrd(offset,0)','CULTIST':'Cultist(offset,0)','GREMLIN_NOB':'GremlinNob(offset,0)'}
    s=s.replace('case "BLUE_SLAVER":',''.join('case "'+k+'":return new '+v+';' for k,v in kinds.items() if 'case "'+k+'":' not in s)+'case "BLUE_SLAVER":')
    powers={'LOSE_STRENGTH':'new LoseStrengthPower(owner,amount)','FLIGHT':'new FlightPower(owner,amount)','RITUAL':'new RitualPower(owner,amount,owner.isPlayer)',
            'CORPSE_EXPLOSION':'new CorpseExplosionPower(owner)','ENRAGE':'new AngerPower(owner,amount)','HEX':'new HexPower(owner,amount)'}
    return s.replace('case "THIEVERY":',''.join('case "'+k+'":return '+v+';' for k,v in powers.items() if 'case "'+k+'":' not in s)+'case "THIEVERY":')
def run(spec):
    num,*parts=spec.split('/');i=int(num);mode=parts[0] if parts else 'present';c=survey.d.read(capture.HERE/f'CASE_{i}.json');b=c['before'];act=c['action']
    assert b['rows']['physical_order']==list(range(len(b['rows']['rows'])))
    def pile(cards):return [[b['names'][r[0]-1],*r[1:]] for r in cards]
    relics={name:code for code,name in old.cards.REL.items()};intent={v+1:k for k,v in schema()['enums']['Intent'].items()}
    actors=[]
    for x,z,r in zip(b['rows']['rows'],b['hidden']['rows'],b['raw_rows']):
        powers=dict(x['powers']) if x['targetable'] else {}
        if mode=='no_explosion':powers.pop('CORPSE_EXPLOSION',None)
        actors.append(dict(x,powers=powers,move=z['move_name'],move_field=MOVES[z['move_name']],misc=z['misc'],intent=intent.get(r[7],'NONE'),displayed_damage=int(r[8]),hits=int(r[9])))
    held=[[old.cards.paired.native_relic(relics[k]),int(n)-1] for k,n in b['relics'] if mode!='no_specimen' or k!='THE_SPECIMEN']
    if mode=='nonlethal':actors[(act-10)//10]['hp']=actors[(act-10)//10]['max']
    pp=b['player'];commands=[old.cards.command(act),'stop']
    if mode.startswith('follow-'):commands.insert(1,old.cards.command(int(mode[7:])))
    cfg=dict(index=i,seed=c['job']['seed'],floor=int(b['stats'][3]),act=int(b['stats'][4]),actors=actors,stats=b['cash_hp'],piles=[pile(v) for v in b['piles'][:3]],
             exhaust=pile(b['exhaust']),held=held,belt=[old.cards.paired.source.POTIONS.get(x) for x in b['belt'][:4 if any(k=='POTION_BELT' for k,n in b['relics']) else 2]],
             energy=int(pp.get('energy',0)),block=int(pp.get('block',0)),turn=int(pp.get('turn',0))+1,
             powers={k[7:].upper():int(n) for k,n in pp.items() if k.startswith('status_')},commands=commands,screens=['NONE']*len(commands),**{k:b['hidden'][k] for k in ('ai','shuffle','card')})
    def setup(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)));return ['-Dr7.curl='+str(root)]
    with TemporaryDirectory() as t:
        root=Path(t);r=root/'CurlRoom.java';w=root/'FixtureHand.java';r.write_text(room());w.write_text(old.previous.witness())
        peer=root/'peer.py';peer.write_text((old.previous.source.HERE/'causal_peer.py').read_text().replace('dict(status=status,rows=rows,last=frame)',
           "dict(status=status,rows=rows,last=frame,damage=[json.loads(x) for x in (root/'barrier').read_text().splitlines()] if (root/'barrier').exists() else [])"))
        out=old.previous.live.run(cfg['seed'],'ordinary-death-'+str(i)+'-'+mode,[r,w,old.previous.previous.exits.source.HERE/'PriorCasualty.java',old.HERE/'Moves.java',survey.HERE/'Barrier.java'],peer,setup)
    out.update(case=survey.d.sha(capture.HERE/f'CASE_{i}.json'),setup=cfg)
    survey.d.write(capture.HERE/f'ORIGINAL_{i}_{mode}.json',out)
    print(i,mode,[(a['id'],a['current_hp']) for a in out['rows'][-1]['actors']],flush=True)
if __name__=='__main__':
    for arg in sys.argv[1:]:run(arg)
