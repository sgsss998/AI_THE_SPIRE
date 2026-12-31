import json,sys
from . import source
from ..event_deck_selection import live
from ... import campaign
HERE=source.HERE
SCRIPTS={'beggar_parasite':(2741,['pay','continue','physical1','undo','physical19','confirm']),
         'beggar_second':(2741,['pay','continue','deny_cancel','deny_past_end','physical2','confirm']),
         'beggar_belt':(4425,['pay','continue','physical1','deny_use','drop0','undo','physical24','confirm']),
         'cleric_curse':(3064,['pay','physical1','undo','physical13','confirm','leave']),
         'cleric_second':(3064,['pay','deny_confirm','physical2','confirm','leave']),
         'beggar_leave':(2741,['skip','leave']),'cleric_heal':(3064,['heal','leave'])}

def run(name):
    i,script=SCRIPTS[name];src=HERE/f'SOURCE_{i}.json';case=campaign.read(src);before=case['before'];beggar=i!=3064
    specs=campaign.read(HERE.parent/'registered_bandit_mask_loot'/'ORIGINAL_HOOKS.json')['relics']
    classes={row['id']:row['cls'] for row in specs.values()}; classes['Du-Vu Doll']='DuVuDoll'
    cfg=dict(seed=str(case['job']['seed']),stats=before['stats'],keys=before['keys'],belt=before['belt'],held=[[classes[k],n+1] for k,n in before['held']],
        deck=[c[:2] for c in before['master']],refs=[0]*3,rng=list(map(str,before['rng'])),event='city.Beggar' if beggar else 'exordium.Cleric',id='Beggar' if beggar else 'The Cleric',script=script)
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dspire.r7.eventcards='+str(root/'plan'),'-Dr7.paidtrace='+str(root/'trace')]
    dest=HERE/f'RETAIL_{name}.json'
    if dest.exists():assert campaign.read(dest)['input']==campaign.sha(src);return
    out=live.run(case['job']['seed'],'paid-'+name,[HERE.parent/'event_deck_selection'/'EventPosition.java',HERE/'PaidTrace.java'],HERE/'peer.py',prepare)
    out.pop('last',None);out.update(input=campaign.sha(src),peer=campaign.sha(HERE/'peer.py'),script=script);campaign.write(dest,out)
    print(name,[(r.get('op'),r['ui'],r['stats'][:3]) for r in out['rows']],flush=True)
if __name__=='__main__':
    for n in sys.argv[1:] or SCRIPTS:run(n)
