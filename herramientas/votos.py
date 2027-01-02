# Conquistá Bahía: lee los comentarios de TikTok y los convierte en votos. Usa sql(q) y run_composio_tool, que ya existen en el workbench.
# preparar() -> lee y guarda los días pendientes, y muestra lo dudoso. resolver({n: 'Barrio' o None}) -> decide lo dudoso. cerrar() -> cuenta y arma los datos del video.
import json,time,re,io,contextlib,unicodedata,subprocess,secrets,datetime as dt,difflib,os
TZ=dt.timezone(dt.timedelta(hours=-3));TOPE_USD=0.25;CORTES={dt.date(2027,1,1):1798885200};BASE='https://conquistabahia.qd.je/herramientas/'
def _q(x):
    r=sql(x)
    if isinstance(r,(str,dict)) and r:raise RuntimeError('SQL: '+str(r)[:400])
    return r or[]
def _t(s):
    k='c'+secrets.token_hex(6);return f'${k}${s}${k}$'
def norm(s):
    s=unicodedata.normalize('NFD',str(s));s=''.join(c for c in s if not unicodedata.combining(c)).lower();return re.sub(r'[^a-z0-9]+',' ',s).strip()
GENERICOS={norm(x) for x in['Bahía Blanca','Esperanza','Mara','Hospital','Obrero','Prensa','Colorado','Latino','Centenario','Polo','El Polo','Progreso','Cooperación','Avellaneda','Colón','Del Sol','Universitario','El Nacional','Misiones','Palermo','Sevilla','Patagonia','Matadero','Ferrocarril','Austral','Vista al Mar','Luján','Maldonado','Taxistas','Vialidad','Autódromo','Mi Casita','Adornado']}
RELLENO=set('barrio el la los las yo mi soy de del para por voto votos vota va vamos aguante arriba dale todo todos con y un una punto puntos esquina esquinas manzana manzanas sumo suma otro mas siempre presente grande capo banco viva al a en es nuestro hoy che gente loco ganar gana ganamos fuerza'.split())
NIEGA=set('no nunca fuera abajo contra ni chau malo horrible feo muere basura'.split())
# barrios que no están en el mapa con ese nombre: juegan con el que los contiene o el más cercano
EXTRA={'Boulevard':'Ingeniero White','Bulevar':'Ingeniero White','Los Chañares':'Bordeu','Cooperación 2':'Avellaneda, Duprat y Cooperación','Cooperación II':'Avellaneda, Duprat y Cooperación','Barrio Evita':'Villa Moresino','Barrio Rivadavia':'Bulevar Rivadavia','Altos de la Falda':'La Falda','Nacional':'El Nacional','Colonias':'Las Colonias','Espora':'Barrio Espora'}
def armar(barrios,alias):
    n={}
    for b in barrios:n[norm(b)]=b
    for a,b in alias.items():n.setdefault(norm(a),b)
    for k,b in list(n.items()):
        if k.startswith('villa '):
            for p in('v ','va ','vlla ','vila '):n.setdefault(p+k[6:],b)
        for a,c in(('ingeniero ','ing '),('general ','gral '),('coronel ','cnel '),('kilometro ','km '),('parque ','pque ')):
            if a in k:n.setdefault(k.replace(a,c),b)
    return n
def clasificar(t,N):
    """devuelve (barrio, motivo): barrio seguro, o None con 'dudoso' o 'sin_barrio'"""
    x=norm(t)
    if not re.search('[a-z0-9]',x):return None,'sin_barrio'
    pal=x.split();resto=' '+x+' ';hall=[]
    for k in sorted(N,key=len,reverse=True):
        if f' {k} ' in resto:hall.append((k,N[k]));resto=resto.replace(f' {k} ',' | ')
    if not hall:
        pegado={k.replace(' ',''):v for k,v in N.items() if len(k)>6}
        for p in pal:
            p=re.sub('^barrio','',p)
            if p in pegado:hall.append((p,pegado[p]))
    B={b for _,b in hall}
    if len(B)==1:
        k,b=hall[0];otras=[w for w in resto.replace('|',' ').split() if w not in RELLENO]
        if NIEGA&set(resto.split()) or(k in GENERICOS and otras):return None,'dudoso'
        return b,'voto'
    if len(B)>1:return None,'dudoso'
    limpio=' '.join(w for w in pal if w not in RELLENO)
    if 5<=len(limpio)<=34:
        c={N[k] for k in difflib.get_close_matches(limpio,[k for k in N if len(k)>4],4,.87)}
        if len(c)==1 and not NIEGA&set(pal):return c.pop(),'voto'
    return None,'dudoso'
