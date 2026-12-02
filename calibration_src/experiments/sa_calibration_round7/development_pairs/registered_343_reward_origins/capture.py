"""Rebuild original inputs at every stopped reward in 343 and identify previously tested decisions."""
import gzip
import json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor

from ..registered_combat_and_merchant_gifts import edition
from ..registered_following_reward_origins import collect as prior
from ..registered_family_reward_origins import survey as old

HERE=Path(__file__).resolve().parent
SIGNATURE='343c654fe69da7c201664cd61f74227ae6d32616d12e7cf29f047419258094c6'
RUNNER='73e1ccba3074990ec60807614386ad2d578403c6578961947540f6436960edb4'
COHORT=HERE.parent/'registered_combat_and_merchant_gifts'/'cohort'/SIGNATURE/RUNNER
files=prior.files

def capture(entry):
    i=entry['index'];route=COHORT/'routes'/f'{i:04}.json.gz'
    packed=json.loads(gzip.decompress(route.read_bytes()));row=packed['row'];job=packed['identity']['job'];actions=row['actions']
    assert files.sha(route)==entry['record'] and edition.interface_signature().state_sha256==SIGNATURE
    assert job['index']==i and packed['identity']['signature']==SIGNATURE
    e,s,f=prior.loot.replay(edition,job,actions[:-1]);before=e._raw;env=e._source._env
    def snap(frame):
        packet=e._raw
        details=prior.bell.earlier.snap(e,frame)
        battle=packet.raw_base[6]==9
        details.update(streams=prior.elite.reader().read(env,battle),map_xy=list(map(int,packet.raw_base[10:12])),
                       bottles=[j for j,c in enumerate(prior.bottle.observer().deck(env)) if c[3]])
        if battle:
            details['actors']=prior.battle.r3.ordinary.observer().inspect(env)
            details['map_and_burning_xy']=prior.elite.mapping().position(env)
        return details
    pre=snap(f)
    assert row['stop']['before']['page']==f.page
    nf=prior.loot.step(s,f,actions[-1]);post=snap(nf)
    assert row['stop']['after']['page']==nf.page=='REWARD_UNVERIFIED'
    rights=prior.native_rights(e)
    older=[]
    for path in sorted(prior.HERE.glob(f'*_{i:04}.json')):
        other=files.read(path)
        older.append(dict(file=path.name,sha=files.sha(path),same_actions=actions==other['route_actions'],
                          same_action=actions[-1]==other['action'],same_before=pre['physics']==other['entry']['physics'],
                          same_after=post['physics']==other['after']['physics'],same_choices=json.loads(json.dumps(rights))==other['undecided']))
    old_case=old.HERE/'cases'/f'{i:04}.json'
    record=dict(index=i,job=job,source_edition='registered_combat_and_merchant_gifts',signature=SIGNATURE,
                runner=RUNNER,registered_source_sha256=files.sha(route),route_actions=actions,action=actions[-1],
                entry=pre,after=post,undecided=rights,older=older,
                same_physical_as_old47=old_case.is_file() and files.read(old_case)['after_source']==post['physics'])
    files.write(HERE/f'CASE_{i:04}.json',record)
    return dict(index=i,steps=len(actions),floor=pre['stats'][3],page=row['stop']['before']['page'],
                prior=older,old47=record['same_physical_as_old47'],
                enemies=[a['id'] for a in pre.get('actors',{}).get('rows',[])],rewards=post['offers'])

if __name__=='__main__':
    rows=[r for r in files.read(COHORT/'RESULT_0_of_1.json')['rows'] if 'reward_page_semantics_unverified' in r['cause']]
    with ProcessPoolExecutor(2) as workers:
        out=list(workers.map(capture,rows))
    files.write(HERE/'ROOTS.json',out)
    for r in out:print(r['index'],r['steps'],r['page'],r['enemies'],[(q['same_before'],q['same_after']) for q in r['prior']],r['old47'],flush=True)
