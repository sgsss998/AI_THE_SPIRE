"""Bind end-turn Burn damage to the native card instances and independently observed model state."""
from . import probe
from ..card_instances_fresh.prefix import journal
from ... import campaign

def receipt(row,calls,states):
    if row['command']!='end' or row['aid']!=170 or not calls:return None
    a,b=[row[k]['raw']['game_state'] for k in ('before','after')]
    c=a.get('combat_state') or {}
    mons=c.get('monsters') or []
    if (a['screen_type']!='NONE' or len(mons)!=1 or mons[0]['id']!='Hexaghost' or c['player']['powers'] or
        set(r['id'] for r in a['relics'])-{'Ring of the Snake','Omamori','Singing Bowl'}):return None
    hand=c['hand']
    ids=[item['uuid'] for item in hand]
    if len(set(ids))!=len(ids):return None
    burns=[card for card in hand if card['id']=='Burn']
    if not burns or len(burns)!=len(calls):return None
    witness=[]
    for burn,record in zip(burns,calls,strict=True):
        args=record['data'];card=args['card'];pos=args['hand_position'];target=args['target']
        if (args['schema']!='native-invocation-v1' or args['source']!='AbstractPlayer.useCard' or
            args['phase']!='before_native_method' or args['floor']!=a['floor'] or args['turn']!=c['turn'] or
            card['uuid']!=burn['uuid'] or card['id']!='Burn' or card['type']!='STATUS' or
            card['status']!='native_argument' or card['target_type']!='NONE' or card['dont_trigger_on_use'] is not True or
            card['upgrades']!=burn['upgrades'] or card['upgrades'] not in (0,1) or target['status']!='null_argument' or
            pos['status']!='matched_by_object_identity' or pos['index_base']!=0 or pos['index']!=ids.index(card['uuid'])):return None
        ids.remove(card['uuid'])
        witness.append(dict(seq=record['seq'],uuid=card['uuid'],upgrades=card['upgrades'],damage=2+2*card['upgrades']))
    before,after=states['before'],states['after']
    if before['model_hand']!=[[x['id'],x['upgrades']] for x in hand]:return None
    if [before['hp'],before['block'],before['turn']]!=[a['current_hp'],c['player']['block'],c['turn']]:return None
    monster=mons[0]
    hits=monster['move_hits'] if monster['move_adjusted_damage']>0 else 0
    damage=max(0,monster['move_adjusted_damage'])
    if list(before['monster'][8:10])!=[damage,hits] or monster['current_hp']<=0:return None
    status=sum(x['damage'] for x in witness)
    hp=max(0,before['hp']-max(0,status+damage*hits-before['block']))
    if hp!=after['hp'] or hp!=b['current_hp']:return None
    return dict(index=row['index'],native_burns=witness,block=int(before['block']),burn_damage=status,
                enemy_damage=damage*hits,original_hp=int(b['current_hp']),model_hp=int(after['hp']))

def resolve(folder,report,model):
    if report['journal_sha256']!=campaign.sha(folder/'ACTIONS.jsonl'):raise ValueError('Original journal changed')
    seals=campaign.read(folder/'RESULT.json')['native_logs']
    if len(seals)!=1:raise ValueError('Expected one independent original callback stream')
    name,signature=next(iter(seals.items()))
    if campaign.sha(folder/name)!=signature:raise ValueError('Original callbacks changed')
    native={r['seq']:r for r in journal(folder/name) if r['kind']=='native_card_invoked'}
    rows=journal(folder/'ACTIONS.jsonl')
    accepted=[];pending=[]
    for issue in report['unbound_or_different']:
        item=None
        if issue['kind']=='additional_native_cast_needs_binding' and str(issue['index']) in model:
            row=rows[issue['index']-1]
            lo,hi=[row[k]['raw']['capture_alignment']['native_record_sequence'] for k in ('before','after')]
            actual=[r for seq,r in native.items() if lo<seq<=hi]
            if [r['seq'] for r in actual]==issue['callbacks']:
                item=receipt(row,actual,model[str(issue['index'])])
        if item:accepted.append(item)
        else:pending.append(issue)
    return dict(verified=accepted,remaining=pending)

def run():
    folder=probe.SOURCE
    binding=campaign.read(probe.HERE/'PHYSICAL.json')
    report=campaign.read(folder/'COMPARISON.json')
    assert binding['journal']==report['journal_sha256']
    result=resolve(folder,report,binding['by_action'])
    assert len(result['verified'])==6 and sum(len(x['native_burns']) for x in result['verified'])==14
    assert [(x['index'],x['kind']) for x in result['remaining']]==[(134,'unbound'),(134,'unmatched_model_actions'),(213,'state')]
    result.update(journal=report['journal_sha256'],model=campaign.sha(probe.HERE/'PHYSICAL.json'),
                  result_scope='independent automatic end-turn card callbacks; other differences remain open')
    campaign.write(probe.HERE/'BOUND.json',result)
    print(len(result['verified']),len(result['remaining']))
if __name__=='__main__':run()
