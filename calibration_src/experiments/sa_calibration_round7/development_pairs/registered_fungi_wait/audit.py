"""Verify the two no-input windows in the original seeded replay."""
import copy,gzip,json
from .run import HERE,campaign
from ...background_native.offscreen_probe import RETAIL

def audit():
    file=HERE/'ORIGINAL.json.gz';d=json.loads(gzip.decompress(file.read_bytes()))
    assert d['source']==RETAIL and d['peer']==campaign.sha(HERE/'peer.py')
    journal=HERE.parent.parent/'background_native/development/random11/recording/ACTIONS.jsonl'
    assert campaign.sha(journal)==d['trace']
    expected=[json.loads(s) for s in journal.read_text().splitlines()][:100]
    assert [(x['index'],x['command']) for x in d['executed']]==[(x['index'],x['command']) for x in expected]
    rows=d['updates'];summary=[]
    for key,(a,b) in d['holds'].items():
        sub=[r for r in rows if a<=r['frame']<=b];assert len(sub)==b-a+1>=301
        def stable(r):
            dead={k:v for k,v in r['actors'][1].items() if k not in ('timer','powers','dead')}
            return dict(**{k:v for k,v in r.items() if k not in ('frame','actors')},survivor=r['actors'][0],casualty=dead)
        base=stable(sub[0]);assert all(stable(x)==base for x in sub)
        native=[x for x in d['wire'] if x['sent']==int(key) and a<=x['native_tick']<=b]
        packets=[copy.deepcopy(x['raw']) for x in native]
        rights=packets[0]['available_commands']
        for q in packets:q['game_state']['combat_state']['monsters'][1].pop('powers')
        assert all(q==packets[0] for q in packets)
        assert sub[0]['powers']['Vulnerable']==2 and base['casualty']['gone'] and base['survivor']['hp']==18
        states=[];current=None
        for row in sub:
            dead=row['actors'][1];new=(dead['dead'],dead['powers'])
            if new!=current:states.append(dict(frame=row['frame'],death_timer=dead['timer'],is_dead=dead['dead'],powers=dead['powers']));current=new
        summary.append(dict(after_command=int(key),range=[a,b],sampled_updates=len(sub),source_packets=len(native),available_commands=rights,whole_remaining_wire_packet_equal=True,
                            current_action=base['current'].split('/')[0],queued=[x.split('/')[0] for x in base['queue']],
                            same_card_uuids=True,unchanged_random_streams=['ai','card','shuffle','misc','hp_rng'],player_powers=base['powers'],corpse_states=states))
    assert summary[0]['corpse_states'][0]['powers']=={'Spore Cloud':2,'Strength':5,'Weakened':2}
    assert len(summary[0]['corpse_states'])==2 and summary[0]['corpse_states'][1]['powers']=={} and summary[0]['corpse_states'][1]['death_timer']<0
    assert len(summary[1]['corpse_states'])==1 and summary[1]['corpse_states'][0]['powers']=={}
    doc=dict(source_jar=d['source'],archive=campaign.sha(file),journal=d['trace'],original_blank_seed=d['initial_seed'],executed=100,floor=7,windows=summary)
    campaign.write(HERE/'AUDIT.json',doc);print(doc['windows'],flush=True)
if __name__=='__main__':audit()
