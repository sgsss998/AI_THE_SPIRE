"""Trace each real damage/block change around an archived lethal input."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json,sys
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_death_lifecycle import original as base
from . import survey
MOVES=dict(base.MOVES,RED_LOUSE_GROW='STRENGTHEN',GREEN_LOUSE_SPIT_WEB='WEAKEN')

def room():
    src=base.room()
    extra={'CHOKED':'new ChokePower(owner,amount)','NO_DRAW':'new NoDrawPower(owner)','ENERGIZED':'new EnergizedPower(owner,amount)','NOXIOUS_FUMES':'new NoxiousFumesPower(owner,amount)','DEXTERITY':'new DexterityPower(owner,amount)'}
    return src.replace('case "THIEVERY":',''.join('case "'+k+'":return '+body+';' for k,body in extra.items() if 'case "'+k+'":' not in src)+'case "THIEVERY":')

def run(spec):
    i=int(spec.split('/')[0]);mode=spec.split('/')[1] if '/' in spec else 'present'
    rec={}
    def native(seed,label,classes,peer,prepare):
        code=peer.read_text().replace('dict(status=status,rows=rows,last=frame,horn=',"dict(status=status,rows=rows,last=frame,barrier=[json.loads(x) for x in (root/'barrier').read_text().splitlines()] if (root/'barrier').exists() else [],horn=")
        peer.write_text(code)
        def setup(root,display):
            vals=prepare(root,display);path=root/'plan';c=json.loads(path.read_text())
            if i==3736:c['commands'][0]='potion use 0'
            if mode=='nocurl':
                for actor in c['actors']:actor['powers'].pop('CURL_UP',None)
            if mode=='noblock':
                for actor in c['actors']:actor['block']=0
            if mode=='nochoke':
                for actor in c['actors']:actor['powers'].pop('CHOKED',None)
            path.write_text(json.dumps(c));rec.update(c)
            if mode=='fade':
                case=survey.d.read(base.HERE/f'CASE_{i}.json')
                slot=next(j for j,(a,b) in enumerate(zip(case['before']['rows']['rows'],case['after']['rows']['rows'])) if a['targetable'] and not b['targetable'])
                vals=['-Dr7.hornslot='+str(slot) if v.startswith('-Dr7.hornslot=') else v for v in vals]
            return vals
        return base.previous.live.run(seed,'death-block-'+spec.replace('/','-'),[*classes,survey.HERE/'Barrier.java'],peer,setup)
    fake=SimpleNamespace(**dict(vars(base.previous),live=SimpleNamespace(run=native)))
    def save(path,result):
        result.update(setup=rec)
        survey.d.write(survey.HERE/path.name,result)
    wrapper=SimpleNamespace(read=survey.d.read,sha=survey.d.sha,write=save)
    bind(base.run,previous=fake,MOVES=MOVES,room=room,campaign=wrapper)((i,mode))
if __name__=='__main__':
    for spec in sys.argv[1:]:run(spec)
