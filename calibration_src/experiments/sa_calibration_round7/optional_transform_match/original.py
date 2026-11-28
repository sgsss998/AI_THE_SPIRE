"""Re-read original transform menus, match-table outcomes and vanilla potion methods."""
import json
from hashlib import sha256
from zipfile import ZipFile
from experiments.ordinary_reward_hooks193.audit import JAR,RETAIL,dump
from .survey import HERE,sha,write


def verify():
    root=HERE.parents[2];grid=root/'experiments/hand_selection_frontiers193/EVIDENCE.json'
    grids=[]
    for ref in json.loads(grid.read_text())['confirmed']:
        file=root.parent/ref['raw'];assert sha(file)==ref['raw_sha256']
        seen={}
        with file.open() as stream:
            for line in stream:
                r=json.loads(line)
                if r.get('sequence') in ref['bridge_frames']:seen[r['sequence']]=r['raw']
        first,selected=(seen[k] for k in ref['bridge_frames'][1:3])
        g,p=(r['game_state'] for r in (first,selected))
        assert g['screen_type']==p['screen_type']=='GRID'
        assert len(g['choice_list'])==len(g['screen_state']['cards'])==ref['rows']
        assert len({c['uuid'] for c in g['screen_state']['cards']})==ref['rows']
        assert 'choose' in first['available_commands'] and not ({'confirm','cancel'}&set(first['available_commands']))
        assert {'confirm','cancel'}<=set(selected['available_commands']) and 'choose' not in selected['available_commands']
        grids.append(dict(seed=ref['seed'],origin=ref['source'],rows=ref['rows'],empty_belt=all(c['id']=='Potion Slot' for c in g['potions']),
                          selected_original_uuid=ref['selected_uuid'],replacement_original_uuid=ref['replacement_uuid'],
                          before_commands=first['available_commands'],preview_commands=selected['available_commands'],source_sha256=sha(file)))
    match_file=root/'experiments/match_retail193/RESULT.json';matched=json.loads(match_file.read_text())
    assert matched['coverage_complete'] and matched['unique_physical']==list(range(12)) and matched['clicks']==40
    assert sha(JAR)==RETAIL
    cls=['AbstractPotion','FairyPotion','SmokeBomb','BloodPotion','FruitJuice','EntropicBrew',
         'LiquidMemories','SkillPotion','ColorlessPotion','SpeedPotion']
    with ZipFile(JAR) as z:
        files={n.rsplit('/',1)[-1][:-6]:n for n in z.namelist() if n.startswith('com/megacrit/cardcrawl/potions/') and n.endswith('.class')}
    assert set(cls)<=files.keys()
    bc=dump(tuple('potions.'+c for c in cls));m=bc['potions.AbstractPotion']
    assert any('RoomPhase.COMBAT' in l for l in m['canUse()Z'])
    d=m['canDiscard()Z'];assert any('WeMeetAgain' in l for l in d) and 'ICONST_1' in d[-2]
    assert 'ICONST_0' in bc['potions.FairyPotion']['canUse()Z'][0]
    assert any('AbstractPotion.canUse' in l for l in bc['potions.SmokeBomb']['canUse()Z'])
    for c in cls[-4:]:assert not set(bc['potions.'+c])&{'canUse()Z','canDiscard()Z'}
    facts={n:{key:sha256('\n'.join(body).encode()).hexdigest() for key,body in methods.items() if key in ('canUse()Z','canDiscard()Z')} for n,methods in bc.items()}
    return dict(original_transform_receipts=grids,original_transform_report=sha(grid),original_match_report=sha(match_file),
                original_match_clicks=matched['clicks'],original_board_cells_covered=matched['unique_physical'],
                original_matched_pairs=matched['matches'],original_missed_pairs=matched['misses'],original_jar=RETAIL,
                audited_potion_method_hashes=facts,method_without_override='inherits base canUse/canDiscard')

if __name__=='__main__':write(HERE/'ORIGINAL.json',verify())
