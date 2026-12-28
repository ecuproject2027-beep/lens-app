"""Records Lumi's sentences with VoiceTut-TTS (Apache 2.0), voice Sarah. Run on a free Colab GPU.
DROP and APPKEY are given in the notebook."""
import json, sys
TEXTS=json.load(open("/content/voice-texts.json"))
import hashlib, os, time, subprocess, zipfile, requests, numpy as np, soundfile as sf, difflib, re, torch
from voicetut_tts import VoiceTutTTS
from voicetut_tts.engine import GenerationParams
tts = VoiceTutTTS.from_pretrained("mohammedaly22/VoiceTut-TTS")
print([(s.speaker_name,s.gender) for s in tts.list_speakers()])
os.makedirs('/content/o',exist_ok=True)
SR=tts.sampling_rate
key=lambda t:hashlib.sha1(t.encode()).hexdigest()[:12]
def make(t,steps=20):
    w=tts.synthesize(t,speaker="Sarah",params=GenerationParams(num_step=steps,guidance_scale=2.0,speed=1.0))
    w=np.asarray(w,dtype=np.float32).reshape(-1)
    a=np.abs(w); on=np.where(a>0.012)[0]
    if len(on): w=w[max(0,on[0]-int(.04*SR)):on[-1]+int(.1*SR)]
    r=np.sqrt((w**2).mean())+1e-6
    return np.clip(w*(0.085/r),-0.97,0.97)
t0=time.time()
for i,t in enumerate(["أهلًا! أنا لومي، صوتي الجديد.","عندنا حداشر مدرسة في القاهرة الجديدة، تحبوا نبدأ بمين؟"]):
    w=make(t); sf.write(f'/content/s{i}.wav',w,SR); print(i,round(len(w)/SR,1),'s',round(time.time()-t0,1))
print('READY')

from faster_whisper import WhisperModel
asr=WhisperModel("large-v3-turbo",device="cuda",compute_type="float16")
N=lambda s:re.sub(r'[^\u0621-\u064a ]','',re.sub('[ى]','ي',re.sub('[ة]','ه',re.sub('[أإآ]','ا',s)))).strip()
def close(t,f):
    seg,_=asr.transcribe(f,language='ar',beam_size=1); h=' '.join(x.text for x in seg)
    return difflib.SequenceMatcher(None,N(t).replace(' ',''),N(h).replace(' ','')).ratio(),h
rep={}; t0=time.time(); sec=0
for n,t in enumerate(TEXTS):
    k=key(t); out=f'/content/o/{k}.mp3'
    if os.path.exists(out): continue
    best=None
    for tr in range(3):
        try:
            w=make(t,20 if tr==0 else 32); sf.write('/content/t.wav',w,SR); r,h=close(t,'/content/t.wav'); cps=len(t)/(len(w)/SR)
            sc=r-(0.3 if cps>26 or cps<5 else 0)
            if best is None or sc>best[0]: best=(sc,w,h,cps)
            if sc>0.72: break
        except Exception as e: print('ERR',k,str(e)[:100])
    if best is None: continue
    sf.write('/content/t.wav',best[1],SR); subprocess.run(['ffmpeg','-v','error','-y','-i','/content/t.wav','-ac','1','-ar','24000','-b:a','40k',out],check=True)
    sec+=len(best[1])/SR; rep[k]=[round(best[0],2),round(len(best[1])/SR,2),t,best[2]]
    if n%25==0: print(n,'/',len(TEXTS),round(time.time()-t0),'s, audio',round(sec),flush=True)
print('RECORDED',len(rep),'low',sum(1 for v in rep.values() if v[0]<.6))

json.dump(rep,open('/content/rep.json','w'),ensure_ascii=False)
with zipfile.ZipFile('/content/v1.zip','w',zipfile.ZIP_STORED) as z:
    for f in sorted(os.listdir('/content/o')): z.write('/content/o/'+f,f)
    z.write('/content/rep.json','rep.json')
print(os.path.getsize('/content/v1.zip')/1e6,'MB')
r=requests.post(DROP,headers={'apikey':APPKEY,'content-type':'application/zip'},data=open('/content/v1.zip','rb')); print('SENT',r.status_code,r.text[:200])
