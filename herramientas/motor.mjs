// Reglas de Conquistá Bahía. La unidad es la esquina: 4 por manzana (ver partes.js). El campo `manzanas` de una jugada cuenta esquinas.
// El mapa siempre se recalcula desde cero con las jugadas y los eventos guardados.
// jugada: {fecha:'2027-01-04', barrio:'Villa Mitre', tipo:'votos'|'aporte', manzanas:12, orden:1}
// evento: {fecha, efecto:{tipo:'doble'|'regalo'|'escudo'|'apagon'|'viento'|'ninguno', barrios:[...], chicos:10, n:3, dx, dy}}
export function crearMotor(M) {
  const NB = M.barrios.length, NM = M.duenio.length;
  const id = Object.fromEntries(M.barrios.map((b, i) => [b.n, i]));
  const norm = s => String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();
  const buscar = {};
  M.barrios.forEach((b, i) => buscar[norm(b.n)] = i);
  for (const a in M.alias) buscar[norm(a)] = id[M.alias[a]];
  const centro = M.cen || M.geo.map(g => {
    let x = 0, y = 0, sx = 0, sy = 0, n = g.length / 2;
    for (let i = 0; i < g.length; i += 2) { x += g[i]; y += g[i + 1]; sx += x; sy += y; }
    return [sx / n, sy / n];
  });
  const inicio = new Array(NB).fill(0);
  M.duenio.forEach(d => inicio[d]++);

  function calcular(jugadas, eventos) {
    const due = M.duenio.slice(), cant = inicio.slice(), movs = [], votos = new Array(NB).fill(0), aportes = new Array(NB).fill(0);
    const tiene = Array.from({ length: NB }, () => new Set()); due.forEach((b, m) => tiene[b].add(m));
    const evPor = {}, dias = new Set(); let dia = '';
    for (const e of eventos) { (evPor[e.fecha] ??= []).push(e); if (e.efecto?.tipo === 'regalo') dias.add(e.fecha); }
    const porDia = {};
    for (const j of jugadas) { (porDia[j.fecha] ??= []).push(j); dias.add(j.fecha); }
    const dist = (m, b) => (centro[m][0] - M.barrios[b].c[0]) ** 2 + (centro[m][1] - M.barrios[b].c[1]) ** 2;

    function conquistar(b, escudo, viento) {
      let mejor = -1, d0 = Infinity, alt = -1, d1 = Infinity;
      for (const m of tiene[b]) {
        for (const v of M.vec[m]) {
          if (due[v] === b || escudo.has(due[v])) continue;
          const d = dist(v, b);
          if (viento && (centro[v][0] - M.barrios[b].c[0]) * viento.dx + (centro[v][1] - M.barrios[b].c[1]) * viento.dy <= 0) { if (d < d1) { d1 = d; alt = v; } continue; }
          if (d < d0) { d0 = d; mejor = v; }
        }
      }
      if (mejor < 0) mejor = alt;
      if (mejor < 0 && !cant[b]) for (let m = 0; m < NM; m++) if (M.duenio[m] === b && !escudo.has(due[m]) && dist(m, b) < d0) { d0 = dist(m, b); mejor = m; }
      if (mejor < 0) return false;
      movs.push({ m: mejor, de: due[mejor], a: b, f: dia });
      tiene[due[mejor]].delete(mejor); tiene[b].add(mejor); cant[due[mejor]]--; cant[b]++; due[mejor] = b;
      return true;
    }

    for (const f of [...dias].sort()) {
      dia = f;
      const ev = (evPor[f] || []).map(e => {
        const x = e.efecto || {}, s = new Set((x.barrios || []).map(n => buscar[norm(n)]).filter(n => n != null));
        if (x.chicos) M.barrios.map((_, i) => i).sort((a, b) => cant[a] - cant[b] || a - b).slice(0, x.chicos).forEach(i => s.add(i));
        return { ...x, s };
      });
      const escudo = new Set(ev.filter(e => e.tipo === 'escudo').flatMap(e => [...e.s]));
      const viento = ev.find(e => e.tipo === 'viento');
      for (const e of ev) if (e.tipo === 'regalo') for (const b of e.s) for (let i = 0; i < (e.n || 1); i++) conquistar(b, escudo, viento);
      for (const j of (porDia[f] || []).sort((a, b) => (a.orden || 0) - (b.orden || 0))) {
        const b = buscar[norm(j.barrio)]; if (b == null) continue;
        let n = Math.min(500, Math.max(0, Math.floor(j.manzanas) || 0));
        if (j.tipo === 'aporte') aportes[b] += n;           // un aporte vale siempre lo mismo: los eventos no lo cambian
        else {
          votos[b] += n;
          if (ev.some(e => e.tipo === 'apagon' && e.s.has(b))) continue;
          if (ev.some(e => e.tipo === 'doble' && (!e.s.size || e.s.has(b)))) n *= 2;
        }
        for (let i = 0; i < n; i++) if (!conquistar(b, escudo, viento)) break;
      }
    }
    return { due, cant, movs, votos, aportes, inicio };
  }
  return { calcular, buscar: s => buscar[norm(s)], centro, inicio };
}
