from tempfile import TemporaryDirectory
from pathlib import Path
import subprocess
from experiments.ordinary_reward_hooks193.audit import JAR,RETAIL,dump
from experiments.sa_calibration_round6.reference import read,write,sha
from ..shop_orrery.original import ROOT
from ..elite_claims.fixed_cases import records
from ..death_family.verify import to
from . import session,verify,candidate

def run():
    assert sha(JAR)==RETAIL
    path,r=next(x for x in records() if x[1]['seed']==6000014)
    e,s,f=to(candidate,r['seed'],r['actions']);step,initial=e._inner.delegate._carry_chest;end=session.reader().random_state(e._source._env)[:3]
    ids=e._source._backend.CARD_IDS;curse=ids[session.events.deck(f.state.vector)[-1][0]-1]
    java=JAR.parent/'jre/bin/java';cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}";comp,=[x for x in read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in x['path']]
    assert sha(Path(comp['path']))==comp['sha256']
    with TemporaryDirectory() as tmp:
        td=Path(tmp);source=td/'HeadlessBoot.java';extra=('cards.AbstractCard','cards.CardGroup','cards.green.Strike_Green','core.Settings','helpers.CardLibrary')
        source.write_text((ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text().replace('"characters.AbstractPlayer"',','.join('"'+n+'"' for n in extra)+',"characters.AbstractPlayer"'))
        def call(args):
            res=subprocess.run(args,cwd=td,text=True,capture_output=True)
            if res.returncode:raise RuntimeError(res.stderr[-1400:]+res.stdout[-200:])
            return res.stdout
        call([java,'-jar',comp['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',td,source,verify.HERE.parent/'neow/RetailBox.java',verify.HERE/'RetailCurse.java'])
        call([java,'-cp',f'{td}:{cp}','HeadlessBoot',JAR,td/'boot'])
        out=call([java,'-Djava.awt.headless=true','-cp',f'{td}/boot:{td}:{cp}','RetailCurse',*map(str,initial),*session.pool()])
    result=next(l.split('\t')[1:] for l in out.splitlines() if l.startswith('CURSE\t'))
    assert result==[curse,*map(str,end)]
    classes=('relics.CursedKey','relics.BottledTornado','rooms.MonsterRoomElite','rewards.RewardItem','events.exordium.DeadAdventurer','characters.AbstractPlayer')
    ds=dump(classes);rules={}
    for n,m,terms in [('relics.CursedKey','onChestOpen(Z)V',('returnRandomCurse','ShowCardAndObtainEffect')),
                      ('relics.BottledTornado','onEquip()V',('getPurgeableCards','getPowers','GridCardSelectScreen.open')),
                      ('relics.BottledTornado','update()V',('selectedCards','inBottleTornado')),
                      ('rooms.MonsterRoomElite','dropReward()V',('addRelicToRewards','addEmeraldKey')),
                      ('rewards.RewardItem','claimReward()Z',('KeyColor.GREEN','ObtainKeyEffect')),
                      ('events.exordium.DeadAdventurer','buttonEffect(I)V',('addGoldToRewards','enterCombat')),
                      ('characters.AbstractPlayer','gainGold(I)V',('Ectoplasm',))]:
        method=ds[n][m];assert all(any(t in l for l in method) for t in terms),(n,m,terms);rules[n+'.'+m]=[l for l in method if any(t in l for t in terms)]
    return dict(original=RETAIL,starting_persisted_seed=r['seed'],simulator_steps_before=step,pool=session.pool(),start=initial,
                native_result=result,simulator_result=curse,end=end,methods=rules)
if __name__=='__main__':write(verify.HERE/'ORIGINAL.json',run())