def videos(cuenta,hasta):
    subprocess.run('pip install -q --break-system-packages yt-dlp || pip install -q yt-dlp',shell=True,capture_output=True)
    for i in range(3):
        r=subprocess.run(['yt-dlp','--flat-playlist','--playlist-end','10','-J',f'https://www.tiktok.com/@{cuenta}'],capture_output=True,text=True)
        try:
            d=json.loads(r.stdout);return[dict(id=e['id'],t=e.get('timestamp') or 0,n=e.get('comment_count') or 0) for e in d['entries'] if hasta-9*86400<(e.get('timestamp') or 0)<hasta]
        except Exception:
            if 'does not have any videos' in r.stderr:return[]
            time.sleep(8)
    raise RuntimeError('No se pudo listar los videos de @'+cuenta+': '+r.stderr[-200:])
def leer(u,gastado):
    L={};cur=None;g=0
    for pag in range(150):
        a={'url':u,'max_cost_usd':'0.01','idempotency_key':secrets.token_hex(12)}
        if cur:a['cursor']=cur
        else:a['require_fields']=['authorUserId']
        for i in range(3):
            with contextlib.redirect_stdout(io.StringIO()):r,e=run_composio_tool('GETANYAPI_TIKTOK_VIDEO_COMMENTS',a)
            if not e:break
            time.sleep(4*(i+1))
        if e:return L,g,str(e)[:200]
        g+=float((r.get('instant_charge') or{}).get('amount') or 0);d=(r['data'].get('output') or{}).get('data') or{}
        for c in d.get('comments') or[]:L[c['id']]=c
        n=d.get('nextCursor')
        if not n or n==cur:return L,g,None
        if gastado+g>TOPE_USD:return L,g,'tope de gasto diario'
        cur=n
    return L,g,'demasiadas páginas'
def segunda(vid,L):
    """otro lector, para sumar los comentarios que el primero no trajo. Si falla, sigue con lo que hay"""
    g=0
    for slug in('TIK_HUB_TIKTOK_APP_V3_FETCH_VIDEO_COMMENTS','TIK_HUB_TIKTOK_WEB_FETCH_POST_COMMENT'):
        cur=0
        for _ in range(40):
            with contextlib.redirect_stdout(io.StringIO()):r,e=run_composio_tool(slug,{'aweme_id':vid,'count':50 if 'APP' in slug else 20,'cursor':cur})
            if e:break
            g+=.001;d=r.get('data') or{}
            while isinstance(d,dict) and 'comments' not in d and isinstance(d.get('data'),dict):d=d['data']
            for c in d.get('comments') or[]:
                u=c.get('user') or{};k=str(c.get('cid'))
                if k not in L and u.get('uid'):L[k]=dict(id=k,text=(c.get('text') or'').replace('[Sticker]','').strip(),createdUtc=c['create_time'],author=u.get('unique_id') or'',authorUserId=str(u['uid']),likes=c.get('digg_count') or 0,replies=c.get('reply_comment_total') or 0)
            if not d.get('has_more') or d.get('cursor') in(None,cur):break
            cur=d['cursor']
    return g
