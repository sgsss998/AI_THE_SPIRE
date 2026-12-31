"""Compare the actually delivered attack, rolled next turn and both sides of lethal damage."""
import copy
import gzip
import hashlib
import json
import subprocess
from zipfile import ZipFile
from experiments.ordinary_reward_hooks193.audit import ARCHIVE,JAR
from ...background_native.offscreen_probe import R6,RETAIL
from .original import HERE,campaign

files=campaign.files


def read_packed(file):
    return json.loads(gzip.decompress(file.read_bytes()))


def converter():
    src=R6/'game/mods/CommunicationMod.jar'
    name='communicationmod.GameStateConverter'
    code=subprocess.check_output([str(JAR.parent/'jre/bin/java'),'-cp',
        str(ARCHIVE/'oracle_work/tools/classes')+':'+str(JAR.parent/'ModTheSpire.jar'),
        'DumpNativeBytecode',str(src),name],text=True)
    method,= [m for m in code.split('\nMETHOD ') if 'LDC_W move_base_damage' in m]
    expected=['AbstractMonster.intent:', 'EnemyMoveInfo.nextMove:', 'LDC_W move_base_damage',
              'EnemyMoveInfo.baseDamage:', 'IFLE', 'LDC_W move_adjusted_damage', 'LDC_W move_adjusted_damage','EnemyMoveInfo.baseDamage:']
    offsets=[];pos=0
    for term in expected:
        start=method.index(term,pos)
        offsets.append(int(method[method.rfind('\n',0,start)+1:start].split(':',1)[0]))
        pos=start+len(term)
    with ZipFile(src) as jar:
        clazz=hashlib.sha256(jar.read(name.replace('.','/')+'.class')).hexdigest()
    return dict(jar=files.sha(src),class_sha=clazz,method=method.splitlines()[0],offsets=offsets)


def compare(delta,model,real):
    assert model['delta']==real['control_hp']==delta and real['status']=='settled' and real['executed']==131
    assert real['source']==RETAIL and real['fixture_sources']['Intent.java']==files.sha(HERE/'Intent.java')
    start,end=real['phases'][0],real['phases'][-1]
    sim,end_sim=model['before'],model['after']
    assert start['hp']==sim['hp']+delta==1+delta
    for a,b in ((start,sim),(end,end_sim)):
        for k in ('block','gold','enemy_hp','enemy_block','poison'):
            assert a[k]==b[k],(k,a[k],b[k])
        assert list(map(int,a['ai']))==b['ai'] and a['turn']==b['turn']+1
    assert end['hp']==end_sim['hp']==delta and model['coins_hp']==[61,delta]
    assert start['moves']=='[1, 1]' and start['move']==1 and start['intent']=='ATTACK' and start['damage']==11
    assert end['moves']=='[1, 1, 2]' and end_sim['move']=='LOOTER_SMOKE_BOMB' and end_sim['last']=='LOOTER_MUG'
    assert end_sim['ai'][-1]==sim['ai'][-1]+1 and end_sim['enemy_hp']==(32 if delta else 35)
    g=real['after']['game_state'];actor,=g['combat_state']['monsters']
    assert (actor['id'],actor['move_id'],actor['move_base_damage'],actor['move_adjusted_damage'],actor['move_hits'])==('Looter',2,-1,-1,1)
    assert g['current_hp']==delta and g['gold']==61 and actor['current_hp']==end['enemy_hp']
    assert sim['move']==sim['last']=='LOOTER_MUG' and model['legal_before']==[170]
    assert model['before_row'][7:10]==[1,11,1] and end['damage']==11
    if delta:
        assert (end['move'],end['intent'],actor['intent'])==(2,'DEFEND','DEFEND')
        assert model['after_row'][7:10]==[9,0,0] and 170 in model['legal_after'] and not model['done']
    else:
        assert (end['move'],end['intent'],actor['intent'])==(1,'ATTACK','ATTACK')
        assert model['after_row'][7:10]==[1,11,1] and not model['legal_after'] and model['done'] and g['screen_type']=='GAME_OVER'
    return dict(added_test_hp=delta,after_hp=end['hp'],enemy_hp=end['enemy_hp'],gold=end['gold'],poison=end['poison'],
                original_display=end['intent'],original_last_displayed_damage=end['damage'],original_queued_move=actor['move_id'],
                wire_damage=actor['move_adjusted_damage'],model_public_intent_and_damage=model['after_row'][7:10],ai_words=end_sim['ai'])


def run():
    pair=read_packed(HERE.parent/'registered_family_candidate/originals/13.json.gz')
    assert pair['checked_original_inputs']==pair['original_inputs']==132
    finding,=pair['unbound_or_different']
    assert finding['kind']=='state' and (finding['index'],finding['phase'])==(132,'after')
    assert finding['fields']=={'incoming':{'original':[[-1,1]],'model':[[11,1]]}}
    model=files.read(HERE/'MODEL.json'); assert model['signature']==pair['signature']['state_sha256']
    rows=[];reject=[]
    for d,w in enumerate(model['rows']):
        path=HERE/f'RETAIL_plus{d}.json.gz';original=read_packed(path)
        assert files.sha(path)==w['original_sha'] and original['journal']==pair['journal_sha256']
        rows.append(compare(d,w,original))
        for k in ('gold','enemy_hp','poison','ai','move'):
            copy_w=copy.deepcopy(w)
            val=copy_w['after'][k]
            if k=='ai':val[0]+=1
            elif k=='move':copy_w['after'][k]='LOOTER_MUG'
            else:copy_w['after'][k]+=1
            try:compare(d,copy_w,original)
            except AssertionError:reject.append([d,k])
            else:raise ValueError(('corrupted result accepted',d,k))
    result=dict(seed=str(int(pair['seed'])%(1<<64)),original_inputs=132,field_group_checks=pair['field_group_checks'],
                original_archive=files.read(HERE.parent/'registered_emerald_comparison/ARCHIVE_13.json')['archive'],
                raw_difference=finding,terminal=pair['terminal_pairs'],signature=model['signature'],measured_decision_differences=0,
                wire_converter=converter(),branches=rows,rejected_corruptions=reject,model=files.sha(HERE/'MODEL.json'))
    files.write(HERE/'AUDIT.json',result)
    print(result['seed'],result['branches'])

if __name__=='__main__':run()
