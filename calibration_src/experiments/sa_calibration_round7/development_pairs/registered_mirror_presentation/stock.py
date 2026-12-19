"""Change only the post-copy global words in a second, identical original Courier purchase."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from ..registered_shop_acquisitions import mirror_stock_control
from .original import original, HERE


def run(path):
    target = HERE / path.name.replace('TRACE_', 'STOCK_')
    if target.is_file():
        return
    with TemporaryDirectory() as temp:
        root = Path(temp)
        source = root / ('MIRROR_' + path.name)
        source.write_bytes(path.read_bytes())
        original.bind(mirror_stock_control.run, HERE=root)(source)
        actual = root / source.name.replace('MIRROR_TRACE', 'MIRROR_STOCK')
        target.write_bytes(actual.read_bytes())


if __name__ == '__main__':
    sources = sorted(HERE.glob('TRACE_*.json.gz'))
    if len(sources) != 16:
        raise ValueError('The 16 registered original observations must exist')
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(run, sources))
