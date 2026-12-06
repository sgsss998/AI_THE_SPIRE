from pathlib import Path
import json,gzip
from experiments.sa_calibration_round7.development_pairs.registered_dot81_three_fixes import edition
from experiments.sa_calibration_round7.development_pairs.following_combat.capture import replay
from experiments.sa_calibration_round7.event_results import session as game
from experiments.sa_calibration_round7.background_native.offscreen_probe import digest
from silent_env.observation import schema
OUT=Path(__file__).resolve().parent
JOB=dict(index=322,seed=1351507720446338786,strategy='boss_relic_and_poison',process_rng=dict(source='synthetic_process',initial_words=[4738912381097876086,17366701008067922506],shop_pitch=True))
def run():
    source=OUT/'BASELINE_322.json.gz'
    if not source.exists():
        from experiments.sa_calibration_round7.development_pairs.registered_wing_and_split import run as previous
        idx,raw=previous.suite(edition.__name__).campaign.worker(JOB,edition.__name__,2000)
        assert idx==322
        source.write_bytes(gzip.compress(raw.encode(),mtime=0))
    row=json.load(gzip.open(source));assert row['exception']=='Unsupported: Elite physical choice changed'
    e,s,f=replay(edition,JOB,row['actions'])
    v=f.state.vector
    item=e._source._backend.CARD_IDS
    cfg=dict(seed=str(JOB['seed']),stats=list(v[:6]),deck=[[item[int(cid)-1],int(up)] for cid,up in game.deck(v)],held=[
      [cls,int(k)] for cls,(i,k) in zip(['BustedCrown','FrozenEgg2','Kunai'],game.relics(v),strict=True)],
      keys=list(v[12:15]),belt=[None,None],green=False,drop='SingingBowl',potion=None,cards=[['Quick Slash',0]])
    assert [int(i) for i,k in game.relics(v)]==[99,143,34] and list(v[17:19])==[0,0] and cfg['stats'][:5]==[25,66,50,13,1]
    assert [(c['kind_name'],int(c['parameters'][0])) for c in e._raw.choice_metadata['choices']]==[('CARD',261),('RELIC',167),('SKIP',0)]
    out=dict(job=JOB,edition=edition.interface_signature().state_sha256,recorded_prefix=row['actions'],stop=row['stop']['before']['sha256'],
             source_sha=digest(source),request=cfg)
    (OUT/'INPUTS.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':run()
