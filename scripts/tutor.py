#!/usr/bin/env python3
"""App tutorial video builder: HTML screens + translated strings + optional voice -> 1080x1920 video with subtitles.

  python3 tutor.py check  PROJECT            find missing translations, cut-off text and possible private data
  python3 tutor.py stills PROJECT LANG       contact sheet: one picture per scene
  python3 tutor.py video  PROJECT LANG       out/<name>-<LANG>.mp4 and .srt
"""
import sys,os,json,re,html,subprocess,wave,glob,tempfile,atexit,shutil
import numpy as np,cv2
from playwright.sync_api import sync_playwright
TMP=tempfile.mkdtemp(prefix='tutor-').replace(os.sep,'/');atexit.register(shutil.rmtree,TMP,ignore_errors=True)   # works on Windows, Mac and Linux
if hasattr(sys.stdout,'reconfigure'):sys.stdout.reconfigure(encoding='utf-8',errors='replace')
W,H,FPS,SR=1080,1920,30,48000
PX,PY,PW,PH=198,150,684,1520          # phone screen on the canvas
VW,VH=440,978;S=PW/VW                 # HTML screen size in css px
hexc=lambda h:tuple(int(h.lstrip('#')[i:i+2],16) for i in(4,2,0))   # -> BGR
cl=lambda v,a=0.,b=1.:max(a,min(b,v))
eo=lambda t:1-(1-cl(t))**3
def eio(t):t=cl(t);return t*t*t*(t*(6*t-15)+10)
def load(p):return json.load(open(p,encoding='utf-8'))
def langs(P):return sorted(os.path.basename(f)[:-5] for f in glob.glob(f'{P}/strings/*.json'))
def fill(src,ui,miss):
    def r(m):
        k=m[1].strip()
        if k not in ui:miss.add(k);return f'[[{k}]]'
        return html.escape(ui[k]).replace('\n','<br>')
    return re.sub(r'\{\{(.*?)\}\}',r,src)

class Project:
    def __init__(s,P,lang):
        s.P,s.lang=P,lang;s.cfg=load(f'{P}/tutorial.json');s.t=load(f'{P}/strings/{lang}.json');s.b=s.cfg['brand'];s.dir=s.t.get('dir','ltr')
        s.font=s.t.get('font',s.b.get('font','Inter, Noto Sans, sans-serif'));s.miss=set();s.sc=s.cfg['scenes']
    def page(s,name):
        css=open(f'{s.P}/screens/style.css',encoding='utf-8').read() if os.path.exists(f'{s.P}/screens/style.css') else ''
        return f'<!doctype html><html lang="{s.lang}" dir="{s.dir}"><meta charset=utf-8><style>html,body{{margin:0;width:{VW}px;height:{VH}px;overflow:hidden;font-family:{s.font}}}{css}</style><body>'+fill(open(f'{s.P}/screens/{name}.html',encoding='utf-8').read(),s.t['ui'],s.miss)+'</body></html>'

# ---------- browser work ----------
def png(g,**k):return cv2.imdecode(np.frombuffer(g.screenshot(**k),np.uint8),cv2.IMREAD_UNCHANGED)
def ready(g,h):g.set_content(h);g.evaluate('document.fonts.ready');g.wait_for_timeout(60)
RECT="q=>{const e=document.querySelector(q);if(!e)return null;const r=e.getBoundingClientRect();return [r.x,r.y,r.width,r.height,parseFloat(getComputedStyle(e).borderTopLeftRadius)||8]}"
CUT="()=>[...document.querySelectorAll('body *')].filter(e=>!e.matches('[data-scroll],[data-scroll] *')&&[...e.childNodes].some(n=>n.nodeType==3&&n.data.trim())&&(e.scrollWidth>e.clientWidth+1&&e.clientWidth>0||(()=>{const r=e.getBoundingClientRect();return r.right>%d+1||r.left<-1||r.bottom>%d+1})())).map(e=>e.textContent.trim().slice(0,50))"%(VW,VH)
def rect(g,q,where):
    r=g.evaluate(RECT,q)
    if r is None:sys.exit(f'{where}: nothing on the screen matches "{q}"')
    return r
