"""Follow exactly which Strike instance is still flying and measure its real energy expenditure."""
import argparse,json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import source,original,causal_original

def witness():
    src=original.witness()
    before='    static JsonObject powers('
    probe='''    static JsonArray flights(AbstractRoom room)throws Exception{
        java.lang.reflect.Field f=com.megacrit.cardcrawl.cards.SoulGroup.class.getDeclaredField("souls");f.setAccessible(true);
        JsonArray out=new JsonArray();
        for(Object s:(java.util.List<?>)f.get(room.souls)){
            Class<?> t=s.getClass();
            java.lang.reflect.Field cf=t.getDeclaredField("card"),ready=t.getDeclaredField("isReadyForReuse"),done=t.getDeclaredField("isDone"),g=t.getDeclaredField("group");
            cf.setAccessible(true);ready.setAccessible(true);done.setAccessible(true);g.setAccessible(true);
            AbstractCard c=(AbstractCard)cf.get(s);CardGroup dest=(CardGroup)g.get(s);
            if(c==null || ready.getBoolean(s) || done.getBoolean(s))continue;
            JsonObject x=new JsonObject();x.addProperty("id",c.cardID);x.addProperty("uuid",c.uuid.toString());x.addProperty("cost",c.costForTurn);
            x.addProperty("destination",dest==null?"":dest.type.name());out.add(x);
        }
        return out;
    }
'''
    return src.replace(before,probe+before).replace('out.add("ai",words','out.add("flights",flights(r));out.add("ai",words')
def run(task):
    pos,extra=task;h=source.HERE;i=1301
    trace=h.parent/'registered_hand_bottle_rules/bark/BarkTrace.java'
    def call(seed,label,classes,peer,prepare):
        def setup(root,display):
            args=prepare(root,display);cfg=json.loads((root/'plan').read_bytes())
            if extra:
                cfg['energy']+=1
                cfg['commands'][-1:]=['play 3 0','stop'];cfg['screens'][-1:]=['NONE','NONE']
            (root/'plan').write_text(json.dumps(cfg));return args
        with TemporaryDirectory() as temp:
            p=Path(temp)/'peer.py';s=peer.read_text()
            s=s.replace('dict(status=status,rows=rows,last=frame)','dict(status=status,rows=rows,last=frame,trace=[json.loads(x) for x in (root/"bark_trace").read_text().splitlines()] if (root/"bark_trace").exists() else [])')
            p.write_text(s)
            return original.live.run(seed,'soul-'+str(extra)+'-'+label,[*classes,trace],p,setup)
    def save(_,doc):
        key=doc['rows'][0]['witness']['hand'][1][0];picked=doc['rows'][2]['menu']['cards'][pos]['uuid']
        returned=doc['rows'][3]['witness']['hand'][-1];assert picked==returned[0]
        effects=[x for x in doc['trace'] if x['uuid']==picked]
        paid=None
        if extra:
            pre,end=doc['rows'][3:5]
            assert pre['actors'][0]['current_hp']-end['actors'][0]['current_hp']==6
            assert not any(c[0]==picked for c in end['witness']['hand'])
            assert end['witness']['discard'][-1][0]==picked
            paid=pre['player']['energy']-end['player']['energy']
        doc.update(energy_at_open=doc['rows'][0]['player']['energy'],chosen=pos,extra_energy=extra,
                   previous_attack_uuid=key,returned_same_attack=key==picked,cost=returned[3],actual_energy_spent=paid,chosen_trace=effects)
        source.files.write(h/f'SOUL_{i}_{pos}_{extra}.json',doc)
    src=SimpleNamespace(HERE=h,files=SimpleNamespace(read=source.files.read,sha=source.files.sha,write=save))
    inst=bind(original.run,witness=witness)
    proxy=SimpleNamespace(run=inst,room=original.room,cards=original.cards,live=SimpleNamespace(run=call))
    return bind(causal_original.run,source=src,original=proxy)((i,pos))

if __name__=='__main__':
    import sys
    with ProcessPoolExecutor(2) as pool:
        for z in pool.map(run,[tuple(map(int,x.split(':'))) for x in sys.argv[1:]]):print(z,flush=True)
