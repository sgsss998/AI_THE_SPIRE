"""Verify that all original continuation fixtures use the exact registered winning/losing-route prefix."""
import gzip,json
from . import source

def run():
    route=json.loads(gzip.decompress((source.HERE/'ROUTE_738.json.gz').read_bytes()))
    for name,action,ticket in (('',23,169),('_ACROBATICS',2,175),('_SURVIVOR',3,179)):
        snapshot=source.campaign.read(source.HERE/('FOLLOW_738'+name+'.json'))
        assert snapshot['prefix']==route['actions'][:ticket] and snapshot['prefix'][-1]==action
        rows=snapshot['before']['rows']['rows'];after=snapshot['after']['rows']['rows']
        assert [m['id'] for m in rows]==['FUNGI_BEAST','SPIKE_SLIME_M'] and rows[0]['hp']==after[0]['hp']==0
    print('three downstream snapshots match the ordinary route')
if __name__=='__main__':run()