def shoot(p,br):
    """one entry per scene: list of (share of the animation, frame) and rects"""
    g=br.new_page(viewport={'width':VW,'height':VH},device_scale_factor=S);out=[]
    f=lambda:cv2.resize(png(g)[...,:3],(PW,PH),interpolation=cv2.INTER_AREA)
    for i,c in enumerate(p.sc):
        ready(g,p.page(c['screen']));w=f'scene {i+1} ({c["screen"]})';ims=[f()]
        for ty in c.get('type',[]):
            txt=p.t['ui'].get(ty['text'],ty['text']);rect(g,ty['into'],w)
            for n in range(1,len(txt)+1):
                g.evaluate("([q,t])=>{document.querySelector(q).textContent=t}",[ty['into'],txt[:n]]);ims.append(f())
        if c.get('scroll'):
            rect(g,c['scroll'],w)
            for n in range(1,37):
                g.evaluate("([q,k])=>{const e=document.querySelector(q);e.scrollTop=(e.scrollHeight-e.clientHeight)*k}",[c['scroll'],eio(n/36)]);ims.append(f())
        hl=c.get('highlight');hl=[] if not hl else [{'on':hl}] if isinstance(hl,str) else hl
        out.append(dict(ims=ims,hl=[(h.get('at'),rect(g,h['on'],w)) for h in hl],tap=rect(g,c['tap'],w) if c.get('tap') else None))
    g.close();return out
SEG="""([t,l])=>{const w=[];for(const s of new Intl.Segmenter(l,{granularity:'word'}).segment(t)){if(s.isWordLike||!w.length)w.push(s.segment);else w[w.length-1]+=s.segment}return w}"""
def words(g,t,lang):
    """space-separated languages split on spaces; Chinese, Japanese, Thai and similar split by dictionary"""
    a=t.split();return ([x+' ' for x in a[:-1]]+a[-1:]) if not re.search('[\u0e00-\u0eff\u1000-\u109f\u1780-\u17ff\u3040-\u30ff\u3400-\u9fff]',t) else [x for x in g.evaluate(SEG,[t,lang]) if x]
def textlayer(g,p,ws,size,maxw=920,weight=600):
    sp=''.join(f'<span>{html.escape(w)}</span>' for w in ws)
    ready(g,f'<html lang="{p.lang}" dir="{p.dir}"><style>body{{margin:0;width:{W}px;text-align:center;font:{weight} {size}px/1.35 {p.font};color:#fff}}#b{{display:inline-block;max-width:{maxw}px;padding:14px 10px;text-wrap:balance;word-break:auto-phrase;unicode-bidi:plaintext}}</style><div id=b>{sp}</div>')
    h=int(g.evaluate("Math.ceil(document.getElementById('b').getBoundingClientRect().height)"));R=g.evaluate("[...document.querySelectorAll('span')].map(e=>[...e.getClientRects()].map(r=>[r.left,r.top,r.right,r.bottom]))")
    return png(g,omit_background=True,clip=dict(x=0,y=0,width=W,height=h))[...,3].astype(np.float32)/255,R
def htmllayer(g,p,h,ht):
    ready(g,f'<html lang="{p.lang}" dir="{p.dir}"><style>body{{margin:0;width:{W}px;font-family:{p.font};text-align:center}}</style>{h}');a=png(g,omit_background=True,clip=dict(x=0,y=0,width=W,height=ht)).astype(np.float32);return a[...,:3],a[...,3]/255

