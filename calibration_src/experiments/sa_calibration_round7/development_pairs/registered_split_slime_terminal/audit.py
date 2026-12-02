"""Bind the one elapsed-time command and independently compare the seven original bodies and the surviving-turn control."""
import gzip,json
from copy import deepcopy
from . import edition,roster
from experiments.sa_calibration_round3.death.split import SPLITTERS
from ..registered_match_recording import recover,adjudicate
from ..registered_shop_frontiers.sales_audit import RETAIL
from ..registered_mushroom_fruit import channels
from ... import campaign
H=edition.HERE
M=recover.HERE
NAMES={'SpikeSlime_M':roster.SPIKE,'AcidSlime_M':roster.ACID,'SpikeSlime_L':roster.LARGE_SPIKE,
       'SlimeBoss':roster.BOSS,'AcidSlime_L':roster.LARGE_ACID}
INTENT={'DEBUFF':6,'ATTACK_DEBUFF':3,'ATTACK':1,'UNKNOWN':17}
def read(path):return json.loads(gzip.decompress(path.read_bytes()))
def actors(g,frame):
    monsters=g['combat_state']['monsters'];n=len(monsters)
    assert n==frame['count'] and n in (5,7)
    assert [g['current_hp'],g['combat_state']['player']['block']]==[frame['hp'],frame['block']]
    for r,m in zip(frame['rows'][:n],monsters,strict=True):
        assert r[:4]==[NAMES[m['id']],m['current_hp'],m['max_hp'],m['block']]
        assert bool(r[4])==m['is_gone'] and bool(r[6])==(m['current_hp']>0 and not m['is_gone'])
        expected={p['id']:p['amount'] for p in m['powers']}
        encoded={name:r[i] for name,i in (('Poison',18),('Weakened',23)) if r[i]}
        if r[6] and r[0] in SPLITTERS:encoded['Split']=-1
        assert encoded==expected,(g['floor'],m['id'],encoded,expected)
        assert not any(r[i] for i in range(10,52) if i not in (18,23))
        if r[6]:
            assert r[7]==INTENT[m['intent']]
            attack=m['intent'].startswith('ATTACK')
            assert r[8:10]==([m['move_adjusted_damage'],m['move_hits']] if attack else [0,0])
def wait():
    folder=recover.FOLDER/'target6_wait1_01';first,last=recover.native.rows(folder/'CORPSE_WAIT.jsonl')
    assert first['phase']=='first' and last['phase']=='cleared' and first['index']==last['index']==282
    a,b=first['snapshot'],last['snapshot']
    assert a['session']==b['session'] and a['sequence']<b['sequence'] and 'wait' in a['raw']['available_commands']
    wires=recover.native.rows(folder/'wire.jsonl')
    assert all(z['command'] in ('ready','state','wait') for z in wires if a['sequence']<=z['sequence']<b['sequence'])
    packet=dict(command='wait',before=a,after=b)
    cap=adjudicate.captures(folder,[packet]);assert adjudicate.original(cap,a) and adjudicate.original(cap,b)
    _,left,right=recover.canonical(packet)
    powers=left['combat_state']['monsters'][2].pop('powers');after=right['combat_state']['monsters'][2].pop('powers')
    assert {q['id']:q['amount'] for q in powers}=={'Poison':3,'Weakened':1} and after==[] and left==right
    f=read(H/'MODEL_target6.json.gz');p,q=f['frames']['282'],f['passive']
    actors(a['raw']['game_state'],p);actors(b['raw']['game_state'],q)
    assert 223 in p['legal'] and 223 not in q['legal'] and q['base_steps']==p['base_steps'] and p['raw']==q['raw']
    return dict(original=recover.native.digest(M/'ORIGINAL18_target6_wait1_01.tar.gz'),before=a['raw_hash'],after=b['raw_hash'],model=recover.native.digest(H/'MODEL_target6.json.gz'))
