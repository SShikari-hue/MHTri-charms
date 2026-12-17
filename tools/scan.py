"""Most referenced absolute addresses of each main.dol given (the main global structures line up across
versions): python scan.py <main.dol>..."""
import sys, collections
from xref import *
def targets(d):
    words=text_words(d)
    c=collections.Counter(); ex={}
    for i,(a,w) in enumerate(words):
        if w>>26==15 and (w>>16)&31==0:
            rd,hi=(w>>21)&31,w&0xFFFF
            for j in range(i+1,min(i+16,len(words))):
                a2,w2=words[j]
                if (w2>>16)&31==rd and (w2>>26) in (14,32,34,36,40,44,48,50,52,54,42):
                    lo=w2&0xFFFF; v=((hi<<16)+(lo-0x10000 if lo&0x8000 else lo))&0xFFFFFFFF
                    c[v]+=1; ex.setdefault(v,a2); break
    return c,ex
if __name__=='__main__':
    for p in sys.argv[1:]:
        d=Dol(p); c,ex=targets(d)
        print(p.split('/')[-4] if 'regions' in p else 'eu', [hex(x) for x in d.secs[-3]], [(hex(v),n,hex(ex[v])) for v,n in c.most_common(4)])
