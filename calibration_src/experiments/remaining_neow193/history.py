"""Search local closed captures and run summaries. Keep receipt timing and final-summary evidence distinct."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
NEOW={"BOSS_RELIC","RANDOM_COLORLESS_2","RANDOM_COLORLESS","RANDOM_COMMON_RELIC","RANDOM_RARE_RELIC","TWENTY_PERCENT_HP_BONUS"}
def read(p):return json.loads(p.read_bytes())
def sha(p):return sha256(p.read_bytes()).hexdigest()
def source(p):return str(p.relative_to(ROOT.parent))
def dump(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
def audit():
    dirs=sorted(ROOT.parent.glob('*SPIRE*'))
    seen=set();chosen=[];scanned=0;missing=[]
    for folder in dirs:
        for p in sorted(folder.rglob('raw.jsonl')):
            base=ROOT/'native_runtime'
            if base in p.parents and not (base/p.relative_to(base).parts[0]/'process_exit.json').exists():continue
            scanned+=1
            small=[]
            for line in p.open('rb'):
                if (b'"floor":0' not in line and b'"floor": 0' not in line):continue
                b=json.loads(line);g=(b.get('raw') or b.get('payload') or {}).get('game_state') or {}
                if g.get('floor')==0 and g.get('screen_type') in ('EVENT','MAP','CARD_REWARD','GRID'):small.append((b,g))
            if not small:continue
            attempts=p.parent/'attempts.jsonl'
            if not attempts.is_file():missing.append(source(p));continue
            actions={a['before']['raw_hash']:a['command'] for a in map(json.loads,attempts.open()) if a.get('event')=='dispatch_intent' and (a.get('before') or {}).get('raw_hash')}
            for j,(b,g) in enumerate(small):
                opts=g.get('choice_list') or []
                if g['screen_type']!='EVENT' or len(opts)!=4 or (g.get('screen_state') or {}).get('event_id')!='Neow Event':continue
                cmd=actions.get(b.get('raw_hash')) or ''
                if not cmd.startswith('choose '):continue
                idx=int(cmd.split()[1]);key=(g['seed'],b['sequence'],b.get('raw_hash'),cmd)
                if key in seen:continue
                seen.add(key)
                path=[]
                for br,gg in small[j:j+5]:
                    if gg['seed']!=g['seed']:break
                    raw=br.get('raw') or br['payload']; cap=raw.get('capture_alignment') or {}
                    path.append(dict(seq=br['sequence'],raw_hash=br.get('raw_hash'),native=cap.get('native_record_sequence'),capture=cap.get('capture_id'),
                                screen=gg['screen_type'],hp=gg['current_hp'],max_hp=gg['max_hp'],gold=gg['gold'],options=gg.get('choice_list',[]),
                                deck=[[c['id'],c.get('upgrades',0)] for c in gg['deck']],relics=[[r['id'],r['counter']] for r in gg['relics']]))
                    if gg['screen_type']=='MAP':break
                chosen.append(dict(seed=g['seed'],chosen=opts[idx],slot=idx,source=source(p),sha=sha(p),attempts_sha=sha(attempts),observed=path))
    unique={};counts=Counter()
    for folder in dirs:
        for p in sorted(folder.rglob('*.run')):
            if p.parent.name!='THE_SILENT':continue
            buf=p.read_bytes();digest=sha256(buf).hexdigest()
            if digest in unique:continue
            try:r=json.loads(buf)
            except ValueError:continue
            if not (r.get('character_chosen')=='THE_SILENT' and r.get('ascension_level')==20 and not any(r.get(k) for k in ('is_daily','is_trial','is_endless'))):continue
            if not isinstance(r.get('relics'),list):continue
            counts[r.get('neow_bonus'),r.get('neow_cost')]+=1
            unique[digest]=dict(seed=r.get('seed_played'),bonus=r.get('neow_bonus'),cost=r.get('neow_cost'),relics=r['relics'][:3],source=source(p),sha=digest,
                current_hp=(r.get('current_hp_per_floor') or [None])[0],max_hp=(r.get('max_hp_per_floor') or [None])[0],gold=(r.get('gold_per_floor') or [None])[0],
                acquisitions=r.get('relics_obtained',[])[:3],first_floor_damage=[e for e in r.get('damage_taken',[]) if e['floor']==1])
    target=[]
    for r in unique.values():
        if ((r['bonus']=='BOSS_RELIC' and r['relics'][:1] in (['HoveringKite'],['Hovering Kite'],['Runic Pyramid'],["Pandora's Box"]))
                or (r['bonus'] in ('TWENTY_PERCENT_HP_BONUS','ONE_RARE_RELIC','RANDOM_RARE_RELIC') and r['cost'] in ('CURSE','TEN_PERCENT_HP_LOSS','NO_GOLD','CURSE','PERCENT_DAMAGE'))):target.append(r)
    return dict(raw_files_examined=scanned,offers_chosen=len(chosen),chosen=chosen,raw_without_attempts=missing,
        unique_a20_run_summaries=len(unique),run_groups=[[k[0],k[1],v] for k,v in counts.items()],target_summaries=target)
if __name__=='__main__':
    a=audit();dump(HERE/'HISTORY.json',a)
    print(a['raw_files_examined'],a['offers_chosen'],a['unique_a20_run_summaries'],a['run_groups'])
    for r in a['chosen']:
        if r['slot']>=2: print(r['seed'],r['chosen'],[(x['screen'],x['relics'][-1]) for x in r['observed']])
