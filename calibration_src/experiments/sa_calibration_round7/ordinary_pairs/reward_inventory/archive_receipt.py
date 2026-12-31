"""Extract the two differently named original money rows and their separate settlements."""
import json
from ...background_native.offscreen_probe import ROOT
from . import context as c


def extract():
    path=ROOT/'native_runtime/compact_fixture_stolen_gold_seed15/gold_audit/commands.jsonl'
    journal=[json.loads(line) for line in path.read_text().splitlines()]
    rows=[]
    for index in (97,98,99):
        source=journal[index]
        def summary(raw):
            gm=raw['game_state']
            return dict(floor=gm['floor'],hp=gm['current_hp'],gold=gm['gold'],screen=gm['screen_type'],
                        choices=gm.get('choice_list',[]),rewards=gm['screen_state'].get('rewards'),belt=gm['potions'])
        rows.append(dict(index=index,command=source['command'],before=summary(source['before']['raw']),
                         after=summary(source['after']['raw'])))
    assert rows[0]['before']['choices']==['stolen_gold','gold','card'] and rows[0]['before']['gold']==68
    assert rows[0]['after']['gold']==84 and rows[1]['after']['gold']==144 and rows[2]['after']['screen']=='MAP'
    c.campaign.write(c.HERE/'LOOTER_ORIGINAL.json',dict(seed=15,journal_sha256=c.campaign.sha(path),
                    original_path=str(path.relative_to(ROOT)),steps=rows))
if __name__=='__main__':extract()
