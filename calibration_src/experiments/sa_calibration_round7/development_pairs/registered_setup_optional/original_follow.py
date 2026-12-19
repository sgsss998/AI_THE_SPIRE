"""Replay the newly discovered Dagger Throw discard after the Setup branch on the original engine."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from . import original,source,edition
from ..fixed_hand_bottles.session import reader

def run(kind='dagger'):
    suffix={'dagger':'','acro':'_ACROBATICS','survivor':'_SURVIVOR'}[kind]
    inp=source.campaign.read(source.HERE/('FOLLOW_738'+suffix+'.json'));b=inp['before'];e,s,f=source.replay(edition,inp['job'],inp['prefix'][:-1])
    cfg=source.campaign.read(source.HERE/'RETAIL_738_-1.json')['cfg']
    pp=b['player'];names=lambda p:[[b['cards'][c[0]-1],*c[1:]] for c in p]
    cfg.update(actors=b['rows']['rows'],stats=b['cash_hp'],piles=[names(p) for p in b['piles'][:3]],exhaust=names(reader().exhaust(e._source._env)),
              energy=int(pp['energy']),block=int(pp.get('block',0)),turn=int(pp.get('turn',0))+1,
              powers={k[7:].upper():int(v) for k,v in pp.items() if k.startswith('status_')},
              commands=[{'dagger':'play 4 1','acro':'play 3','survivor':'play 4'}[kind],'choose 1','undo','choose 1','confirm','stop'])
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)));return ['-Dr7.curl='+str(root),'-Dspire.r7.picker='+str(root)]
    with TemporaryDirectory() as tmp:
        path=Path(tmp);peer=path/'peer.py'
        text=(source.HERE/'peer.py').read_text().replace("if len(w['enemies'])!=len(cfg['actors']) or any((m['hp'],m['gone'])!=(t['hp'],not t['targetable']) for m,t in zip(w['enemies'],cfg['actors'])):continue","if len(w['enemies'])!=2 or not w['enemies'][0]['gone'] or w['enemies'][1]['hp']!=(14 if rows else 23):continue")
        if kind!='dagger':text=text.replace('(14 if rows else 23)','5')
        peer.write_text(text);rf=path/'CurlRoom.java';wf=path/'FixtureHand.java';room=original.room()
        if kind=='survivor':room=room.replace('case "THIEVERY":','case "FRAIL":return new FrailPower(owner,amount,false);case "THIEVERY":')
        rf.write_text(room);wf.write_text(original.witness())
        files=[rf,wf,original.exits.source.HERE/'PriorCasualty.java',original.hand.HERE.parent/'act_four_edits/rebirth/PickerClick.java']
        real=original.live.run(inp['job']['seed'],'follow738-dagger',files,peer,prepare);real['peer']=source.campaign.sha(peer)
    real.pop('last',None);real['cfg']=cfg;source.campaign.write(source.HERE/('RETAIL_FOLLOW_738'+suffix+'.json'),real)
    print([(r['command'],r['screen'],len(r['witness']['hand'])) for r in real['rows']],flush=True)
if __name__=='__main__':
    import sys
    for k in sys.argv[1:] or ['dagger']:run(k)
