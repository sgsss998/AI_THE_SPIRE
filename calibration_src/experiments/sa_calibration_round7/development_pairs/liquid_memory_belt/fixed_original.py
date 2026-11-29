"""Control four original grids with the exact physical picker layouts encountered by registered jobs."""
import gzip,json
from pathlib import Path
from tempfile import TemporaryDirectory
from .original import HERE,offscreen
CASES={4000027:0,4000047:2,5000036:1,8000016:2}
CARDS={103:'Defend_G',320:'Strike_G',326:'Survivor',230:'Neutralize',16:'AscendersBane'}
NAMES={'EXPLOSIVE_POTION':'ExplosivePotion','FAIRY_POTION':'FairyPotion','GAMBLERS_BREW':'GamblersBrew'}
def run(early_draw=False,actual_enemy=False):
    trials=json.loads((HERE/'FIXED.json').read_text())['trials']
    for seed,position in CASES.items():
        case=next(t for t in trials if t['seed']==seed and t['index']==position)
        suffix='-matched' if actual_enemy else '' if early_draw else '-settled'
        file=HERE/f'fixed-{seed}{suffix}.json.gz'
        if file.exists():continue
        quote=lambda cards:','.join(json.dumps(CARDS[x[0]]) for x in cards)
        j=(HERE/'FixedLayout.java').read_text()
        slot=case['slot'];names=[CARDS[x[0]] for x in case['grid']]
        encounter=case['enemies_before'][0]
        monster={15:'Cultist',29:'Jaw Worm'}[encounter[0]] if actual_enemy else 'Cultist'
        for marker,v in dict(ENCOUNTER=monster,FIRST_MAX=f'first.maxHealth={encounter[2]};' if actual_enemy else '', HAND_FACES=quote(case['hand_before']),DISCARD_FACES=quote(case['grid']),MEMORY_SLOT=1-slot,
                OTHER_SLOT=slot,OTHER_POTION=NAMES[case['name']],START_HP=int(case['original_hp']),START_DRAW=5 if early_draw else 7).items():
            j=j.replace(marker,str(v))
        peer=(HERE/'fixed_peer.py').read_text().replace('CONFIG=None','CONFIG='+repr(dict(names=names,slot=slot,position=position)))
        with TemporaryDirectory() as tmp:
            folder=Path(tmp);(folder/'FixtureAwakened.java').write_text(j);(folder/'peer.py').write_text(peer)
            offscreen.HERE=folder;offscreen.run(file)
if __name__=='__main__':
    import sys
    run('--early-draw' in sys.argv,'--match-enemy' in sys.argv)

