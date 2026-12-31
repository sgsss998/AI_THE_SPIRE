"""Compare every controlled native picker and its discarded card with the public model."""
from pathlib import Path
import gzip,json
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from tempfile import TemporaryDirectory
from ....awakened.retail.compare import paired,build,prepared,step,digest,RETAIL,GROUPS
from ....first import CARD,write
from experiments.sa_calibration_round7.selection_inventory import physical
from experiments.sa_calibration_round7.selection_inventory.card_potions import session as entities
from . import controlled
from . import candidate as with_pause

P=Path(__file__).resolve().parent

def names(cards):
    return [c['id'].replace(' ','').replace('_','').lower() for c in cards]

def run():
    archive=P/'VANILLA.json.gz'
    rows=json.loads(gzip.decompress(archive.read_bytes()))['rows'];result=[]
    picker_pairs=_local_dependencies(paired,GROUPS=tuple(k for k in GROUPS if k!='playable_card_target_pairs'))
    with TemporaryDirectory() as tmp:
        init=build(tmp,P/'entry.cpp','_r7_awakened_retain_entry')
        e,s,f=prepared(controlled,35,init.prepare);f=step(s,f,110)
        kernel=e._source._env
        native_id=model_id=None
        layout=json.loads((P.parents[6]/'sa_calibration_round3/compat/LAYOUT.json').read_text())
        block=next(z for z in layout['observation'] if z['name']=='class')
        offset=block['start']+next(i for i,field in enumerate(block['layout_template']) if field['name']=='retain_amount')
        assert offset==1740
        for i,entry in enumerate(rows):
            msg=entry['snapshot'];g=msg['game_state'];c=g['combat_state'];op=entry['command']
            compare=picker_pairs if g['screen_type']=='HAND_SELECT' else paired
            pairs,_=compare(g,msg,f,e);v=f.state.vector
            source,powers=pairs['all_player_powers']
            powers=dict(powers)
            if int(v[offset]):
                powers['retaincards']=int(v[offset])
            pairs['all_player_powers']=[source,powers]
            pairs['retain_capacity']=[next((p['amount'] for p in c['player']['powers'] if p['id']=='Retain Cards'),0),int(v[offset])]
            if g['screen_type']=='HAND_SELECT':
                layout,_=physical.shape(e,f)
                # The original removes a selected card from the displayed hand while it sits in the selection.
                # The compact frame stores physical cards and both display position lists separately.
                faces=[CARD[int(v[1253+6*j])].replace('_','').lower() for j in range(len(layout.remaining)+len(layout.selected))]
                display=g['screen_state']
                pairs['hand']=[names(display['hand']),[faces[j] for j in layout.remaining]]
                pairs['selected']=[names(display['selected']),[faces[j] for j in layout.selected]]
                pairs['confirmed_selection']=[bool(display['selected'] or display.get('can_pick_zero')),'confirm_hand_selection' in (k.operation for k in e._raw.bindings)]
                pairs['fairy_manual_drink']=[bool(g['potions'][0]['can_use']),any(f.supported_actions[j] for j in range(60,105))]
                if i==5:
                    native_id=display['selected'][0]['uuid']
                    model_id=entities.extension().cards(kernel)[0][layout.selected[0]][1]
            if i==6:
                pairs['selected_card_retained']=[native_id in [r['uuid'] for r in c['hand']],
                    model_id in [r[1] for r in entities.extension().cards(kernel)[0]]]
            pairs['fairy_discard']=[bool(g['potions'][0]['can_discard']),bool(f.supported_actions[105])]
            differing={k:[l,r] for k,(l,r) in pairs.items() if l!=r}
            action=None
            if op:
                parts=op.split()
                if parts[0]=='play':
                    pos=int(parts[1])-1
                    action=pos if len(parts)==2 else (int(parts[2])+1)*10+pos
                else:action={'choose':110,'potion':105,'key':172,'end':170}[parts[0]]
            result.append(dict(i=i,command=op,action=action,offered=[a for a,on in enumerate(f.supported_actions) if on],
                        differences=differing,fields=pairs,page=f.page,gaps=f.action_gaps))
            write(P/'RESULT.json',dict(original_jar=RETAIL,archive_sha256=digest(archive),
                    source_sha256=digest(P/'session.py'),
                    controlled=controlled.interface_signature().metadata(),natural=with_pause.interface_signature().metadata(),
                    checked=len(result),field_groups=sum(len(z['fields']) for z in result),differences=sum(len(z['differences']) for z in result),
                    steps=result))
            if differing:print('difference',i,differing,flush=True)
            if action is not None:
                assert f.policy_mask==f.supported_actions and f.supported_actions[action],(i,op,f.action_gaps,action,result[-1]['offered'])
                f=step(s,f,action)
        assert len(result)==7 and not any(r['differences'] for r in result)
if __name__=='__main__':run()
