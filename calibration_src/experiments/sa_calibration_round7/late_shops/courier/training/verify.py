"""Replay a real seller by the public policy interface and compare reproducible training streams."""
from pathlib import Path
import json
from dataclasses import replace
from struct import pack,unpack
from experiments.sa_calibration_round6.reference import read,write
from ....wall.verify import step,legal
from ...remaining_goods import current
from ..supplies import session as supplies
from ..natural.independent import predict
from .candidate import wrap
from .process import vector,decode
HERE=Path(__file__).parent
old=read(HERE.parent/'natural/NATURAL.json')
route=[r['public'] for r in old['physical_controls'][:-1] if not r['ui_ack']]
source=old['prospective']['before']
edition=wrap(current)

def probe(*,sources=None,words=None,sound=True,expected=None,aid=111):
    e=edition.make_engine(original_sources=sources,process_words=words,purchase_sound=sound);s=edition.make_session(e);f=s.reset(int(source['seed']))
    start=f.state.vector[-9:];seen=[]
    for a in route:
        f=step(s,f,a)
    assert f.page=='SHOP_SCREEN' and aid in legal(f),(f.page,legal(f),f.action_gaps)
    exposed=f.state.vector[-9:];core=tuple(f.state.vector[:-9]);assert vector(*decode(exposed))==exposed
    f=step(s,f,aid)
    p=s.process_record();receipt=p['purchases'][-1]
    if expected:
        assert (receipt['replacement'],receipt['new_price'],receipt['settled_gold'])==(expected['item'],expected['price'],expected['settled_gold'])
    assert receipt['settled_gold']==f.state.vector[2]
    return dict(initial=start,at_shelf=exposed,post=f.state.vector[-9:],episode=p,receipt=receipt),core

def main():
    paired,core=probe(sources=[source],expected=predict(source))
    assert decode(paired['initial'])==(None,None) and decode(paired['post'])==(None,None)
    words=tuple(map(int,source['global_rng']))
    audible,first=probe(words=words,sound=True);identical,again=probe(words=words,sound=True);silent,same=probe(words=words,sound=False)
    alternate,other=probe(words=(words[1],words[0]),sound=True)
    assert audible==identical and first==core==same==again==other
    assert audible['at_shelf']!=silent['at_shelf'] and audible['at_shelf']!=alternate['at_shelf']
    for r in (paired,audible,silent,alternate):
        suffix=r['at_shelf'];assert suffix==unpack('<9f',pack('<9f',*suffix)) and decode(suffix)==decode(unpack('<9f',pack('<9f',*suffix)))
    write(HERE/'PUBLIC.json',dict(shape={'state':len(core)+9,'actions':len(edition.make_session().reset(12).supported_actions)},
        natural=paired,audible=audible,muted=silent,changed_process=alternate,repeated_same_words_identical=audible==identical,
        equal_original_prefix_for_four_process_models=True,unknown_observation=vector(None,None)))
if __name__=='__main__':main()
