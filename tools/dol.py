import struct
class Dol:
    def __init__(s,path):
        d=s.d=open(path,'rb').read()
        s.secs=[]
        for i in range(18):
            off,addr,sz=[struct.unpack('>I',d[b+4*i:b+4*i+4])[0] for b in (0,0x48,0x90)]
            if sz: s.secs.append((off,addr,sz))
    def a2o(s,a):
        for off,addr,sz in s.secs:
            if addr<=a<addr+sz: return off+a-addr
    def o2a(s,o):
        for off,addr,sz in s.secs:
            if off<=o<off+sz: return addr+o-off
    def u8(s,a): return s.d[s.a2o(a)]
    def s8(s,a): v=s.u8(a); return v-256 if v>127 else v
    def u16(s,a): return struct.unpack('>H',s.d[s.a2o(a):s.a2o(a)+2])[0]
    def u32(s,a): return struct.unpack('>I',s.d[s.a2o(a):s.a2o(a)+4])[0]
    def b(s,a,n): o=s.a2o(a); return s.d[o:o+n]
