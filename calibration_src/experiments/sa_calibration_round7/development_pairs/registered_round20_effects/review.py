"""Normalize the original non-stacking No Draw sentinel only for the actual NoDrawPower object."""
from copy import deepcopy
from pathlib import Path
import json,gzip
from .native import HERE,archive,previous

NATIVE_CLASS='com.megacrit.cardcrawl.powers.NoDrawPower'

def identify(finding,snapshot,capture):
    fields=finding.get('fields',{})
    if finding.get('kind')!='state' or set(fields)!={'all_player_powers'}:return
    pair=fields['all_player_powers'];n,m=pair['original'],pair['model']
    if n.get('nodraw')!=-1 or m.get('nodraw')!=1:return
    expected=dict(n,nodraw=1)
    if m!=expected or not capture.get('stable_decision') or capture.get('screen')!='NONE':return
    g=snapshot['raw']['game_state'];b=g.get('combat_state') or {}
    if g['floor']!=capture['floor'] or b.get('turn')!=capture['turn'] or g['current_hp']!=capture['player']['hp']:return
    powers=[p for p in capture['player']['powers'] if p['id']=='No Draw']
    raw=[p for p in b.get('player',{}).get('powers',[]) if p['id']=='No Draw']
    if len(powers)!=1 or len(raw)!=1 or powers[0]['class']!=NATIVE_CLASS or powers[0]['amount']!=raw[0]['amount'] or raw[0]['amount']!=-1:return
    return dict(rule='non-stacking NoDrawPower',original=-1,model=1,original_class=powers[0]['class'],turn=capture['turn'],floor=capture['floor'])

def review(result,folder,validated):
    db=previous.campaign.files
    if not validated.get('blocked') or not validated.get('same_top_card_drawn_when_cleared'):raise ValueError('Missing controlled draw evidence')
    rows=[json.loads(z) for z in (folder/'ACTIONS.jsonl').open()]
    captures={}
    for path in db.read(folder/'RESULT.json')['native_logs']:
        for line in (folder/path).open():
            entry=json.loads(line)
            if entry['kind']=='native_capture':captures[entry['data']['capture_id']]=entry['data']['pre']
    matched=[];left=[]
    for f in result['unbound_or_different']:
        if f.get('phase') not in ('before','after') or not 0<f.get('index',0)<=len(rows):left.append(f);continue
        snap=rows[f['index']-1][f['phase']];cid=snap['raw']['capture_alignment']['capture_id'];cap=captures[cid]
        reason=identify(f,snap,cap)
        if not reason:left.append(f);continue
        for change in ('wrong_present_value','extra_power','wrong_class'):
            bad=deepcopy(f);wrong=deepcopy(cap)
            if change=='wrong_present_value':bad['fields']['all_player_powers']['model']['nodraw']=2
            if change=='extra_power':bad['fields']['all_player_powers']['model']['strength']=1
            if change=='wrong_class':next(p for p in wrong['player']['powers'] if p['id']=='No Draw')['class']='Other'
            assert identify(bad,snap,wrong) is None
        matched.append(dict(index=f['index'],phase=f['phase'],capture=cid,**reason))
    return dict(original_inputs=result['original_inputs'],checked_original_inputs=result['checked_original_inputs'],field_group_checks=result['field_group_checks'],
            source_signature=result['signature']['state_sha256'],raw=result['raw_exact_differences'],verified=matched,remaining=left,
            passing_in_measured_scope=result['naturally_replayed'] and result['original_inputs']==result['checked_original_inputs'] and not left)
