"""Verify real power classes and the sleeping/stunned monster independently of display labels."""
from copy import deepcopy
import json
from . import native
from ..registered_match_recording.adjudicate import alias
from ...native_evidence.source import sleeping

def sleep_with_weak(finding,snapshot,cap):
    old=deepcopy(finding);snap=deepcopy(snapshot);c=deepcopy(cap)
    field=old.get('fields',{})
    if set(field)!={'all_living_monster_powers'}:return
    pair=field['all_living_monster_powers'];native_group=pair['original'];model=pair['model']
    if len(native_group)!=1 or len(model)!=1 or set(native_group[0])!={'metallicize','weakened'} or model[0]!=dict(native_group[0],asleep=1):return
    game=snap['raw']['game_state'];raw=game['combat_state']['monsters']
    if len(raw)!=1 or len(c.get('monsters',[]))!=1:return
    m=raw[0];p=c['monsters'][0];typed=[r for r in p['powers'] if r['id']=='Weakened'];wire=[r for r in m['powers'] if r['id']=='Weakened']
    if (len(typed)!=1 or len(wire)!=1 or typed[0]['class']!='com.megacrit.cardcrawl.powers.WeakPower' or
            typed[0]['amount']!=wire[0]['amount'] or typed[0]['amount']!=native_group[0]['weakened']):return
    count=native_group[0].pop('weakened');model[0].pop('weakened');p['powers'].remove(typed[0]);m['powers'].remove(wire[0])
    result=sleeping(old,{old['phase']:snap},c)
    return dict(result,weak_count=count,weak_class=typed[0]['class']) if result else None

def review(report):
    folder=native.louse.archive(21);db=native.louse.previous.campaign.files;j=[json.loads(z) for z in (folder/'ACTIONS.jsonl').open()]
    captures={}
    for file in db.read(folder/'RESULT.json')['native_logs']:
        for l in (folder/file).open():
            q=json.loads(l)
            if q['kind']=='native_capture':captures[q['data']['capture_id']]=q['data']['pre']
    explained=[];remaining=[]
    for issue in report['unbound_or_different']:
        if issue.get('kind')!='state' or issue.get('phase') not in ('before','after'):remaining.append(issue);continue
        snap=j[issue['index']-1][issue['phase']];cid=snap['raw']['capture_alignment']['capture_id'];c=captures[cid]
        fields=issue['fields'];good=None
        if set(fields)=={'all_player_powers'} and alias(fields['all_player_powers'],c):
            bad=deepcopy(fields['all_player_powers']);bad['model']['drawcardnextturn']+=1
            assert not alias(bad,c)
            good=dict(rule='DrawCardNextTurnPower',amount=fields['all_player_powers']['model']['drawcardnextturn'])
        else:
            good=sleep_with_weak(issue,snap,c)
            if good:
                bad=deepcopy(issue);bad['fields']['all_living_monster_powers']['model'][0]['weakened']+=1
                assert sleep_with_weak(bad,snap,c) is None
        if good:explained.append(dict(**good,at=issue['index'],edge=issue['phase'],capture=cid))
        else:remaining.append(issue)
    return dict(raw=report['raw_exact_differences'],prior_sleep=report['original_sleep_state'],verified=explained,remaining=remaining,
                passing_in_scope=not remaining and report['naturally_replayed'] and report['checked_original_inputs']==report['original_inputs'])
