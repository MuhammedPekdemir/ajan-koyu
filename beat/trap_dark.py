import numpy as np, wave
SR=44100; BPM=136; beat=60/BPM; bar=4*beat; s16=beat/4
rng=np.random.default_rng(11)
f=lambda m:440*2**((m-69)/12)
def env(n,a,d,s=0):
    t=np.arange(n)/SR; return np.minimum(1,t/max(a,1e-4))*((1-s)*np.exp(-t/d)+s)
def bp(x,fc,q):
    X=np.fft.rfft(x); fr=np.fft.rfftfreq(len(x),1/SR)
    return np.fft.irfft(X/(1+(q*(fr/fc-fc/np.maximum(fr,1)))**2),len(x))
def fade(x,ms=8):
    k=min(len(x),int(ms/1000*SR)); x[-k:]*=np.linspace(1,0,k); return x
# ---------- instruments ----------
def kick(punch=1.0):
    n=int(.35*SR);t=np.arange(n)/SR; fr=48+170*np.exp(-t*45)
    x=np.sin(2*np.pi*np.cumsum(fr)/SR)*env(n,.0005,.15)
    click=np.diff(np.r_[0,rng.standard_normal(n)])*env(n,.0001,.004)*.35*punch
    beater=np.sin(2*np.pi*1800*t)*env(n,.0001,.006)*.25
    return np.tanh(2.6*(x+click+beater))*.9
def clap():
    n=int(.35*SR); nz=rng.standard_normal(n); nz=np.diff(np.r_[0,nz])
    e=np.zeros(n)
    for o in (0,.009,.018,.027): i=int(o*SR); e[i:]+=env(n-i,.0005,.012 if o<.027 else .12)
    body=bp(nz,1300,2.5)*1.6+bp(nz,5000,1.5)*.6
    return np.tanh(2*body*e)*.42
def snare():
    n=int(.3*SR);t=np.arange(n)/SR; nz=rng.standard_normal(n)
    return np.tanh(1.8*(.55*bp(nz,3500,1)*env(n,.0005,.09)+.7*np.sin(2*np.pi*np.cumsum(200+80*np.exp(-t*60))/SR)*env(n,.0005,.06)))*.6
def snap():
    n=int(.12*SR); nz=np.diff(np.r_[0,rng.standard_normal(n)]); nz=np.diff(np.r_[0,nz])
    x=bp(rng.standard_normal(n),2600,4)*env(n,.0003,.018)
    return np.tanh(3*x)*.38
def hat(op=False):
    n=int((.3 if op else .05)*SR); t=np.arange(n)/SR
    x=sum(np.sign(np.sin(2*np.pi*fr*t)) for fr in (3150,4020,5130,6370,7810,8920))
    x=np.diff(np.r_[0,x+rng.standard_normal(n)*2]); x=np.diff(np.r_[0,x]); return x*env(n,.0002,.11 if op else .014)*.03
def crash():
    n=int(2.2*SR); x=np.diff(np.r_[0,rng.standard_normal(n)]); return x*env(n,.001,.7)*.18
def riser(dur):
    n=int(dur*SR); t=np.arange(n)/SR; x=rng.standard_normal(n)
    x=np.diff(np.r_[0,x])*(t/dur)**2*.25
    tone=np.sin(2*np.pi*np.cumsum(200+1800*(t/dur)**2)/SR)*(t/dur)**2*.08
    return x+tone
def b808(notes,length):
    """notes: list of (start_s, midi, dur_s, glide_from_midi or None)"""
    out=np.zeros(int(length*SR))
    for st,m,d,g in notes:
        n=int(d*SR); t=np.arange(n)/SR
        fr=np.full(n,f(m))
        if g is not None:
            k=min(n,int(.07*SR)); fr[:k]=f(g)+(f(m)-f(g))*np.linspace(0,1,k)**.5
        x=np.sin(2*np.pi*np.cumsum(fr)/SR+np.sin(2*np.pi*np.cumsum(fr)/SR)*.3*np.exp(-t*20))
        x=np.tanh(2.2*x)*env(n,.002,max(d*1.5,.5))*.55
        x=fade(x,15); i=int(st*SR); j=min(len(out),i+n); out[i:j]=x[:j-i]  # mono 808 cut
    return out