E_={}
def preparar(ahora=None):
    c=_q('select * from public.config where id=1')[0];ah=ahora or dt.datetime.now(TZ);hh,mm=map(int,c['cierre'].split(':'));hoy=ah.date()
    if ah.hour*60+ah.minute<hh*60+mm:hoy-=dt.timedelta(days=1)
    ini=dt.date.fromisoformat(c['inicio'])
    if hoy<ini or hoy.isoformat()[:7]!=c['mes']:print('NADA: el juego no está en curso para',hoy);return False
    hechas={r['fecha']:r['completa'] for r in _q(f"select fecha::text,completa from public.lecturas where fecha>='{ini}'")}
    dias=[d for d in(hoy-dt.timedelta(days=k) for k in(2,1,0)) if d>=ini and not hechas.get(d.isoformat())]
    if not dias:print('NADA: los votos de',hoy,'ya están leídos');return False
    M=json.loads(__import__('requests').get('https://conquistabahia.qd.je/mapa3d.json',timeout=60).content);N=armar([b['n'] for b in M['barrios']],{**M['alias'],**EXTRA});E_.update(N=N,dias=dias,cuenta=c['cuenta'],barrios={b['n'] for b in M['barrios']},M=M,config=c)
    cierre=lambda d:CORTES.get(d) or dt.datetime(d.year,d.month,d.day,hh,mm,tzinfo=TZ).timestamp()
    fin=cierre(hoy);desde=lambda d:cierre(d-dt.timedelta(days=1))
    V=videos(c['cuenta'],fin);G=0;err=[];todo=[];falta=0
    for v in V:
        if not v['n']:continue
        L,g,e=leer(f"https://www.tiktok.com/@{c['cuenta']}/video/{v['id']}",G);G+=g
        try:G+=segunda(v['id'],L)
        except Exception:pass
        if len(L)+sum(x.get('replies') or 0 for x in L.values())<v['n']-2 and G<TOPE_USD/2:  # TikTok no siempre muestra todo a la primera
            time.sleep(15);L2,g,_=leer(f"https://www.tiktok.com/@{c['cuenta']}/video/{v['id']}",G);G+=g;L={**L2,**L}
        if e and len(L)<v['n']*.5:err.append(f"video {v['id']}: {e}")
        vi=len(L)+sum(x.get('replies') or 0 for x in L.values())
        if vi<v['n']*.85-3:falta+=v['n']-vi
        todo+=[{**x,'videoId':v['id']} for x in L.values()]
    if falta:err.append(f'faltaron unos {falta} comentarios')
    for d in dias:
        F=[]
        for x in todo:
            if not desde(d)<=x['createdUtc']<cierre(d) or(x.get('author') or'').lower()==c['cuenta'].lower() or not x.get('authorUserId'):continue
            b,m=clasificar(x.get('text') or'',N);F.append(dict(cid=x['id'],fecha=d.isoformat(),video=x['videoId'],autor_id=x['authorUserId'],autor=(x.get('author') or'')[:60],texto=(x.get('text') or'').replace('\x00','')[:400],creado=dt.datetime.fromtimestamp(x['createdUtc'],TZ).isoformat(),likes=x.get('likes') or 0,estado='dudoso' if m=='voto' else m,barrio=b))
        for i in range(0,len(F),250):_q("insert into public.comentarios(cid,fecha,video,autor_id,autor,texto,creado,likes,estado,barrio) select cid,fecha,video,autor_id,autor,texto,creado,likes,estado,barrio from jsonb_to_recordset("+_t(json.dumps(F[i:i+250],ensure_ascii=False))+"::jsonb) as r(cid text,fecha date,video text,autor_id text,autor text,texto text,creado timestamptz,likes int,estado text,barrio text) on conflict(cid) do update set likes=excluded.likes")
        nota='; '.join(err) or None
        _q(f"insert into public.lecturas(fecha,corrio,videos,leidos,completa,costo,nota) values('{d}',now(),{len(V)},{len(F)},{'false' if err else 'true'},{G/len(dias):.5f},{_t(nota) if nota else 'null'}) on conflict(fecha) do update set corrio=now(),videos=excluded.videos,leidos=excluded.leidos,completa=excluded.completa,costo=public.lecturas.costo+excluded.costo,nota=excluded.nota")
        _q(f"select public.recontar('{d}') n")
    print('DÍAS',[str(d) for d in dias],'| videos',len(V),'| comentarios en total',len(todo),'| USD',round(G,5),'| avisos:',err or 'ninguno');pendientes();return True
