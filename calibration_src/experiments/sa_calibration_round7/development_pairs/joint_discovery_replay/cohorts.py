"""Verify the two pre-existing development registrations before creating or resuming a replay."""
from datetime import datetime,timezone
from copy import deepcopy
from ... import campaign as files
from .. import full_process_replay as mixed
from ...ordinary_pairs.reward_inventory.map_return.integration import batch as small

SOURCES={
    'discovery-courier-200-v76':(200,'c39f5bf97211698c727254181346f7a6879f42ee59cab91131ca0d40aefe0d06'),
    'discovery-mix-10000-process-v80':(10000,'f2b24ac2b06a6e5069f4c1cbd519588aa288bbcf19e555ca2426cacaba0b9533'),
}

def read_source(name):
    if name not in SOURCES:raise ValueError('Unregistered development source')
    length,digest=SOURCES[name];p=files.RUNS/name/'manifest.json'
    if files.sha(p)!=digest:raise ValueError('Changed source digest')
    data=files.read(p);jobs=data['jobs'];master=data['process_master']
    if (data['purpose']!='development-replay' or data['cap']!=2000 or len(jobs)!=length or
        [j['index'] for j in jobs]!=list(range(length)) or len({j['seed'] for j in jobs})!=length):
        raise ValueError('Development seed, position or scope differs')
    if length==10000:
        original,registered_master=mixed.inputs()
        if registered_master!=master or jobs!=original:raise ValueError('Changed historical policies or process words')
    elif jobs!=small.old.process_jobs(jobs,master):raise ValueError('Changed 200-game process inputs')
    return data

def fields(name,count,cap):
    if (name not in SOURCES or type(count) is not int or not 1<=count<=SOURCES[name][0] or cap!=2000):
        raise ValueError('Unexpected count, action limit or development source')
    data=read_source(name)
    return dict(cap=cap,purpose='development-replay',replay_cohort=name,source_manifest_sha256=SOURCES[name][1],
                process_master=data['process_master'],jobs=deepcopy(data['jobs'][:count]))

def manifest(folder,count,cap,env,purpose,replay):
    if purpose!='development-replay':raise ValueError('Development registrations only')
    data=fields(replay,count,cap)
    data.update(created=datetime.now(timezone.utc).isoformat(),environment=env,
                verification='Identical development seeds, policies, process words and shop options. Two episodes per job.')
    files.write(folder/'manifest.json',data)
    return data

def resume(record,name,count,cap):
    for key,value in fields(name,count,cap).items():
        if record.get(key)!=value:raise ValueError('Changed historical replay field '+key)