def bell(m,dur,vol=.1):
    n=int(dur*SR);t=np.arange(n)/SR; fc=f(m)
    mod=np.sin(2*np.pi*fc*3.5*t)*2.5*np.exp(-t*6)
    return np.sin(2*np.pi*fc*t+mod)*env(n,.002,.5)*vol
def keys(ms,dur,vol=.06):
    n=int(dur*SR);t=np.arange(n)/SR
    x=sum(np.sin(2*np.pi*f(m)*t)+.35*np.sin(4*np.pi*f(m)*t)*np.exp(-t*3)+.15*np.sin(6*np.pi*f(m)*t)*np.exp(-t*5) for m in ms)
    return fade(x*env(n,.005,dur*.8)*vol)
def saw(fr,t,harm=12,det=0):
    x=0
    for k in range(1,harm+1):
        if fr*k>SR/2.2: break
        x=x+np.sin(2*np.pi*fr*(1+det)*k*t+k)/k
    return x
def pad(ms,dur,vol=.035,bright=6):
    n=int(dur*SR);t=np.arange(n)/SR
    x=sum(saw(f(m),t,bright,d) for m in ms for d in (-.004,0,.005))
    e=np.minimum(1,t/.6)*np.minimum(1,(dur-t)/.5).clip(0,1)
    return x*e*vol
def lead(m,dur,vol=.07,prev=None):
    n=int(dur*SR);t=np.arange(n)/SR
    fr=np.full(n,f(m))
    if prev: k=min(n,int(.05*SR)); fr[:k]=np.linspace(f(prev),f(m),k)
    vib=1+.006*np.sin(2*np.pi*5.5*t)*np.clip((t-.15)/.2,0,1)
    ph=2*np.pi*np.cumsum(fr*vib)/SR
    x=sum(np.sin(k*ph)/k*(.9**k) for k in range(1,9))+.5*np.sin(ph*1.003)
    return fade(x*env(n,.01,.9,.6)*vol,20)
# ---------- arrangement ----------
SECT=[('intro',8),('verse',16),('hook',8),('verse2',16),('hook2',8),('outro',8)]
total=sum(b for _,b in SECT)*bar+3; N=int(total*SR)
bus={k:np.zeros((2,N)) for k in ('drum','bass','mus','rev')}
def put(k,x,t,g=1.,pan=0.,rev=0.):
    i=int(t*SR); j=min(N,i+len(x)); x=x[:j-i]*g
    l,r=np.cos((pan+1)*np.pi/4),np.sin((pan+1)*np.pi/4)
    bus[k][0,i:j]+=x*l*1.41; bus[k][1,i:j]+=x*r*1.41
    if rev: bus['rev'][0,i:j]+=x*rev; bus['rev'][1,i:j]+=x*rev
CH={'E':[52,56,59],'Am':[58,61,65],'Dm':[51,54,58],'B':[47,51,54],'Gm':[56,59,63],'A':[58,62,65],'Cs':[61,65,68],'Fs':[54,58,61]}
ROOT={'E':40,'Am':34,'Dm':39,'B':35,'Gm':44,'A':46,'Cs':37,'Fs':42}
P_INTRO=['Dm','E','Dm','B']; P_VERSE=['Dm','Dm','E','Gm']; P_HOOK=['B','E','Dm','Am']
hookmel=[[(0,82,3),(3,80,3),(6,78,2),(8,75,4),(12,78,4)],
         [(0,80,3),(3,82,3),(6,83,2),(8,80,6),(14,76,2)],
         [(0,78,3),(3,75,3),(6,78,2),(8,82,8)],
         [(0,77,4),(4,78,4),(8,73,3),(11,75,5)]]
