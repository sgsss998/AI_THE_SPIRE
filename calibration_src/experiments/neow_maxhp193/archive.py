"""Bounded historical CM survey, deduplicated A20 run files, and checked original retail instructions."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import json
import subprocess
from zipfile import ZipFile
from .native import DEST,ROOT,HERE
from experiments.neow_rules_patch.verify import CLASSES,ARCHIVE as AUDIT,run_bytecode
from native_runtime import GAME,sha,write
from native_pilot import read

def historical():
    roots=sorted(ROOT.parent.glob('*SPIRE*'))
    rows={};files=[]
    for folder in roots:
        for p in sorted(folder.rglob('raw.jsonl')):
            if DEST in p.parents:continue
            if ROOT/'native_runtime' in p.parents:
                inst=ROOT/'native_runtime'/p.relative_to(ROOT/'native_runtime').parts[0]
                if not (inst/'process_exit.json').is_file():continue
            data=p.read_bytes();files.append([str(p.relative_to(ROOT.parent)),sha256(data).hexdigest()])
            for line in data.splitlines():
                if b'EVENT' not in line:continue
                r=json.loads(line);raw=r.get('raw') or r.get('payload') or {};g=raw.get('game_state') or {}
                labels=g.get('choice_list') or []
                if g.get('floor')!=0 or g.get('screen_type')!='EVENT' or len(labels)!=4 or (g.get('screen_state') or {}).get('event_id')!='Neow Event':continue
                key=(r.get('session',str(p)),r['sequence'],r.get('raw_hash',r.get('state_hash')))
                if key not in rows:rows[key]=(p,r,g)
    offers=[]
    for k,(p,r,g) in rows.items():
        for i,label in enumerate(g['choice_list']):
            if label.strip().lower() not in ('max hp +6','最大生命 +6'):continue
            actions=[e for e in map(json.loads,(p.parent/'attempts.jsonl').open()) if e['event']=='dispatch_intent' and (e.get('before') or {}).get('raw_hash')==r.get('raw_hash')]
            assert len(actions)==1
            offers.append(dict(seed=g['seed'],hp=[g['current_hp'],g['max_hp']],raw_sequence=r['sequence'],
                slot=i,label=label,chosen=actions[0]['command'],selected=actions[0]['command']==f'choose {i}',source=str(p.relative_to(ROOT.parent)),sha256=sha(p)))
    runs={}
    for folder in roots:
        for p in sorted(folder.rglob('*.run')):
            if p.parent.name!='THE_SILENT':continue
            data=p.read_bytes()
            try:r=json.loads(data)
            except (ValueError,UnicodeError):continue
            if r.get('ascension_level')!=20 or r.get('neow_bonus')!='TEN_PERCENT_HP_BONUS' or r.get('neow_cost')!='NONE':continue
            h=sha256(data).hexdigest()
            if h not in runs:runs[h]=dict(seed=r['seed_played'],first_floor_hp=r['current_hp_per_floor'][0],first_floor_maxhp=r['max_hp_per_floor'][0],
                zero_first_fight_damage=any(e['floor']==1 and e['damage']==0 for e in r['damage_taken']),
                source=str(p.relative_to(ROOT.parent)),sha256=h)
    return dict(archived_raw_file_count=len(files),distinct_four_option_offers=len(rows),scope='archived CM logs in five local project directories; current maxhp fixture and unclosed processes excluded',
                exact_free_offers=offers,unique_a20_silent_final_summaries=list(runs.values()),
                archived_files=files)

def retail():
    run_bytecode()
    jar=GAME/'desktop-1.0.jar';game=ROOT/'native_runtime/compact_native_004/game'
    names=['neow/NeowReward','neow/NeowEvent','core/AbstractCreature','characters/AbstractPlayer']
    with ZipFile(jar) as z,ZipFile(game/'desktop-1.0.jar') as tgt:
        c={}
        for name in names:
            rel='com/megacrit/cardcrawl/'+name+'.class';content=z.read(rel)
            assert content==tgt.read(rel);c[name]=sha256(content).hexdigest()
            if name in CLASSES:assert c[name]==CLASSES[name]
    classes=AUDIT/'oracle_work/tools/classes'
    code=subprocess.check_output([game/'jre/bin/java','-cp',str(classes)+':'+str(game/'ModTheSpire.jar'),'DumpNativeBytecode',jar,
        'com.megacrit.cardcrawl.neow.NeowEvent#buttonEffect','com.megacrit.cardcrawl.core.AbstractCreature#heal'],text=True)
    points=['243: ICONST_1','250: INVOKEVIRTUAL com.megacrit.cardcrawl.neow.NeowReward.activate()V',
       '263: GOTO ->320','323: PUTFIELD com.megacrit.cardcrawl.neow.NeowEvent.screenNum:I','336: INVOKEVIRTUAL com.megacrit.cardcrawl.events.RoomEventDialog.updateDialogOption',
       '343: INVOKEVIRTUAL com.megacrit.cardcrawl.events.RoomEventDialog.clearRemainingOptions','420: INVOKEVIRTUAL com.megacrit.cardcrawl.neow.NeowEvent.openMap()V',
       '135: PUTFIELD com.megacrit.cardcrawl.core.AbstractCreature.currentHealth:I']
    assert all(t in code for t in points)
    return dict(retail_archive_sha256=sha(jar),identical_compared_classes=c,checked_event_and_heal_instructions=points,
                expected_resource_values={'before':[59,66],'after':[65,72]})

if __name__=='__main__':
    result=dict(archived=historical(),bytecode=retail())
    write(HERE/'HISTORY.json',result)
    print(result['archived']['archived_raw_file_count'],len(result['archived']['exact_free_offers']),len(result['archived']['unique_a20_silent_final_summaries']))
