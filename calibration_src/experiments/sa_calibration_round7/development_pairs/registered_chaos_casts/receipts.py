"""Bind a three-card Distilled Chaos into Survivor by ordered source instances, targets and outcomes."""
import gzip,json
from copy import deepcopy
from . import capture
from ... import campaign

def evidence(row,confirmation,calls,states):
    a,b=[row[k]['raw']['game_state'] for k in ('before','after')];z=confirmation['after']['raw']['game_state']
    c0,c1,c2=[g.get('combat_state') or {} for g in (a,b,z)]
    if not c0 or not c1 or not c2 or len(calls)!=3:return None
    cmd=row['command'].split()
    if len(cmd)!=3 or cmd[:2]!=['potion','use'] or a['potions'][int(cmd[2])]['id']!='DistilledChaos':return None
    if b['potions'][int(cmd[2])]['id']!='Potion Slot' or b['screen_type']!='HAND_SELECT' or confirmation['aid']!=172 or z['screen_type']!='NONE':return None
    i=row['index'];start,middle,end=[states[f'{i}/{off}/{phase}'] for off,phase in [(0,'before'),(0,'after'),(2,'after')]]
    if any(x['gaps'] for x in (start,middle,end)) or len(c0['monsters'])!=1 or c0['monsters'][0]['id']!='TheGuardian':return None
    if not c0['monsters'][0]['current_hp'] or c0['monsters'][0]['is_gone']:return None
    zones=('hand','discard_pile','draw_pile','exhaust_pile');lookup={};reverse={}
    def bind(mapped,native,model,key,initial=False):
        if len(native)!=len(mapped):return False
        for x,c in zip(native,mapped,strict=True):
            uid=x['uuid'];ident=(c[1],model['names'][c[0]-1],c[2])
            if (x['id'],x['upgrades'])!=ident[1:]:return False
            if initial:
                if uid in lookup or ident[0] in reverse:return False
                lookup[uid]=ident[0];reverse[ident[0]]=uid
            if lookup.get(uid)!=c[1] or reverse.get(c[1])!=uid:return False
        return True
    for j,(model,native) in enumerate(((start,c0),(middle,c1),(end,c2))):
        if not all(bind(cards,native[name],model,name,j==0) for name,cards in zip(zones,(*model['piles'],model['exhaust']))):return None
    top=list(reversed(c0['draw_pile'][-3:]))
    if [k['id'] for k in top]!=['Strike_G','Underhanded Strike','Survivor'] or any(k['upgrades'] for k in top):return None
    originals=[];bound=[]
    for x,src in zip(calls,top):
        d=x['data'];t=d['target'];card=d['card'];loc=d['hand_position']
        if (x['kind']!='native_card_invoked' or d['schema']!='native-invocation-v1' or d['source']!='AbstractPlayer.useCard' or
                d['phase']!='before_native_method' or (d['act'],d['floor'],d['turn'])!=(a['act'],a['floor'],c0['turn']) or
                card['uuid']!=src['uuid'] or card['id']!=src['id'] or card['status']!='native_argument' or
                card['upgrades']!=src['upgrades'] or not card['is_in_autoplay'] or card['dont_trigger_on_use'] or
                loc!={'index':None,'index_base':0,'status':'object_not_in_array'} or
                t.get('id')!='TheGuardian' or t['status']!='matched_by_object_identity' or
                t.get('monster_position')!={'index':0,'index_base':0,'status':'matched_by_object_identity'}):return None
        real=card['uuid'];originals.append(real);bound.append(dict(callback=x['seq'],original_uuid=real,model_instance=lookup[real],
            card=card['id'],kind=card['type'],card_target=card['target_type'],callback_target='TheGuardian',physical_enemy_slot=0))
    if [x['uuid'] for x in c1['discard_pile']]!=[x['uuid'] for x in c0['discard_pile']]+originals[:2]:return None
    pending=c1.get('card_in_play') or {}
    if pending.get('uuid')!=originals[-1] or middle['current'][:6]!=[start['piles'][2][-3][0],lookup[originals[-1]],0,0,True,0]:return None
    if c2['discard_pile'][-1]['uuid']!=originals[-1] or (c2.get('card_in_play') or {}):return None
    if len(c0['draw_pile'])-len(c1['draw_pile'])!=3 or c0['turn']!=c1['turn'] or not set(originals).isdisjoint({c['uuid'] for c in c0['hand']}):return None
    e0=c0['monsters'][0];e1=c1['monsters'][0];p0=c0['player'];p1=c1['player']
    if (p0['energy']!=p1['energy'] or e0['block']+e0['current_hp']-e1['block']-e1['current_hp']!=18 or p1['block']-p0['block']!=12):return None
    for model,native in ((start,c0),(middle,c1),(end,c2)):
        mr=model['actors'][0];monster=native['monsters'][0];resources=model['resources']
        if (mr['id'],mr['hp'],mr['block'],resources[2],resources[3])!=('THE_GUARDIAN',monster['current_hp'],monster['block'],native['player']['block'],native['player']['energy']):return None
        if mr['powers']['MODE_SHIFT']!=next(x['amount'] for x in monster['powers'] if x['id']=='Mode Shift'):return None
    return dict(index=i,casts=bound,damage_including_block=18,added_player_block=12,energy_spent=0,discard_choice=middle['legal'],settled_after=confirmation['index'])

