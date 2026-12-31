from . import source,full_trials,full_gym,complete
import sys

def run():
    ids=set(map(int,sys.argv[1:]));sig=complete.interface_signature().state_sha256;folder=source.HERE/'replays'/sig
    print('candidate',sig,flush=True)
    for c in source.cases():
        i=c['index']
        if ids and i not in ids:continue
        if not (folder/f'NATURAL_{i}.json').is_file():full_trials.one(c)
        if not (folder/f'GYM_{i}.json').is_file():full_gym.one(i)
if __name__=='__main__':run()
