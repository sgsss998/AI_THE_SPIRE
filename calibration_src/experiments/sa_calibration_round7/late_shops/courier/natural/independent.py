"""First-act Silent Courier + Bell, Torii and Ceramic Fish after a natural boss swap."""
from ..prediction.predict import predict as predict_courier
from ....shop_range.followup.effects import Sequence

def predict(source):
    held=set(source['relics'])
    if 'The Courier' not in held or not held<={'The Courier','Calling Bell','Torii','CeramicFish'}:
        raise ValueError(f'Purchase hooks not verified for {held}')
    muted_on_unfocus,backgrounded,registered,implementor=source['shop_pitch_sound']
    if implementor!='com.megacrit.cardcrawl.audio.SoundMaster':
        raise ValueError('Unknown purchase sound implementation')
    stream=Sequence((*map(int,source['global_rng']),0))
    if registered and not (muted_on_unfocus and backgrounded):
        stream.next()
    expected=predict_courier(dict(source,relics=['The Courier'],global_rng=[stream.a,stream.b]))
    return dict(**expected,settled_gold=expected['gold']+(9 if 'CeramicFish' in held else 0))
