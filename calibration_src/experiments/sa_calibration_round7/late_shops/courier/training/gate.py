from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ....seven_runner import gate as old,regression as oldreg
from . import geometry,process
from ....deep_state.roster_offers import gate as roster

def verify_episode(row,job,shape):
    roster.verify_episode(row,job,shape)
    if geometry.tail(shape.version) is None:return
    r=row.get('process_rng')
    if not isinstance(r,dict) or r.get('game_seed')!=row['seed'] or r.get('seed_only_exact_original') is not False:raise ValueError('Missing process source')
    source=r.get('source')
    if source=='synthetic_process':
        process.vector(r.get('process_initial_words'),r.get('audible_purchase'))
        if not r.get('process_initial_words'):raise ValueError('Missing independent process initial state')
    elif source!='recorded_original' or r.get('process_initial_words') is not None:raise ValueError('Unknown original process source')
    for sale in r['purchases']:
        process.vector(sale['before_words'],sale['purchase_pitch_advanced'])
        if sale['physical_slot'] not in range(5) or sale['price']<=0 or sale['new_price']<=0:raise ValueError('Unbound Courier purchase')

training=bind(old.training,geometry=geometry,verify_episode=verify_episode)
evaluate=bind(old.old.evaluate,training=training)
replay=bind(oldreg.replay,geometry=geometry)
regression=bind(oldreg.old.run,replay=replay)

from ....native_evidence import gate as previous_evidence
from . import compare
validate_original=bind(previous_evidence.validate_original,compare=compare)
_held_training=bind(old.training,geometry=geometry,verify_episode=verify_episode)
def training(root,suite,dossier,development,freeze,manifest,release_repo,stats):
    return _held_training(root,suite,dossier,development,freeze,manifest,release_repo,stats,native_check=validate_original)
evaluate=bind(old.old.evaluate,training=training)
