from . import edition,source,session
from .original import TESTS
from ..fixed_hand_bottles import verify as prior
from ..following_combat.capture import step,legal
from ... import campaign
from experiments.ordinary_reward_hooks193.audit import RETAIL
from experiments.sa_calibration_round3.fresh.replay import model

def button(cmd):
    return 15 if cmd=='play 6 0' else prior.button(cmd)

def pair(label):
    native=campaign.read(source.HERE/(label+'.json'))
    assert native['source']==RETAIL and native['fixture_sources']['PickerPosition.java']==campaign.sha(source.HERE/'PickerPosition.java')
    e,s,f=source.at(edition,81);rows=[];uuids={}
    for i,n in enumerate(native['rows']):
        real=n['object_state'];sim=prior.snapshot(e,f);cmd=n.get('command')
        def same(name,actual,expected):
            if actual!=expected:raise AssertionError((label,i,name,actual,expected))
        for k,data in (('remaining','hand'),('draw','draw'),('discard','discard'),('exhaust','exhaust'),('picked','selected')):
            if k=='picked' and not sim['task']:continue
            out=[]
            for uid,key,up,ident in real[data]:
                uuids.setdefault(ident,uid);same('card uuid',uuids[ident],uid)
                out.append((ident,key,up))
            same(k,sim[k],out)
        same('distinct UUID count',len(set(uuids.values())),len(uuids))
        for k in ('hp','gold','belt','rng'):same(k,sim[k],real[k])
        public = model(f,e)
        same('public hand faces', public['hand'], [[key,up] for uid,key,up,ident in real['hand']])
        if real['ui']=='HAND_SELECT':
            same('public selected faces',public['selected_hand'],[[key,up] for uid,key,up,ident in real['selected']])
            same('public confirm right',172 in sim['actions'],'confirm' in n['available'])
        same('public turn',public['turn_energy_block'][0],real['turn'])
        same('public block',public['turn_energy_block'][2],real['block'])
        same('public pile sizes',public['pile_counts'],[len(real[k]) for k in ('draw','discard','exhaust')])
        same('enemy',[(m['id'],m['hp'],m['targetable'],m['powers']) for m in sim['bodies']],
             [({'SlaverRed':'RED_SLAVER'}[m['id']],m['hp'],m['targetable'],m['powers']) for m in real['enemies']])
        physical=[session.UPGRADE if name=='ArmamentsAction' else session.HEAL for name,amount,j in real['queue'] if name=='ArmamentsAction' or (name=='HealAction' and amount==5)]
        same('queue',sim['queue'],physical)
        same('queue coverage',sum(1 for name,*rest in real['queue'] if name not in ('UseCardAction','RelicAboveCreatureAction')),len(physical))
        if real['ui']=='HAND_SELECT':
            same('source original use right',70 in sim['actions'],n['belt'][0][1] and real['belt'][0]!='Potion Slot')
            same('source original discard right',105 in sim['actions'],n['belt'][0][2] and real['belt'][0]!='Potion Slot')
        if 'USE' in str(real['ui']):raise AssertionError('Unexpected source screen')
        same('gaps',sim['flags'],())
        frame_issues=edition.checks.audit_frame(f);same('state audit',frame_issues,[])
        rows.append(dict(command=cmd,hp=sim['hp'],remaining=sim['remaining'],selected=sim['picked'],
                discard=sim['discard'],belt=sim['belt'],queue=sim['queue'],actions=sim['actions'],rng=sim['rng']))
        if cmd:
            a=button(cmd);old=f;f=step(s,f,a);same('transition audit',edition.checks.audit_transition(old,a,f),[])
    print(label,len(rows),rows[-1]['hp'],rows[-1]['remaining'],flush=True)
    return dict(label=label,original_sha=campaign.sha(source.HERE/(label+'.json')),frames=rows)

def run():
    results=[pair(name) for name in TESTS]
    campaign.write(source.HERE/'PAIRS.json',dict(signature=edition.interface_signature().state_sha256,cases=results))
if __name__=='__main__':run()
