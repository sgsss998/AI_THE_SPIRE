"""Persist a separate synthetic process RNG or admit only original pre-purchase observations."""
from hashlib import sha256
from pathlib import Path
from functools import lru_cache
from tempfile import TemporaryDirectory
from copy import deepcopy
from ....death_family.thief_rewards.observation.build import build
from ....shop_orrery.kernel import reader as card_reader
from ..supplies import session as supply
from ..colored.survey import GAME_DATA
HERE=Path(__file__).parent
DEFAULT_MASTER='a20-courier-training-process-v1'
UNKNOWN=(0,)*8+(-1,)

@lru_cache(maxsize=1)
def reader():
    with TemporaryDirectory() as tmp:return build(tmp,HERE/'process.cpp','_r7_process_observation')

def vector(words,pitch):
    if words is None:return UNKNOWN
    if not any(words) or len(words)!=2 or any(type(n) is not int or not 0<=n<1<<64 for n in words):raise ValueError('Invalid RandomXS128 state')
    if type(pitch) is not bool:raise ValueError('Missing known purchase sound condition')
    return tuple((w>>shift)&0xffff for w in words for shift in (0,16,32,48))+(int(pitch),)

def decode(s):
    if len(s)!=9 or any(float(n)!=int(n) for n in s):raise ValueError('Malformed process observation')
    if tuple(s)==UNKNOWN:return None,None
    if s[-1] not in (0,1) or not any(s[:8]) or any(not 0<=n<=65535 for n in s[:8]):raise ValueError('Cannot decode process observation')
    return tuple(sum(int(s[i+j])<<(16*j) for j in range(4)) for i in (0,4)),bool(s[-1])

def pitch(source):
    mute,background,registered,impl=source['shop_pitch_sound']
    if impl!='com.megacrit.cardcrawl.audio.SoundMaster' or any(type(x) is not bool for x in (mute,background,registered)):raise ValueError('Unbound shop audio source')
    return registered and not (mute and background)

def pre_key(source):
    return (int(source['seed']),int(source['floor']),int(source['act']),int(source['gold']),int(source['bias']),tuple(map(int,source['game_card_rng'])),tuple(map(int,source['merchant_rng'])))

class Process:
    def __init__(self,master=DEFAULT_MASTER,*,initial_words=None,native_sources=None,sound=True):
        self.master=master;self.override=tuple(initial_words) if initial_words is not None else None
        if type(sound) is not bool:raise ValueError('Specify enabled or silent purchases')
        self.sound=sound;self.native={} if native_sources is not None else None;self.original_context={}
        if native_sources is not None:
            for captured in native_sources:
                source=deepcopy(captured)
                if source['room']!='com.megacrit.cardcrawl.rooms.ShopRoom' or source['ascension']!=20 or source['global_class']!='com.badlogic.gdx.math.RandomXS128':
                    raise ValueError('Unsupported original process')
                if set(source['pool'])!=set(GAME_DATA['pool']) or any(sorted(source['pool'][k])!=sorted(v) for k,v in GAME_DATA['pool'].items()):
                    raise ValueError('Unexpected original card pool')
                key=pre_key(source);value=tuple(map(int,source['global_rng'])),pitch(source)
                vector(*value)
                if key in self.native and self.native[key]!=value:raise ValueError('Ambiguous original purchase; load one process at a time')
                self.native[key]=value;self.original_context[key]=(tuple(source['relics']),tuple(source['bought']))
        self.mode='recorded_original' if self.native is not None else 'synthetic_process'
        self.seed=None;self.record=None;self.aligned=None
    def reset(self,env,*,fixture=False):
        self.aligned=None;self.seed=int(reader().info(env)[0])
        words=None
        if self.native is None and not fixture:
            b=sha256((str(self.master)+'|sample='+str(self.seed)).encode()).digest()
            words=self.override or (int.from_bytes(b[:8],'big'),int.from_bytes(b[8:16],'big'))
            vector(words,self.sound);reader().initial(env,*words)
        self.record={'game_seed':self.seed,'source':self.mode,'process_initial_words':list(words) if words else None,'audible_purchase':self.sound if words else None,
          'seed_only_exact_original':False,'purchases':[],'fixture_unknown':bool(fixture)}
    def state(self,env):
        if self.record is None or self.record['fixture_unknown']:return None,None
        if self.native is not None:return self.aligned if self.aligned else (None,None)
        _,a,b=reader().info(env);return (a,b),self.sound
    def match(self,env,v,backend):
        if self.record is None or self.native is None:return
        if v[6]!=8:self.aligned=None;return
        raw=supply.reader().snapshot(env);m=raw['merchant']
        key=(self.seed,int(v[3]),int(v[4]),int(v[2]),int(card_reader().random_state(env)[3]),tuple(card_reader().random_state(env)[:3]),(m[1],m[2],m[0]))
        self.aligned=None
        if key not in self.native:return
        refs,bought=self.original_context[key];normalize=lambda text:''.join(c.lower() for c in text if c.isalnum())
        held=[normalize(backend.RELIC_NAMES[int(i)-1]) for i,_ in supply.store.stock.relics(v)]
        if held!=[normalize(name) for name in refs]:return
        offered=[r for r in supply.store.stock.stock(v)[:5] if r[0]==1 and backend.CARD_IDS[int(r[1])-1]==bought[0] and r[3]==bought[3]]
        if len(offered)!=1:return
        self.aligned=self.native[key]
