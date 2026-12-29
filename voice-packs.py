"""Joins Sarah's clips into packs of 60 so a phone can keep them all for use without internet. Usage: voice-packs.py site/voice"""
import sys,os,json,struct,hashlib
D=sys.argv[1];have={f[:-4] for f in os.listdir(D) if f.endswith('.mp3')};o=[]
for f in("voice-texts5.json","voice-texts.json","voice-texts2.json"):
    if os.path.exists(f):
        for x in json.load(open(f)):
            k=hashlib.sha1((x if isinstance(x,str) else x[0]).encode()).hexdigest()[:12]
            if k in have:have.discard(k);o.append(k)
o+=sorted(have);os.makedirs(D+'/pack',exist_ok=True);L=[]
for i in range(0,len(o),60):
    B=[open(f'{D}/{k}.mp3','rb').read() for k in o[i:i+60]];j=json.dumps([[k,len(b)] for k,b in zip(o[i:i+60],B)]).encode();b=struct.pack('<I',len(j))+j+b''.join(B);h=hashlib.sha1(b).hexdigest()[:12];open(f'{D}/pack/{h}.bin','wb').write(b);L.append(f'{h} {len(b)}')
open(D+'/packs.txt','w').write('\n'.join(L));print(len(o),'clips',len(L),'packs')
