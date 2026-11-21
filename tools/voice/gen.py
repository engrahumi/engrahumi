import json,re,wave,subprocess,os,sys
from piper import PiperVoice, SynthesisConfig
model, outdir, vocfile = sys.argv[1], sys.argv[2], sys.argv[3]
L=json.load(open('phrases.json')); V=open(vocfile,encoding='utf-8').read().strip().split('\n')
assert len(L)==len(V)
v=PiperVoice.load(model); v.use_tashkeel=False
cfg=SynthesisConfig(length_scale=1.1, noise_scale=0.5, noise_w_scale=0.7)
os.makedirs(outdir,exist_ok=True)
only = set(map(int,sys.argv[4].split(','))) if len(sys.argv)>4 else None
for i,txt in enumerate(V):
    if only is not None and i not in only: continue
    w=f'{outdir}/{i}.wav'
    with wave.open(w,'wb') as f: v.synthesize_wav(txt,f,syn_config=cfg)
    subprocess.run(['ffmpeg','-loglevel','error','-y','-i',w,'-af',
      'highpass=f=70,equalizer=f=3000:t=q:w=1.2:g=2.5,apad=pad_dur=0.15,loudnorm=I=-16:TP=-1.5',
      '-ac','1','-ar','22050','-b:a','48k',f'{outdir}/{i}.mp3'],check=True)
print('done',outdir)