# ---------- voice ----------
def split_voice(p,L):
    """Cut one recording into the script lines: picks real pauses closest to where each line should end."""
    one=sorted(x for x in glob.glob(f'{p.P}/voice/{p.lang}/*') if x.endswith(('.wav','.mp3','.m4a','.ogg')))
    if one:                                     # one file per line, in order: 01.mp3, 02.mp3 ...
        if len(one)!=len(L):sys.exit(f'voice/{p.lang}/ has {len(one)} files but the script has {len(L)} lines')
        return [np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',x,'-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).copy() for x in one]
    f=next((x for e in('wav','mp3','m4a','ogg') for x in glob.glob(f'{p.P}/voice/{p.lang}.{e}')),None)
    if not f:return None
    raw=subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout;v=np.frombuffer(raw,np.float32).copy();h=SR//100
    db=20*np.log10(np.sqrt(np.convolve(v**2,np.ones(2*h)/(2*h),'same')[::h])+1e-6);th=min(-30,max(np.percentile(db,5)+8,db.max()-42));q=db<th;runs=[];a=None
    for i,x in enumerate(list(q)+[False]):
        if x and a is None:a=i
        if not x and a is not None:
            runs.append((a,i));a=None
    s0=runs[0][1] if runs and runs[0][0]==0 else 0;e0=runs[-1][0] if runs and runs[-1][1]>=len(db) else len(db);runs=[r for r in runs if r[0]>s0 and r[1]<e0 and r[1]-r[0]>=8]
    voiced=np.cumsum(~q);tot=voiced[min(e0,len(db)-1)]-voiced[s0];n=[len(re.sub(r'\W','',x)) for x in L];ex=np.cumsum(n)[:-1]/sum(n)
    if len(runs)<len(L)-1:sys.exit(f'{f}: found {len(runs)} pauses but the script has {len(L)} lines. Record with a pause after every line.')
    # dynamic programming: every line should be spoken at a similar speed, and longer pauses are better cuts
    m=len(runs);N=len(L);pos=[0]+[int(voiced[r[0]]-voiced[s0]) for r in runs]+[int(tot)];rate=tot/sum(n);gain=lambda j:min(runs[j-1][1]-runs[j-1][0],60)/60*1.5
    fit=lambda k,i,j:2.5*np.log(max(pos[j]-pos[i],1)/(n[k]*rate))**2*min(1.5,(n[k]/25)**.5)
    D=np.full((N,m+2),1e9);B=np.zeros((N,m+2),int)
    for k in range(N):
        for j in range(k+1,m+2) if k<N-1 else [m+1]:
            if k<N-1 and j==m+1:continue
            for i in [0] if k==0 else range(k,j):
                q_=(0 if k==0 else D[k-1][i])+fit(k,i,j)-(gain(j) if j<=m else 0)
                if q_<D[k][j]:D[k][j]=q_;B[k][j]=i
    cut=[];j=m+1
    for k in range(N-1,0,-1):j=B[k][j];cut.append(runs[j-1])
    cut=cut[::-1];A=[s0]+[c[1] for c in cut];Z=[c[0] for c in cut]+[e0];cps=[c/((z-a)/100) for c,a,z in zip(n,A,Z)];med=float(np.median(cps));clips=[]
    for k,(a,z) in enumerate(zip(A,Z)):
        x=v[max(0,a*h-int(.07*SR)):z*h+int(.09*SR)].copy();fd=int(.012*SR);x[:fd]*=np.linspace(0,1,fd);x[-fd:]*=np.linspace(1,0,fd);clips.append(x)
        print(f'  line {k+1}: {len(x)/SR:.2f} s, {cps[k]:.1f} letters/s'+('   <-- CHECK this cut by ear' if not .6<cps[k]/med<1.6 else ''))
    return clips

