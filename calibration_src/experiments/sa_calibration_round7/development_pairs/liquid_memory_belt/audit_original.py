"""Check stable original decisions, original card UUIDs, and actual potion settlement."""
import gzip,json
from hashlib import sha256
from pathlib import Path
from ...liquid_memories.original import RETAIL,JAR
HERE=Path(__file__).resolve().parent
CASES=('ExplosivePotion-use','ExplosivePotion-discard','ExplosivePotion-lethal','GamblersBrew-use','GamblersBrew-discard','FairyPotion-use')
def ids(seq):return [c['uuid'] for c in seq]
def audit(path):
    result=json.load(gzip.open(path))
    trace=result['rows'];commands=[r['command'] for r in trace];g=[r['snapshot']['game_state'] for r in trace]
    assert result['status']=='settled' and commands[:3]==['play 1','play 1','potion use 0']
    assert len({s['seed'] for s in g})==1 and all(s['ascension_level']==20 for s in g)
    name=path.name.split('-')[0];is_gamble=name=='GamblersBrew';is_fairy=name=='FairyPotion'
    kind=path.name.split('-')[1].split('.')[0]
    drink=kind!='discard' and not is_fairy
    assert commands[3:5]==[('potion use 1' if drink else 'potion discard 1'),'choose 1']
    before,after=g[3:5]
    for a in (before,after):
        assert a['screen_type']=='GRID' and a['screen_state']['num_cards']==1
        assert ids(a['screen_state']['cards'])==ids(a['combat_state']['discard_pile'])
    faces=before['screen_state']['cards'];assert faces[0]['id']==faces[1]['id'] and faces[0]['uuid']!=faces[1]['uuid']
    assert ids(faces)==ids(after['screen_state']['cards'])
    assert before['potions'][1]['can_use']==(not is_fairy) and before['potions'][1]['can_discard']
    assert after['potions'][1]['id']=='Potion Slot' and all(k['id']=='Potion Slot' for k in after['potions'])
    assert before['combat_state']==after['combat_state']
    settled=g[5];initial=before['combat_state']['monsters'][0]['current_hp']
    summary=dict(file=path.name,sha256=sha256(path.read_bytes()).hexdigest(),original_commands=commands[:-1],permissions=[before['potions'][1][k] for k in ('can_use','can_discard')],same_grid_after_inventory=True,initial_hp=initial,first_settled=settled['screen_type'])
    if kind=='lethal':
        assert initial==1 and settled['screen_type']=='COMBAT_REWARD' and settled['room_phase']=='COMPLETE'
        summary['rewards']=settled['screen_state']['rewards']
        return summary
    c=settled['combat_state'];expect=ids(before['combat_state']['hand'])+[faces[1]['uuid']]
    assert ids(c['hand'])==expect and ids(c['discard_pile'])==[faces[0]['uuid']]
    assert c['monsters'][0]['current_hp']==initial-(10 if name=='ExplosivePotion' and drink else 0)
    summary.update(target_uuid=faces[1]['uuid'],target_id=faces[1]['id'],returned_to_hand=True,final_hp=c['monsters'][0]['current_hp'])
    if is_gamble and drink:
        assert settled['screen_type']=='HAND_SELECT' and settled['screen_state']['can_pick_zero']
        picked,done=g[6:8];chosen=expect[0]
        assert ids(picked['screen_state']['selected'])==[chosen]
        assert ids(done['combat_state']['discard_pile'])==[faces[0]['uuid'],chosen]
        assert ids(done['combat_state']['hand'])[:-1]==expect[1:] and len(done['combat_state']['hand'])==len(expect)
        summary.update(gambler_discarded=chosen,new_card=ids(done['combat_state']['hand'])[-1],final_page=done['screen_type'])
    else:assert settled['screen_type']=='NONE'
    return summary
def run():
    assert sha256(JAR.read_bytes()).hexdigest()==RETAIL
    rows=[audit(HERE/(n+'.json.gz')) for n in CASES]
    previous=HERE.parents[1]/'liquid_memories/ORIGINAL.json'
    (HERE/'ORIGINAL.json').write_text(json.dumps(dict(jar_sha256=RETAIL,cases=rows,previous_original_cost_checks=json.loads(previous.read_text())),indent=2)+'\n')
    print('original cases',len(rows),'decisions',sum(len(r['original_commands']) for r in rows))
if __name__=='__main__':run()
