"""Reconstruct job 9260's registered end turn against a 5 HP Nob with 6 poison and a charged Pen Nib."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from . import original
from .source import HERE,files,elite,loot
from ..registered_louse_choke.session import battle

def trial(branch):
    src=HERE/'INPUT_9260.json';d=files.read(src);job=d['job']
    e,s,f=loot.replay(elite.edition,job,d['inputs'][:-1]);state=battle.r3.ordinary.observer().inspect(e._source._env);actors=state['rows']
    assert d['inputs'][-1]==170 and len(actors)==1
    nob=actors[0];assert nob['id']=='GREMLIN_NOB' and 0<nob['hp']<=nob['powers']['POISON'] and not nob['block']
    actual=dict(index=9260,action=170,turn=state['turn'],public_frame=f.engine_steps,nob=nob,pre_kill=d['pre_kill']['held'])
    files.write(HERE/'FINISH_9260.json',actual)
    choices=['card','back'] if branch=='generation' else ['ordinary','relic:Mummified Hand','card','take0']
    cfg=dict(d['pre_kill'],seed=str(job['seed']),search=d['search'],encounter='Gremlin Nob',monster='GremlinNob',
             enemy_count=1,choices=choices,finish=actual)
    def prep(root,display):
        (root/'start').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.bowlpurse='+str(root)]
    with TemporaryDirectory() as tmp:
        td=Path(tmp);java=td/'ReturnedPurse.java';peer=td/'peer.py';code=original.java()
        code=original.replace(code,'m.currentHealth=1;m.currentBlock=0;m.healthBarUpdatedEvent();',
                   '''JsonObject x=plan.getAsJsonObject("finish").getAsJsonObject("nob");
                   m.maxHealth=x.get("max").getAsInt();m.currentHealth=x.get("hp").getAsInt();m.currentBlock=0;m.healthBarUpdatedEvent();
                   m.powers.clear();m.powers.add(new com.megacrit.cardcrawl.powers.PoisonPower(m,p,x.getAsJsonObject("powers").get("POISON").getAsInt()));''')
        java.write_text(code);script=original.peer()
        start=script.rindex("\n                hand=[c['id'] for c in combat.get('hand',[])]")+1
        end=script.index('                if item not in event:',start)
        script=script[:start]+'''                if screen!='NONE' or 'end' not in commands or not (root/'finish-card').exists():continue
                m=combat['monsters'][0]
                poison=next((v['amount'] for v in m['powers'] if v['id']=='Poison'),0)
                if m['current_hp']!=cfg['finish']['nob']['hp'] or poison!=cfg['finish']['nob']['powers']['POISON']:continue
                item=dict(page=screen,enemies=[m['id']],enemy_hp=m['current_hp'],poison=poison,cmd='end')
'''+script[end:]
        compile(script,"original game controller","exec");peer.write_text(script)
        o=original.elite.native.run(job['seed'],'adventurer-poison-nib-'+branch,[java],peer,prep)
        o.update(input=files.sha(src),peer=files.sha(peer),fixture=files.sha(java),finish=files.sha(HERE/'FINISH_9260.json'))
    assert o['event'][-1]['cmd']=='end' and o['event'][-1]['enemy_hp']==5 and o['event'][-1]['poison']==6
    files.write(HERE/f'ORIGINAL_9260_{branch}.json',o)
    print(branch,o['event'][-1],o['rows'][0]['relics'],flush=True)
if __name__=='__main__':
    import sys
    for choice in sys.argv[1:]:trial(choice)
