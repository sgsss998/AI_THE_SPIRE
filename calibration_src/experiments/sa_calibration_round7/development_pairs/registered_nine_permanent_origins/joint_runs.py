"""Recheck the same incomplete decision from each signed prefix after installing all five fixes together."""
import sys
from . import source,combined,natural
def run(i):
    c=source.files.read(source.HERE/f'CASE_{i}.json');natural.run(combined,c)
if __name__=='__main__':
    for index in map(int,sys.argv[1:]):run(index)
