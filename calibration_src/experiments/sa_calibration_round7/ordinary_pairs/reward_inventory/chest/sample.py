from pathlib import Path
from .... import campaign,process_room_decisions as base
from ....wall.verify import step,legal
from ....shop_range.followup import effects
HERE=Path(__file__).resolve().parent
SOURCE=campaign.HERE/'development_pairs/original-random05/process_room_decisions/COMPARISON.json'
JOURNAL=campaign.HERE/'background_native/development/random05/recording/ACTIONS.jsonl'


def position(module,count):
    report=campaign.read(SOURCE);e=module.make_engine();s=module.make_session(e);f=s.reset(report['seed'])
    for row in report['rows'][:count]:f=step(s,f,row['public_action'])
    return e,s,f


if __name__=='__main__':
    e,s,f=position(base,102)
    owner=e._inner.delegate._reward;print(type(owner),vars(owner).keys(),f.page,f.action_gaps,legal(f),effects.reader().streams(e._source._env)[0])
