"""Match the nine captured original inputs, including the selected duplicate and next turn's copies."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from hashlib import sha256
import gzip,json
from experiments.sa_calibration_round7.death_family.thief_rewards.observation.build import build
from experiments.sa_calibration_round7.deep.entry import prepared
from . import candidate,session
from .port import HERE_OUT
from ...first import write,CARD
from .....endgame_search.tournament import step

def card(c):
    return c['id'],int(c['upgrades']),int(c.get('misc',0))

def simulated(c):
    names={'RITUAL_DAGGER':'RitualDagger','NIGHTMARE':'Night Terror'}
    return names[CARD[c[0]]],c[2],c[6]

def run():
    archive=HERE_OUT/'VANILLA.json.gz'
    rows=json.load(gzip.open(archive))['rows']
    report=[]
    runtime=SimpleNamespace(make_engine=lambda:candidate.make_engine(original_sources=()),make_session=candidate.make_session)
    retained_native=retained_sim=None
    with TemporaryDirectory() as temp:
        ext=build(temp,HERE_OUT/'entry.cpp','_r7_nightmare_control')
        e,s,f=prepared(runtime,35,ext.prepare)
        f=step(s,f,110)
        for i,r in enumerate(rows):
            g=r['snapshot']['game_state'];fight=g['combat_state'];mobs=fight['monsters'];player=fight['player']
            v=f.state.vector;combat=session.picker.cards(e)
            actual=list(combat[0]);display=g['screen_state'];slots=e._remaining_menu if f.page==session.picker.HAND_PAGE else None
            hand=[actual[k] for k in slots.layout.remaining] if slots else actual
            choose=[actual[k] for k in slots.layout.selected] if slots else []
            fields=dict(hp=(g['current_hp'],v[0]),energy=(player['energy'],v[901]),block=(player['block'],v[900]),
                turn=(fight['turn'],int(v[902])+1),actors=([(n['current_hp'],n['block'],n['half_dead'],n['is_gone']) for n in mobs],
                   [(int(v[j+1]),int(v[j+3]),bool(v[j+5]),bool(v[j+4])) for j in (993,1045,1097)]),
                hand=([card(c) for c in (display['hand'] if slots else fight['hand'])],[simulated(c) for c in hand]),
                preview=([card(c) for c in display.get('selected',[])],[simulated(c) for c in choose]),
                can_discard=(g['potions'][0]['can_discard'],bool(f.supported_actions[105])),
                can_drink=(g['potions'][0]['can_use'],bool(f.supported_actions[70])),
                pending=(next((p['amount'] for p in player['powers'] if p['id']=='Night Terror'),0),sum(combat[-1])))
            if slots:
                fields['selectable_rows']=(len(display['hand']),sum(f.supported_actions[110:120]))
                fields['can_confirm']=(bool(display['selected']),bool(f.supported_actions[172]))
            if i==6:
                retained_native=display['selected'][0]['uuid'];retained_sim=choose[0][1]
            if i==8:
                fields['retained_selected_original']=(fight['hand'][-1]['uuid']==retained_native,actual[-1][1]==retained_sim)
                fields['source_of_three_copies']=(card(fight['hand'][-1]),simulated(combat[-2][0]))
            if i==9:
                n_ids={c['uuid'] for row in rows[:9] for c in row['snapshot']['game_state']['combat_state']['hand']}
                fields['new_daggers_this_turn']=(sum(c['id']=='RitualDagger' and c['uuid'] not in n_ids for c in fight['hand']),
                     sum(CARD[c[0]]=='RITUAL_DAGGER' and c[1] not in previous_model_ids for c in actual))
            if i==0:previous_model_ids=set()
            previous_model_ids.update(c[1] for c in actual)
            op=r['command'];a=None
            if op:
                chunks=op.split()
                if chunks[0]=='play':a=int(chunks[1])-1 + (10*(int(chunks[2])+1) if len(chunks)==3 else 0)
                elif chunks[0]=='choose':a=110+int(chunks[1])
                else:a={'potion':105,'key':172,'end':170}[chunks[0]]
                fields['legal_actual_command']=(True,bool(f.supported_actions[a]))
            report.append(dict(i=i,command=op,action=a,fields=fields,differences=[k for k,(x,y) in fields.items() if x!=y]))
            write(HERE_OUT/'ORIGINAL_PAIR.json',dict(archive_sha256=sha256(archive.read_bytes()).hexdigest(),
                 source='controlled offscreen original Silent A20, seed 35, F50',frames=len(report),rows=report,
                 field_groups=sum(len(o['fields']) for o in report),field_differences=sum(len(o['differences']) for o in report)))
            if a is not None:
                assert f.supported_actions[a],(i,op,f.page,f.action_gaps)
                f=step(s,f,a)
    discrepancies=[(o['i'],o['differences']) for o in report if o['differences']]
    assert not discrepancies,discrepancies
    print('Matched',len(report),'original states and',len(report)-1,'commands',flush=True)

if __name__=='__main__':run()
