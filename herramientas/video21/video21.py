"""Video de las 21:00 de Conquistá Bahía.
  python3 video21.py guion.json --texto                     controla el guion y muestra el texto para la voz
  python3 video21.py guion.json VOZ --ver                   hoja de cuadros en hoja.png
  python3 video21.py guion.json VOZ salida.mp4              render
VOZ: el archivo JSON que devuelve creative_get_flow_run_status, o la palabra kokoro (voz gratis, plan B)."""
import sys,json,subprocess,threading,http.server,time,wave,os,re,difflib,unicodedata,urllib.request,io
AQ=os.path.dirname(os.path.abspath(__file__));GU=json.load(open(sys.argv[1]));FPS=30;VEL=1.14;sr=44100
DATOS=[a[8:] for a in sys.argv if a.startswith('--datos=')];SB='https://aqgaovewrlfovlfufxhs.supabase.co/rest/v1/'
def traer(q):
    k=re.search("clave:'([^']+)'",urllib.request.urlopen('https://conquistabahia.qd.je/config.js',timeout=30).read().decode()).group(1);o=[]
    while True:
        p=json.load(urllib.request.urlopen(urllib.request.Request(SB+q+f'&limit=1000&offset={len(o)}',headers={'apikey':k}),timeout=30));o+=p
        if len(p)<1000:return o
if not os.path.exists(AQ+'/mapa3d.json'):urllib.request.urlretrieve('https://conquistabahia.qd.je/mapa3d.json',AQ+'/mapa3d.json')
dia=GU['dia'];mes=dia[:7]
if DATOS:D=json.load(open(DATOS[0]))
else:D=dict(jugadas=traer(f'jugadas?select=fecha,barrio,tipo,manzanas,pesos,orden&fecha=gte.{mes}-01&fecha=lte.{dia}&order=fecha,orden'),eventos=traer(f'eventos?select=fecha,titulo,efecto,serio,final&fecha=gte.{mes}-01&fecha=lte.{dia}&order=fecha'))
D['jugadas']=[j for j in D['jugadas'] if j['fecha']<=dia];D['eventos']=[e for e in D['eventos'] if e['fecha']<=dia]
norm=lambda s:re.sub('[^a-z0-9]','',''.join(c for c in unicodedata.normalize('NFD',s.lower()) if not unicodedata.combining(c)))
M=json.load(open(AQ+'/mapa3d.json'));VAL={norm(b['n']) for b in M['barrios']}|{norm(a) for a in M['alias']}
PLANOS='manza evento conquista pierde podio ciudad donado pregunta'.split();EFE='palomas viento lluvia nieve granizo noche monedas confeti corazon apagado'.split();POSE='alegre susto duda picara senala calma'.split()
E=GU['escenas'];mal=[];serio=bool(GU.get('serio'))
for i,e in enumerate(E):
    n=f"escena {i+1} ({e.get('texto','')[:30]}): "
    if e.get('plano') not in PLANOS:mal.append(n+'plano desconocido')
    if e.get('efecto') and e['efecto'] not in EFE:mal.append(n+'efecto desconocido')
    if e.get('pose') and e['pose'] not in POSE:mal.append(n+'pose desconocida')
    for c in('barrio','otro'):
        if e.get(c) and norm(e[c]) not in VAL:mal.append(n+'no existe el barrio '+e[c])
    if e.get('plano') in('conquista','pierde') and not e.get('barrio'):mal.append(n+'falta barrio')
    if len(e.get('texto','').split())<2:mal.append(n+'texto muy corto')
    if e.get('texto','').count('*')%2:mal.append(n+'asteriscos sin cerrar')