notes808=[]; KICKS=[]
pos=0
for name,nb in SECT:
    for b in range(nb):
        t0=pos+b*bar; S=lambda st:t0+st*s16; last=b==nb-1
        if name=='intro':
            c=P_INTRO[b%4]
            if b%4==0: put('mus',pad([m-12 for m in CH[P_INTRO[0]]]+[m for m in CH[c]],bar,.03,4),t0,rev=.5)
            put('mus',pad(CH[c],bar,.03,3 if b<6 else 7),t0,pan=-.2,rev=.6)
            for st in (0,3,6,10,12):  # bell arp
                put('mus',bell(CH[c][(st//3)%3]+24,.8,.06),S(st),pan=.4*np.sin(st),rev=.5)
            if b>=4: put('drum',snap(),S(4),.9,.3,.3); put('drum',snap(),S(12),.9,.3,.3)
            if b>=6:
                for st in range(0,16,2): put('drum',hat(),S(st),.6,.25)
            if last: put('mus',riser(bar),t0,.8,rev=.3)
            continue
        hook=name.startswith('hook'); v2=name=='verse2'
        prog=P_HOOK if hook else P_VERSE; c=prog[b%4]; r=ROOT[c]
        drop_bar = last and name!='outro'
        # ---- harmony ----
        if name=='outro':
            put('mus',pad(CH[c],bar,.03,3),t0,rev=.6)
            if b<4:
                for st,m,d in hookmel[b%4]: put('mus',lead(m-12,d*s16,.05),S(st),pan=.2,rev=.6)
            if b in (0,): put('drum',crash(),t0,.8)
            if b<4:
                put('drum',kick(),S(0)); notes808.append((S(0),r,bar*.9,None))
            continue
        if hook:
            put('mus',pad(CH[c]+[CH[c][0]+12],bar,.04,8),t0,rev=.5)
            prev=None
            for st,m,d in hookmel[b%4]:
                put('mus',lead(m-12,d*s16,.07,prev and prev-12),S(st),pan=-.1,rev=.35)
                put('mus',lead(m,d*s16,.018),S(st),pan=.5,rev=.5); prev=m
            if name=='hook2':  # counter bells
                for st in range(0,16,3): put('mus',bell(CH[c][st%3]+12,.5,.04),S(st),pan=.6,rev=.4)
        else:
            put('mus',pad(CH[c],bar,.022,3),t0,pan=.1,rev=.5)
            arp=[0,1,2,1,0,2,1,2] if b%8<4 else [2,1,0,1,2,0,1,0]
            for k,st in enumerate((0,2,3,6,8,10,11,14)):
                put('mus',keys([CH[c][arp[k]]+24],s16*1.8,.045),S(st),pan=.35*(1 if k%2 else -1),rev=.4)
            if v2 and b%2==1:  # verse2: lead call-and-response
                ph=[(8,82,2),(10,80,2),(12,78,4)] if b%4==1 else [(8,75,2),(10,78,2),(12,73,4)]
                for st,m,d in ph: put('mus',lead(m-12,d*s16,.045),S(st),pan=-.4,rev=.6)
        if b==0: put('drum',crash(),t0,1.0,.2)
        # ---- drums ----
        if drop_bar:  # stop before section change
            put('drum',kick(),S(0)); notes808.append((S(0),r,beat*1.8,None))
            put('drum',clap(),S(8),1,0,.3)
            put('mus',riser(beat*2),S(8),1,rev=.3)
            continue
        if hook: K=[0,3,7,10,13] if b%2 else [0,6,10]
        elif v2: K=[0,7,10] if b%4!=3 else [0,3,6,10,11]
        else:    K=[0,10] if b%2==0 else [0,7,10]
        for st in K: put('drum',kick(),S(st)); KICKS.append(S(st))
        # 808 follows kick with glides
        for i,st in enumerate(K):
            nxt=K[i+1] if i+1<len(K) else 16
            m=r; g=None
            if hook and st==13: m=r+12; g=r
            if v2 and st==11: m=r+7; g=r
            if not hook and b%4==3 and st==10: m=r+12; g=r+5
            notes808.append((S(st),m,(nxt-st)*s16,g))
        put('drum',clap(),S(8),1,0,.25)
        if hook or v2: put('drum',snare(),S(8),.7)
        if hook and b%2: put('drum',snare(),S(15),.25)  # ghost
        if not hook: put('drum',snap(),S(4),.6,.35,.3); put('drum',snap(),S(12),.6,-.35,.3)
        # hats: rolls & variations
        step=1 if hook else 2
        roll = (b%2==1) if hook else (b%4==3 or (v2 and b%2==1))
        for st in range(0,16,step):
            if roll and st>=12: continue
            vel=1 if st%4==0 else .65
            put('drum',hat(),S(st),vel,.3)
        if roll:
            kind=b%3
            if kind==0: ts=[12+i*.5 for i in range(8)]          # 32nds
            elif kind==1: ts=[12+i*4/6 for i in range(6)]       # triplets
            else: ts=[12+i*.25 for i in range(16)]              # 64th buzz
            for i,s in enumerate(ts): put('drum',hat(),S(s),.4+.6*i/len(ts),.3-.6*i/len(ts))
        if hook and b%2==0: put('drum',hat(True),S(14),.7,-.3)
        if v2 and b%4==2: put('drum',hat(True),S(6),.6,-.3)
    pos+=nb*bar
# dark drone under everything (D# + A# fifth, slowly moving)
tt_=np.arange(N)/SR
dr=(np.sin(2*np.pi*f(51)*tt_+.4*np.sin(2*np.pi*.07*tt_))+.6*np.sin(2*np.pi*f(58)*1.002*tt_)+.3*saw(f(39),tt_,5))*.018
dr*=np.clip(tt_/4,0,1)*np.clip((total-tt_)/4,0,1)
bus['mus'][0]+=dr; bus['mus'][1]+=np.roll(dr,int(.012*SR)); bus['rev'][0]+=dr*.5; bus['rev'][1]+=dr*.5
b=b808(notes808,total); bus['bass'][0]+=b; bus['bass'][1]+=b
# ---------- fx / mix ----------
def fftconv(x,h):
    L=len(x)+len(h); n=1<<int(np.ceil(np.log2(L)))
    return np.fft.irfft(np.fft.rfft(x,n)*np.fft.rfft(h,n),n)[:len(x)]
ir_n=int(2.4*SR); tt=np.arange(ir_n)/SR
for ch in (0,1):
    h=rng.standard_normal(ir_n)*np.exp(-tt/.55); h[:int(.02*SR)]=0
    H=np.fft.rfft(h); fr=np.fft.rfftfreq(ir_n,1/SR); H*=1/(1+(fr/4500)**2); h=np.fft.irfft(H,ir_n)
    bus['rev'][ch]=fftconv(bus['rev'][ch],h/np.sqrt(np.sum(h**2)))*.35
# intro lowpass sweep on music (filtered intro feel)
def lp(x,fc):
    X=np.fft.rfft(x); fr=np.fft.rfftfreq(len(x),1/SR); return np.fft.irfft(X/(1+(fr/fc)**4),len(x))
introN=int(8*bar*SR); seg=int(bar*SR)
for ch in (0,1):
    m=bus['mus'][ch]; src=m[:introN+seg].copy(); outp=np.zeros_like(src)
    cuts=[500,600,750,950,1200,1600,3000,8000]
    for k,fc in enumerate(cuts):
        a=max(0,k*seg-seg//4); e=min(len(src),(k+1)*seg+seg//4)
        y=lp(src[a:e],fc); w=np.ones(e-a)
        r_=seg//2; 
        if k>0: w[:r_]=np.linspace(0,1,r_)
        if k<7: w[-r_:]=np.linspace(1,0,r_)
        outp[a:e]+=y*w
    m[:introN]=outp[:introN]
# sidechain music & reverb from kick-ish: duck on clap/kick? simple: duck pads on beat
# darken music: lowpass 4.5k; sidechain music+rev to kick
for ch in (0,1):
    X=np.fft.rfft(bus['mus'][ch]); fr=np.fft.rfftfreq(N,1/SR); bus['mus'][ch]=np.fft.irfft(X/(1+(fr/4500)**4),N)
sc=np.zeros(N); kn=int(.22*SR); kenv=1-.55*np.exp(-np.arange(kn)/SR/.07)
for t_ in KICKS:
    i=int(t_*SR); j=min(N,i+kn); sc[i:j]=np.maximum(sc[i:j],1-kenv[:j-i])
duck=1-sc
bus['mus']*=duck; bus['rev']*=duck
# parallel drum saturation for punch
bus['drum']=bus['drum']+np.tanh(3*bus['drum'])*.35
import os
os.makedirs('stems',exist_ok=True)
def wr(path,x):
    x=x/np.max(np.abs(x))*.9; d=(x.T*32767).astype(np.int16)
    w=wave.open(path,'wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes(d.tobytes());w.close()
for k in ('drum','bass','mus','rev'): wr(f'stems/{k}.wav',bus[k])
mix=bus['drum']*1.25+bus['bass']*.95+bus['mus']*.9+bus['rev']*.8
mix/=np.max(np.abs(mix)); mix=np.tanh(1.6*mix)/np.tanh(1.6)*.95
d=(mix.T*32767).astype(np.int16)
w=wave.open('/home/user/ajan-koyu/beat/trap_dark_136_Dsharp_minor.wav','wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes(d.tobytes());w.close()
print("ok",total)