def source_data(number,archive):
    folder=capture.archive(number);j=folder/'ACTIONS.jsonl';m=campaign.read(folder/'RESULT.json')
    assert m['trace_sha256']==campaign.sha(j)==archive['journal']
    journal=[json.loads(x) for x in j.read_text().splitlines()]
    (relative,expected),=m['native_logs'].items();native=folder/relative
    assert campaign.sha(native)==expected
    seq=[json.loads(x) for x in native.read_text().splitlines()]
    return journal,native,seq

def resolve(number,report,model):
    journal,path,events=source_data(number,model)
    assert report['journal_sha256']==model['journal'] and report['signature']['state_sha256']==model['signature']
    valid=[];unresolved=[];negative=[]
    for issue in report['unbound_or_different']:
        if issue.get('kind')!='additional_native_cast_needs_binding' or f"{issue['index']}/0/before" not in model['states']:
            unresolved.append(issue);continue
        i=issue['index'];row=journal[i-1];confirm=journal[i+1]
        lo,hi=[row[k]['raw']['capture_alignment']['native_record_sequence'] for k in ('before','after')]
        hit=[x for x in events if lo<x['seq']<=hi and x['kind']=='native_card_invoked']
        real=evidence(row,confirm,hit,model['states'])
        if real is None or [x['seq'] for x in hit]!=issue['callbacks']:
            unresolved.append(issue);continue
        tests={}
        for kind in ('wrong_duplicate','wrong_target','permuted','manual_play','wrong_simulator_instance'):
            calls=deepcopy(hit);states=deepcopy(model['states'])
            if kind=='wrong_duplicate':
                g=row['before']['raw']['game_state'];z=next(x for x in g['combat_state']['draw_pile'] if x['id']==hit[0]['data']['card']['id'] and x['uuid']!=hit[0]['data']['card']['uuid'])
                calls[0]['data']['card']['uuid']=z['uuid']
            elif kind=='wrong_target':calls[1]['data']['target']['monster_position']['index']=1
            elif kind=='permuted':calls[0],calls[1]=calls[1],calls[0]
            elif kind=='manual_play':calls[2]['data']['card']['is_in_autoplay']=False
            else:states[f'{i}/0/after']['current'][1]+=1
            tests[kind]=evidence(row,confirm,calls,states) is None
        assert all(tests.values());negative.append(dict(index=i,refused=tests));valid.append(real)
    return dict(verified=valid,remaining=unresolved,negative=negative,native_trace=campaign.sha(path))
