import gzip,json
from pathlib import Path
from tempfile import TemporaryDirectory
from ...awakened.retail.compare import paired,prepared,build,step,digest,RETAIL
from ...first import write
from . import candidate,controlled
HERE=Path(__file__).resolve().parent
def run():
    source=HERE/'VANILLA.json.gz';trace=json.loads(gzip.decompress(source.read_bytes()))['rows'];rows=[]
    with TemporaryDirectory() as tmp:
        hookup=build(tmp,HERE/'entry.cpp','_r7_awakened_fairy_entry')
        e,s,f=prepared(controlled,35,hookup.prepare);f=step(s,f,110)
        for j,ref in enumerate(trace):
            raw=ref['snapshot'];g=raw['game_state'];command=ref['command'];v=f.state.vector
            if command=='proceed':
                assert g['screen_type']=='COMPLETE' and 'proceed' in raw['available_commands'];rows.append(dict(acknowledgment=command));continue
            target,codec=paired(g,raw,f,e)
            potion=g['potions'][0];actions={i for i in range(60,110) if f.supported_actions[i]}
            target['active_or_discardable_fairy']=[[potion['id']=='FairyPotion',potion['can_use'],potion['can_discard']],
                [v[17]==22,bool(actions-{105}),105 in actions]]
            diffs={k:(u,v) for k,(u,v) in target.items() if u!=v}
            assert not diffs,(j,diffs)
            if command is None:aid=None
            elif command=='potion discard 0':aid=105
            elif command=='end':aid=170
            else:words=command.split();aid=(int(words[2])+1)*10+int(words[1])-1
            rows.append(dict(index=j,original=command,aid=aid,public=sorted(actions),fields=target,raw_powers=codec))
            if aid is not None:
                assert f.policy_mask==f.supported_actions and f.supported_actions[aid];f=step(s,f,aid)
        assert len(rows)==8 and f.state.vector[3]==51
    write(HERE/'RESULT.json',dict(original=RETAIL,archive=digest(source),live_candidate=candidate.interface_signature().metadata(),controlled_candidate=controlled.interface_signature().metadata(),session=digest(HERE/'session.py'),
        combat_inputs=6,proceed_acknowledgments=1,field_groups=sum(len(x.get('fields',{})) for x in rows),differences=0,positions=rows))
if __name__=='__main__':run()
