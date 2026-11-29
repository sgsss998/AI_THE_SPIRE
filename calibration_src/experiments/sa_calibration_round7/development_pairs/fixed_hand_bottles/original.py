import json,sys
from ..event_deck_selection import live
from .source import HERE,campaign
TRIALS={
 'purity-gamble':(3000036,'EXHAUST_MANY',1,['play 3','potion use 1','choose 1','confirm','choose 0','confirm','stop']),
 'purity-all':(3000036,'EXHAUST_MANY',1,['play 3','choose 0','choose 0','potion use 1','confirm','stop']),
 'purity-drop':(3000036,'EXHAUST_MANY',1,['play 3','choose 1','potion discard 1','confirm','stop']),
 'survivor-two':(7000006,'DISCARD',1,['play 3','potion use 0','potion use 1 0','choose 0','confirm','stop']),
 'survivor-target':(7000006,'DISCARD',1,['play 3','reject potion use 1 1','potion use 1 0','choose 4','confirm','stop']),
 'survivor-reverse':(7000006,'DISCARD',1,['play 3','choose 1','potion use 1 0','potion use 0','confirm','stop']),
 'survivor-full':(7000006,'DISCARD',1,['play 3','potion use 0','choose 2','confirm','stop']),
 'survivor-discard':(7000006,'DISCARD',1,['play 3','potion discard 0','potion discard 1','choose 3','confirm','stop']),
 'retain-brew':(17000036,'RETAIN',5,['end','choose 0','potion use 0','confirm','stop']),
 'retain-no-card':(17000036,'RETAIN',5,['end','potion use 0','confirm','stop']),
 'retain-drop':(17000036,'RETAIN',5,['end','potion discard 0','choose 0','confirm','stop']),
}
def run(label):
    seed,task,floor,script=TRIALS[label]
    pos=next(r for r in campaign.read(HERE/'POSITIONS.json') if r['seed']==seed)
    cfg=dict(seed=seed,task=task,floor=floor,position=pos,script=script,expected_intent=pos.get("original_intent_damage",0))
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)));return ['-Dspire.r7.fixedhand='+str(root)]
    sources=[HERE/'PickerPosition.java']
    if pos['exhaust']:sources.append(HERE/'OpeningExhaustPile.java')
    if task=='RETAIN':sources.append(HERE/'PendingWeakAttack.java')
    result=live.run(seed,'fixed-hand-'+label,sources,HERE/'peer.py',prepare)
    result.update(label=label,script=script,task=task,scope='Independent original controlled room and cards; real commands, distinct card UUIDs, original action queue and settled outcome.')
    campaign.write(HERE/(label+'.json'),result)
    print(label,len(result['rows']),result['last']['object_state']['powers'],flush=True)
if __name__=='__main__':
    for k in sys.argv[1:] or TRIALS:run(k)
