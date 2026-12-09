import gzip,json,tarfile
from . import candidate,branches
from .real import HERE
def run():
    db=branches.survey.d;h=HERE
    a=h.parent/'registered_emerald_comparison'/'ORIGINAL_RANDOM17.tar.gz'
    with tarfile.open(a) as tar:
        journal=[json.loads(line) for line in tar.extractfile('ACTIONS.jsonl')];start=json.loads(tar.extractfile('launch.json').read());assert start['seed_argument'] is None
    summary=db.read(h/'originals/17.json');q=json.load(gzip.open(h/'originals/17.json.gz'))
    sig=candidate.interface_signature().state_sha256;assert sig==summary['version']==q['signature']['state_sha256']
    assert not q['first_problem'] and not q['unbound_or_different'] and not q['raw_exact_differences'] and q['timer_mismatches']==0
    assert q['naturally_replayed'] and q['original_inputs']==q['checked_original_inputs']==len(journal)==120 and q['field_group_checks']==2373
    assert len(q['terminal_pairs'])==1 and q['terminal_pairs'][0]['native']==q['terminal_pairs'][0]['model']
    b=q['rows'][115];old=db.read(h.parent/'registered_rooms_and_boss_gifts'/'originals/17.json')
    assert old['first_problem']['index']==b['index']==116 and b['offered']==b['retail_legal']==[0,2,3,21,170]
    assert sorted(x['retail_action'] for x in old['first_problem']['evidence'])==[0,2,3]
    model=db.read(h/'MODEL_BRANCHES.json');assert model['signature']==sig
    checks=[]
    for slot in (0,3,2):
        physical=model['branches'][str(slot)];before=physical['prior'];after=physical['after']
        if slot:
            p=h/f'ORIGINAL_CARD_{slot}.json.gz';src=json.load(gzip.open(p));assert src['prefix']==115 and src['slot']==slot and src['source_archive']==db.sha(a)
            oldstate=src['before']['game_state'];state=src['after']['game_state'];source=db.sha(p)
        else:
            src=journal[115];oldstate=src['before']['raw']['game_state'];state=src['after']['raw']['game_state'];source=src['after']['raw_hash']
        combat1=oldstate['combat_state'];combat2=state['combat_state'];n1,n2=combat1['player'],combat2['player']
        assert (before['block'],before['energy'],after['block'],after['energy'])==(n1['block'],n1['energy'],n2['block'],n2['energy'])
        orig=combat1['hand'][slot];cardid=before['hand'][slot][1]
        assert (after['selection'],state['screen_type'])==((1,'NONE') if slot in (0,3) else (2,'HAND_SELECT'))
        if slot in (0,3):
            assert orig['id']=='Defend_G' and combat2['discard_pile'][-1]['uuid']==orig['uuid'] and after['discard'][-1][1]==cardid
            assert [x['uuid'] for x in combat2['hand']]==[x['uuid'] for j,x in enumerate(combat1['hand']) if j!=slot]
        else:
            assert orig['id']=='Survivor'
            assert [x['uuid'] for x in state['screen_state']['hand']]==[x['uuid'] for j,x in enumerate(combat1['hand']) if j!=slot]
            assert [x[1] for x in after['hand']]==[x[1] for j,x in enumerate(before['hand']) if j!=slot]
        checks.append(dict(action=slot,name=orig['id'],native_instance=orig['uuid'],physical=cardid,energy=n2['energy'],block=n2['block'],screen=state['screen_type'],source=source))
    assert checks[0]['physical']!=checks[1]['physical']
    db.write(h/'AUDIT.json',dict(signature=sig,parent=candidate.base.interface_signature().state_sha256,seed=q['seed'],inputs=120,checks=2373,
        native_journal=q['journal_sha256'],archive=db.sha(a),base_missing=[0,2,3],actual_menu=b['retail_legal'],physical_actions=checks,
        terminal=q['terminal_pairs'][0],raw_differences=0,original_wait_proof=db.sha(h.parent/'registered_fungi_wait'/'AUDIT.json')))
    db.write(h/'FILES.json',{str(p.relative_to(h)):db.sha(p) for p in sorted(h.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.name!='FILES.json'})
    print(sig,len(checks),q['checked_original_inputs'],q['field_group_checks'])
if __name__=='__main__':run()
