import json
from pathlib import Path
from .. import arena,battle
from . import edition
from ....deep_state.gremlin_leader.original import execute,RETAIL
from ....development_rewards.encounters import original as old
from ...act_two_registered_grids.paired import fork_test
from ....development_rewards.encounters import session as room
from ...following_combat.capture import legal
from experiments.ordinary_reward_hooks193.audit import dump
HERE=Path(__file__).resolve().parent
NAMES=('PandorasBox','Omamori','TinyChest','PenNib','MummifiedHand','Courier')
def branch(e,s,f,inputs):
    gold=f.state.vector[2];hp=f.state.vector[0:2];deck=room.game.deck(f.state.vector);relics=room.game.relics(f.state.vector)
    out=[];names=e._source._backend.CARD_IDS
    for a in inputs:
        assert a in legal(f);bf=f;f=arena.natural.step(s,f,a)
        assert not edition.checks.audit_frame(f) and not edition.checks.audit_transition(bf,a,f)
        out.append(dict(action=a,page=f.page,gold=int(f.state.vector[2]),deck=len(room.game.deck(f.state.vector))))
        assert f.state.vector[0:2]==hp and room.game.relics(f.state.vector)==relics
    assert f.page=='BOSS_CHEST_ROOM' and f.state.vector[3]==34
    return dict(inputs=inputs,sequence=out,final_gold=f.state.vector[2],acquired=[names[k-1] for k,u in room.game.deck(f.state.vector)[len(deck):]])
def run():
    q=json.loads((arena.HERE/'991362494-33-natural-boss-loot.json').read_bytes())
    e,s,f=battle.at(edition,q['seed'],q['actions']);assert f.page=='COMBAT_REWARD' and legal(f)==[110,111,171]
    cases=[[171],[110,171],[111,177,171],[111,110,110,171],[111,111,110,171],[111,112,110,171],[110,110,110,171],[110,110,111,171],[110,110,112,171]]
    results=[fork_test(branch,e,s,f,test) for test in cases]
    assert [r['final_gold'] for r in results]==[95,167,95,167,167,167,167,167,167]
    assert [x['acquired'] for x in results[3:]]==[['A Thousand Cuts'],['Doppelganger'],['Night Terror']]*2
    native=execute(HERE/'RetailPassive.java','RetailPassive',tuple('relics.'+n for n in NAMES if n!='PandorasBox'))
    claims=[line for line in native.splitlines() if line.startswith('CLAIM\t')];assert len(claims)==6
    methods=dump(('vfx.cardManip.ShowCardAndObtainEffect','rooms.MonsterRoomBoss',*('relics.'+n for n in NAMES)))
    acquire=methods['vfx.cardManip.ShowCardAndObtainEffect']['update()V'];assert any('AbstractRelic.onObtainCard' in w for w in acquire)
    restore=old.evidence()
    arena.write(HERE/'RESULT.json',dict(original=RETAIL,kind='real retail method calls and compiled original reward rules; no simulated initial injection',source=edition.interface_signature().state_sha256,
        branches=results,native_claims=claims,purse_rule=restore['ascension13_boss_purse'],rare_rule=methods['rooms.MonsterRoomBoss']['getCardRarity(I)Lcom/megacrit/cardcrawl/cards/AbstractCard$CardRarity;']))
    print(len(results),claims,flush=True)
if __name__=='__main__':run()
