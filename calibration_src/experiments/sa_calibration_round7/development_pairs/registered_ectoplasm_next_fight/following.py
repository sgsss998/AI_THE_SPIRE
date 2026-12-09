"""Identify the independently reached next stopping decision after the Chosen's reward."""
import gzip,json
from . import candidate,source
def run():
    path=source.HERE/'ROUTE_5965.json.gz';route=json.loads(gzip.decompress(path.read_bytes()))
    prior=source.files.read(source.HERE/'INPUT_5965.json')
    assert route['actions'][:len(prior['inputs'])]==prior['inputs'] and route['engine_floor']==20
    before,after,options=source.capture(candidate,prior,route['actions'])
    record=dict(index=5965,job=prior['job'],actions=route['actions'],route=source.files.sha(path),before=before,after=after,physical=options)
    source.files.write(source.HERE/'FOLLOWING_5965.json',record)
    print(before['stats'][:10],before['held'],[x['id'] for x in before['actors']],before['last']['card'],options,flush=True)
if __name__=='__main__':run()
