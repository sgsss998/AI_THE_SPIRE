"""Cross-check combat composition, incoming attacks and reward contents from independent, archived client frames."""
from collections import Counter
import gzip
import json
from pathlib import Path
import sys
from . import arena,cultist_blast
from ...boss_receipts import decoded
from ...background_native.adjudicate import canonical_power_names
from ...deep_state.natural import run as natural
from ...episode import option_row
from ... import campaign

def receipt(e,f,g):
    raw=dict(g,public_run_keys={'ruby':None,'emerald':None,'sapphire':None})
    native,projection=decoded(raw,f,e)
    if g.get('combat_state') and f.state.vector[7]:
        native=canonical_power_names(raw,native)
        from ..act_four_edits.adjudicate import canonical
        native['all_player_powers']=canonical(native['all_player_powers'])
        v=f.state.vector
        if v[1740]:projection['all_player_powers']['retaincards']=int(v[1740])
        actors=g['combat_state']['monsters']
        for j,actor in enumerate(actors):
            damage=actor.get('move_adjusted_damage',-1)
            if actor['intent']=='DEBUG' and isinstance(damage,int) and damage>0 and actor['current_hp']>0:
                native['incoming'][j]=[damage,actor.get('move_hits',1)]
        for label,alive in [('all_living_monster_powers',True),('corpse_powers',False)]:
            group=[m for m in actors if (m['current_hp']>0 and not m.get('is_gone'))==alive]
            for current,entity in zip(native[label],group,strict=True):
                if entity['id']=='Lagavulin' and entity.get('move_id')==5 and entity['intent'] in ('DEBUG','SLEEP') and entity['current_hp']>0:
                    current['asleep']=1
                if any(power['id']=='CorpseExplosionPower' and power['name']=='Corpse Explosion' for power in entity['powers']) and 'corpseexplosionpower' in current:
                    current['corpseexplosion']=current.pop('corpseexplosionpower')
    fields=('draw_multiset','discard_multiset','exhaust_multiset','incoming','all_player_powers','all_living_monster_powers','corpse_powers','playable_card_target_pairs','rewards')
    pairs={k:(native[k],projection.get(k)) for k in fields if k in native and (k=='rewards' or f.state.vector[7])}
    if g['screen_type']=='CARD_REWARD':
        offered=[[c['id'],int(c['upgrades'])] for c in g['screen_state']['cards']]
        visible=[option_row(f.state.vector,110+j) for j in range(56)]
        comparable=[[e._source._backend.CARD_IDS[r[1]-1],r[2]] for r in visible if len(r)==6 and r[0]==1 and r[5]]
        pairs['offered_cards']=(offered,comparable)
    if g['screen_type']=='COMBAT_REWARD' and 'rewards' in pairs:
        original,simulated=pairs['rewards']
        simulated=[list(r) for r in (simulated or [])]
        for i,existing in enumerate(simulated):
            offer=option_row(f.state.vector,110+i)
            if offer[:2]==(5,1) and offer[5] and f.supported_actions[110+i]:
                simulated[i]=['EMERALD_KEY',None]
        pairs['rewards']=(original,simulated)
    return pairs

def run(source,tag):
    q=campaign.read(arena.HERE/source);actions=q['actions']
    address=arena.HERE/f"original-inputs-{q['seed']}-{tag}.jsonl.raw.gz"
    sig=arena.HERE/f"ORIGINAL_OPEN_{q['seed']}_{tag}.json"
    result=campaign.read(sig)
    e=cultist_blast.make_engine();s=cultist_blast.make_session(e);f=s.reset(q['seed'],ascension=20,final_act=True)
    groups=Counter();diff=Counter();first={};index=0;frames=0;errors=[];rows=[];pending_intents=[]
    with gzip.open(address,'rt') as stream:
        for line in stream:
            data=json.loads(line);n=data['step'];g=data['source']['game_state']
            if n>result['inputs']:break
            while index<n:
                f=natural.step(s,f,actions[index]);index+=1
            try:items=receipt(e,f,g)
            except (KeyError,AssertionError,IndexError,TypeError,ValueError) as exc:
                errors.append(dict(step=n,screen=g['screen_type'],error=repr(exc)));continue
            frames+=1
            for k,(native,model) in items.items():
                groups[k]+=1
                if native!=model:
                    if k=='incoming':
                        actors=g['combat_state']['monsters']
                        if len(native)==len(model)==len(actors) and all(nt==mt or x['intent']=='DEBUG' and x.get('move_adjusted_damage')==-1 for nt,mt,x in zip(native,model,actors,strict=True)):
                            pending_intents.append(dict(step=n,raw=[x['intent'] for x in actors],hud=native,simulation=model))
                            continue
                    rows.append(dict(step=n,floor=g['floor'],field=k,original=native,simulation=model))
                    diff[k]+=1;first.setdefault(k,dict(step=n,floor=g['floor'],target=g['screen_type'],original=native,simulation=model))
    proof=dict(source=source,seed=q['seed'],retail_raw_sha256=campaign.sha(address),frames=frames,
        matched_input_count=result['inputs'],independent_field_comparisons=sum(groups.values()),per_field=dict(groups),unadjudicated=dict(diff),
        first_per_field=first,points=rows,initial_hud_not_set=pending_intents,decode_errors=errors,coverage='Raw communication offers no separate key-bit telemetry. Three-key actions and map progression are recorded independently; absent bits are excluded from these fields.')
    campaign.write(arena.HERE/f'EXTRA_FIELDS_{tag}.json',proof)
    print(frames,groups,diff,len(errors),flush=True)
if __name__=='__main__':run(*sys.argv[1:])
