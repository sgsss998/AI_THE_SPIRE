import gzip,json,sys,zipfile
from . import source,edition
from ..registered_event_followups.natural_original import original as first,driver
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind

def run(i,folder=None):
    p=source.HERE;dest=folder or p/f'native_{i}';file=dest/'PLAN.json';plan=source.campaign.read(file)
    assert not (dest/'RESULT.json').exists()
    def build(_,tag):return dest,plan
    def stage(root):
        game,args=first.stage(root)
        first.compile_sources(root,p/'RetailQueue.java')
        with zipfile.ZipFile(game/'mods/R7HeldQueue.jar','w') as jar:
            jar.writestr('ModTheSpire.json',json.dumps(dict(modid='r7heldqueue',name='Original pending potion observation',version='1.0.0',author_list=['R7'],description='Read only',sts_version='12-18-2022',mts_version='3.30.3',dependencies=['basemod'])))
            for f in (root/'r7/heldtrace').rglob('*.class'):jar.write(f,f.relative_to(root))
        args[1:1]=['-Dr7.held.floor='+str(plan['rows'][source.inputs(i)[1]['first_semantic']['step']-1]['before']['floor']),'-Dr7.held.log='+str(dest/'QUEUE.jsonl')];args.append('mods/R7HeldQueue.jar')
        return game,args
    read=bind(driver.respond,edition=edition)
    bind(first.run,build=build,respond=read,stage=stage,HERE=p)(i,'registered-hand-potions')
    q=dest/'QUEUE.jsonl'
    if q.exists(): (dest/'QUEUE.jsonl.gz').write_bytes(gzip.compress(q.read_bytes(),mtime=0));q.unlink()
if __name__=='__main__':
    for i in map(int,sys.argv[1:]):run(i)
