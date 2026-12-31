"""Compare every coordinate and directed edge, including the distinct terminal boss edge."""
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

from silent_env.silent_a20 import make_session
from .model import HERE,PROJECT,ROOM,build,layout,PINNED_SHA

ARCHIVE=PROJECT.parent/'AI_THE_SPIRE_实机验证'
FIRST=ARCHIVE/'20261114'
LATER=ARCHIVE/'20261115_SA验收'
SIGNED=-4790995033138456399
BOSS=(3,16)
COORDS=[(x,y) for y in range(15) for x in range(7)]
GRID=set(COORDS)


def read(p):return json.loads(p.read_bytes())
def rows(p):
    with p.open('rb') as f:
        for line in f:yield json.loads(line)
def digest(p):return sha256(p.read_bytes()).hexdigest()
def relative(p):return str(p.resolve().relative_to(PROJECT.parent))
def xy(value):return (int(value['x']),int(value['y']))


@dataclass
class Layout:
    rooms:dict
    roads:set
    boss:set
    key:dict

    def physical(self):return (self.rooms,self.roads,self.boss)


def from_rows(nodes,*,native=False,external_leaf=None):
    rooms={};roads=set();boss=set();keys={}
    for n in nodes:
        src=xy(n)
        assert src in GRID and src not in rooms and n['symbol'] in ROOM.values()
        rooms[src]=n['symbol']
        if 'has_emerald_key' in n:
            assert type(n['has_emerald_key']) is bool
            keys[src]=n['has_emerald_key']
        if native:
            assert all((edge['src_x'],edge['src_y'])==src for edge in n['edges'])
            exits=[(e['dst_x'],e['dst_y']) for e in n['edges']]
        else:
            exits=[xy(c) for c in n['children']]
        assert len(exits)==len(set(exits))
        for dst in exits:
            if src[1]==14:
                assert dst==BOSS
                boss.add((src,dst))
            else:
                assert dst in GRID and dst[1]==src[1]+1 and abs(dst[0]-src[0])<=1
                roads.add((src,dst))
    assert all(t in rooms or t==external_leaf for _,t in roads)
    return Layout(rooms,roads,boss,keys)


def from_observation(m):
    rooms={};roads=set();boss=set()
    for (x,y),(code,bits) in zip(COORDS,m['nodes'],strict=True):
        assert int(code)==code and int(bits)==bits
        code,bits=int(code),int(bits)
        if not code:
            assert bits==0
            continue
        rooms[x,y]=ROOM[code]
        if y==14:
            assert bits in (0,2)
            if bits:boss.add(((x,y),BOSS))
        else:
            assert 0<=bits<=7
            for i in range(3):
                if bits & (1<<i):roads.add(((x,y),(x+i-1,y+1)))
    marked=tuple(m['emerald_observed'])
    assert marked==(-1,-1) or rooms.get(marked)=='E'
    return Layout(rooms,roads,boss,{p:p==marked for p in rooms})


def differences(a,b):
    return dict(rooms=[dict(x=x,y=y,native=a.rooms.get((x,y)),model=b.rooms.get((x,y))) for x,y in COORDS if a.rooms.get((x,y))!=b.rooms.get((x,y))],
             missing_ordinary=sorted(a.roads-b.roads),extra_ordinary=sorted(b.roads-a.roads),
             missing_boss=sorted(a.boss-b.boss),extra_boss=sorted(b.boss-a.boss),
             differing_observed_key_flags=[(k,v,b.key.get(k)) for k,v in a.key.items() if b.key.get(k)!=v])


