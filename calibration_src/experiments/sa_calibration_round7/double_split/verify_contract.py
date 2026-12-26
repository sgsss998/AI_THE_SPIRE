from dataclasses import replace
import subprocess
from experiments.ordinary_reward_hooks193.audit import ARCHIVE,JAR
from experiments.sa_calibration_round6.reference import write,sha
from experiments.sa_calibration_round3.fresh.replay import hand
from verify.lightspeed_adapter import monster_id
from ..oracles import dome
from ..wall.verify import legal
from ..grids.verify import step
from . import candidate,evidence,coordinates,audit,session

def installed_bridge():
    jar=JAR.parent/'mods/CommunicationMod.jar'
    cmd=[str(JAR.parent/'jre/bin/java'),'-cp',str(ARCHIVE/'oracle_work/tools/classes')+':'+str(JAR.parent/'ModTheSpire.jar'),'DumpNativeBytecode',str(jar),'communicationmod.CommandExecutor']
    blocks=subprocess.check_output(cmd,text=True).split('\nMETHOD ')[1:]
    methods={k:[x for x in body.splitlines() if 'MonsterGroup.monsters' in x or 'ArrayList.size()' in x or 'ArrayList.get(' in x or 'parseInt' in x or 'ISUB' in x or 'CardQueueItem.<init>' in x or 'AbstractPotion.use(' in x] for m in blocks for k,_,body in [m.partition('\n')] if k.startswith(('executePlayCommand(','executePotionCommand('))}
    assert len(methods)==2 and all(sum('MonsterGroup.monsters' in x for x in body)==2 for body in methods.values())
    return dict(mod_sha256=sha(jar),methods=methods)

def fixture(e,f):
    actors=[dict(id=monster_id(e._source._backend.MONSTER_NAMES[int(z[0])-1]),current_hp=z[1],max_hp=z[2],is_gone=not bool(z[6]),half_dead=False) for z in coordinates.rows(f)]
    return dict(combat_state=dict(monsters=actors,hand=[dict(id=n,upgrades=u) for n,u in hand(f,e)]),
        potions=[dict(id=coordinates.POT[int(k)].replace('_',' ') if k else 'Potion Slot') for k in f.state.vector[17:17+int(f.state.vector[16])]])
def negative(f):
    bits=list(f.supported_actions);bits[193]=True
    bad=replace(f,supported_actions=tuple(bits),policy_mask=tuple(bits))
    assert any(x['kind']=='dead_target_193' for x in audit.validate_frame(bad))
    state=list(f.state.vector);state[-54]=state[-106]
    bad=replace(f,state=replace(f.state,vector=tuple(state)))
    assert any(x['kind']=='seven_monster_id_order' for x in audit.validate_frame(bad))

def cases():
    results=[]
    for r in evidence.read():
        e,s,f=evidence.to(candidate,r['seed'],r['actions']);native=fixture(e,f);assert not audit.validate_frame(f)
        negative(f)
        for a in legal(f):
            addr=coordinates.decode(a);cmd=coordinates.retail_command(a,native,f,e)
            if addr is not None:
                assert cmd is not None and coordinates.retail_action(cmd,native,f,e)==a,(a,cmd)
            else:assert cmd is None
            results.append(dict(seed=r['seed'],action=a,command=cmd))
        assert coordinates.retail_action('play 1 5',native,f,e) is None
        assert coordinates.retail_action('potion use 0 5',native,f,e) is None
        assert coordinates.parse_command('end') is None and coordinates.parse_command(170) is None
    return results
def main():
    data=cases();write(evidence.HERE/'CONTRACT.json',dict(bridge=installed_bridge(),simulator_samples=data,
        counts=dict(physical_target_ids=2*15,old_unchanged=193),scope='Original mod bytecode and original Java object-order proof. Command round trips use reconstructed communication rows at natural simulator prefixes.'))
    print('command checks',len(data))
if __name__=='__main__':main()
