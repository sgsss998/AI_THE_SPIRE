"""Replay the same original inputs, waking the transport when a second modal replaces the first."""
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip
import json
from ..registered_round22_original import original

HERE=Path(__file__).resolve().parent
def run():
    live=original.native.previous.live
    journal=original.native.archive(22)/'ACTIONS.jsonl'
    rows=[json.loads(x) for x in journal.read_bytes().splitlines()][:233]
    base=Path(original.native.branch_peer.__file__).read_text()
    peer=(original.HERE/'peer.py').read_text().replace('# ORIGINAL_SIGNATURE',base[base.index('def faces(cards):'):base.index('def run(root):')])
    marker="                elif mode in ('use_potion','discard_potion'):\n                    cmd="
    assert peer.count(marker)==1
    peer=peer.replace(marker,marker.replace('                    cmd=',"""                    if not (root/'armed').exists():
                        (root/'armed').touch()
                        continue
                    if not frames():continue
                    cmd="""))
    k="            if not q.get('ready_for_command'):"
    peer=peer.replace(k,"""            if sent==len(prefix) and q.get('in_game'):
                game=q['game_state'];last=dict(ready=q.get('ready_for_command'),screen=game['screen_type'],
                    cards=faces(game['screen_state'].get('cards',[])),hand=faces(game.get('combat_state',{}).get('hand',[])),
                    commands=q['available_commands'])
"""+k)
    a=peer.index("                if signature(q)==signature(states[-1]['raw']):")
    b=peer.index("                record('after_choice',q)",a)
    peer=peer[:a]+"""                observed=frames()
                if not observed:continue
                w=observed[-1]
                cards=g['screen_state'].get('cards') or []
                if screen!='CARD_REWARD' or len(cards)!=3 or not b.get('hand') or b['hand'][-1]['id']!='Backflip':continue
                if [c['uuid'] for c in cards]!=[c['uuid'] for c in w['offers']]:continue
                if [c['uuid'] for c in b['hand']]!=[c['uuid'] for c in w['hand']]:continue
"""+peer[b:]
    def stage(root,display):
        (root/'plan').write_text(json.dumps(dict(prefix=rows,display=display,mode='use_potion')))
        return ['-Dr7.offerwatch='+str(root)]
    with TemporaryDirectory() as temp:
        driver=Path(temp)/'peer.py';driver.write_text(peer)
        result=live.run(rows[0]['before']['raw']['game_state']['seed'],'round22-queued-offer',[HERE/'Watch.java'],driver,stage)
        files=original.native.previous.campaign.files
        result.update(journal=files.sha(journal),peer=files.sha(driver),mode='use_potion')
    (HERE/'ORIGINAL_use_potion.json.gz').write_bytes(gzip.compress(json.dumps(result).encode(),mtime=0))
    print(result['prefix'],[(s['label'],s['raw']['game_state']['screen_type']) for s in result['states']],flush=True)
if __name__=='__main__':run()