def cm_archives():
    paths=sorted((*FIRST.glob('captures/*/raw.jsonl'),*LATER.glob('**/bridge/sessions/*/raw.jsonl')))
    groups={};files=[]
    for p in paths:
        count=0
        for index,entry in enumerate(rows(p),1):
            raw=entry.get('raw') or entry.get('payload') or {}
            g=raw.get('game_state') or {}
            if g.get('class')!='THE_SILENT' or g.get('ascension_level')!=20 or not g.get('map'):continue
            seed,act=g['seed'],g['act']
            assert type(seed) is int and act in (1,2)
            count+=1
            view=from_rows(g['map'])
            rev={((h['x'],h['y']),xy(n)) for n in g['map'] for h in n.get('parents',[])}
            key=seed,act
            d=groups.setdefault(key,dict(view=view,parents=rev,frames=0,records=[],held=set()))
            assert d['view']==view and d['parents']==rev,(seed,act,index,'archive changed graph, subdivide before analysis')
            if not d['records'] or d['records'][-1]['file']!=relative(p):
                d['records'].append(dict(file=relative(p),line=index,floor=g['floor'],sequence=entry.get('sequence')))
            d['frames']+=1
            if g.get('public_run_keys',{}).get('available') is True:
                held=g['public_run_keys']['emerald']
                assert type(held) is bool
                d['held'].add(held)
        if count:files.append(dict(file=relative(p),frames=count,sha256=digest(p)))
    return groups,files


def native_pairs():
    # Original run-specific raw and renderer files. Claim only same-run layout; these early logs need no inferred frame pairing.
    entries=[]
    for d in sorted((LATER/'oracle_comparisons').glob('*/final')):
        if not d.is_dir():continue
        if d.parent.name=='explore-01':
            meta=read(d/'summary.json')['inputs'];files={}
            for nm in ('raw.jsonl','native_oracle.jsonl'):
                src,h=next((Path(f),v) for f,v in meta.items() if Path(f).name==nm)
                assert digest(src)==h
                files[nm]=src
            entries.append((d.parent.name,files['raw.jsonl'],files['native_oracle.jsonl']))
        elif (d/'frozen_inputs').is_dir():
            entries.append((d.parent.name,d/'frozen_inputs/raw.jsonl',d/'frozen_inputs/native_oracle.jsonl'))
    v6=LATER/'next_iteration/live_v6'
    paths={d.name:d for d in (v6/'audits').glob('*') if d.is_dir()}
    paths.update({d.name:d for d in (v6/'audits_final').glob('*') if d.is_dir()})
    for name,d in paths.items():
        if (d/'frozen_inputs/native_oracle.jsonl').exists():entries.append((name,d/'frozen_inputs/raw.jsonl',d/'frozen_inputs/native_oracle.jsonl'))
    found={}
    for name,cm,native in entries:
        seeds={(g['seed'],g['act']) for r in rows(cm) if (g:=r.get('raw',{}).get('game_state') or {}).get('map')}
        assert len(seeds)==1
        key=seeds.pop()
        views=[]
        for rec in rows(native):
            if rec['kind']!='native_state':continue
            d=rec['data']['payload'];ui=d.get('public_ui',{})
            if ui.get('kind')!='MAP':continue
            f=ui['fields']
            assert d['act']==key[1] and 'visibleMapNodes' in f['node_source']
            view=from_rows(f['nodes'],native=True)
            # Historical render instrumentation can include an empty/partial list before layout; retain as a distinct discrepancy.
            views.append((rec['seq'],view))
        assert views and key not in found
        found[key]=dict(run=name,cm=relative(cm),source=relative(native),sha256=digest(native),views=views)
    return found


def screenshot():
    image=HERE/'retail_act2_seed_log.png'
    fp=digest(image)
    assert fp=='47b2b6277173ce7b8824c7858f284d52c35979052047cf74eaa417c55c245f0b'
    ocr=subprocess.run(['tesseract',str(image),'stdout','--psm','6'],capture_output=True,check=True,text=True).stdout
    matched={}
    for label,pattern in dict(seed=r'Game Seed: (-?\d+)',green=r'Emerald Key placed in: \[(\d+),(\d+)\]',elites=r'Elite nodes identified: (\d+)',enemy=r'MONSTER: (Shell Parasite)').items():
        match,=re.finditer(pattern,ocr)
        matched[label]=list(match.groups())
    assert int(matched['seed'][0])==SIGNED
    return dict(filename=image.name,sha256=fp,source='Original user message containing codex-clipboard-06ccd2b5-2978-4234-a61a-cc78fbcaccac.png; preserved inline PNG from the same user message.',original_chat='01a1d4a3-816d-72c1-a438-b840ed598572',original_message_row=357,**matched)


