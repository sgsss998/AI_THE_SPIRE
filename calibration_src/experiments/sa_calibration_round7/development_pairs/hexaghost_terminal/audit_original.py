"""Check two actual original turns, their native move/AI histories, and the confirmed Sear action ordering."""
from hashlib import sha256
import json
from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from .verify import original,HERE

def run():
    assert sha256(JAR.read_bytes()).hexdigest()==RETAIL
    spec={}
    for cl,m in (('monsters.exordium.Hexaghost','takeTurn'),('monsters.exordium.Hexaghost','getMove'),
                 ('actions.common.RollMoveAction','update'),('monsters.AbstractMonster','rollMove')):
        lines=next(iter(dump((cl+'#'+m,))[cl].values()))
        spec[cl+'.'+m]=dict(bytecode_listing_sha256=sha256('\n'.join(lines).encode()).hexdigest())
        if m=='takeTurn':
            ops=[l for l in lines if 489<=int(l.split(':')[0])<=583]
            tags=('NEW com.megacrit.cardcrawl.actions.common.DamageAction','NEW com.megacrit.cardcrawl.actions.common.MakeTempCardInDiscardAction',
                  'NEW com.megacrit.cardcrawl.actions.common.ChangeStateAction','LDC Activate Orb',
                  'NEW com.megacrit.cardcrawl.actions.common.RollMoveAction')
            ix=[next(i for i,line in enumerate(ops) if tag in line) for tag in tags]
            assert len(ix)==len(set(ix)) and sorted(ix)==ix
            assert sum('addToBottom(' in line for line in ops)==4
            spec[cl+'.'+m]['deferred_sear_operations']=[ops[i] for i in ix]
    cases={}
    for hp,final,turn,move,damage,hits,orbs,ai in ((3,0,15,4,12,1,5,0),(7,1,16,6,9,6,6,1)):
        a,b=original(hp);assert [a[k] for k in ('hp','block','turn','move','damage','hits')]==[hp,10,15,4,12,1]
        assert [b[k] for k in ('hp','block','turn','move','damage','hits')]==[final,0,turn,move,damage,hits]
        assert b['physical'][4]==orbs and b['physical'][5]-a['physical'][5]==ai
        if final==0:assert a['physical'][3:]==b['physical'][3:]
        path=HERE/f'original-hp{hp}.json.gz'
        cases[hp]=dict(states=[a,b],record_sha256=sha256(path.read_bytes()).hexdigest())
    (HERE/'ORIGINAL.json').write_text(json.dumps(dict(game_jar=RETAIL,ordered_source=spec,cases=cases),indent=2)+'\n')
    print('two live controlled turns and four original methods checked')
if __name__=='__main__':run()
