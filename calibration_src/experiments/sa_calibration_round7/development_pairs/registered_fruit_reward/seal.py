from . import source, verify


def run():
    summary = verify.run()
    p = source.HERE
    entries = {str(f.relative_to(p)): source.io.sha(f) for f in sorted(p.rglob('*'))
               if f.is_file() and '__pycache__' not in f.parts and f != p / 'FILES.json'}
    source.io.write(p / 'FILES.json', dict(signature=summary['signature'], parent=summary['parent'], files=entries))
    print(len(entries), source.io.sha(p / 'FILES.json'))


if __name__ == '__main__':
    run()
