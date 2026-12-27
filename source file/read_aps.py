"""Read the Windows APS variant tested with PrefSet61_20241218.aps. Python 3.10+."""
from pathlib import Path
import sys,struct
def entries(s):
 p=s.index(b'package.entry\n@\n')+len(b'package.entry\n@\n')
 while s[p:p+4]==b'\x02\0\0\0':
  a=p+12;e=s.index(0,a);name=s[a:e].decode()
  off,size=struct.unpack_from('<Qq',s,e+1)
  if size>=0:
   if off+size>len(s):raise ValueError(name)
   yield name,s[off:off+size]
  p=e+26
def decode(x):
 tab=[bytes([i]) for i in range(256)]+[b'',b'']
 w=9;pos=24;start=24;out=bytearray();prev=b''
 while pos+w<=8*len(x):
  if len(tab)==(1<<w) and w<16:
   pos=start+((pos-start+8*w-1)//(8*w))*8*w;start=pos;w+=1
  i=pos//8;c=(int.from_bytes(x[i:i+3],'little')>>(pos%8))&((1<<w)-1);pos+=w
  if c==257:return out
  if c==256:
   pos=start+((pos-start+8*w-1)//(8*w))*8*w;start=pos;w=9;tab=tab[:258];prev=b'';continue
  if c>len(tab) or len(out)>64000000:raise ValueError("invalid or oversized stream")
  v=tab[c] if c<len(tab) else prev+prev[:1]
  if prev and len(tab)<65536:tab.append(prev+v[:1])
  prev=v;out.extend(v)
 raise ValueError("missing terminator")

def unpack(v):
 if not v.startswith(b'\x1f\x9d\x90'):return v
 a=decode(v);d=bytearray();p=0
 while p<len(a):
  n,r=struct.unpack_from('>II',a,p)
  if n+r!=0xffffffff or p+10+n>len(a):raise ValueError("bad frame")
  d.extend(a[p+10:p+10+n]);p+=10+n
 return d

if __name__=='__main__':
 src=Path(sys.argv[1]);s=src.read_bytes()
 if not s.startswith(b'\x8fAutodeskPortablePackageFile\n'):raise ValueError("unknown header")
 out=src.with_suffix('.unpacked').resolve()
 out.mkdir(exist_ok=False)
 for name,v in entries(s):
  path=(out/name).resolve()
  if not path.is_relative_to(out) or ':' in name:raise ValueError(name)
  path.parent.mkdir(parents=True,exist_ok=True)
  with path.open('xb') as f:f.write(unpack(v))
  print(name,path.stat().st_size)

