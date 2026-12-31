"""Run the original lethal Dash, the original policy continuation, and the second casualty."""
import json
from ..event_deck_selection import live
from ..registered_three_shapes import source as shapes
from ..registered_enemy_exits import original as cards
from .source import HERE,campaign

def run():
    reference = campaign.read(HERE/'RETAIL_dash.json')
    cfg = reference['inputs']
    actions = [30,21,11,170,12]
    cfg['commands'] = [cards.command(a) if a != 170 else 'end' for a in actions]
    def prepare(root, display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.shapes='+str(root)]
    peer = shapes.HERE/'peer.py'
    result = live.run(cfg['seed'],'sentry2076-second',[HERE/'ShapesRoom.java',shapes.HERE/'Trace.java'],peer,prepare)
    result.update(inputs=cfg, case=reference['case'], peer=campaign.sha(peer), actions=actions)
    campaign.write(HERE/'RETAIL_SECOND.json',result)
    print([(r['energy'], [(m['hp'],m['powers']) for m in r['actors']]) for r in result['rows']],flush=True)

if __name__=='__main__':
    run()
