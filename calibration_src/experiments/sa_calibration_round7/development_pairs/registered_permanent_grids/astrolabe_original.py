"""Restore the observed boss chest inventory; original game owns relic selection and card transformations."""
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip,json,sys
from experiments.sa_calibration_round7.deep_events.wheel_relics.session import words
from ...opening_edges.shrine.session import observer
from ...shop_range.followup.effects import Sequence
from ..event_deck_selection import original as events,live
from ..bowl_doll_followups import source as equipment
from .capture import HERE,campaign,replay,edition

PLANS={'curse-first':[18,2,1],'curse-last':[1,2,18],'green-only':[2,1,3],'toggle':[1,1,2,18,3],'advanced':[18,2,1]}
ADVANCE={'advanced':6}
def restore():
    c=campaign.read(HERE/'CASE_1178.json')
    e,s,f=replay(edition,c['job'],c['actions'][:-1]);raw=e._raw.raw_base
    chest=[equipment.relic_class(equipment.REL[int(row['parameters'][0])]) for row in c['before']['choices'] if row['kind_name']=='RELIC']
    rng=list(words(observer().audit(e._source._env)['all_rng'][6]))
    return dict(seed=str(c['job']['seed']),stats=raw[:26],keys=list(map(int,raw[12:15])),deck=c['before']['deck'],
        held=[[equipment.relic_class(k),n] for k,n in c['before']['relics']],refs=[0,0,0],belt=c['before']['belt'],chest=chest,rng=rng,source=c['before']['packet'])

def run(label):
    c=campaign.read(HERE/'CASE_1178.json')
    matrix=label.startswith('matrix-');label=label.removeprefix('matrix-')
    cfg=campaign.read(HERE/'ASTRO_POSITION.json');java=(events.HERE/'EventPosition.java').read_text()
    stream=Sequence(cfg['rng'])
    for _ in range(ADVANCE.get(label,0)):stream.integer(101)
    cfg=dict(cfg,rng=stream.state())
    moves=PLANS.get(label)
    if label=='parasite':
        moves=[18,2,1]
        assert cfg['deck'][18]==['Doubt',0]
        cfg['deck'][18]=['Parasite',0]
        cfg['stats'][0]=cfg['stats'][1]
    if moves is None:raise ValueError(label)
    a=java.index('        EventRoom room=new EventRoom();')
    java=java[:a]+'''        com.megacrit.cardcrawl.rooms.TreasureRoomBoss room=new com.megacrit.cardcrawl.rooms.TreasureRoomBoss();
        AbstractDungeon.getCurrMapNode().room=room;room.onPlayerEntry();
        com.megacrit.cardcrawl.rewards.chests.BossChest chest=(com.megacrit.cardcrawl.rewards.chests.BossChest)room.chest;
        chest.relics.clear();
        for(JsonElement e:cfg.getAsJsonArray("chest"))
            chest.relics.add((AbstractRelic)Class.forName("com.megacrit.cardcrawl.relics."+e.getAsString()).newInstance());
        chest.isOpen=true;chest.open(false);
        AbstractDungeon.miscRng.random.setState(Long.parseUnsignedLong(rng.get(0).getAsString()),Long.parseUnsignedLong(rng.get(1).getAsString()));
        AbstractDungeon.miscRng.counter=rng.get(2).getAsInt();
    }
}
'''
    def prepare(root,display):
        path=root/'plan';path.write_text(json.dumps(dict(cfg,display=display,choices=moves,exhaustive=matrix)))
        if matrix:(root/'exhaustive').touch()
        return ['-Dspire.r7.eventcards='+str(path)]
    with TemporaryDirectory() as temp:
        file=Path(temp)/'EventPosition.java';file.write_text(java)
        result=live.run(c['job']['seed'],'boss-curse-'+label,[file,HERE/'AstroRng.java',*([HERE/'AstroMatrix.java'] if matrix else [])],HERE/'astrolabe_peer.py',prepare)
    if matrix:
        lines=result.pop('matrix')
        path=HERE/f'ORIGINAL_MATRIX_{label}.tsv.gz'
        path.write_bytes(gzip.compress(('\n'.join(lines)+'\n').encode(),mtime=0))
        result.update(matrix_sha256=campaign.sha(path),combinations=len(lines))
        assert len(lines)==21*20*19
    result.update(advanced_by=ADVANCE.get(label,0),start_rng=cfg['rng'],start_packet=cfg['source'],start_sha256=campaign.sha(HERE/'ASTRO_POSITION.json'),physical_positions=moves,peer_sha256=campaign.sha(HERE/'astrolabe_peer.py'))
    campaign.write(HERE/(('MATRIX_' if matrix else 'ASTRO_')+label+'.json'),result)
    print(label,[(x['screen'],x.get('chose'),len(x['selected'])) for x in result['rows']],result['rows'][-1]['deck'][-3:],flush=True)
if __name__=='__main__':
    if sys.argv[1:]==['position']:campaign.write(HERE/'ASTRO_POSITION.json',restore())
    else:
        for label in sys.argv[1:] or PLANS:run(label)
