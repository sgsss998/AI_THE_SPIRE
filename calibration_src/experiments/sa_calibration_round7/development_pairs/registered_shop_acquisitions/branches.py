"""Select an occurrence from an actual shop relic, then follow the original game's next choice."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import gzip
import json
import sys
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .original import source,HERE


def run(args):
    idx,choice=args
    slot=9
    pos,case,cfg=source.setup(idx,slot)
    bought=cfg['plan'][1].split(':',1)[1]

    def record(seed,label,java,original,prepare):
        text=original.read_text().replace("page not in ('SHOP_SCREEN','SHOP_ROOM')",
            "page not in ('SHOP_SCREEN','SHOP_ROOM','COMBAT_REWARD','CARD_REWARD','GRID','MAP')")
        marker="            if state==previous:continue"
        extra="""            if len(rows)>1:
                bought=cfg['plan'][1].split(':',1)[1]
                if bought not in dict(state['relics']):continue
                if len(rows)==2:
                    if page not in ('COMBAT_REWARD','GRID'):continue
                    if TEST_CHOICE<0:
                        if 'proceed' not in commands:continue
                        cmd='proceed'
                    else:
                        if TEST_CHOICE>=len(choices) or 'choose' not in commands:continue
                        cmd='choose '+str(TEST_CHOICE)
                else:
                    prev=rows[-1]
                    if prev.get('cmd')=='return':
                        if page=='MAP':continue
                        rows.append(dict(state,label='back_to_rewards' if page=='COMBAT_REWARD' else 'returned'));return save('settled')
                    if page=='CARD_REWARD' and len(rows)==3:
                        if 'skip' not in commands:continue
                        cmd='skip'
                    elif page=='GRID' and state['shop'].get('confirm_up') and 'confirm' in commands:
                        cmd='confirm'
                    elif page=='COMBAT_REWARD' and len(rows)==3 and TEST_CHOICE>=0 and bought=='Cauldron':
                        if len(choices)==len(prev['choices']) and prev['belt']==state['belt']:continue
                        cmd='proceed'
                    elif page=='COMBAT_REWARD' and len(rows)==4 and 'proceed' in commands:
                        cmd='proceed'
                    elif page=='MAP' and prev.get('cmd')=='proceed':
                        if 'return' not in commands:
                            rows.append(dict(state,label='map_no_return'));return save('settled')
                        cmd='return'
                    elif page in ('SHOP_SCREEN','SHOP_ROOM'):
                        if bought=='DollysMirror':
                            if len(state['deck'])!=len(rows[2]['deck'])+1:continue
                            selected=rows[2]['shop']['cards'][TEST_CHOICE]
                            if not any(c[0]==selected['id'] and c[1]==selected['upgrades'] and c[2] not in {a[2] for a in rows[2]['deck']} for c in state['deck']):
                                return save('failed','Dolly copy does not match selected object')
                        rows.append(dict(state,label='returned'));return save('settled')
                    else:continue
                if cmd.split()[0] not in commands:return save('failed',(cmd,diagnostic))
                rows.append(dict(state,cmd=cmd,label='follow'));previous=state;save('running')
                print(cmd,flush=True);deadline=time.monotonic()+50;continue
"""
        assert marker in text
        with TemporaryDirectory() as t:
            peer=Path(t)/'peer.py'
            peer.write_text(text.replace(marker,extra.replace('TEST_CHOICE',str(choice))+marker))
            doc=source.live.run(seed,label+'-follow-'+str(choice),java,peer,prepare)
            doc['branch_peer']=source.files.sha(peer)
            return doc
    with TemporaryDirectory() as t:
        root=Path(t)
        (root/'Inventory.inc').write_bytes((source.HERE/'Inventory.inc').read_bytes())
        bind(source.run,HERE=root,live=SimpleNamespace(run=record))(idx,slot)
        path=root/f'RETAIL_{idx:04}_slot9.json.gz'
        doc=json.load(gzip.open(path))
        assert doc['status']=='settled' and doc['rows'][-1]['label'] in ('back_to_rewards','returned','map_no_return')
        prefix='COPY' if bought=='DollysMirror' else 'BRANCH'
        (HERE/f'{prefix}_{idx:04}_{choice}.json.gz').write_bytes(path.read_bytes())
        print(idx,bought,choice,[(r['page'],r.get('cmd')) for r in doc['rows']],flush=True)

if __name__=='__main__':
    work=[tuple(map(int,t.split(':'))) for t in sys.argv[1:]]
    for branch in work:run(branch)