texto=' '.join(e['texto'].replace('*','') for e in E);largo=len(texto)
if not 7<=len(E)<=13:mal.append(f'{len(E)} escenas: tienen que ser de 7 a 13')
if not 220<=largo<=430:mal.append(f'{largo} letras de voz: tienen que ser de 220 a 430')
if E[-1]['plano']!='pregunta':mal.append('la última escena tiene que ser pregunta')
if mal:print('CORREGIR:\n- '+'\n- '.join(mal));sys.exit(1)
if '--texto' in sys.argv:print(('[calm, warm, respectful] ' if serio else '[excited, fast-paced] ')+texto);sys.exit()
import numpy as np
from playwright.sync_api import sync_playwright
TK=[(i,w) for i,e in enumerate(E) for w in e['texto'].split()]
if sys.argv[2]=='kokoro':
    import kokoro_onnx,soundfile
    K=kokoro_onnx.Kokoro(AQ+'/kokoro-v1.0.onnx',AQ+'/voices-v1.0.bin');P=[];U=[];t=0
    for e in E:
        a,r=K.create(e['texto'].replace('*',''),voice='em_alex',speed=1.0,lang='es-419');w=e['texto'].split();z=[len(x)+1 for x in w];d=len(a)/r
        for j in range(len(w)):U.append(t+d*.96*sum(z[:j])/sum(z))
        P+=[a,np.zeros(int(.1*r))];t+=d+.1
    soundfile.write('voz.wav',np.concatenate(P),r);VOZ='voz.wav'
else:
    J=json.load(open(sys.argv[2]));L=J['generation_links'][0];VOZ='voz.mp3'
    for u in(L['fallback_download_url'],L['download_url']):
        if subprocess.run(['curl','-sSf','-m','90','-o',VOZ,u]).returncode==0:break
    W=[w for w in J['media'][0]['words'] if norm(w.get('text') or w.get('word') or '')];A=[norm(w) for _,w in TK];B=[norm(w.get('text') or w.get('word')) for w in W];ini=[w.get('start_secs',w.get('start')) for w in W];U=[None]*len(A)
    for a,b,n in difflib.SequenceMatcher(None,A,B,autojunk=False).get_matching_blocks():
        for j in range(n):U[a+j]=ini[b+j]
    for j in range(len(U)):
        if U[j] is None:
            p=next((k for k in range(j-1,-1,-1) if U[k] is not None),None);q=next((k for k in range(j+1,len(U)) if U[k] is not None),None);x=U[p] if p is not None else 0;y=U[q] if q is not None else x+.4*(j-(p or 0)+1);U[j]=x+(y-x)*((j-(p if p is not None else -1))/((q if q is not None else j+1)-(p if p is not None else -1)))
def leer(f,ex=()):
    r=subprocess.run(['ffmpeg','-v','error','-i',f,*ex,'-ac','1','-ar',str(sr),'-f','f32le','-'],capture_output=True).stdout;return np.frombuffer(r,'<f4').copy()
v=leer(VOZ,['-af',f'atempo={VEL if not serio else 1.0},highpass=f=80,acompressor=threshold=-20dB:ratio=3:attack=5:release=80'])
if serio:VEL=1.0
D_=len(v)/sr+.7;N=int(D_*FPS)
amp=np.array([np.sqrt(np.mean(v[int(i/FPS*sr):int((i+1)/FPS*sr)]**2)) if i/FPS*sr<len(v)-sr/FPS else 0 for i in range(N)]);amp=np.clip(amp/np.percentile(amp,92),0,1)
# subtítulos: de 1 a 4 palabras, cortados en la puntuación y nunca entre dos escenas
SUB=[];gr=[];neg=False
def suelta():
    if not gr:return
    t='';ab=False
    for j,(w,b) in enumerate(gr):
        t+=(' ' if j else '')+('' if b==ab else '*' if b and not ab else '');
        if ab and not b:t=t[:-1]+'* ' if j else t
        ab=b;t+=w
    SUB.append([gt[0],t+('*' if ab else '')]);gr.clear()
gt=[0];ult=-1;CORTAS=set('el la los las un una unos unas de del al a en y e o que se le les lo su sus mi tu con por para sin muy es son como ni si mas no'.split())
for j,(i,w) in enumerate(TK):
    if i!=ult:suelta();ult=i;neg=False;E[i]['u']=0 if i==0 else max(0,U[j]-.06)
    if not gr:gt[0]=max(0,U[j]-.03)
    a=w.startswith('*') or neg or bool(re.match(r'^[¿¡(]+\*',w));neg=(neg^(w.count('*')%2==1));x=w.replace('*','');fin=x[-1] in'.,;:!?…'
    gr.append((re.sub(r'[.,;:…]+$','',x),a))
    sig=TK[j+1][1].replace('*','') if j+1<len(TK) and TK[j+1][0]==i else '';flojo=norm(x) in CORTAS and sig
    if fin or(not flojo and(len(gr)>=4 or sum(len(q[0])+1 for q in gr)>=14 or(len(gr)>=3 and norm(sig) in CORTAS and len(gr)+2>4))):suelta()
