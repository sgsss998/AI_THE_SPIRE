"""Gymnasium adapter for a signed 3445/224 parent. Unknown decisions cannot become training transitions."""
from hashlib import sha256
from importlib import import_module,util
from numbers import Integral
import sys
from functools import lru_cache
import gymnasium as gym
import numpy as np
from experiments.episode_outcomes193.rollout import terminal_or_act_change
from . import runtime

@lru_cache(maxsize=1)
def reward_defaults():
    source=runtime.campaign.HERE.parents[1]/'vendor/sts-lightspeed-toolkit/bindings/sts_rl/rewards.py'
    spec=util.spec_from_file_location('_r7_original_gym_rewards',source)
    mod=util.module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod)
    return mod.RewardConfig()

class SilentA20(gym.Env):
    metadata={'render_modes':[]}
    def __init__(self,edition,*,process_master,excluded_seeds=()):
        super().__init__()
        if not isinstance(process_master,str) or not process_master:raise ValueError('A reproducible independent process master is required')
        self.module=import_module(edition);self.signature=self.module.interface_signature()
        with runtime.geometry.for_runtime(self.module):shape=runtime.geometry.describe(self.signature)
        if (shape.width,shape.actions)!=(3445,224):raise ValueError('Unsupported trainer coordinates')
        self.process_master=process_master;self.excluded=frozenset(excluded_seeds)
        self.observation_space=gym.spaces.Box(-np.inf,np.inf,shape=(shape.width,),dtype=np.float32)
        self.action_space=gym.spaces.Discrete(shape.actions)
        self.frame=None;self.session=None;self.episode_seed=None

    def read(self,frame):
        if frame.action_gaps or frame.policy_mask is None:raise ValueError('Episode has an incomplete public action menu')
        errors=self.module.checks.audit_frame(frame)
        if errors:raise ValueError(f'Incorrect public state: {errors}')
        mask=np.asarray(frame.policy_mask,dtype=bool)
        if (mask.shape!=(224,) or bool(mask.any())==bool(frame.done) or
                frame.policy_mask!=self.session.real_action_mask(frame_id=frame.frame_id)):
            raise ValueError('Published and executable masks disagree')
        raw=np.asarray(frame.state.vector,dtype=np.float64);obs=raw.astype(np.float32)
        if obs.shape!=(3445,) or not np.isfinite(obs).all() or not np.array_equal(raw,obs.astype(np.float64)):
            raise ValueError('Wide observation lost precision before policy inference')
        self.frame=frame
        return obs

    def action_masks(self):
        if self.frame is None:raise RuntimeError('Reset the environment first')
        return np.asarray(self.frame.policy_mask,dtype=bool).copy()

    def info(self):
        from ..late_shops.courier.training.process import decode
        current = self.frame.state.vector[3430:3439]
        words, pitch = decode(current)
        source = 'unknown' if words is None else ('recorded_original' if self.words is None else 'synthetic_process')
        info = dict(action_mask=self.action_masks(), game_seed=self.episode_seed, process_source=source,
                    process_initial_words=None if self.words is None else list(self.words), shop_pitch=pitch,
                    process_current=current, pending_cauldron=self.frame.state.vector[3439:3445])
        if self.words is None:
            from ..shop_door.original_shop import original_settlement_actions
            info["original_settlement_actions"] = original_settlement_actions(self.engine, self.frame)
        return info

    def reset(self,*,seed=None,options=None):
        super().reset(seed=seed)
        options={} if options is None else options
        if set(options)-{'process_words','shop_pitch','original_sources','original_frame'}:raise ValueError('Unknown reset options')
        use_original = 'original_sources' in options
        if use_original and (options['original_sources'] is None or {'process_words', 'shop_pitch'} & options.keys()):
            raise ValueError('Original sources must be a collection with no synthetic process overrides')
        if not use_original and 'original_frame' in options:
            raise ValueError('An original frame requires recorded-source mode')
        if seed is None:
            seed=int(self.np_random.bit_generator.random_raw())
            while seed in self.excluded:seed=int(self.np_random.bit_generator.random_raw())
        if type(seed) is not int or not 0<=seed<1<<64 or seed in self.excluded:raise ValueError('Invalid or reserved game seed')
        from ..late_shops.courier.training.process import vector
        if use_original:
            from ..shop_door.original_shop import for_original_frame
            self.words, self.pitch = None, None
            sources, step = for_original_frame(options.get('original_frame'), options['original_sources'])
            self.engine = self.module.make_engine(original_sources=sources, original_engine_steps=step)
        else:
            independent=sha256(f'{self.process_master}|game={seed}'.encode()).digest()
            default=[int.from_bytes(independent[i:i+8],'big') for i in (0,8)]
            self.words=tuple(options.get('process_words',default));self.pitch=options.get('shop_pitch',True)
            self.engine=self.module.make_engine(process_words=self.words,purchase_sound=self.pitch)
        encoded=vector(self.words,self.pitch)
        self.session=self.module.make_session(self.engine);self.episode_seed=seed
        f=self.session.reset(seed)
        if tuple(f.state.vector[3430:3439])!=encoded:raise ValueError('Physical random state differs from the registered input')
        return self.read(f),self.info()

    def step(self,action):
        before=self.frame
        if before is None or before.done:raise RuntimeError('Start a new episode before stepping')
        if not isinstance(action,Integral) or isinstance(action,(bool,np.bool_)) or not self.action_space.contains(action) or not before.policy_mask[int(action)]:
            raise ValueError('Invalid or masked action')
        raw=self.engine._source._current;core=self.engine._source._env
        prior=raw.raw_base[:32];steps=core.steps;count=sum(raw.backend_mask)
        after=self.session.step(int(action),frame_id=before.frame_id,action_version=before.action_version)
        errors=self.module.checks.audit_transition(before,int(action),after)
        if errors:raise ValueError(f'Incorrect transition: {errors}')
        obs=self.read(after);terminated=bool(after.done)
        if terminated!=bool(core.done):raise ValueError('Terminal frame differs from game process')
        info=self.info()
        if terminated or (prior[4]==3 and self.engine._source._current.raw_base[4]==4):
            outcome=terminal_or_act_change(core,prior,steps,count,self.engine._source._backend)
            if terminated:
                if not outcome.terminated or outcome.stage not in ('loss','act3_win','heart_win'):raise ValueError('Unverified natural end')
                info['ending']=outcome.stage;info['process_rng']=self.session.process_record()
        reward=float(reward_defaults().compute(np.asarray([before.state.vector]),obs[None],np.asarray([core.won]),np.asarray([core.lost]))[0])
        return obs,reward,terminated,False,info