def pendientes(m=220):
    L=_q("select cid,texto,likes,fecha::text from public.comentarios where estado='dudoso' and barrio is null and fecha in("+','.join(f"'{d}'" for d in E_['dias'])+f") order by likes desc,creado limit {m}");E_['p']={i+1:r['cid'] for i,r in enumerate(L)}
    print('DUDOSOS',len(L));[print(f"{i+1}|{r['likes']}|{re.sub(chr(10),' ',r['texto'])[:140]}") for i,r in enumerate(L)]
def resolver(d):
    for n,b in d.items():
        cid=E_['p'][n]
        if b is not None:
            b=E_['N'].get(norm(b)) or b
            if b not in E_['barrios']:print('No existe el barrio',b);continue
        _q(f"update public.comentarios set barrio={_t(b) if b else 'null'},estado='{'dudoso' if b else 'sin_barrio'}',fuente='ia' where cid={_t(cid)}")
def cerrar():
    js={k:__import__('requests').get(BASE+k,timeout=60).text for k in('motor.mjs','partes.mjs','resumen.mjs')};os.makedirs('/tmp/cb',exist_ok=True)
    for k,v in js.items():open('/tmp/cb/'+k,'w').write(v)
    c=E_['config'];json.dump(E_['M'],open('/tmp/cb/mapa.json','w'))
    for d in E_['dias']:
        n=_q(f"select public.recontar('{d}') n")[0]['n'];J=[];
        while True:
            p=_q(f"select fecha::text,barrio,tipo,manzanas,pesos,orden from public.jugadas where fecha>='{c['mes']}-01' and fecha<='{d}' order by fecha,orden limit 1000 offset {len(J)}");J+=p
            if len(p)<1000:break
        ev=_q(f"select fecha::text,titulo,texto,paso,regla,efecto,serio,final from public.eventos where fecha>='{c['mes']}-01' and fecha<='{d}'")
        json.dump(dict(dia=str(d),jugadas=J,eventos=ev),open('/tmp/cb/datos.json','w'));r=subprocess.run(['node','/tmp/cb/resumen.mjs'],capture_output=True,text=True)
        if r.returncode:raise RuntimeError(r.stderr[-400:])
        S=json.loads(r.stdout);S['comentarios']=_q(f"select count(*) leidos,count(*) filter(where estado='voto') votos,count(*) filter(where estado='repetido') repetidos,count(*) filter(where estado='sin_barrio') sin_barrio,count(*) filter(where estado='dudoso') dudosos from public.comentarios where fecha='{d}'")[0]
        S['mas_likes']=_q(f"select texto,likes from public.comentarios where fecha='{d}' order by likes desc,creado limit 8")
        _q(f"update public.lecturas set resumen={_t(json.dumps(S,ensure_ascii=False))}::jsonb where fecha='{d}'");print(d,'votos',n)
        if d==E_['dias'][-1]:print('RESULTADO',json.dumps(S,ensure_ascii=False));print('MAÑANA (solo para no contradecirlo, es secreto)',json.dumps(_q(f"select efecto->>'tipo' efecto from public.eventos where fecha='{d+dt.timedelta(days=1)}'"),ensure_ascii=False))
def textos(n=60):
    """comentarios con contenido, para los días en que el video cuenta lo que escribió la gente (sin usuarios)"""
    for r in _q(f"select texto,likes from public.comentarios where fecha='{E_['dias'][-1]}' and length(texto)>18 order by likes desc,length(texto) desc limit {n}"):print(f"{r['likes']}|{re.sub(chr(10),' ',r['texto'])[:220]}")
def ultimo():
    """vuelve a mostrar los datos de la última lectura"""
    r=_q("select fecha::text,completa,resumen from public.lecturas order by fecha desc limit 1");print('RESULTADO',json.dumps(r[0] if r else None,ensure_ascii=False))