def audit():
    groups,files=cm_archives();ind=native_pairs();exe=build();pic=screenshot();data=[]
    assert len(ind)==15 and set(ind)<=set(groups) and len(groups)==16
    policy=make_session()
    for (seed,act),r in sorted(groups.items(), key=lambda kv:(kv[0][1],kv[0][0])):
        v=r['view']; entry=dict(seed_signed=seed,seed_uint64=seed%(1<<64),act=act,raw_frames=r['frames'],
            observations=r['records'],rooms=len(v.rooms),empty=105-len(v.rooms),ordinary_edges=len(v.roads),boss_edges=len(v.boss),
            boss_destination=BOSS,explicit_emerald_flags=len(v.key),explicit_emerald_true=[p for p in v.key if v.key[p]],
            observed_held_emerald=sorted(r['held']),serialized_parents=len(r['parents']),
            ordinary_incoming_edges_absent_from_parents=len(v.roads-r['parents']))
        model=layout(seed,act,False,exe);obs=from_observation(model);entry['diff']=differences(v,obs)
        entry['model_emerald_if_not_already_owned']=model['emerald_observed']
        if act==1:
            f=policy.reset(seed,ascension=20,final_act=True);facade=f.state.vector
            entry['normal_A193_reset_map_210_and_emerald_2_match']=tuple(n for cell in model['nodes'] for n in cell)==facade[112:322] and tuple(model['emerald_observed'])==facade[24:26]
        else:
            acquired=layout(seed,act,True,exe)
            assert acquired['nodes']==model['nodes'] and acquired['emerald_observed']==[-1,-1]
            xy_=list(map(int,pic['green']))
            assert xy_==model['emerald_observed'] and Counter(v.rooms.values())['E']==int(pic['elites'][0])
            entry['screenshot_emerald_match']=xy_
            entry['model_already_owned_counterfactual']=dict(emerald=acquired['emerald_observed'],same_105_cells=True)
        if (seed,act) in ind:
            n=ind[seed,act];first=n['views'][0][1]
            divergent=[dict(sequence=seq,diff=differences(v,w)) for seq,w in n['views'] if w.physical()!=v.physical() or any(w.key.get(k)!=b for k,b in v.key.items())]
            actual_flags={tuple(sorted(k for k,value in w.key.items() if value)) for _,w in n['views']}
            missing=sum(len(v.rooms)-len(w.key) for _,w in n['views'])
            entry['native_renderer']=dict(run=n['run'],cm=n['cm'],source=n['source'],sha256=n['sha256'],frames=len(n['views']),first_sequence=n['views'][0][0],last_sequence=n['views'][-1][0],keypositions=[list(t) for t in sorted(actual_flags)],unreported_key_instances=missing,vs_cm_diff=divergent,
                                          vs_model_first=differences(first,obs),all_vs_model_differences=sum(any(differences(w,obs).values()) for _,w in n['views']))
        data.append(entry)
    totals=dict(cm_frames=sum(r['raw_frames'] for r in data),distinct_seed_acts=len(data),cells=105*len(data),
                rooms=sum(r['rooms'] for r in data),empty=sum(r['empty'] for r in data),
                ordinary_edges=sum(r['ordinary_edges'] for r in data),boss_edges=sum(r['boss_edges'] for r in data),
                cm_explicit_emerald_flags=sum(r['explicit_emerald_flags'] for r in data),
                native_renderer_frames=sum(r['native_renderer']['frames'] for r in data if 'native_renderer' in r))
    return dict(schema='retail-original-maps-a193-a20-v1',current_policy_build=PINNED_SHA,training_eligible=False,totals=totals,cm_files=files,act2_screenshot=pic,runs=data)


if __name__=='__main__':
    res=audit()
    (HERE/'RESULT.json').write_text(json.dumps(res,indent=2)+'\n')
    for line in res['runs']:
        n=line.get('native_renderer',{});print(line['seed_signed'],line['act'],line['rooms'],line['ordinary_edges'],line['boss_edges'],line['explicit_emerald_flags'],
            sum(map(len,line['diff'].values())),n.get('frames'),len(n.get('vs_cm_diff',[])),n.get('all_vs_model_differences'),line.get('normal_A193_reset_map_210_and_emerald_2_match'))