def check():
    raw=read(H/'REPLAY18_slimes02.json.gz');g=adjudicate.audit(H/'REPLAY18_slimes02.json.gz')
    assert g['replayed']==g['original_actions']==290 and g['signature']['state_sha256']==edition.interface_signature().state_sha256
    finding,=g['remaining'];binding=wait()
    assert (finding['index'],finding['kind'],finding['evidence'])==(283,'unmatched_model_actions',[223])
    matches={}
    for spec,capture,target in [('lethal','slimes02',3),('target0','target0_wait0_01',0),('target6','target6_wait1_01',6)]:
        f=read(H/f'MODEL_{spec}.json.gz');journal=recover.native.rows(recover.FOLDER/capture/'ACTIONS.jsonl')
        assert f['signature']==g['signature']['state_sha256'] and len(journal)==290 and journal[-2]['command']==f'play 2 {target}'
        for i in range(280,291):actors(journal[i-1]['after']['raw']['game_state'],f['frames'][str(i)])
        assert len(set(f['negative']))==7 and f['frames']['290']['done'] and not f['frames']['290']['legal']
        matches[spec]=dict(original=recover.native.digest(M/f'ORIGINAL18_{capture}.tar.gz'),model=recover.native.digest(H/f'MODEL_{spec}.json.gz'),physical_target=target,negative=f['negative'])
    for hp,spec in ((0,'lethal'),(14,'surviving')):
        path=M/f'SLIME_TURN_extra{hp}.json.gz';actual=read(path);f=read(H/f'MODEL_{spec}.json.gz')
        assert actual['source']==RETAIL and actual['source_journal']==raw['journal_sha256']
        assert actual['fixture_sources']['SlimeTurn.java']==recover.native.digest(M/'SlimeTurn.java')
        assert actual['executed']==289 and actual['issued_prefix_commands']==288 and actual['animation_ack_omitted']==46
        fixed=deepcopy(actual['before']);v=fixed['game_state'];v['current_hp']+=hp;v['combat_state']['player']['current_hp']+=hp
        assert fixed==actual['fixed'] and v['current_hp']==1+hp and v['combat_state']['player']['block']==9
        assert f['frames']['289']['hp']==1 and f['frames']['290']['hp']==(8 if hp else 0)
        actors(actual['after']['game_state'],f['frames']['290'])
        assert f['frames']['290']['done']==(not hp) and (170 in f['frames']['290']['legal'])==bool(hp)
        assert any(z['current_action']=='DamageAction' for z in actual['phases'])
        matches.setdefault(spec,{})['hp_control']=dict(delta=hp,original=recover.native.digest(path),model=recover.native.digest(H/f'MODEL_{spec}.json.gz'),end_hp=f['frames']['290']['hp'])
    # The other adjudications are already individually bound to the original board and typed powers.
    # The channels verifier also requires the full action inventory for every remaining discrepancy.
    reviews={(r['index'],r.get('phase')):r for r in g['matched_groups']}
    reviewed=[]
    for z in raw['unbound_or_different']:
        if z==finding:continue
        verified=reviews.pop((z['index'],z.get('phase')))
        reviewed.append({**z,'rule':verified['rule'],'capture':verified['raw']})
    assert not reviews
    reviewed.append({**finding,'rule':'elapsed_original_corpse_animation','capture':binding['after']})
    summary=channels.summarize(raw,[],reviewed)
    assert summary['all_checks_pass']
    result=dict(signature=g['signature']['state_sha256'],seed=g['seed'],inputs=290,field_groups=raw['field_group_checks'],
                archive=recover.native.digest(M/'ORIGINAL18_slimes02.tar.gz'),raw=recover.native.digest(H/'REPLAY18_slimes02.json.gz'),
                grounded=recover.native.digest(H/'GROUNDED18.json'),wait=binding,branches=matches,channels=summary)
    campaign.write(H/'RESULT.json',result);print(result['signature'],result['field_groups'],summary['remaining'],flush=True)
if __name__=='__main__':check()
