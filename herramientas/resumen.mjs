// Datos del video de las 21:00: qué cambió hoy y cómo quedó el mes. Todo sale de las reglas del juego, nada inventado.
import{readFileSync as L}from'node:fs';import{crearMotor}from'./motor.mjs';import{dividir}from'./partes.mjs';
const j=f=>JSON.parse(L(new URL(f,import.meta.url))),D=j('./datos.json'),M=dividir(j('./mapa.json')),E=crearMotor(M),N=b=>M.barrios[b].n;
const A=E.calcular(D.jugadas.filter(x=>x.fecha<D.dia),D.eventos.filter(x=>x.fecha<D.dia)),B=E.calcular(D.jugadas,D.eventos),I=B.inicio,all=[...M.barrios.keys()];
const tabla=R=>all.map(b=>({b,s:R.cant[b]-I[b],n:R.cant[b]})).sort((x,y)=>y.s-x.s||y.n-x.n||x.b-y.b),TA=tabla(A),TB=tabla(B),pA=Object.fromEntries(TA.map((q,i)=>[q.b,i+1])),pB=Object.fromEntries(TB.map((q,i)=>[q.b,i+1]));
const hubo=A.movs.length>0,dia=all.map(b=>({barrio:N(b),neto:B.cant[b]-A.cant[b]})),votos={};let don=0,donMes=0;for(const x of D.jugadas){if(x.tipo==='aporte'){donMes+=x.pesos;if(x.fecha===D.dia)don+=x.pesos}else if(x.fecha===D.dia){const n=N(E.buscar(x.barrio));votos[n]=(votos[n]||0)+x.manzanas}}
const hoy=B.movs.filter(m=>m.f===D.dia),peleas={};for(const m of hoy){const k=N(m.a)+' le sacó a '+N(m.de);peleas[k]=(peleas[k]||0)+1}
const orden=(o,n)=>Object.entries(o).sort((x,y)=>y[1]-x[1]).slice(0,n);
const ev=D.eventos.find(e=>e.fecha===D.dia);
// a quién le tocó el evento y cómo le fue: es lo que une el resultado con lo que pasó en el día
const x=ev?.efecto||{},toca=new Set((x.barrios||[]).map(E.buscar).filter(b=>b!=null));if(x.chicos)[...all].sort((a,b)=>A.cant[a]-A.cant[b]||a-b).slice(0,x.chicos).forEach(b=>toca.add(b));
const alcanzados=[...toca].map(b=>({barrio:N(b),votos:votos[N(b)]||0,neto:B.cant[b]-A.cant[b]})).sort((a,b)=>b.neto-a.neto);
console.log(JSON.stringify({dia:D.dia,evento:ev?{titulo:ev.titulo,que_paso:ev.texto,cuando:ev.paso,regla:ev.regla,efecto:x.tipo,alcanza:toca.size?alcanzados:x.tipo&&x.tipo!=='ninguno'?'a todos':'sin efecto',serio:!!ev.serio,final:!!ev.final}:null,mas_votados_hoy:orden(votos,8),ganaron_hoy:dia.filter(x=>x.neto>0).sort((x,y)=>y.neto-x.neto).slice(0,5),perdieron_hoy:dia.filter(x=>x.neto<0).sort((x,y)=>x.neto-y.neto).slice(0,5),batallas:orden(peleas,5),
 podio_mes:TB.slice(0,5).filter(q=>q.s>0).map((q,i)=>({puesto:i+1,barrio:N(q.b),sumo_en_el_mes:q.s,tiene:q.n,puesto_ayer:hubo?pA[q.b]:null})),cambio_de_lider:hubo&&TA[0].b!==TB[0].b?{antes:N(TA[0].b),ahora:N(TB[0].b)}:null,mas_subio:hubo?all.map(b=>({barrio:N(b),de:pA[b],a:pB[b]})).filter(x=>x.de>x.a&&x.a<=30).sort((x,y)=>(y.de-y.a)-(x.de-x.a))[0]||null:null,distancia_1_y_2:TB[0].s-TB[1].s,esquinas_que_cambiaron_hoy:hoy.length,donado_hoy:don,donado_mes:donMes}));
