import json,sys
from ..event_deck_selection import live
from .source import HERE,campaign

def run(seed,mode,where,pick,undo=False):
    source=campaign.read(HERE/f'INPUT_{seed}.json');z=source['frames'][0];objects=z['objects'];hand=objects[0][:]
    poison=seed==6000029;card=['Forethought',0,0,0,0,0,0,0] if poison else ['Night Terror',0,0,0,3,0,0,0];slot=1 if poison else 2;hand.insert(slot,card)
    use=mode!='drop';target=int(mode[-1]) if mode.startswith('target') else -1
    potion='potion '+('use 0'+(' '+str(target) if target>=0 else '') if use else 'discard 0')
    script=[f'play {slot+1}']
    if where=='before':script.append(potion)
    script.append('choose '+str(pick))
    if where=='after':script.append(potion)
    if undo:script.extend(['undo','choose 0'])
    script.extend(['confirm','end','stop'])
    plan=dict(seed=seed,mode=mode,when=where,pick=pick,undo=undo,target=target,use=use,objects=objects,hand_before=hand,script=script)
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(plan,display=display)));return ['-Dspire.r7.handpotions='+str(root)]
    label=f'single-hand-{seed}-{mode}-{where}-{pick}'+('-undo' if undo else '')
    evidence=live.run(seed,label,[HERE/'FixtureHand.java'],HERE/'peer.py',prepare)
    evidence.update(plan=plan,peer_sha256=campaign.sha(HERE/'peer.py'),scope='Controlled original combat. Original cards, potions, physical hand selections and end-turn effects.')
    campaign.write(HERE/(label+'.json'),evidence)
    print(label,[(r.get('command'),r['object_state']['powers'],[m['hp'] for m in r['object_state']['enemies']]) for r in evidence['rows']],flush=True)
if __name__=='__main__':
    for arg in sys.argv[1:]:
        s,m,t,c,*undo=arg.split('/');run(int(s),m,t,int(c),bool(undo))
