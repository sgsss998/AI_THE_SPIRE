from ..discard_poison import policy,route,RUNS
from ...first import HERE,read,write
from . import candidate

def run():
    source=read(HERE/'build_paths/mass/advanced.json');human=read(next(RUNS.glob('*THE_SILENT/1718091506.run')))
    pick,choices=policy(human);result=route(source['seed'],candidate,prefix=source['actions'],pick=pick,cap=2400)
    result.update(source='build_paths/mass/advanced.json',chosen=choices);write(HERE/'build_paths/fairy/advanced.json',result)
    print(result['peak'],len(result['actions']),result['end'],flush=True)
if __name__=='__main__':run()
