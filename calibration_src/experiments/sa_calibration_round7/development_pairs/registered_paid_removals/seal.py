from . import source,verify

def run():
    r=verify.run();p=source.HERE
    files={str(f.relative_to(p)):source.campaign.sha(f) for f in sorted(p.rglob('*'))
           if f.is_file() and '__pycache__' not in f.parts and f!=p/'FILES.json'}
    source.campaign.write(p/'FILES.json',dict(signature=r['signature'],parent=r['parent'],files=files))
    print(len(files),source.campaign.sha(p/'FILES.json'))

if __name__=='__main__':run()
