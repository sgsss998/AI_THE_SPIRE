from . import edition,paired
from .. import source
import json,traceback

def run():
    pending=[]
    for p in sorted(source.HERE.glob('OTHER_*.json')):
        source_case=source.campaign.read(p)
        i=source_case['cfg']['index']
        if i in (524,1739,3416,4847,6908,9363,9743):continue
        target=edition.HERE/p.name.replace('OTHER','PAIR')
        sig=edition.interface_signature().state_sha256
        if target.is_file():
            old=source.campaign.read(target)
            if old['signature']==sig and old['retail']==source.campaign.sha(p):continue
        try:
            result=paired.run(p);source.campaign.write(target,result)
            print(p.name,'matched',flush=True)
        except Exception as ex:
            print(p.name,repr(ex),flush=True)
            pending.append(dict(file=p.name,diagnostic=traceback.format_exc()))
    source.campaign.write(edition.HERE/'PENDING_COMPARISONS.json',pending)
if __name__=='__main__':run()
