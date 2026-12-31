import gzip,json
from . import candidate,source

def run():
    path=source.HERE/'ROUTE_5965.json.gz'
    route=json.loads(gzip.decompress(path.read_bytes()))
    data=source.files.read(source.HERE/'INPUT_5965.json')
    assert route['actions'][:len(data['inputs'])]==data['inputs'] and route['engine_floor']==22
    before,after,options=source.prior.capture(candidate,data,route['actions'])
    record=dict(index=5965,job=data['job'],actions=route['actions'],route=source.files.sha(path),
                before=before,after=after,physical=options)
    source.files.write(source.HERE/'FOLLOWING_5965.json',record)
    print(before['stats'][:10],before['actors'],before['last'],options,flush=True)
if __name__=='__main__':run()
