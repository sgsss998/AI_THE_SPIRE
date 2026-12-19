"""Compare accepted original commands and public physical objects against the independently replayed route."""
import gzip
import json
from .source import HERE,campaign,sim,cards
from . import belt_edition
from .cultist_original import TRIALS
from .belt import DEX_AT
from ..fixed_hand_bottles.session import reader
from ...seven_runner.native_retail import monster_id
from experiments.sa_calibration_round2.diagnostic_slime.probe import powers
OPS={'dex':[71],'dex-drop':[106],'fairy-drop':[105],'escape':[1],'expertise':[3],
     'left':[14],'boss':[34],'survivor':[5,110,172],'end':[170],'fairy-passive':[],
     'picker-dex':[5,71,110,172],'picker-selected':[5,110,71,172],
     'picker-fairy-drop':[5,105,110,172],'picker-dex-drop':[5,106,110,172],'end-confirm':[170,172],'retain-dex':[170,71,172],
     'two-discards':[34,3,1,15,2,112,172,2,110,112,172,1,170,111,172]}
def model(e,f):
    v=f.state.vector;raw=e._raw;obj=cards(e);ids=e._source._backend.CARD_IDS
    selection=raw.hand_order
    slot=lambda seq:[(ids[x[0]-1],x[1],x[2]) for x in seq]
    hands=slot(obj[0])
    return dict(stats=[int(x) for x in v[:5]],resources=list(reader().position(e._source._env)[:2]),powers=int(v[DEX_AT]),
                monsters=[[monster_id(e._source._backend.MONSTER_NAMES[int(v[i])-1]),*map(int,v[i+1:i+4])] for i in (993,1045,1097)],
                intents=[[int(v[i+8]),int(v[i+9])] for i in (993,1045,1097) if v[i+1]],
                hand=[hands[i] for i in selection.remaining] if selection.active else hands,selected=[hands[i] for i in selection.selected] if selection.active else [],
                discard=slot(obj[1]),draw=slot(obj[2]),exhaust=slot(reader().exhaust(e._source._env)),held=[int(x) for x in v[17:19]],gaps=list(f.action_gaps),menu=[i for i,b in enumerate(f.supported_actions) if b])
def native(r):
    raw=r['snapshot'];g=raw['game_state'];c=g['combat_state'];ss=g['screen_state'];mid=r['uuids']
    slot=lambda seq:[(x['id'],mid.get(x['uuid'],-1),x['upgrades']) for x in seq]
    from .belt import DEX,FAIRY
    potion={'Dexterity Potion':DEX,'FairyPotion':FAIRY,'Potion Slot':0}
    menu=set()
    for j,x in enumerate(g['potions']):
        if x['can_use']:menu.add(70+j)
        if x['can_discard']:menu.add(105+j)
    if g['screen_type']=='HAND_SELECT':
        hand=ss['hand'];picked=ss['selected']
        if len(picked)<ss['max_cards'] or ss['max_cards']==1:menu.update(110+j for j in range(len(hand)))
        menu.update(179+j for j in range(len(picked)))
        if 'confirm' in raw['available_commands']:menu.add(172)
    else:
        hand=c['hand'];picked=[]
        if 'end' in raw['available_commands']:menu.add(170)
        for j,x in enumerate(hand):
            if not x['is_playable']:continue
            if x['has_target']:menu.update(10+10*i+j for i,m in enumerate(c['monsters']) if m['current_hp']>0 and not m['is_gone'])
            else:menu.add(j)
    return dict(stats=[g['current_hp'],g['max_hp'],g['gold'],g['floor'],g['act']],resources=[c['player']['block'],c['player']['energy']],
        powers=next((p['amount'] for p in c['player']['powers'] if p['id']=='Dexterity'),0),
        monsters=[[x['id'],x['current_hp'],x['max_hp'],x['block']] for x in c['monsters']],
        intents=[[x.get('move_adjusted_damage'),x.get('move_hits')] for x in c['monsters'] if x['current_hp']>0],
        hand=slot(hand),selected=slot(picked),discard=slot(c['discard_pile']),draw=slot(c['draw_pile']),exhaust=slot(c['exhaust_pile']),
        held=[potion[x['id']] for x in g['potions']],menu=sorted(menu))
def run(which=None):
    target=campaign.read(HERE/'saved-dex-51.json');checks=[];skipped=[]
    for b,steps in OPS.items():
        if which and b not in which:continue
        path=HERE/'cultist_retail'/f'{b}.json.gz'
        if not path.exists():skipped.append(b);continue
        raw=json.load(gzip.open(path,'rt'))
        e,s,f=sim.at(belt_edition,target['seed'],target['actions'][:-1]);seq=[26,*steps]
        rows=[]
        for i,row in enumerate(raw['rows']):
            a=native(row);z=model(e,f);diff={k:[v,z.get(k)] for k,v in a.items() if v!=z.get(k)}
            c=row['snapshot']['game_state']['combat_state']
            player=powers(c['player']['powers'],f.state.vector,898,'player')
            player['model']['retaincards']=int(f.state.vector[1740])
            canon=lambda values:{('wraithform' if k=='wraithformv2' else k):v for k,v in values.items() if v}
            if 'wraithformv2' in player['original']:player['original']['wraithformv2']=-player['original']['wraithformv2']
            if canon(player['original'])!=canon(player['model']):diff['all-player-powers']=[player['original'],player['model']]
            for j,m in enumerate(c['monsters']):
                p=powers(m['powers'],f.state.vector,993+52*j,'monsters')
                norm=lambda t:{'regeneration' if k=='regenerate' else k:v for k,v in t.items()}
                if norm(p['original'])!=norm(p['model']):diff['powers-monster-'+str(j)]=[p['original'],p['model']]
            timing={}
            for j,m in enumerate(c['monsters']):
                field='powers-monster-'+str(j)
                if field in diff and m['is_gone'] and m['current_hp']==0 and (not diff[field][0] or not diff[field][1]):
                    timing[field]=diff.pop(field)
            rows.append(dict(index=i,menu=a['menu'],checks=len(a)+4,differences=diff,corpse_animation=timing))
            if i==len(seq):break
            move=seq[i]
            if not f.supported_actions[move]:
                rows[-1]['blocked']=move;break
            f=sim.step(s,f,move)
        checks.append(dict(branch=b,source=campaign.sha(path),reason=raw['reason'],rows=rows))
        print(b,[(q['index'],list(q['differences'])) for q in rows],flush=True)
    campaign.write(HERE/('CULTIST_PAIRED.json' if not which else 'PAIRED_SELECTION.json'),dict(version=belt_edition.interface_signature().state_sha256,branches=checks,waiting=skipped))
if __name__=='__main__':
    import sys
    run(sys.argv[1:])