suelta()
G=dict(escenas=E,subs=SUB,fin=D_*VEL,jugadas=D['jugadas'],eventos=D['eventos'],dia=dia,serio=serio)
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k):super().__init__(*a,directory=AQ,**k)
    def log_message(s,*a):pass
sv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=sv.serve_forever,daemon=True).start()
def audio(FX,ruta):
    D=D_;n=int(D*sr);fx=np.zeros((n,2));mu=np.zeros((n,2));rng=np.random.default_rng(int(dia.replace('-','')));tt=lambda L:np.arange(int(L*sr))/sr;env=lambda L,d:np.exp(-tt(L)/d);f=lambda m:440*2**((m-69)/12)
    def pon(y,t,s,g=1,p=0):
        i=max(0,int(t*sr))
        if i>=n:return
        s=s[:n-i];y[i:i+len(s),0]+=s*g*(1-p*.5);y[i:i+len(s),1]+=s*g*(1+p*.5)
    b=60/(84 if serio else 118);AC=[[57,60,64,67],[53,57,60,64],[60,64,67,71],[55,59,62,65]] if serio else [[[60,64,67,71],[57,60,64,67],[53,57,60,64],[55,59,62,65]],[[62,65,69,72],[55,59,62,65],[60,64,67,71],[57,60,64,67]],[[53,57,60,64],[55,59,62,65],[57,60,64,67],[60,64,67,71]]][int(dia[-2:])%3];t=0;k=0
    while t<D-.2:
        a=AC[(k//8)%4];m=a[[0,2,1,3,2,1,3,2][k%8]]+12;pon(mu,t,(np.sin(2*np.pi*f(m)*tt(.5))+.25*np.sin(2*np.pi*f(m)*3.93*tt(.5))*env(.5,.04))*env(.5,.13),.5,(-1)**k*.6)
        if k%8 in(0,3,6):pon(mu,t,np.sin(2*np.pi*f(a[0]-24)*tt(.4))*env(.4,.16),.9)
        if k%4==0:pon(mu,t,np.sin(2*np.pi*(48*tt(.2)+6*(1-np.exp(-tt(.2)*30))))*env(.2,.06),1.1)
        t+=b/2;k+=1
    pop=lambda q,L=.13:np.sin(2*np.pi*np.cumsum(f(q)*(1+.6*np.exp(-tt(L)*45)))/sr)*env(L,.035)
    def soplo(L):
        r=np.convolve(rng.normal(size=int(L*sr)),np.ones(14)/14,'same');return r*np.sin(np.pi*tt(L)/L)**2
    F={'soplo':lambda q:(soplo(.24),.8),'pop':lambda q:(pop(74+q),.42),'nota':lambda q:(pop(72+[0,2,4,7,9,12,14,16,19,21][q%10]),.42),'moneda':lambda q:((np.sin(2*np.pi*1976*tt(.3))+np.sin(2*np.pi*2637*tt(.3)))*env(.3,.07),.16),'campana':lambda q:((np.sin(2*np.pi*f(84)*tt(.8))+.5*np.sin(2*np.pi*f(91)*tt(.8)))*env(.8,.2),.32),'paloma':lambda q:(np.sin(2*np.pi*np.cumsum(330+40*np.sin(2*np.pi*22*tt(.32)))/sr)*np.sin(np.pi*tt(.32)/.32),.3),'rafaga':lambda q:(soplo(1.1),1.5),'baja':lambda q:(np.sin(2*np.pi*np.cumsum(420*np.exp(-tt(.5)*2.2))/sr)*env(.5,.2),.4)}
    for k,q in enumerate(FX):
        s,g=F[q[1]](q[2] if len(q)>2 else 0);pon(fx,q[0]/VEL,s,g,((k%5)-2)*.25)
    if not FX:fx[0]=1e-4
    rms=lambda y:np.sqrt((y**2).mean());db=lambda x:10**(x/20);vv=np.zeros((n,2));vv[:len(v)]=v[:n,None];act=rms(v[np.abs(v)>.01])
    e=np.convolve(np.abs(vv[:,0]),np.ones(4000)/4000,'same');duck=1-.45*np.clip(e/act,0,1)
    mu*=act*db(-28)/rms(mu)*duck[:,None];p=np.abs(fx).max();fx*=np.abs(v).max()*db(-17)/p*3.0;fx=np.clip(fx,-np.abs(v).max()*db(-12),np.abs(v).max()*db(-12))
    y=vv+mu+fx;y[-int(.3*sr):]*=np.linspace(1,0,int(.3*sr))[:,None];y/=np.abs(y).max()/.95
    print('voz sobre música',round(20*np.log10(act/rms(mu)),1),'dB · voz sobre efectos (pico)',round(20*np.log10(np.abs(v).max()/np.abs(fx).max()),1),'dB')
    w=wave.open(ruta,'wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes((y*32767).astype('<i2').tobytes());w.close()
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None,args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    pg=b.new_page(viewport=dict(width=1080,height=1920));pg.set_default_timeout(180000);ER=[];pg.on('pageerror',lambda e:ER.append(str(e)))
    pg.goto(f'http://127.0.0.1:{sv.server_port}/rodaje.html');pg.wait_for_function('window.listo');pg.evaluate("Promise.all(['800 60px \"Barlow Condensed\"','700 60px Barlow'].map(f=>document.fonts.load(f)))")
    pg.evaluate('g=>{window.G=g}',G);q=pg.evaluate('('+open(AQ+'/resultado.js').read()[open(AQ+'/resultado.js').read().index('G=>'):]+')(window.G)');audio(q['fx'],'mix.wav')
    print('duración',round(D_,1),'s, tomas',len(q['cortes']));[print('AVISO: no hubo ninguna conquista así hoy, cambiá esa escena:',x) for x in q['vacias']]
    C=q['cortes']+[G['fin']]
    if '--ver' in sys.argv:
        from PIL import Image;L=[C[i]+(C[i+1]-C[i])*.7 for i in range(len(C)-1)];n=min(6,len(L));h=Image.new('RGB',(n*270,480*((len(L)+n-1)//n)))
        for i,u in enumerate(L):
            for d in(1,.6,.3,0):pg.evaluate('([u,b,t])=>cuadro(u,b,t)',[max(C[i]+.01,u-d*.5),.7,u])
            h.paste(Image.open(io.BytesIO(pg.screenshot(type='jpeg',quality=85))).resize((270,480)),(i%n*270,i//n*480))
        h.save('hoja.png');print('hoja.png lista',ER);sys.exit()
    # por tramos: si se corta, el mismo comando sigue desde el último tramo terminado
    import hashlib,shutil
    OUT=sys.argv[3];h=hashlib.md5((json.dumps(G,sort_keys=True)+open(AQ+'/resultado.js').read()).encode()).hexdigest()[:10];DIR='tramos-'+h;os.makedirs(DIR,exist_ok=True);t0=time.time();TR=120;partes=[]
    for a in range(0,N,TR):
        f=f'{DIR}/{a:05d}.mp4';partes.append(f)
        if os.path.exists(f):continue
        ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','image2pipe','-framerate',str(FPS),'-c:v','mjpeg','-i','-','-c:v','libx264','-preset','veryfast','-crf','24','-maxrate','9M','-bufsize','18M','-pix_fmt','yuv420p','-f','mp4',f+'.tmp'],stdin=subprocess.PIPE)
        for i in range(a,min(N,a+TR)):
            pg.evaluate('([u,b,t])=>cuadro(u,b,t)',[i/FPS*VEL,float(amp[i]),i/FPS]);ff.stdin.write(pg.screenshot(type='jpeg',quality=93))
        ff.stdin.close()
        if ff.wait():sys.exit('falló ffmpeg')
        os.rename(f+'.tmp',f);print(min(N,a+TR),'de',N,round(time.time()-t0),'s',flush=True)
    open(DIR+'/lista.txt','w').write(''.join(f"file '{os.path.basename(f)}'\n" for f in partes))
    if subprocess.run(['ffmpeg','-y','-loglevel','error','-f','concat','-i',DIR+'/lista.txt','-i','mix.wav','-map','0:v','-map','1:a','-af','loudnorm=I=-14:TP=-1.5:LRA=11','-ar','48000','-c:v','copy','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',OUT]).returncode:sys.exit('falló la unión')
    shutil.rmtree(DIR);print('listo',OUT,round(time.time()-t0),'s',ER)