# ---------- building ----------
class Build:
    def __init__(s,p,stills=False):
        s.p=p;c=p.cfg;b=p.b;s.ac=np.array(hexc(b['accent']),np.float32);s.N=len(p.sc)
        say=[p.t['lines'][x['line']] for x in p.sc];plain=[x.replace('|',' ') for x in say];s.clips=split_voice(p,plain)
        if not s.clips:print(f'  no voice/{p.lang}.* file: using estimated timing, no speech')
        with sync_playwright() as pw:
            br=pw.chromium.launch();g=br.new_page(viewport={'width':W,'height':900});s.shots=shoot(p,br);s.sub=[];s.D=[]
            for i,x in enumerate(p.sc):
                ch=[words(g,re.sub(r'\s+',' ',q).strip(),p.lang) for q in say[i].split('|')];cjk=bool(re.search('[\u0e00-\u0eff\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]',plain[i]))
                dur=len(s.clips[i])/SR if s.clips else max(1.2,len(plain[i])/(6.5 if cjk else 14.5))
                wt=[[len(w.strip())+1+(4 if w.strip()[-1:] in '.!?:。!?؟।' else 2.5 if w.strip()[-1:] in ',،、' else 0) for w in q] for q in ch];tot=sum(map(sum,wt));t=.4;L=[]
                for q,z in zip(ch,wt):
                    ts=[]
                    for k in z:ts.append(t);t+=k/tot*dur
                    m,R=textlayer(g,p,q,c.get('subtitle_size',46));L.append([ts[0]-.1,t+.3,m,R,ts])
                for a_,b_ in zip(L,L[1:]):a_[1]=b_[0]
                n=len(s.shots[i]['ims']);an=0 if n<2 else 1.4 if x.get('scroll') else min(3.2,.085*n);s.sub.append(L);s.D.append(round(max(.4+dur+.65,x.get('min',2.6),(1.0+an+1.5) if an else 0)*FPS)/FPS);s.shots[i]['an']=an;s.shots[i]['speech']=dur;s.shots[i]['txt']=[''.join(q).strip() for q in ch]
            st=[];s.chip={}
            for i,x in enumerate(p.sc):
                if x['step'] not in st:st.append(x['step'])
            for i,k in enumerate(st):
                num='✓' if k==st[-1] and c.get('last_step_check',True) else str(i+1)
                s.chip[k]=htmllayer(g,p,f'<div style="display:inline-flex;align-items:center;gap:14px;margin-top:6px;height:70px;padding:0 32px 0 10px;{"padding:0 10px 0 32px;" if p.dir=="rtl" else ""}border-radius:36px;background:#ffffff20;border:1px solid #ffffff3c;font-weight:600;font-size:32px;color:#fff"><span style="width:50px;height:50px;border-radius:50%;background:{b["accent"]};color:{b.get("on_accent","#191b1f")};font:700 28px/50px {p.font}">{num}</span>{html.escape(p.t["steps"][k])}</div>',84)
            logo=b.get('logo');lg=f'<div style="font-weight:700;font-size:92px;color:{b.get("text","#fff")}">{html.escape(b["name"])}</div>'
            if logo:
                import base64;lg=f'<img style="max-width:640px;max-height:260px" src="data:image/{"svg+xml" if logo.endswith("svg") else "png"};base64,{base64.b64encode(open(f"{p.P}/{logo}","rb").read()).decode()}">'
            card=lambda k,q:htmllayer(g,p,f'<div style="height:{560}px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:30px">{lg}<div style="width:120px;height:8px;border-radius:4px;background:{b["accent"]}"></div><div style="font-weight:600;font-size:54px;line-height:1.25;max-width:900px;text-wrap:balance;color:{b.get("text","#fff")}">{html.escape(p.t["titles"][k])}</div></div>',560)
            s.card=[card('intro',0),card('outro',1)];br.close()
        s.T=np.cumsum([0]+s.D);s.TOT=float(s.T[-1]);s.bg=s.back();s.body()
    def back(s):
        c=hexc(s.p.b.get('background','#191b1f'));yy,xx=np.mgrid[0:H//8,0:W//8].astype(np.float32);o=np.zeros((H//8,W//8,3),np.float32)+np.array(c,np.float32)
        for x,y,r,k in((20,60,70,.20),(125,130,75,.13),(60,235,60,.10)):o+=np.exp(-((xx-x)**2+(yy-y)**2)/(r*r)*2.2)[...,None]*(s.ac-np.array(c,np.float32))*k
        o=cv2.resize(o,(W,H),interpolation=cv2.INTER_CUBIC)+np.random.default_rng(3).uniform(-1.2,1.2,(H,W,1)).astype(np.float32);return np.clip(o,0,255).astype(np.uint8)
    def rr(s,w,h,r):
        k=4;m=np.zeros((h*k,w*k),np.uint8);r*=k;cv2.rectangle(m,(r,0),(w*k-r-1,h*k),255,-1);cv2.rectangle(m,(0,r),(w*k,h*k-r-1),255,-1)
        for x in(r,w*k-r-1):
            for y in(r,h*k-r-1):cv2.circle(m,(x,y),r,255,-1)
        return cv2.resize(m,(w,h),interpolation=cv2.INTER_AREA).astype(np.float32)/255
    def body(s):
        P=60;s.pad=P;h,w=PH+2*P,PW+2*P;a=np.zeros((h,w),np.float32);col=np.zeros((h,w,3),np.float32);m=s.rr(PW+26,PH+26,57);a[P-13:P-13+PH+26,P-13:P-13+PW+26]=m;sh=cv2.resize(cv2.GaussianBlur(cv2.resize(a,None,fx=.25,fy=.25),(0,0),6),(w,h))*.6;col+=0
        col=col*(1-a[...,None])+np.array([112,106,104],np.float32)*a[...,None];al=sh*(1-a)+a;n=np.zeros((h,w),np.float32);n[P-11:P-11+PH+22,P-11:P-11+PW+22]=s.rr(PW+22,PH+22,55);col=col*(1-n[...,None])+np.array([12,11,10],np.float32)*n[...,None];s.pc,s.pa=col,al;s.mk=s.rr(PW,PH,44)
        s.base=s.bg.copy();s.phone(s.base,None,0)
    def blit(s,fr,c,m,x,y,a=1.):
        h,w=m.shape;X0,Y0,X1,Y1=max(0,x),max(0,y),min(W,x+w),min(H,y+h)
        if X1<=X0 or Y1<=Y0 or a<=0:return
        q=np.s_[Y0-y:Y1-y,X0-x:X1-x];k=(m[q]*a)[...,None];r=fr[Y0:Y1,X0:X1];fr[Y0:Y1,X0:X1]=(r*(1-k)+(c[q] if getattr(c,'ndim',1)==3 else np.array(c,np.float32))*k+.5).astype(np.uint8)
    def phone(s,fr,im,dy):
        if im is None or dy:s.blit(fr,s.pc,s.pa,PX-s.pad,PY-s.pad+dy)
        if im is None:return
        if dy:s.blit(fr,im.astype(np.float32),s.mk,PX,PY+dy);return
        R=50;r=fr[PY:PY+PH,PX:PX+PW]
        for a,b in((0,R),(PH-R,PH)):k=s.mk[a:b,:,None];r[a:b]=(r[a:b]*(1-k)+im[a:b]*k+.5).astype(np.uint8)
        r[R:PH-R]=im[R:PH-R]
    def screen(s,i,u):
        x=s.shots[i];n=len(x['ims']);return x['ims'][0 if n<2 else int(cl((u-1.0)/x['an'])*(n-1)+.001)]
    def hl_times(s,i):
        x=s.shots[i];n=len(x['hl']);D=s.D[i];st=[(.4+h[0]*x['speech']) if h[0] is not None else (.55 if n==1 or k==0 else .4+x['speech']*k/n) for k,h in enumerate(x['hl'])]
        return [(a,(st[k+1] if k+1<n else D),h[1]) for k,(a,h) in enumerate(zip(st,x['hl']))]
    def frame(s,t):
        i=min(s.N-1,int(np.searchsorted(s.T,t+1e-6,side='right')-1));u=t-s.T[i];D=s.D[i];sc=s.p.sc[i];x=s.shots[i];im=s.screen(i,u);dy=0;fr=s.base.copy()
        if i==0:
            dy=int((1-eo(u/.8))*(H-PY+40))
            if dy:fr=s.bg.copy()
        elif sc.get('enter','push')!='none' and u<.5:
            e=eio(u/.5);pr=s.screen(i-1,99);d=int(PW*e);sg=-1 if s.p.dir=='rtl' else 1
            if sc.get('enter')=='fade':im=cv2.addWeighted(im,e,pr,1-e,0)
            else:
                q=int(PW*.3*e);o=np.zeros_like(im);v=cv2.convertScaleAbs(pr,alpha=1-.45*e)
                if sg>0:
                    o[:,:PW-q]=v[:,q:]
                    if d:o[:,PW-d:]=im[:,:d]
                else:
                    o[:,q:]=v[:,:PW-q]
                    if d:o[:,:d]=im[:,PW-d:]
                im=o
        s.phone(fr,im,dy);ac=tuple(int(v) for v in s.ac)
        for a,b,(rx,ry,rw,rh,rad) in s.hl_times(i):
            if a<u<b:
                X0,Y0,X1,Y1=PX+rx*S-8,PY+ry*S-8,PX+(rx+rw)*S+8,PY+(ry+rh)*S+8;r=min(rad*S+8,(Y1-Y0)/2,(X1-X0)/2,40);pts=[]
                for cx,cy,a0 in((X1-r,Y0+r,-90),(X1-r,Y1-r,0),(X0+r,Y1-r,90),(X0+r,Y0+r,180)):pts+=[(cx+r*np.cos(np.radians(a0+z)),cy+r*np.sin(np.radians(a0+z))) for z in range(0,91,10)]
                pts=np.array(pts+pts[:1]);ln=np.concatenate([[0],np.cumsum(np.hypot(*np.diff(pts,axis=0).T))]);g=np.linspace(0,ln[-1]*eio((u-a)/.5),90);q=np.stack([np.interp(g,ln,pts[:,0]),np.interp(g,ln,pts[:,1])],1);k=1-cl((u-b+.12)/.12);o=fr if k>=1 else fr.copy();cv2.polylines(o,[(q*16).astype(np.int32)],False,ac,6,cv2.LINE_AA,4)
                if k<1:cv2.addWeighted(o,k,fr,1-k,0,fr)
        if x['tap']:
            rx,ry,rw,rh,_=x['tap'];tp=D-.42;m=eio((u-tp+1)/.8);cx=PX+(rx+rw/2)*S+(1-m)*90;cy=PY+(ry+rh/2)*S+(1-m)*130;a=cl((u-tp+1)/.25)*(1-cl((u-tp-.28)/.14));v=(u-tp)/.42;c=lambda X,Y:(int(X*16),int(Y*16))
            if 0<v<1:o=fr.copy();cv2.circle(o,c(cx,cy),int((26+58*eo(v))*16),ac,5,cv2.LINE_AA,4);cv2.addWeighted(o,.9*(1-v),fr,.1+.9*v,0,fr)
            if a>0:
                R=30*(1-.2*cl(1-abs(u-tp)/.13));o=fr.copy();cv2.circle(o,c(cx,cy+4),int((R+3)*16),(0,0,0),-1,cv2.LINE_AA,4);cv2.addWeighted(o,.25*a,fr,1-.25*a,0,fr);o=fr.copy();cv2.circle(o,c(cx,cy),int(R*16),(255,255,255),-1,cv2.LINE_AA,4);cv2.addWeighted(o,.68*a,fr,1-.68*a,0,fr)
        k=sc['step'];new=i==0 or s.p.sc[i-1]['step']!=k;v=eo((u-.1)/.35) if new else 1;s.blit(fr,*s.chip[k],0,32-int((1-v)*18),v)
        for a,b,m,R,ts in s.sub[i]:
            if a<=u<b:
                al=np.zeros_like(m);co=np.zeros(m.shape+(3,),np.float32)+255
                for j,rs in enumerate(R):
                    e=cl((u-ts[j]+.05)/.12);nx=ts[j+1] if j+1<len(ts) else b;cur=e*(1-cl((u-nx)/.12))
                    for x0,y0,x1,y1 in rs:q=np.s_[max(0,int(y0)-8):int(y1)+8,max(0,int(round(x0))):int(round(x1))];al[q]=.35+.65*e;co[q]=255*(1-cur)+s.ac*cur
                s.blit(fr,co,m*al,0,1792-m.shape[0]//2,min(cl((u-a)/.1),cl((b-u)/.08)))
        cv2.rectangle(fr,(0,H-8),(W,H),(58,52,50),-1);n=int(W*t/s.TOT);cv2.rectangle(fr,((W-n,H-8) if s.p.dir=='rtl' else (0,H-8)),((W,H) if s.p.dir=='rtl' else (n,H)),ac,-1);return fr
    def title(s,k,t,D):
        fr=s.bg.copy();a=eo((t-.15)/.5)*(1-cl((t-D+.3)/.28));s.blit(fr,*s.card[k],0,660+int((1-eo((t-.1)/.6))*40),a);return fr
    # ---------- sound ----------
    def audio(s,a,z,path):
        n=int(round((a+s.TOT+z)*SR));o=np.zeros(n,np.float32);fx=np.zeros(n,np.float32)
        def put(d,x,t,g=1):
            p=int(t*SR);x=x[:n-p];d[p:p+len(x)]+=(x*g).astype(np.float32)
        t=np.arange(int(.09*SR))/SR;tap=np.sin(2*np.pi*(520*t+15*(1-np.exp(-t*60))))*np.exp(-t*70);t=np.arange(int(1.5*SR))/SR;bell=lambda f:np.sin(2*np.pi*f*t)*np.exp(-t*3.6)*np.minimum(1,t/.006)
        for i in range(s.N):
            if s.clips:put(o,s.clips[i],a+s.T[i]+.4-.07)
            if s.shots[i]['tap']:put(fx,tap,a+s.T[i]+s.D[i]-.42,.09)
        for tt in([.35] if a else [])+[a+s.T[-2]+.5]+([a+s.TOT+.35] if z else []):
            for f,d,g in((659.3,0,.045),(987.8,.11,.04),(1318.5,.22,.022)):put(fx,bell(f),tt+d,g)
        if s.clips:
            wav(f'{TMP}/v.wav',o);r=subprocess.run(['ffmpeg','-hide_banner','-i',f'{TMP}/v.wav','-af','loudnorm=print_format=json','-f','null','-'],capture_output=True,text=True).stderr;o*=10**((-16-float(json.loads(r[r.rindex('{'):r.rindex('}')+1])['input_i']))/20)
        wav(path,o+fx)
def wav(p,x):
    q=wave.open(p,'wb');q.setnchannels(1);q.setsampwidth(2);q.setframerate(SR);q.writeframes((np.clip(x,-1,1)*32767).astype(np.int16).tobytes());q.close()
def tc(x):n=int(round(x*1000));return f'{n//3600000:02d}:{n//60000%60:02d}:{n//1000%60:02d},{n%1000:03d}'
def enc(path,frames):
    q=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-preset','medium','-crf','17','-video_track_timescale','15360',path],stdin=subprocess.PIPE)
    for f in frames:q.stdin.write(cv2.cvtColor(f,cv2.COLOR_BGR2RGB).tobytes())
    q.stdin.close()
    if q.wait():sys.exit('ffmpeg failed')
def clipfile(p,key):
    v=p.b.get(key);v=v.get(p.lang) if isinstance(v,dict) else v;return f'{p.P}/{v}' if v else None
def norm(src,dst):
    has=subprocess.run(['ffprobe','-v','error','-select_streams','a','-show_entries','stream=index','-of','csv=p=0',src],capture_output=True,text=True).stdout.strip()
    subprocess.run(['ffmpeg','-v','error','-y','-i',src,'-an','-vf',f'scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:-1:-1,fps={FPS},setsar=1,format=yuv420p','-c:v','libx264','-preset','medium','-crf','17','-video_track_timescale','15360',dst],check=True)
    d=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',dst],capture_output=True,text=True).stdout)
    a=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',src,'-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout,np.float32) if has else np.zeros(0,np.float32);return d,a

def check(P):
    bad=0;L=langs(P);base=load(f'{P}/tutorial.json').get('source','en');src=load(f'{P}/strings/{base}.json')
    luhn=lambda s:sum(sum(divmod(int(c)*(2 if k%2 else 1),10)) for k,c in enumerate(reversed(s)))%10==0
    blob={f:open(f,encoding='utf-8').read() for f in glob.glob(f'{P}/screens/*.html')+glob.glob(f'{P}/strings/*.json')}
    for f,t in blob.items():
        for n in re.findall(r'(?<!\d)(?:\d[ -]?){13,19}(?!\d)',t):
            d=re.sub(r'\D','',n)
            if set(d)!={'0'} and luhn(d):print(f'PRIVATE? {f}: this could be a real card number');bad+=1
        for m in re.findall(r'[\w.+-]+@[\w-]+\.[\w.]+',t):
            if not re.search(r'example\.(com|org|net)$',m):print(f'PRIVATE? {f}: {m} (use name@example.com)');bad+=1
    with sync_playwright() as pw:
        br=pw.chromium.launch()
        for l in L:
            p=Project(P,l)
            for sec in('ui','steps','lines','titles'):
                for k,v in src[sec].items():
                    if k not in p.t.get(sec,{}):print(f'MISSING  {l}: {sec}.{k}');bad+=1
                    elif l!=base and p.t[sec][k]==v and re.search('[A-Za-z]{3}',v) and k not in p.t.get('keep',[]):print(f'SAME AS {base}  {l}: {sec}.{k} = "{v}"  (list it under "keep" if intended)');bad+=1
            g=br.new_page(viewport={'width':VW,'height':VH})
            for n in dict.fromkeys(c['screen'] for c in p.sc):
                ready(g,p.page(n))
                for x in g.evaluate(CUT):print(f'CUT OFF  {l}: {n}.html "{x}"');bad+=1
            for k in p.miss:print(f'MISSING  {l}: ui.{k} is used on a screen');bad+=1
            g.close()
        br.close()
    print(f'{len(L)} languages, {bad} things to fix' if bad else f'{len(L)} languages, all good');return bad
def main():
    if len(sys.argv)<3:sys.exit(__doc__)
    cmd,P=sys.argv[1],sys.argv[2].rstrip('/\\')
    if cmd=='check':sys.exit(1 if check(P) else 0)
    p=Project(P,sys.argv[3]);b=Build(p);out=f'{P}/out';os.makedirs(out,exist_ok=True);name=f'{out}/{p.cfg["name"]}-{p.lang}'
    if p.miss:sys.exit('missing texts: '+', '.join(sorted(p.miss)))
    if cmd=='stills':
        ims=[b.title(0,1.5,3)]+[b.frame(float(b.T[i]+b.D[i]-.62)) for i in range(b.N)]+[b.title(1,1.5,3)];ims=[cv2.resize(x,(378,672),interpolation=cv2.INTER_AREA) for x in ims]
        while len(ims)%6:ims.append(ims[0]*0)
        cv2.imwrite(name+'-stills.jpg',cv2.vconcat([cv2.hconcat(ims[k:k+6]) for k in range(0,len(ims),6)]));print(name+'-stills.jpg',f'main part {b.TOT:.1f} s');return
    parts=[];dur=[];au=[]
    for k,key in enumerate(('intro_video','outro_video')):
        f=clipfile(p,key);dst=f'{TMP}/{key}.mp4';D=float(p.b.get(key.split('_')[0]+'_seconds',3))
        if f:d,a=norm(f,dst)
        else:enc(dst,(b.title(k,n/FPS,D) for n in range(round(D*FPS))));d,a=round(D*FPS)/FPS,None
        parts.append(dst);dur.append(d);au.append(a)
    enc(f'{TMP}/main.mp4',(b.frame(n/FPS) for n in range(round(b.TOT*FPS))));b.audio(dur[0],dur[1],f'{TMP}/a.wav')
    if any(x is not None for x in au):
        q=wave.open(f'{TMP}/a.wav');v=np.frombuffer(q.readframes(q.getnframes()),np.int16).astype(np.float32)/32768;t0=[0,dur[0]+b.TOT]
        for a,t,d in zip(au,t0,dur):
            if a is not None:i=int(t*SR);n=min(int(d*SR),len(v)-i);v[i:i+n]=0;a=a[:n];v[i:i+len(a)]=a
        wav(f'{TMP}/a.wav',v)
    open(f'{TMP}/l.txt','w').write(''.join(f"file '{f}'\n" for f in(parts[0],f'{TMP}/main.mp4',parts[1])))
    subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',f'{TMP}/l.txt','-i',f'{TMP}/a.wav','-map','0:v','-map','1:a','-c:v','copy','-af','alimiter=limit=0.84:level=false','-ac','2','-c:a','aac','-b:a','192k','-movflags','+faststart',name+'.mp4'],check=True)
    cues=[(dur[0]+b.T[i]+a+.1,dur[0]+b.T[i]+min(z,b.D[i]),t) for i in range(b.N) for (a,z,*_),t in zip(b.sub[i],b.shots[i]['txt'])];open(name+'.srt','w',encoding='utf-8').write('\n'.join(f'{n+1}\n{tc(a)} --> {tc(z)}\n{t}\n' for n,(a,z,t) in enumerate(cues)))
    subprocess.run(['ffmpeg','-v','error','-i',name+'.mp4','-f','null','-'],check=True);print(name+'.mp4',f'{sum(dur)+b.TOT:.1f} s')
if __name__=='__main__':main()
