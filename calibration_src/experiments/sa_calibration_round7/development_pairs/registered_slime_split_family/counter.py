from ..registered_unified_candidate import edition
from ..following_combat.capture import replay
from ..three_key_endgame.cultist_before import physical
from . import source

if __name__=='__main__':
    i=5577
    job,r=source.registration(source.FOLDER/f'{i:04}.json.gz')
    e,s,f=replay(edition,job,r['actions'][:-1])
    counters=physical().read(e._source._env)
    source.campaign.files.write(source.HERE/'NORMALITY.json',dict(index=i,cards_played=counters[2],
                                attacks=counters[1],discarded=counters[0],step=len(r['actions'])-1))
