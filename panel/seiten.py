"""Seiteninhalte des Panels — Aktivität, Ablauf & Prompt, Einstellungen.

Nur Inhalt: das Gerüst (Titelleiste, Navigation) kommt aus `huelle.py`, das Aussehen aus C22.
Die Seiten laden ihre Daten per JSON-API nach; die Entscheidungen (Filtern, Zählen, Blättern,
Typumwandlung) stehen getestet in `kern.py`, hier wird nur dargestellt.

Klassen im JavaScript stehen immer in doppelten Anführungszeichen (class=, dann "), damit
`tests/test_c22_klassen.py` sie gegen das C22-Pack prüfen kann.
"""
from __future__ import annotations

from huelle import abschnitt, dialog, e, kopf, symbol, u
from kern import GEHEIM_FELDER

# Die fünf Kennzahlen: Art (wie kern.log_art), Titel, Symbol, Badge-Variante.
ARTEN = [
    ("klassifiziert", "Klassifiziert", "circle-check", "success"),
    ("ocr", "OCR gelesen", "file-text", "info"),
    ("repariert", "Repariert", "refresh-ccw", "secondary"),
    ("fehler", "Fehler", "circle-alert", "destructive"),
    ("pruefen", "Prüfen", "triangle-alert", "warning"),
    ("uebersprungen", "Übersprungen", "clock", "outline"),
]

# Gemeinsame Helfer für alle Seiten: Escapen, JSON holen/senden, einfaches Markdown.
_JS_GRUND = r"""
function txt(v){return String(v==null?'':v).replace(/[<>&"]/g,c=>({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;'}[c]))}
async function holen(u,o){const r=await fetch((u[0]==='/'?PL_BASIS:'')+u,o);if(!r.ok)throw new Error(r.status+' '+(await r.text()).slice(0,200));return r.json()}
function senden(u,body){return holen(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})}
// Markdown, wie ihn Mistral-OCR liefert: Überschriften, Tabellen, Listen, Fettdruck. Erst escapen,
// dann auszeichnen — der Text kommt aus einem fremden Dokument und darf kein HTML einschleusen.
function md(roh){
  const zeilen=txt(roh||'').split('\n'); let h='', tab=[], liste=[];
  const inline=s=>s.replace(/\*\*([^*]+)\*\*/g,'<b>$1</b>');
  const tabZu=()=>{ if(!tab.length) return; const z=tab.filter(t=>!/^\s*\|?\s*:?-{2,}/.test(t));
    h+='<div class="overflow-x-auto"><table class="table"><tbody>'+z.map(t=>'<tr>'+t.replace(/^\s*\||\|\s*$/g,'').split('|')
      .map(c=>'<td>'+inline(c.trim())+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>'; tab=[]; };
  const listeZu=()=>{ if(!liste.length) return; h+='<ul class="space-y-1">'+liste.map(l=>'<li>• '+inline(l)+'</li>').join('')+'</ul>'; liste=[]; };
  for(const z of zeilen){
    if(/^\s*\|/.test(z)){ listeZu(); tab.push(z); continue; } tabZu();
    const m=z.match(/^\s*[-*]\s+(.*)/); if(m){ liste.push(m[1]); continue; } listeZu();
    const u=z.match(/^(#{1,6})\s+(.*)/);
    if(u) h+='<p class="mt-3 font-semibold">'+inline(u[2])+'</p>';
    else if(z.trim()) h+='<p>'+inline(z)+'</p>';
  }
  tabZu(); listeZu(); return h;
}
"""


# Schritte: EINE Darstellung für den Ablauf (Vorlage, bearbeitbar) und den Lauf eines Dokuments
# (echte Werte). Jeder Schritt: Nummer, Art (Paperless/Schritt/KI/Entscheidung als Wort, keine
# Sonderformen), Titel, Regeln „wenn … → …", und zum Aufklappen Eingabe und Ausgabe — bei KI-
# Schritten der Prompt und die Antwort.
_JS_SCHRITTE = r"""
const CHEV=%CHEV%, CHEVK=%CHEVK%, SYMA=%SYMA%, SYME=%SYME%, SYM=%SYM%, SYMG=%SYMG%, SYMK=%SYMK%;
const ART={paperless:['Paperless','info','inbox'],code:['paperlaiss','outline','settings-2'],ki:['KI','','bot'],ocr:['Mistral-OCR','','file-text'],entscheidung:['Entscheidung','outline','git-branch'],grenze:['','','']};
// Eingesetzte Werte und Platzhalter farbig hinterlegt — so sieht man, was fest im Prompt steht
// und was je Dokument eingesetzt wird (Muster aus Prompt-Editoren wie Langfuse).
const MARK='rounded-sm bg-info/10 px-1 text-info';
const markiere=h=>h.replace(/‹[^›]*›/g,m=>'<span class="'+MARK+'">'+m+'</span>');
// Lesbar statt Code: Text mit Absätzen und Zeilenumbrüchen in normaler Schrift, Objekte als Tabelle.
function prosa(t){
  const abs=String(t||'').trim().split(/\n\s*\n/).map(a=>'<p>'+markiere(txt(a)).replace(/\n/g,'<br>')+'</p>').join('');
  return '<div class="grid max-h-96 gap-2 overflow-y-auto leading-relaxed">'+(abs||'<p>—</p>')+'</div>';
}
// Stücke aus classify.py: [Text, eingesetzt als …, nur wenn …]. Fester Text normal, Eingesetztes
// hinterlegt; ein Block, der nur manchmal kommt, bekommt seine Bedingung als kleine Zeile davor.
function teileHtml(T,PL){
  let aus='', w0=null;
  for(const [t,v,w] of (T||[])){
    if(w&&w!==w0) aus+='<span class="text-muted-foreground text-xs">'+txt(w)+'</span><br>';
    w0=w||null;
    const h=txt(t).replace(/\n/g,'<br>');
    if(!v){ aus+=h; continue; }
    const pl=PL&&PL[v];
    // Angehängter fester Text (etwa die Feld-Anweisung): beschriftet, aber nicht hinterlegt.
    if(!pl&&PL){ aus+='<br><span class="text-muted-foreground text-xs">'+txt(v)+'</span><br>'+h; continue; }
    // Leerer Platzhalter (etwa {TAGBLOCK} bei ausgeschaltetem Tagging): sagen, dass hier nichts kommt.
    if(!t.trim()){ aus+='<span class="text-muted-foreground text-xs">[{'+txt(v)+'} leer]</span> '; continue; }
    aus+='<span class="'+MARK+'" title="'+txt(pl?'{'+v+'} — '+pl:v)+'">'+h+'</span>';
  }
  return '<div class="max-h-96 overflow-y-auto leading-relaxed">'+(aus||'—')+'</div>';
}
function wertText(v){ if(v===null||v===undefined) return '<span class="text-muted-foreground">leer</span>';
  if(Array.isArray(v)) return v.length?v.map(x=>txt(typeof x==='object'?JSON.stringify(x):x)).join(', '):'<span class="text-muted-foreground">keine</span>';
  if(typeof v==='object') return txt(JSON.stringify(v)); if(typeof v==='boolean') return v?'ja':'nein'; return txt(v); }
function tabelle(obj,kopf){
  const zeilen=[]; const rein=(o,vor)=>{ for(const [k,v] of Object.entries(o||{})){
      if(v&&typeof v==='object'&&!Array.isArray(v)) rein(v,vor+k+' · '); else zeilen.push([vor+k,v]); } };
  rein(obj,'');
  if(!zeilen.length) return '<p class="text-muted-foreground">—</p>';
  return '<div class="overflow-x-auto"><table class="table" data-wrap><thead><tr><th>'+txt((kopf||['Feld','Wert'])[0])+'</th><th>'+txt((kopf||['Feld','Wert'])[1])+'</th></tr></thead><tbody>'+
    zeilen.map(([k,v])=>'<tr><td class="whitespace-nowrap font-medium">'+txt(k)+'</td><td>'+wertText(v)+'</td></tr>').join('')+'</tbody></table></div>';
}
// Eingabe und Ausgabe als eigene, abgesetzte Kästen mit farbigem Etikett — wie die Input-/Output-
// Bereiche in Trace-Ansichten (Langfuse, n8n), statt schlichter Aufklapp-Zeilen.
function klapp(titel,inhalt,offen){
  const m=/^(Eingabe|Ausgabe)(?: — )?(.*)$/.exec(titel), art=m?m[1]:'', rest=m?m[2]:titel;
  const etikett=art?'<span class="badge" data-variant="'+(art==='Eingabe'?'info':'success')+'">'+art+'</span>':'';
  // Die ersten drei Zeilen stehen immer da; ist mehr Text da, blendet C22 ihn nach unten aus und zeigt den Knopf.
  return '<div class="min-w-0 rounded-lg border bg-background/70">'+
    '<div class="flex items-center gap-3 px-4 py-3 font-medium">'+etikett+'<span>'+txt(rest)+'</span></div>'+
    '<div class="text-clamp min-w-0 border-t p-4" data-lines="3"'+(offen?' data-open':'')+'>'+
    '<div class="min-w-0 leading-relaxed" data-clamp-body><div class="grid min-w-0 gap-3">'+inhalt+'</div></div>'+
    '<button type="button" class="btn w-fit" data-variant="ghost" data-size="sm" data-clamp-toggle aria-expanded="false" data-more="… mehr anzeigen" data-less="weniger anzeigen" hidden>… mehr anzeigen</button></div></div>';
}
function schritt(o){
  // Auslöser oben (jeder mit Symbol) und Ende unten (Haken oder Kreuz), mit Luft zum Rand.
  const pille=(sym,t)=>'<div class="flex items-center gap-3 rounded-full border bg-muted px-6 py-3 text-base font-semibold shadow-md">'+sym+txt(t)+'</div>';
  if(o.art==='grenze'&&o.ende) return '<div class="flex justify-center mb-6">'+pille(SYME[o.fehler?'x':'check'],o.titel)+'</div>';
  if(o.art==='grenze') return '<div class="flex flex-col items-center gap-3 pt-6"><span class="text-muted-foreground text-base">Auslöser</span>'+
    '<div class="flex flex-wrap justify-center gap-3">'+o.ausloeser.map(a=>pille(SYMA[a[0]]||'',a[1])).join('')+'</div></div>';
  const a=ART[o.art]||['',''];
  // Symbol GETRENNT vom Chip und größer — im Chip war es zu klein, um etwas zu sagen.
  const badge=(SYMG[a[2]]||'')+'<span class="badge"'+(a[1]?' data-variant="'+a[1]+'"':'')+'>'+a[0]+'</span>';
  const erg=o.ergebnis?'<span class="badge" data-variant="'+(o.variante||'outline')+'">'+txt(o.ergebnis)+'</span>':'';
  // Regeln als Tabelle „Wenn → Dann" in normaler Schrift — Plaketten mit Text waren schwer zu lesen.
  const regeln=(o.regeln||[]).length?'<div class="overflow-x-auto"><table class="table" data-wrap><thead><tr><th>Wenn</th><th>Dann</th></tr></thead><tbody>'+
    o.regeln.map(r=>'<tr><td>'+txt(r[0])+'</td><td>'+r[1]+'</td></tr>').join('')+'</tbody></table></div>':'';
  const stand=(o.stand||[]).length?'<p class="text-muted-foreground text-xs">Aktuell: '+o.stand.map(x=>txt(x[0])+' <b>'+txt(x[1])+'</b>').join(' · ')+'</p>':'';
  // min-w-0: ein Grid-Kind ist sonst so breit wie sein längster Inhalt, Code liefe aus der Karte.
  const klappen=(o.klappen||[]).length?'<div class="grid min-w-0 gap-3">'+o.klappen.map(k=>klapp(k[0],k[1],k[2])).join('')+'</div>':'';
  return '<div class="card bg-muted shadow-md"'+(o.id?' id="k-'+o.id+'"':'')+'><header class="flex flex-wrap items-center justify-between gap-3">'+
    '<h3 class="flex items-center gap-3 text-sm font-semibold">'+badge+txt(o.titel)+'</h3>'+
    '<div class="flex items-center gap-2">'+erg+(o.knopf||'')+'</div></header>'+
    '<section class="grid min-w-0 gap-4">'+(o.was?'<p class="text-muted-foreground">'+o.was+'</p>':'')+(o.text?'<p>'+o.text+'</p>':'')+regeln+stand+klappen+'</section></div>';
}
// Ein Schritt ist ein Container um alles, was zu ihm gehört: aufeinanderfolgende Einträge mit
// derselben Phase werden zu einem nummerierten Schritt zusammengefasst. Die Pfeile zeichnet C22 (ol.flow).
function kette(liste){
  const liste_html=teile=>'<ol class="flow">'+teile.map(t=>'<li>'+t+'</li>').join('')+'</ol>';
  const gruppen=[];
  for(const o of liste){ const g=gruppen[gruppen.length-1];
    if(o.phase&&g&&g.phase===o.phase) g.teile.push(o); else gruppen.push({phase:o.phase,teile:[o]}); }
  let n=0;
  return liste_html(gruppen.flatMap(g=>{
    if(!g.phase) return g.teile.map(schritt);
    return '<div class="card shadow-md"><header><h2 class="flex items-center gap-3 text-base font-semibold">'+
      '<span class="text-muted-foreground tabular-nums">'+(++n)+'</span>'+txt(g.phase)+'</h2></header>'+
      '<section class="grid min-w-0">'+liste_html(g.teile.map(schritt))+'</section></div>';
  }));
}
"""


# ---------------------------------------------------------------- Aktivität
def aktivitaet() -> str:
    karten = "".join(
        f'<button type="button" class="card min-w-0 flex-1 cursor-pointer text-left hover:border-ring" data-size="sm" '
        f'data-art="{art}" onclick="setzeFilter({{art:\'{art}\'}})">'
        f'<header><h2 class="flex items-center gap-2">{symbol(sym, "size-4")}{titel}</h2></header>'
        f'<section><span class="text-2xl font-semibold tabular-nums" id="kz-{art}">…</span></section></button>'
        for art, titel, sym, _ in ARTEN)
    manuell = (
        '<form class="flex items-center gap-2" onsubmit="event.preventDefault();anstossen(this.doc.value,\'classify\')">'
        '<input class="input w-28" name="doc" inputmode="numeric" placeholder="Dok-ID" aria-label="Dokument-ID">'
        f'<button class="btn" data-size="sm" type="submit">{symbol("refresh-ccw")}Neu klassifizieren</button>'
        f'<button class="btn" data-variant="outline" data-size="sm" type="button" '
        f'onclick="anstossen(this.form.doc.value,\'ocr\')">{symbol("file-text")}mit OCR</button></form>')
    filterleiste = (
        '<div id="filter" class="mt-6 flex flex-wrap items-center gap-2" hidden>'
        '<span class="text-muted-foreground text-sm">Gefiltert:</span><span id="filter-text" class="badge" data-variant="secondary"></span>'
        f'<button type="button" class="btn" data-variant="outline" data-size="sm" onclick="history.back()">'
        f'{symbol("chevron-left")}Zurück</button>'
        f'<button type="button" class="btn" data-variant="ghost" data-size="sm" onclick="setzeFilter({{}})">'
        f'{symbol("funnel-x")}Filter aufheben</button></div>')
    tabelle = (
        '<div class="overflow-x-auto"><table class="table"><thead><tr>'
        '<th>Zeit</th><th>Dokument</th><th>Ereignis</th><th>Korrespondent</th><th>Typ</th><th>Hinweis</th>'
        '</tr></thead><tbody id="zeilen"><tr><td colspan="6" class="text-muted-foreground">lädt…</td></tr></tbody></table></div>'
        '<nav id="seiten" role="navigation" aria-label="Seitennavigation" data-pagination '
        'class="mt-4 flex w-full justify-center"></nav>')
    lauf = dialog("lauf", "Lauf", '<div id="lauf-schritte" class="grid gap-3"></div>')
    arten_js = "{" + ",".join(f"'{a}':['{t}','{v}']" for a, t, _, v in ARTEN) + ",'trockenlauf':['Trockenlauf','outline'],'hinweis':['Hinweis','outline'],'vorschlag':['Vorschlag','outline']}"
    return (
        kopf("Aktivität", "Was der Klassifizierer getan hat. Kästen und Verlauf filtern, eine Zeile öffnet den Lauf.",
             manuell)
        + '<div id="laufend" class="mb-4"></div>'
        # Eine Reihe mit fünf: min-w-0 statt Mindestbreite (sonst bricht die fünfte um).
        + f'<div class="flex gap-4">{karten}</div>'
        + abschnitt("Verlauf (60 Tage) — Klick auf einen Tag filtert", '<div id="verlauf" class="w-full"></div>')
        + filterleiste
        + abschnitt("Einträge", tabelle, '<span id="anzahl" class="text-muted-foreground text-sm"></span>')
        + lauf
        + "<script>" + _JS_GRUND + _JS_SCHRITTE_FERTIG + "const ARTEN=" + arten_js + ";" + _JS_AKTIVITAET + "</script>"
    )


_JS_AKTIVITAET = r"""
let F=Object.fromEntries(new URLSearchParams(location.search)); let TYPEN={};
function setzeFilter(neu, ersetzen){
  const f={...neu}; if(!('seite' in neu)) delete f.seite;
  const q=new URLSearchParams(Object.entries(f).filter(([k,v])=>v!=null&&v!=='')).toString();
  // Filter landen in der Adresse: „Zurück" im Browser und der Zurück-Knopf heben sie wieder auf.
  (ersetzen?history.replaceState:history.pushState).call(history,f,'',q?'?'+q:location.pathname);
  F=f; laden();
}
window.addEventListener('popstate',()=>{F=Object.fromEntries(new URLSearchParams(location.search));laden()});
const ART_SYM={klassifiziert:'circle-check',ocr:'file-text',repariert:'refresh-ccw',fehler:'circle-alert',pruefen:'triangle-alert',uebersprungen:'clock',trockenlauf:'eye',hinweis:'info'};
function badge(art){const a=ARTEN[art]||[art,'outline'];return '<span class="flex items-center gap-2">'+(SYMK[ART_SYM[art]]||'')+'<span class="badge" data-variant="'+a[1]+'">'+txt(a[0])+'</span></span>'}
async function laden(){
  const q=new URLSearchParams({...F}); let d;
  try{ d=await holen('/api/aktivitaet?'+q); }catch(e){ document.getElementById('zeilen').innerHTML='<tr><td colspan="6">'+txt(e.message)+'</td></tr>'; return; }
  TYPEN=d.typen||TYPEN;
  for(const [a,n] of Object.entries(d.kennzahlen)){const el=document.getElementById('kz-'+a); if(el) el.textContent=n;}
  document.querySelectorAll('[data-art]').forEach(k=>k.classList.toggle('border-primary',k.dataset.art===F.art));
  const teile=[]; if(F.art) teile.push((ARTEN[F.art]||[F.art])[0]); if(F.tag) teile.push(F.tag); if(F.doc) teile.push('Dokument '+F.doc);
  document.getElementById('filter').hidden=!teile.length; document.getElementById('filter-text').textContent=teile.join(' · ');
  document.getElementById('anzahl').textContent=d.gesamt+' Einträge';
  const tb=document.getElementById('zeilen');
  tb.innerHTML = d.eintraege.length ? d.eintraege.map(e=>{
    const typ = e.typ ? (TYPEN[e.typ]||e.typ) : '';
    const korr = e.korrespondent ? txt(e.korrespondent)+(e.korrespondent_neu?' <span class="badge" data-variant="warning">neu</span>':'') : '';
    const hinweis = e.ocr ? 'mit OCR' : (e.art==='fehler'||e.art==='pruefen'||e.art==='hinweis'||e.art==='ocr'||e.art==='uebersprungen' ? txt(e.text.replace(/^\S+\s+\d+:?\s*\|?\s*/,'')).slice(0,90) : '');
    return '<tr class="cursor-pointer hover:bg-muted" onclick="lauf('+(e.doc||0)+')">'+
      '<td class="whitespace-nowrap tabular-nums text-muted-foreground">'+txt(e.ts)+'</td>'+
      '<td class="tabular-nums">'+(e.doc?'#'+e.doc:'—')+'</td><td>'+badge(e.art)+'</td>'+
      '<td>'+korr+'</td><td>'+txt(typ)+'</td><td class="text-muted-foreground text-sm">'+hinweis+'</td></tr>';
  }).join('') : '<tr><td colspan="6" class="text-muted-foreground">Keine Einträge für diesen Filter.</td></tr>';
  seiten(d.seite,d.seiten);
}
function seiten(s,n){
  const nav=document.getElementById('seiten'); if(n<=1){nav.innerHTML='';return;}
  const knopf=(z,t,aktiv)=>'<li><a href="#" class="btn" data-variant="'+(aktiv?'outline':'ghost')+'" data-size="icon"'+(aktiv?' aria-current="page"':'')+
    ' onclick="event.preventDefault();setzeFilter({...F,seite:'+z+'})">'+t+'</a></li>';
  let h='<ul class="flex flex-row items-center gap-1">';
  if(s>1) h+='<li><a href="#" class="btn" data-variant="ghost" onclick="event.preventDefault();setzeFilter({...F,seite:'+(s-1)+'})">Zurück</a></li>';
  const zeig=new Set([1,n,s-1,s,s+1].filter(z=>z>=1&&z<=n)); let vorher=0;
  for(const z of [...zeig].sort((a,b)=>a-b)){ if(z-vorher>1) h+='<li><span class="btn text-muted-foreground" data-variant="ghost" data-size="icon" aria-hidden="true">…</span></li>'; h+=knopf(z,z,z===s); vorher=z; }
  if(s<n) h+='<li><a href="#" class="btn" data-variant="ghost" onclick="event.preventDefault();setzeFilter({...F,seite:'+(s+1)+'})">Weiter</a></li>';
  nav.innerHTML=h+'</ul>';
}
// Verlauf als flache Balkenreihe über die volle Breite. Das C22-Diagramm hat ein festes
// Seitenverhältnis (320×180): voll breit würde es riesig hoch und die Beschriftung überlappte.
// Sonderweg aus C22-Farben (bg-success/info/destructive/muted) — Diagramm mit einstellbarer
// Höhe ist im C22-Backlog gemeldet. Die Höhen sind Daten (style), keine Gestaltung.
const SERIEN=[['klassifiziert','Klassifiziert','success'],['ocr','OCR','info'],['fehler','Fehler','destructive'],['uebersprungen','Übersprungen','muted-foreground']];
// Tage ohne Aufzeichnung bleiben als leere Plätze stehen, damit die Achse immer 60 Tage zeigt.
function verlaufDiagramm(tage){
  return {type:'stacked',height:160,selectable:true,legend:true,
    labels:tage.map(t=>t.tag.slice(8)+'.'+t.tag.slice(5,7)+'.'),
    series:SERIEN.map(([k,n,c])=>({name:n,color:c,data:tage.map(t=>t[k]||0)}))};
}
async function verlauf(){
  let d; try{ d=await holen('/api/verlauf?tage=60'); }catch(e){ return; }
  const tage=d.verlauf||[], el=document.getElementById('verlauf');
  const erster=tage.find(t=>!t.vor_beginn), seit=(erster&&tage[0].vor_beginn)
    ?'<div class="mt-1 text-center text-muted-foreground text-xs">Aufzeichnung seit '+erster.tag.slice(8)+'.'+erster.tag.slice(5,7)+'.'+erster.tag.slice(0,4)+'</div>':'';
  el.innerHTML='<div class="w-full"></div>'+seit;
  const bild=el.firstChild;
  bild.dataset.chart=JSON.stringify(verlaufDiagramm(tage));
  bild.addEventListener('c22:chart-select',e=>{ const t=tage[e.detail.index]; if(t&&!t.vor_beginn) setzeFilter({...F,tag:t.tag}); });
  // Lief c22.js (defer) noch nicht, verdrahtet es beim Start alle [data-chart] selbst.
  if(window.C22) C22.wireChart(bild);
}
async function laufend(){
  try{ const d=await holen('/api/running'); const el=document.getElementById('laufend');
    el.innerHTML=(d.jobs||[]).map(j=>'<span class="badge" data-variant="info">läuft: #'+txt(j.doc||j.id)+' · '+txt(j.stage||'')+' · '+j.dauer+' s</span>').join(' ');
  }catch(e){}
}
async function anstossen(doc,modus){
  doc=String(doc||'').trim(); if(!/^\d+$/.test(doc)) return;
  try{ await senden('/api/reclassify',{doc:doc,mode:modus}); }catch(e){ alert(e.message); }
  laden(); laufend();
}
// ---- Lauf-Dialog: die Schritte dieses Laufs, mit Prompt und Antwort je KI-Aufruf ----
async function lauf(doc){
  if(!doc) return; const dlg=document.getElementById('lauf'), ziel=document.getElementById('lauf-schritte');
  document.getElementById('lauf-titel').textContent='Lauf · Dokument #'+doc;
  ziel.innerHTML='<p class="text-muted-foreground">lädt…</p>'; dlg.showModal();
  let t; try{ t=await holen('/api/trace/'+doc); }catch(e){ ziel.innerHTML='<p>Kein Ablauf gespeichert ('+txt(e.message)+'). Aufgezeichnet wird je Dokument der letzte Lauf.</p>'; return; }
  const o=t.ocr||{}, p0=t.pass0||{}, p1=t.pass1||{}, r=p1.response||{}, k=t.correspondent||{}, w=t.writeback||{};
  const tr=t.trigger||'automatisch (Post-Consume)';
  const trSym=tr.startsWith('KI-Knopf mit')?'message-square':tr.startsWith('KI-Knopf')?'bot':tr.startsWith('Bestands')?'list':tr.startsWith('manuell')?'layout-dashboard':'file-plus';
  const L=[{art:'grenze',ausloeser:[[trSym,tr+(t.ts?' · '+t.ts:'')]]}];
  if(t.hinweis) L.push({phase:'Vorbereiten',art:'code',titel:'Hinweis vom Knopf',text:txt(t.hinweis)});
  // Nur Schritte, die in DIESEM Lauf passiert sind: was fehlt, lief nicht.
  if(o.triggered) L.push({phase:'Text beschaffen',art:'ocr',titel:'OCR — Text neu erkennen',
    ergebnis:o.triggered?(o.error?'OCR-Fehler':o.verworfen?'OCR verworfen':'OCR gelesen'):'Paperless-Text',
    variante:o.error?'destructive':o.triggered?'info':'success',
    text:txt(o.grund||'')+(o.chars?' · '+o.chars+' Zeichen':'')+(o.verworfen?' · '+txt(o.verworfen):'')+(o.error?' · '+txt(o.error):''),
    klappen:o.excerpt?[['Ausgabe — erkannter Text','<div class="grid gap-2">'+md(o.excerpt)+'</div>']]:[]});
  // Seit 2026-09-27: Vorsuche ohne KI (t.vorsuche). Ältere Läufe haben noch Pass 0 (t.pass0).
  const vs=t.vorsuche, vk=Object.entries((vs&&vs.kandidaten)||{});
  if(vs) L.push({phase:'Kandidaten suchen',art:'code',titel:'Mail, Stammdaten und Namen im Text',
    text:(vs.mail?'Mail: '+txt(vs.mail)+'<br>':'')+
      (vk.length?'Kandidaten für Pass 1: '+vk.map(([n,g])=>'<b>'+txt(n)+'</b> ('+g.map(txt).join(', ')+')').join(' · '):'Nichts gefunden — Pass 1 nennt den Absender selbst.')});
  if(t.pass0) L.push({phase:'Kandidaten suchen',art:'ki',titel:'Pass 0 — Absender erkennen (alter Lauf)',ergebnis:p0.vorschlag||'keiner',
    text:'Quelle: '+txt(p0.quelle||'—')+' · Kandidaten: '+((p0.kandidaten||[]).map(txt).join(', ')||'keine'),
    klappen:p0.system?[['Eingabe — Anweisung (System-Prompt)',prosa(p0.system)],['Eingabe — Nachricht',prosa(p0.user||'')],['Ausgabe',tabelle(p0.response||{})]]:[]});
  if(t.pass1) L.push({phase:'Analysieren',art:'ki',titel:'Pass 1 — Dokument analysieren',ergebnis:r.document_type||'kein Typ',variante:r.document_type?'success':'warning',
    text:'Korrespondent: '+txt(r.correspondent||'—')+' · Datum: '+txt(r.document_date||'—')+(r.needs_ocr?' · meldet unlesbaren Text':''),
    klappen:[['Eingabe — Anweisung (System-Prompt)',prosa(p1.system||'—')],['Eingabe — Nachricht',prosa(p1.user||'—')],['Ausgabe',tabelle(r),true]]});
  if(o.nach_pass1) L.push({phase:'Analysieren',art:'entscheidung',titel:'OCR-Nachlauf',ergebnis:o.nachlauf_fehler?'Fehler':o.nachlauf_verworfen?'verworfen':'nachgeholt',
    variante:o.nachlauf_fehler?'destructive':'info',text:txt(o.nach_pass1.join('; '))+(o.nachlauf_verworfen?' · '+txt(o.nachlauf_verworfen):'')});
  const kname=((k.ergebnis||'').match(/'([^']*)'/)||[])[1]||k.vorschlag||'—';
  const kart=(k.ergebnis||'').startsWith('NEU')?'neu angelegt':(k.ergebnis||'').startsWith('exakt')?'bekannt':(k.ergebnis||'').startsWith('zuweisung')?'feste Zuweisung (KI: '+(k.vorschlag||'—')+')':(k.ergebnis||'—');
  if(t.correspondent) L.push({phase:'Korrespondent zuordnen',art:'entscheidung',titel:'Abgleich mit den Korrespondenten',
    text:'Ergebnis: <b>'+txt(kart)+'</b>'+(kname!=='—'?' — '+txt(kname):''),
    klappen:k.pass2&&k.pass2.uebersprungen?[['Pass 2 nicht gefragt — '+txt(k.pass2.uebersprungen),prosa((k.pass2.abgelehnt||[]).join('\n'))]]:
            k.pass2?[['Eingabe — Pass 2'+(k.pass2.im_gespraech?' (angehängt an die Pass-1-Unterhaltung)':''),prosa((k.pass2.system?k.pass2.system+'\n\n':'')+(k.pass2.user||''))],['Ausgabe — Pass 2',tabelle(k.pass2.response||{})]].concat((k.pass2.abgelehnt||[]).length?[['Ausgeschlossen (Namensregel)',prosa(k.pass2.abgelehnt.join('\n'))]]:[]):[]});
  const sd=t.stammdaten;
  if(sd) L.push({phase:'Schreiben',art:'code',titel:'Stammdaten nachtragen'+(sd.trocken?' (Trockenlauf — nur gezeigt)':''),
    text:sd.fehler?'Fehler: '+txt(sd.fehler):
      (Object.keys(sd.geschrieben||{}).length?'Nachgetragen: '+Object.entries(sd.geschrieben).map(([k,v])=>txt(k)+' <b>'+txt(v)+'</b>').join(' · '):'nichts nachzutragen — Felder schon gefüllt oder nichts gefunden')+
      (Object.keys(sd.verworfen||{}).length?'<br>Verworfen: '+Object.entries(sd.verworfen).map(([k,v])=>txt(k)+' ('+txt(v)+')').join(' · '):'')});
  const felder=Object.entries(w.fields_ki||{});
  if(t.writeback||t.error) L.push({phase:'Schreiben',art:'paperless',titel:t.error?'Abgebrochen':'Nach Paperless geschrieben',ergebnis:t.error?'Fehler':(t._stage||'fertig'),variante:t.error?'destructive':'success',
    text:(w.document_type?'Typ: '+txt(w.document_type)+' · ':'')+(felder.length?felder.length+' Felder':'')+((t.repair||[]).length?' · Korrekturrunden: '+t.repair.length:'')+(t.error?' · '+txt(t.error):''),
    klappen:[['Ausgabe — geschrieben',tabelle(w),true]]});
  L.push({art:'grenze',ende:true,fehler:!!t.error,titel:t.error?'Abgebrochen':'Ende'});
  ziel.innerHTML=kette(L);
}
setzeFilter(F,true); verlauf(); laufend(); setInterval(laufend,5000); setInterval(()=>{ if(!document.getElementById('lauf').open) laden(); },30000);
"""





# ---------------------------------------------------------------- Ablauf & Prompt
# Das Diagramm folgt den üblichen Flussdiagramm-Regeln (ISO 5807): EINE Form je Bedeutung,
# Fluss von oben nach unten, Zweige mit „ja"/„nein" beschriftet —
#   Oval        Start / Ende
#   Rechteck    Schritt (Code, kein Modell)
#   Daten       Lesen/Schreiben in Paperless (blau hinterlegt; ISO: Parallelogramm)
#   Raute       Entscheidung
#   KI-Knoten   ein Modellaufruf: EINGABE (Prompt) → Modell → AUSGABE (was zurückkommt)
# Jeder Knoten mit Einstellungen öffnet sie per Klick (wie ein Knoten in n8n). Schlüssel mit
# Punkt liegen verschachtelt (ocr_regeln.max_muell_anteil).
KNOTEN_FELDER = {
    "vorpruefung": ("Schon klassifiziert?", [("enabled", "Klassifizierer aktiv"), ("marker_tag", "Marker-Tag")]),
    "ocr": ("OCR — Text neu erkennen", [("ocr_enabled", "OCR erlaubt"), ("ocr_modus", "OCR-Modus (rescue, scans, immer)"),
                                ("ocr_always", "Immer OCR (kostet; alt, = Modus „immer“)"),
                                ("ocr_model", "OCR-Modell"), ("ocr_min_len", "Mindestlänge (Zeichen)"),
                                ("ocr_regeln.min_schluesselwoerter", "Mindestens bekannte Wörter"),
                                ("ocr_regeln.max_zeichen_je_wort", "Höchstens Zeichen je echtem Wort"),
                                ("ocr_regeln.max_muell_anteil", "Höchstanteil Zeichensalat (0–1)"),
                                ("ocr_regeln.schluesselwoerter", "Bekannte Wörter")]),
    "vorsuche": ("Mail, Stammdaten und Namen im Text", [("mail_from_field", "Feld mit Absender-Mail"),
                                                 ("eigene_kennungen.ustid", "Eigene USt-IDs"),
                                                 ("eigene_kennungen.iban", "Eigene IBANs"),
                                                 ("eigene_kennungen.domains", "Eigene Mail-Domains"),
                                                 ("eigene_kennungen.email", "Eigene Mail-Adressen"),
                                                 ("eigene_kennungen.namen", "Eigene Namen"),
                                                 ("eigene_kennungen.telefon", "Eigene Telefonnummern")]),
    "abgleich": ("Abgleich mit den Korrespondenten", [("korrespondent_beispiele", "Beispielpaare für den Abgleich")]),
    "stammdaten": ("Stammdaten nachtragen", [("stammdaten_erfassen", "Stammdaten erfassen"),
                                             ("eigene_kennungen.ustid", "Eigene USt-IDs"),
                                             ("eigene_kennungen.iban", "Eigene IBANs"),
                                             ("eigene_kennungen.domains", "Eigene Mail-Domains"),
                                             ("eigene_kennungen.email", "Eigene Mail-Adressen")]),
    "pass1": ("Pass 1 — Analyse", [("system_prompt", "System-Prompt (leer = eingebaut; {TYPES}, {TAGBLOCK}/{TAGS})"),
                                   ("eigene_regel", "Regel zum Gegenüber (leer = eingebaut)"),
                                   ("model", "Modell"), ("temperature", "Temperatur"),
                                   ("content_max_len", "Text bis (Zeichen, gesamt)"),
                                   ("content_end_len", "Davon am Ende (Zeichen)")]),
    "nachlauf": ("Text lesbar laut KI?", [("ocr_regeln.nach_ki_meldung", "Wenn die KI unlesbaren Text meldet"),
                                          ("ocr_regeln.wenn_kein_typ", "Wenn kein Dokumenttyp erkannt"),
                                          ("ocr_regeln.wenn_kein_korrespondent", "Wenn kein Korrespondent erkannt")]),
    "schreiben": ("Nach Paperless schreiben", [("titel_setzen", "Titel setzen"),
                                               ("manual_fields", "Felder, die die KI nie anfasst"),
                                               ("reserved_fields", "Reservierte Felder"),
                                               ("tagging_enabled", "KI vergibt Tags"),
                                               ("reserved_tags", "Reservierte Tags"),
                                               ("summary_field", "Feld für die Zusammenfassung"),
                                               ("unsicher_tag", "Tag bei Unsicherheit")]),
    "nachbearbeitung": ("Eigenes Skript danach", [("nachbearbeitung", "Skript-Pfad")]),
}


def ablauf() -> str:
    import json
    editor = dialog("knoten", "Einstellungen", '<div id="knoten-felder" class="grid gap-4"></div>',
                    fuss=('<span id="knoten-meldung" class="text-muted-foreground text-sm"></span>'
                          '<button type="button" class="btn" data-variant="outline" onclick="this.closest(\'dialog\').close()">Abbrechen</button>'
                          '<button type="button" class="btn" onclick="speichern()">Speichern</button>'))
    knoten_js = json.dumps({k: {"titel": t, "felder": f} for k, (t, f) in KNOTEN_FELDER.items()}, ensure_ascii=False)
    return (kopf("Ablauf & Prompt",
                 "Jeder Schritt, den ein Dokument durchläuft — aufklappbar mit Eingabe und Ausgabe, bei der KI mit Prompt "
                 "und Antwortformat. Der Prompt ist hier bearbeitbar.")
            + '<div id="schritte" class="grid gap-3"><p class="text-muted-foreground">lädt…</p></div>' + editor
            + "<script>" + _JS_GRUND + _JS_SCHRITTE_FERTIG + "const KNOTEN=" + knoten_js + ";" + _JS_ABLAUF + "</script>")


_JS_ABLAUF = r"""
let CFG={}, V={}, AKTIV=null;
function wert(pfad){return pfad.split('.').reduce((o,k)=>o==null?undefined:o[k],CFG)}
function an(b){return b?'an':'aus'}
function knopf(id){return '<button type="button" class="btn" data-variant="outline" data-size="sm" onclick="bearbeiten(\''+id+'\')">'+%STIFT%+'Einstellungen</button>'}
function zeichnen(){
  const o=CFG.ocr_regeln||{}, mz=o.min_zeichen??CFG.ocr_min_len;
  const L=[
    {art:'grenze',ausloeser:[['file-plus','nach dem Import (automatisch)'],['bot','KI-Knopf in Paperless'],['message-square','KI-Knopf mit Hinweis'],['layout-dashboard','Panel'],['list','Bestands-Durchlauf']]},
    {phase:'Vorbereiten',art:'paperless',titel:'Dokument laden',
      was:'Holt Titel, Text, Metadaten und Felder des Dokuments über die Paperless-API.'},
    {phase:'Vorbereiten',art:'entscheidung',id:'vorpruefung',titel:'Schon klassifiziert?',knopf:knopf('vorpruefung'),
      was:'Schutz vor doppelter Arbeit: Ein automatischer Lauf bearbeitet jedes Dokument nur einmal.',
      regeln:[['der Klassifizierer ist ausgeschaltet (automatischer Lauf)','Ende'],
              ['automatischer Lauf und das Dokument trägt den Marker-Tag','Ende — schon klassifiziert'],
              ['KI-Knopf oder Panel','immer weiter'],['sonst','weiter']],
      stand:[['Klassifizierer',an(CFG.enabled)],['Marker-Tag',CFG.marker_tag]]},
    {phase:'Text beschaffen',art:'ocr',id:'ocr',titel:'OCR — Text neu erkennen',knopf:knopf('ocr'),
      was:'Texterkennung: <b>'+txt(CFG.ocr_model)+'</b> liest das PDF neu und ersetzt den Text, den Paperless beim Import erkannt hat. '+
          'Das lohnt sich nur, wenn dieser Text schlecht ist — sonst bleibt er.',
      regeln:[['KI-Knopf in Paperless','neu erkennen'],['Modus „immer“ (oder „Immer OCR“ eingeschaltet)','neu erkennen'],
              ['Modus „scans“ und das Original ist ein Scan oder Foto (eine Scan-Seite genügt)','neu erkennen'],
              ['der Text ist kürzer als '+mz+' Zeichen','neu erkennen'],
              ['weniger als '+o.min_schluesselwoerter+' bekannte Wörter im Text','neu erkennen'],
              ['mehr als '+Math.round((o.max_muell_anteil||0)*100)+' % Zeichensalat','neu erkennen'],
              ['sonst','Paperless-Text behalten']],
      stand:[['OCR erlaubt',an(CFG.ocr_enabled)],['OCR-Modus',CFG.ocr_modus||(CFG.ocr_always?'immer':'rescue')],['Immer OCR',an(CFG.ocr_always)]],
      klappen:[['Eingabe — das Dokument','<p>Die PDF-Datei aus Paperless.</p>'],['Ausgabe — der erkannte Text','<p>Text als Markdown, mit Überschriften und Tabellen.</p>']]},
    {phase:'Kandidaten suchen',art:'code',id:'vorsuche',titel:'Mail, Stammdaten und Namen im Text',knopf:knopf('vorsuche'),
      was:'Ohne KI: Kam das Dokument per Mail, zählt die Absender-Mail. Außerdem sucht paperlaiss immer im Text nach den Stammdaten aller Korrespondenten (USt-ID, IBAN, Mail, Domain, Kundennummer) und im Briefkopf nach ihren Namen und Aliasen. Was gefunden wird, geht mit Kontext und Fundstelle als Kandidat an Pass 1.',
      regeln:[['die Absender-Mail passt zu genau einem Korrespondenten','starker Kandidat, keine Zuordnung (Portale!)'],
              ['die Mail kommt von einer eigenen Adresse oder Domain','Weiterleitung — zählt nicht'],
              ['Stammdaten eines Korrespondenten stehen im Text','Kandidat (stärkster Hinweis)'],
              ['alle Wörter eines Namens oder Alias stehen im Briefkopf (erste 1000 Zeichen)','Kandidat (schwächer)'],['der Name ist ein eigener Name (Firma oder Haushalt)','kein Kandidat'],
              ['eigene Kennungen im Text','zählen nie'],['nichts gefunden','Pass 1 nennt den Absender ohne Kandidaten']],
      stand:[['eigene USt-IDs',((CFG.eigene_kennungen||{}).ustid||[]).length],['eigene IBANs',((CFG.eigene_kennungen||{}).iban||[]).length],['eigene Domains',((CFG.eigene_kennungen||{}).domains||[]).length],['eigene Adressen',((CFG.eigene_kennungen||{}).email||[]).length]]},
    {phase:'Analysieren',art:'ki',id:'pass1',titel:'Pass 1 — Dokument analysieren',knopf:knopf('pass1'),
      was:'Die Hauptanfrage: Die KI liest den Text und bestimmt Dokumenttyp, Absender, Datum, Felder, Zusammenfassung und Tags. '+
          'Modell <b>'+txt(CFG.model)+'</b>, Temperatur '+txt(CFG.temperature)+', Text bis '+txt(CFG.content_max_len)+' Zeichen (bei längeren Dokumenten Anfang + die letzten '+txt(CFG.content_end_len??1000)+'). Die Antwort ist per JSON-Schema festgelegt (Dokumenttyp nur aus der Liste).',
      klappen:[['Eingabe — Anweisung (System-Prompt)',promptEditor()],
               ['Eingabe — Nachricht je Dokument',teileHtml(V.nachricht_teile)],
               ['Ausgabe',tabelle({dokumentart:'wie das Dokument sich nennt, frei (z. B. Einverständniserklärung)',document_type:'Dokumenttyp aus der Liste, frei geschrieben und danach zugeordnet (genau, ä = ae, Wortende), sonst die Dokumentart, oder leer',correspondent:'Name des Absenders, oder leer',
                  fields:'je Feld: Wert · leer (löschen) · „BEHALTEN“',document_date:'tatsächliches Dokumentdatum (JJJJ-MM-TT)',
                  summary:'kurze Zusammenfassung',titel_kennung:'was dieses Dokument unterscheidet (Nummer, Zeitraum, Betreff) — für den Titel',tags:'Tags aus der Liste (nur bei aktivem Tagging)',needs_ocr:'ja, wenn der Text unlesbar ist'},['Feld','Bedeutung'])]]},
    {phase:'Analysieren',art:'entscheidung',id:'nachlauf',titel:'Text lesbar laut KI?',knopf:knopf('nachlauf'),
      was:'Meldet die KI unlesbaren Text, wird die OCR nachgeholt und Pass 1 mit dem neuen Text wiederholt — in derselben Unterhaltung.',
      regeln:[['in diesem Lauf lief die OCR schon','weiter — kein zweites Mal'],
              ['die KI meldet unlesbaren Text','OCR nachholen, Pass 1 wiederholen'],
              ['kein Dokumenttyp erkannt','ebenso (wenn eingeschaltet)'],['kein Korrespondent erkannt','ebenso (wenn eingeschaltet)'],
              ['sonst','weiter']],
      stand:[['bei KI-Meldung',an(o.nach_ki_meldung)],['ohne Typ',an(o.wenn_kein_typ)],['ohne Korrespondent',an(o.wenn_kein_korrespondent)]]},
    {phase:'Korrespondent zuordnen',art:'entscheidung',id:'abgleich',titel:'Abgleich mit den Korrespondenten',knopf:knopf('abgleich'),
      was:'Ordnet den Absender aus Pass 1 einem Korrespondenten in Paperless zu — oder legt einen neuen an.',
      regeln:[['ein Korrespondent mit Zuweisung „Exakt“ oder „Regulärer Ausdruck“ trifft den Text','ihn nehmen — vor der KI, ohne Stammdaten'],
              ['der Name aus Pass 1 passt exakt zu einem Korrespondenten','zuordnen'],
              ['ähnliche Korrespondenten, die die Namensregel bestehen','Pass 2: die KI wählt einen davon oder keinen'],
              ['kein ähnlicher Name besteht die Namensregel','ohne zweiten KI-Aufruf neu anlegen'],
              ['Namensregel','Name steckt im anderen (Tippfehler nur bei langen Wörtern) · Personen: Nach- und Vorname gleich · sonst ein seltenes gemeinsames Wort ab 6 Zeichen']],
      klappen:[['Eingabe — Pass 2 (eine weitere Nachricht in der Pass-1-Unterhaltung)',prosa(V.pass2_frage||'')],
               ['Ausgabe — Pass 2',tabelle({match:'exakter Name aus der Liste, oder leer'},['Feld','Bedeutung'])]]},
    {phase:'Schreiben',art:'code',id:'stammdaten',titel:'Stammdaten nachtragen',knopf:knopf('stammdaten'),
      was:'Trägt USt-ID, IBAN, Mail, Domain, Telefon, Adresse und Kundennummer des Absenders beim zugeordneten Korrespondenten nach — aus der Absender-Mail und dem, was Pass 1 unter „absender“ liefert. Im Korrespondenten-Dialog in Paperless steht dann, woher der Wert kommt.',
      regeln:[['das Feld ist leer','füllen'],
              ['Listenfeld (IBAN, Mail, Domain, Telefon, Kundennummer), Korrespondent exakt zugeordnet','neuen Wert anhängen (höchstens 10)'],
              ['Zuordnung nur über Pass 2 (ähnlicher Name)','nichts anhängen, nur leere Felder füllen'],
              ['USt-ID oder Adresse schon gefüllt','bleibt — nie überschreiben; eine andere USt-ID wird als Warnung gemeldet'],
              ['IBAN, USt-ID, Mail, Domain oder Telefon gehört schon einem anderen Korrespondenten','verworfen — Dokument „Prüfen“ (Aktivität, Tag „'+txt(CFG.unsicher_tag||'—')+'“)'],
              ['die USt-ID weicht von der gespeicherten ab','ebenso „Prüfen“'],
              ['Kontext (was das Gegenüber ist) leer','den Satz der KI übernehmen'],['der Wert ist eine eigene Kennung','verworfen'],
              ['USt-ID, IBAN oder Mail hat kein gültiges Format','verworfen'],['Freemail-Adresse (gmail, gmx …)','nur die Adresse, keine Domain'],
              ['die Absender-Mail gehört nicht erkennbar zu diesem Absender (z. B. ein Portal)','Mail und Domain nicht übernehmen'],
              ['die Zuordnung ist unsicher (bestehender behalten)','nichts nachtragen'],['sonst','nachtragen, mit Herkunft']],
      stand:[['Stammdaten erfassen',an(CFG.stammdaten_erfassen!==false)]]},
    {phase:'Schreiben',art:'paperless',id:'schreiben',titel:'Nach Paperless schreiben',knopf:knopf('schreiben'),
      was:'Schreibt das Ergebnis über die API zurück nach Paperless. Lehnt Paperless einen Wert ab, geht die Fehlermeldung in dieselbe KI-Unterhaltung; die KI korrigiert, dann wird erneut geschrieben.',
      text:(CFG.titel_setzen!==false?'Titel („Korrespondent – Dokumentart Kennung“), ':'')+'Typ, Korrespondent, Datum, Felder'+(CFG.tagging_enabled?', Tags':'')+'; Tag „'+txt(CFG.marker_tag)+'“. Nie angefasst: '+((CFG.manual_fields||[]).concat(CFG.reserved_fields||[]).map(txt).join(', ')||'—')+'.'},
    {phase:'Schreiben',art:'code',id:'nachbearbeitung',titel:'Eigenes Skript danach (optional)',knopf:knopf('nachbearbeitung'),
      was:'Optional: Ein eigenes Skript bekommt das Ergebnis, etwa für eine Verknüpfung in ein anderes System.',
      text:CFG.nachbearbeitung?'Eingerichtet: <b>'+txt(CFG.nachbearbeitung)+'</b>':'Nicht eingerichtet.'},
    {art:'grenze',ende:true,titel:'Ende'}];
  const sch=document.getElementById('schritte'); sch.innerHTML=kette(L);
}
async function laden(){
  try{ CFG=await holen('/api/config'); }catch(e){}
  try{ V=await holen('/api/prompt-vorschau'); }catch(e){ V={system:'Vorschau nicht verfügbar: '+e.message}; }
  zeichnen();
}
// Ein Feld statt zwei: die Anweisung so, wie sie an die KI geht, eingesetzte Werte hinterlegt.
// „Bearbeiten“ zeigt die Vorlage darüber; jede Änderung rechnet classify.py sofort neu durch.
function promptEditor(){
  const pl=Object.entries(V.platzhalter||{}).map(([k,b])=>'<span class="'+MARK+'">{'+txt(k)+'}</span> '+txt(b)).join(' · ');
  return '<div class="flex flex-wrap items-center gap-2"><span class="text-muted-foreground text-xs">'+
      (V.eigener_prompt?'Eigener Prompt.':'Eingebauter Prompt.')+' Hinterlegt = wird beim Senden eingesetzt.</span>'+
      '<button type="button" id="p-auf" class="btn ms-auto" data-variant="outline" data-size="sm" onclick="promptAuf()">'+%STIFT%+'Bearbeiten</button></div>'+
    '<div id="p-editor" class="grid gap-2" hidden>'+
      '<textarea class="textarea max-h-96 w-full font-mono" rows="14" id="prompt-vorlage" oninput="promptLive()"></textarea>'+
      '<p class="text-muted-foreground text-xs">Platzhalter: '+pl+'</p>'+
      '<div class="flex flex-wrap items-center gap-2"><button type="button" class="btn" data-size="sm" onclick="promptSpeichern()">Speichern</button>'+
      '<button type="button" class="btn" data-variant="outline" data-size="sm" onclick="promptZu()">Verwerfen</button>'+
      '<button type="button" class="btn" data-variant="ghost" data-size="sm" onclick="promptStandard()">Eingebauten Prompt einsetzen</button>'+
      '<span id="prompt-meldung" class="text-muted-foreground text-sm"></span></div></div>'+
    '<p class="text-muted-foreground text-xs" id="p-titel" hidden>Vorschau — so geht die Anweisung an die KI:</p>'+
    '<div id="p-vorschau">'+teileHtml(V.system_teile,V.platzhalter)+'</div>';
}
function promptAuf(){
  const t=document.getElementById('prompt-vorlage'), k=t.closest('.text-clamp');
  if(k&&!k.hasAttribute('data-open')) k.querySelector(':scope > [data-clamp-toggle]').click();
  t.value=V.vorlage||'';
  document.getElementById('p-editor').hidden=false; document.getElementById('p-titel').hidden=false;
  document.getElementById('p-auf').hidden=true; t.focus();
}
function promptZu(){ zeichnen(); }
function promptStandard(){ const t=document.getElementById('prompt-vorlage'); t.value=V.standard||''; promptLive(); }
let LIVE=null, LIVE_NR=0;
function promptLive(){
  clearTimeout(LIVE); const m=document.getElementById('prompt-meldung'); m.textContent='Vorschau wird gerechnet…';
  LIVE=setTimeout(async()=>{ const nr=++LIVE_NR;
    try{ const r=await senden('/api/prompt-vorschau',{system_prompt:document.getElementById('prompt-vorlage').value});
      if(nr!==LIVE_NR) return;   // eine spätere Eingabe hat schon neu gerechnet
      document.getElementById('p-vorschau').innerHTML=teileHtml(r.system_teile,r.platzhalter); m.textContent='';
    }catch(e){ m.textContent='Vorschau fehlgeschlagen: '+e.message; } },500);
}
async function promptSpeichern(){
  const m=document.getElementById('prompt-meldung');
  let wert=document.getElementById('prompt-vorlage').value;
  if(wert.trim()===(V.standard||'').trim()) wert='';   // unverändert = eingebauter Prompt, keine Kopie ablegen
  try{ const d=await senden('/api/config',{system_prompt:wert});
    m.textContent=(d.uebergangen||[]).length?'übergangen: '+d.uebergangen.join(', '):'gespeichert'; await laden();
  }catch(e){ m.textContent='Fehler: '+e.message; }
}
function feldHtml(pfad,name){
  const v=wert(pfad), id='f-'+pfad.replace(/\W/g,'_');
  if(typeof v==='boolean') return '<div class="field" role="group" data-orientation="horizontal"><input class="input" type="checkbox" role="switch" id="'+id+'"'+(v?' checked':'')+'><label class="label" for="'+id+'">'+txt(name)+'</label></div>';
  let e;
  if(pfad==='system_prompt') e='<textarea class="textarea max-h-96 font-mono" rows="18" id="'+id+'">'+txt(v)+'</textarea>';
  else if(pfad==='eigene_regel') e='<textarea class="textarea max-h-48 font-mono" rows="6" id="'+id+'">'+txt(v??'')+'</textarea>';
  else if(Array.isArray(v)&&v.every(x=>typeof x==='string')) e='<textarea class="textarea max-h-48 font-mono" rows="5" id="'+id+'">'+txt(v.join('\n'))+'</textarea><p class="text-muted-foreground text-sm">Ein Eintrag je Zeile.</p>';
  else if(Array.isArray(v)||(v&&typeof v==='object')) e='<textarea class="textarea max-h-48 font-mono" rows="5" id="'+id+'">'+txt(JSON.stringify(v,null,1))+'</textarea>';
  else if(typeof v==='number') e='<input class="input" type="number" step="any" id="'+id+'" value="'+txt(v)+'">';
  else e='<input class="input" id="'+id+'" value="'+txt(v??'')+'">';
  return '<div class="field" role="group"><label class="label" for="'+id+'">'+txt(name)+'</label>'+e+'</div>';
}
function bearbeiten(id){
  const k=KNOTEN[id]; if(!k) return; AKTIV=id;
  document.getElementById('knoten-titel').textContent=k.titel;
  document.getElementById('knoten-felder').innerHTML=k.felder.map(([p,n])=>feldHtml(p,n)).join('');
  document.getElementById('knoten-meldung').textContent='';
  document.getElementById('knoten').showModal();
}
async function speichern(){
  const k=KNOTEN[AKTIV], body={}, meld=document.getElementById('knoten-meldung');
  try{
    for(const [p] of k.felder){
      const el=document.getElementById('f-'+p.replace(/\W/g,'_')), alt=wert(p); let v;
      if(typeof alt==='boolean') v=el.checked;
      else if(Array.isArray(alt)&&alt.every(x=>typeof x==='string')) v=el.value.split('\n').filter(x=>x.trim()!=='');
      else if(Array.isArray(alt)||(alt&&typeof alt==='object')) v=JSON.parse(el.value||'null');
      else if(typeof alt==='number') v=Number(el.value);
      else v=el.value;
      if(p.includes('.')){ const [a,b]=p.split('.'); body[a]=body[a]||{...(CFG[a]||{})}; body[a][b]=v; } else body[p]=v;
    }
    const d=await senden('/api/config',body);
    meld.textContent=(d.uebergangen||[]).length?'übergangen: '+d.uebergangen.join(', '):'gespeichert';
    await laden(); if(!(d.uebergangen||[]).length) setTimeout(()=>document.getElementById('knoten').close(),500);
  }catch(e){ meld.textContent='Fehler: '+e.message; }
}
laden();
"""



# ---------------------------------------------------------------- Nacharbeit
# Was Menschen nach einem KI-Lauf geändert haben (Backlog T-6). Rechnet nichts: Quoten, Gruppen und
# Fälle kommen fertig aus nacharbeit.auswertung() über /api/nacharbeit.
NACHARBEIT_KZ = [
    ("laeufe", "KI-Läufe", "bot"),
    ("nachgearbeitet", "Nachgearbeitet", "pencil"),
    ("korrekturen", "Korrekturen", "list"),
    ("angefasst", "Von Hand angefasst", "eye"),
]


def nacharbeit() -> str:
    karten = "".join(
        f'<div class="card min-w-0 flex-1" data-size="sm">'
        f'<header><h2 class="flex items-center gap-2">{symbol(sym, "size-4")}{titel}</h2></header>'
        f'<section><span class="text-2xl font-semibold tabular-nums" id="na-{k}">…</span></section></div>'
        for k, titel, sym in NACHARBEIT_KZ)
    zeitraum = (
        '<select class="select w-fit" id="na-tage" aria-label="Zeitraum" onchange="setzeFilter({...F,tage:this.value})">'
        '<option value="30">30 Tage</option><option value="90">90 Tage</option>'
        '<option value="365">1 Jahr</option><option value="0">alles</option></select>'
        f'<button type="button" class="btn" data-variant="outline" data-size="sm" onclick="abgleichen()">'
        f'{symbol("refresh-ccw")}Neu abgleichen</button>'
        f'<button type="button" class="btn" data-variant="outline" data-size="sm" onclick="sollliste()" '
        f'title="Nachgearbeitete Dokumente als Sollliste für eval.py (JSON)">{symbol("arrow-down")}Sollliste</button>')
    filterleiste = (
        '<div id="filter" class="mt-6 flex flex-wrap items-center gap-2" hidden>'
        '<span class="text-muted-foreground text-sm">Gefiltert:</span><span id="filter-text" class="badge" data-variant="secondary"></span>'
        f'<button type="button" class="btn" data-variant="ghost" data-size="sm" onclick="setzeFilter({{tage:F.tage}})">'
        f'{symbol("funnel-x")}Filter aufheben</button></div>')

    def tab(kennung: str, spalten: list[str]) -> str:
        return ('<div class="overflow-x-auto"><table class="table"><thead><tr>'
                + "".join(f"<th>{s}</th>" for s in spalten)
                + f'</tr></thead><tbody id="{kennung}"><tr><td colspan="{len(spalten)}" '
                  f'class="text-muted-foreground">lädt…</td></tr></tbody></table></div>')
    return (
        kopf("Nacharbeit", "Was Menschen nach einem KI-Lauf geändert haben — laut Änderungshistorie von "
             "Paperless, dazu Änderungen ohne Protokoll (Massenbearbeitung, Skripte). Nie angefasste Dokumente zählen als richtig.", zeitraum)
        + '<p id="na-stand" class="text-muted-foreground text-sm mb-4"></p>'
        + f'<div class="flex gap-4">{karten}</div>'
        + filterleiste
        + abschnitt("Je Feld — Klick filtert die Fälle", tab("na-felder", ["Feld", "Korrigiert", "von Läufen", "Quote", "Art"]))
        + abschnitt("Je Korrespondent (ab 2 Läufen)", tab("na-korr", ["Korrespondent", "Läufe", "Nachgearbeitet", "Quote"]))
        + abschnitt("Je Dokumenttyp", tab("na-typ", ["Dokumenttyp", "Läufe", "Nachgearbeitet", "Quote"]))
        + abschnitt("Je Woche", tab("na-woche", ["Woche", "Läufe", "Nachgearbeitet", "Quote"]))
        + abschnitt("Fälle", tab("na-faelle", ["Geändert", "Dokument", "Feld", "KI", "Jetzt", "Wer"]),
                    '<span id="na-anzahl" class="text-muted-foreground text-sm"></span>')
        + "<script>" + _JS_GRUND + _JS_NACHARBEIT + "</script>"
    )


_JS_NACHARBEIT = r"""
let F=Object.fromEntries(new URLSearchParams(location.search)); if(!F.tage) F.tage='90';
function setzeFilter(neu){
  const q=new URLSearchParams(Object.entries(neu).filter(([k,v])=>v!=null&&v!=='')).toString();
  history.pushState(neu,'',q?'?'+q:location.pathname); F={tage:'90',...neu}; laden();
}
window.addEventListener('popstate',()=>{F=Object.fromEntries(new URLSearchParams(location.search)); if(!F.tage) F.tage='90'; laden()});
// Filterwert aus data-Attributen: ein Name mit Apostroph bräche ein onclick mit eingesetztem Text.
function filterAus(el){ setzeFilter({...F,[el.dataset.k]:el.dataset.v}); }
const ART={'geändert':'warning','ergänzt':'info','geleert':'destructive','entfernt':'destructive'};
const leer=n=>'<tr><td colspan="'+n+'" class="text-muted-foreground">Keine Einträge.</td></tr>';
const zahl=v=>'<td class="tabular-nums">'+txt(v)+'</td>';
const quote=v=>'<td class="tabular-nums font-medium">'+txt(v)+' %</td>';
const wert=v=>v===null||v===undefined?'<span class="text-muted-foreground">(unbekannt)</span>':(v===''?'<span class="text-muted-foreground">leer</span>':txt(v));
function gruppe(id,zeilen,schluessel){
  document.getElementById(id).innerHTML=zeilen.length?zeilen.map(z=>
    '<tr class="cursor-pointer hover:bg-muted" data-k="'+schluessel+'" data-v="'+txt(z.name)+'" onclick="filterAus(this)">'+
    '<td>'+txt(z.name)+'</td>'+zahl(z.laeufe)+zahl(z.nachgearbeitet)+quote(z.quote)+'</tr>').join(''):leer(4);
}
let warten=null;
async function laden(){
  document.getElementById('na-tage').value=F.tage;
  let d; try{ d=await holen('/api/nacharbeit?'+new URLSearchParams(F)); }
  catch(e){ document.getElementById('na-stand').textContent=e.message; return; }
  for(const k of ['laeufe','nachgearbeitet','korrekturen','angefasst']){
    const el=document.getElementById('na-'+k); el.textContent=d[k]+(k==='nachgearbeitet'&&d.laeufe?' ('+d.quote+' %)':''); }
  document.getElementById('na-stand').textContent=(d.laeuft?'Abgleich mit Paperless läuft … ':'')+
    (d.stand?'Stand '+d.stand.replace('T',' ').slice(0,16):'Noch kein Abgleich.')+(d.fehler?' · Letzter Abgleich fehlgeschlagen: '+d.fehler:'');
  const teile=[]; if(F.feld) teile.push('Feld '+F.feld); if(F.korrespondent) teile.push(F.korrespondent); if(F.typ) teile.push(F.typ);
  document.getElementById('filter').hidden=!teile.length; document.getElementById('filter-text').textContent=teile.join(' · ');
  // Felder ohne Korrektur nur als Zeile am Ende: sonst verdecken zwanzig Nullen die drei Treffer.
  const mit=d.je_feld.filter(z=>z.korrigiert), ohne=d.je_feld.filter(z=>!z.korrigiert);
  const rest=ohne.length?'<tr><td colspan="5" class="text-muted-foreground text-sm">Ohne Korrektur: '+ohne.map(z=>txt(z.feld)+' ('+z.basis+')').join(', ')+'</td></tr>':'';
  document.getElementById('na-felder').innerHTML=(mit.length||rest)?mit.map(z=>
    '<tr class="cursor-pointer hover:bg-muted" data-k="feld" data-v="'+txt(z.feld)+'" onclick="filterAus(this)">'+
    '<td class="font-medium">'+txt(z.feld)+'</td>'+zahl(z.korrigiert)+zahl(z.basis)+quote(z.quote)+
    '<td><span class="flex flex-wrap gap-1">'+Object.entries(z.arten).map(([a,n])=>'<span class="badge" data-variant="'+(ART[a]||'outline')+'">'+txt(a)+' '+n+'</span>').join('')+'</span></td></tr>').join('')+rest:leer(5);
  gruppe('na-korr',d.je_korrespondent,'korrespondent'); gruppe('na-typ',d.je_typ,'typ');
  document.getElementById('na-woche').innerHTML=d.je_woche.length?d.je_woche.map(z=>
    '<tr><td class="tabular-nums">'+txt(z.woche)+'</td>'+zahl(z.laeufe)+zahl(z.nachgearbeitet)+quote(z.quote)+'</tr>').join(''):leer(4);
  const basis=d.paperless||location.origin;
  document.getElementById('na-anzahl').textContent=d.faelle_gesamt+' Fälle'+(d.faelle_gesamt>d.faelle.length?' (die neuesten '+d.faelle.length+')':'');
  document.getElementById('na-faelle').innerHTML=d.faelle.length?d.faelle.map(f=>
    '<tr><td class="whitespace-nowrap tabular-nums text-muted-foreground">'+txt((f.wann||'').replace('T',' ').slice(0,16))+'</td>'+
    '<td class="whitespace-nowrap"><a class="underline" href="'+txt(basis)+'/documents/'+f.doc+'/details" target="_blank" rel="noopener">#'+f.doc+'</a> · '+
    '<a class="underline" href="'+txt(PL_BASIS)+'/?doc='+f.doc+'">Lauf</a>'+
    '<div class="text-muted-foreground text-xs">'+txt(f.korrespondent||'')+(f.typ?' · '+txt(f.typ):'')+'</div></td>'+
    '<td><span class="badge" data-variant="'+(ART[f.art]||'outline')+'">'+txt(f.feld)+'</span></td>'+
    '<td>'+wert(f.ki)+'</td><td>'+wert(f.neu)+'</td><td class="text-muted-foreground">'+txt(f.wer)+'</td></tr>').join(''):leer(6);
  clearTimeout(warten); if(d.laeuft) warten=setTimeout(laden,3000);
}
async function abgleichen(){ try{ await senden('/api/nacharbeit/abgleichen',{}); }catch(e){} laden(); }
function sollliste(){ location.href=PL_BASIS+'/api/nacharbeit/sollliste?tage='+encodeURIComponent(F.tage); }
laden();
"""


# ---------------------------------------------------------------- Prüfen (T-9 items 1 and 7)
FELD_NAMEN = {"iban": "IBAN", "telefon": "Telefon", "email": "E-Mail", "ustid": "USt-ID"}


def pruefen() -> str:
    def tab(kennung: str, spalten: list[str]) -> str:
        return ('<div class="overflow-x-auto"><table class="table"><thead><tr>'
                + "".join(f"<th>{s}</th>" for s in spalten)
                + f'</tr></thead><tbody id="{kennung}"><tr><td colspan="{len(spalten)}" '
                  f'class="text-muted-foreground">lädt…</td></tr></tbody></table></div>')
    import json
    return (
        kopf("Prüfen", "Dokumente mit Prüf-Markierung und warum — ohne jedes Dokument zu öffnen. Dazu Kennungen, "
             "die wahrscheinlich eure eigenen sind.",
             f'<button type="button" class="btn" data-variant="outline" data-size="sm" onclick="laden()">'
             f'{symbol("refresh-ccw")}Neu laden</button>')
        + '<p id="pr-stand" class="text-muted-foreground text-sm mb-4"></p>'
        + abschnitt("Markierte Dokumente", tab("pr-doks", ["Dokument", "Grund", "Lauf"]),
                    '<span id="pr-anzahl" class="text-muted-foreground text-sm"></span>', kennung="pr-dokumente")
        + abschnitt("Wahrscheinlich eigene Kennungen",
                    '<p class="text-muted-foreground text-sm mb-4">Eine IBAN oder Telefonnummer, die auf Dokumenten '
                    'vieler Korrespondenten steht, lernt paperlaiss nicht als Stammdaten. „Als eigene übernehmen“ trägt '
                    'sie in die eigenen Kennungen ein und entfernt sie aus den Stammdaten aller Korrespondenten.</p>'
                    + tab("pr-kennungen", ["Kennung", "Warum", "Aktion"]),
                    kennung="pr-eigene")
        + "<script>" + _JS_GRUND + "const FELD=" + json.dumps(FELD_NAMEN, ensure_ascii=False) + ";"
        + _JS_PRUEFEN + "</script>"
    )


_JS_PRUEFEN = r"""
const leer=(n,t)=>'<tr><td colspan="'+n+'" class="text-muted-foreground">'+txt(t)+'</td></tr>';
let K=[];
async function laden(){
  let d; try{ d=await holen('/api/pruefen'); }
  catch(e){ document.getElementById('pr-stand').textContent='Fehler: '+e.message; return; }
  const basis=d.paperless||location.origin;
  document.getElementById('pr-stand').textContent=d.tags.length?'Markierung: '+d.tags.join(', '):
    'Kein Prüf-Tag eingerichtet (Einstellungen: unsicher_tag, kaputt_tag) — die Gründe stehen dann nur in der Aktivität.';
  document.getElementById('pr-anzahl').textContent=d.dokumente.length+' Dokumente';
  document.getElementById('pr-doks').innerHTML=d.dokumente.length?d.dokumente.map(z=>
    '<tr data-doc="'+z.doc+'"><td class="min-w-0"><a class="underline" href="'+txt(basis)+'/documents/'+z.doc+'/details" target="_blank" rel="noopener">#'+z.doc+'</a> '+txt(z.titel)+
    '<div class="text-muted-foreground text-xs">'+txt(z.korrespondent||'')+(z.typ?' · '+txt(z.typ):'')+'</div></td>'+
    '<td><ul class="space-y-1">'+z.gruende.map(g=>'<li>'+(g.art?'<span class="badge" data-variant="outline">'+txt(g.art)+'</span> ':'')+txt(g.text)+'</li>').join('')+'</ul></td>'+
    '<td class="whitespace-nowrap tabular-nums text-muted-foreground"><a class="underline" href="'+txt(PL_BASIS)+'/?doc='+z.doc+'">'+txt((z.lauf||'').replace('T',' ').slice(0,16)||'Lauf')+'</a></td></tr>').join('')
    :leer(3,'Keine markierten Dokumente.');
  K=d.kennungen;
  document.getElementById('pr-kennungen').innerHTML=K.length?K.map((k,i)=>
    '<tr data-kennung="'+i+'"><td><span class="badge" data-variant="secondary">'+txt(FELD[k.feld]||k.feld)+'</span> <span class="font-mono">'+txt(k.wert)+'</span>'+
    '<div class="text-muted-foreground text-xs" data-bei>'+(k.bei.length?'in den Stammdaten bei '+k.bei.map(c=>'#'+txt(c)).join(', '):'in keinen Stammdaten')+'</div></td>'+
    '<td>'+txt(k.grund)+(k.dokumente.length?'<div class="text-muted-foreground text-xs">zuletzt in '+k.dokumente.slice(-3).map(x=>'<a class="underline" href="'+txt(basis)+'/documents/'+x+'/details" target="_blank" rel="noopener">#'+x+'</a>').join(', ')+'</div>':'')+'</td>'+
    '<td><div class="flex flex-wrap gap-2">'+(k.schon_eigen
      ?'<button type="button" class="btn" data-size="sm" data-aktion="raeumen" onclick="aktion(this)">Aus den Stammdaten räumen</button>'
      :'<button type="button" class="btn" data-size="sm" data-aktion="uebernehmen" onclick="aktion(this)">Als eigene übernehmen</button>'+
       '<button type="button" class="btn" data-variant="outline" data-size="sm" data-aktion="verwerfen" onclick="aktion(this)">Nicht eigene</button>')+
    '</div></td></tr>').join(''):leer(3,'Keine Vorschläge.');
  if(d.je_konto&&K.length) document.getElementById('pr-stand').textContent+=' · Übernommen wird in die gemeinsamen eigenen Kennungen, nicht in die eines Kontos.';
}
// Index and action from data attributes: a value with an apostrophe would break an onclick with inserted text.
async function aktion(el){
  const k=K[Number(el.closest('tr').dataset.kennung)], a=el.dataset.aktion;
  try{ const r=await senden('/api/pruefen/kennung',{feld:k.feld,wert:k.wert,aktion:a});
    document.getElementById('pr-stand').textContent=(a==='verwerfen'?'Verworfen: ':'Erledigt: ')+k.wert+(r.aus_stammdaten&&r.aus_stammdaten.length?' — aus den Stammdaten von '+r.aus_stammdaten.length+' Korrespondenten entfernt':'');
  }catch(e){ document.getElementById('pr-stand').textContent='Fehler: '+e.message; return; }
  laden();
}
laden();
"""


# ---------------------------------------------------------------- Info
# Die Info-Seite ist die Anleitung im Panel. Sie hat KEINE zweite Pflege der Einstellungen: Gruppen, Schlüssel,
# Titel und Kurzbeschreibung kommen aus EINSTELLUNGEN (dieselbe Quelle wie die Seite „Einstellungen"). Für die
# Einzelheiten verweist sie auf Abschnitte der README; `tests/test_panel_info.py` prüft, dass jeder dieser Anker
# in der README (und ihrer deutschen Fassung) wirklich als Überschrift existiert.
README_URL = "https://github.com/Ollornog/paperlaiss/blob/main/README.md"
INFO_ANKER = {
    "panel": "panel",
    "knoepfe": "buttons-in-paperless-optional",
    "routing": "routing-by-person-tags",
    "ingest": "ingest-api",
    "stammdaten": "correspondent-metadata",
    "konfiguration": "configuration-classify-configjson",
    "ocr": "ocr-fallback-ocr_regeln",
    "von-hand": "manual-runs-and-testing",
    "menschenfelder": "fields-and-tags-only-people-set",
    "vorab": "pre-consume-steps-oversized-page-images-blank-pages-upside-down-pages-mails-as-documents-optional",
    "einsatz": "deployment-docker",
}
INFO_ABSCHNITTE = [("was", "Was es tut"), ("benutzung", "So wird es benutzt"),
                   ("konfiguration", "Konfiguration"), ("grenzen", "Grenzen"), ("bausteine", "Bausteine und Lizenzen")]


def _liste(punkte: list[str]) -> str:
    return '<ul class="grid gap-2 text-sm">' + "".join(f"<li>{p}</li>" for p in punkte) + "</ul>"


def _teil(titel: str, koerper: str) -> str:
    return f'<div class="grid min-w-0 gap-2"><h3 class="font-medium">{titel}</h3>{koerper}</div>'


def _kurz(text: str) -> str:
    """Erster Satz einer Beschreibung (bis zum ersten „. ")."""
    ende = text.find(". ")
    return text if ende < 0 else text[:ende + 1]


def info_konfiguration() -> str:
    """Die Einstellungen nach Gruppen, aus EINSTELLUNGEN. API-Schlüssel stehen nie darin."""
    geheim = set(GEHEIM_FELDER)
    je: dict[str, list[tuple[str, str, str]]] = {}
    for schluessel, (gruppe, titel, text) in EINSTELLUNGEN.items():
        if schluessel.split(".")[0] in geheim:
            continue
        je.setdefault(gruppe, []).append((schluessel, titel, text))
    karten = []
    for gruppe in GRUPPEN:
        if gruppe not in je:
            continue
        zeilen = "".join(
            f'<tr><td class="whitespace-nowrap"><code>{e(k)}</code></td><td class="font-medium">{e(t)}</td>'
            f'<td class="text-muted-foreground">{e(_kurz(x))}</td></tr>' for k, t, x in je[gruppe])
        karten.append(_teil(e(gruppe), '<div class="overflow-x-auto"><table class="table"><thead><tr>'
                            '<th>Schlüssel</th><th>Name</th><th>Wirkung</th></tr></thead>'
                            f'<tbody>{zeilen}</tbody></table></div>'))
    return "".join(karten)


def info() -> str:
    def link(href: str, text: str) -> str:
        return (f'<a class="btn" data-variant="outline" data-size="sm" href="{href}" rel="noopener">'
                f'{symbol("external-link")}{text}</a>')

    def doku(schluessel: str, text: str = "Mehr in der README") -> str:
        return (f'<a class="underline" href="{README_URL}#{INFO_ANKER[schluessel]}" rel="noopener">{text}</a>')

    def seite_(pfad: str, text: str) -> str:
        return f'<a class="underline" href="{u(pfad)}">{text}</a>'

    sprung = "".join(
        f'<a class="btn" data-variant="ghost" data-size="sm" href="#{k}">{t}</a>' for k, t in INFO_ABSCHNITTE)
    was = (
        '<div class="grid gap-4 text-sm">'
        '<p>paperlaiss ist ein Klassifizierer für Paperless-ngx mit diesem Panel. Es läuft nach jedem Import (als '
        'Post-Consume-Skript), auf Knopfdruck in Paperless oder von Hand aus dem Panel, lässt die KI '
        '(Mistral) das Dokument lesen und schreibt das Ergebnis über die Paperless-API zurück — geerdet gegen den '
        'vorhandenen Bestand, damit keine erfundenen Korrespondenten oder Typen entstehen.</p>'
        + _teil("Was bei einem Lauf herauskommt", _liste([
            '<b>Dokumenttyp und Korrespondent</b> — abgeglichen mit dem, was in Paperless schon steht (Namen, Aliase, '
            'Stammdaten). Ein ähnlicher Name führt zu einer Rückfrage an die KI, nicht zu einem Duplikat.',
            '<b>Felder</b> — je Feld ein Wert, leer (löschen) oder „BEHALTEN“, wenn die KI unsicher ist.',
            '<b>Datum und Titel</b> — das tatsächliche Dokumentdatum statt eines nur erwähnten, der Titel nach dem '
            'Muster „Korrespondent – Dokumentart Kennung“ (schaltbar).',
            '<b>Tags und Zusammenfassung</b> — nur wenn eingeschaltet.',
            '<b>OCR</b> — schwacher Text wird per Mistral-OCR neu gelesen, je nach Modus nur bei schwachem Text, bei '
            'Scans und Fotos oder immer. ' + doku("ocr", "Regeln")]))
        + _teil("Prüfen statt Raten", _liste([
            'Unsichere Fälle bekommen das Prüf-Tag und erscheinen als „Prüfen“ in der Aktivität: Dublette oder Teilkopie, '
            'Sammeldokument, kaputter Scan (leere oder fehlende Seiten, erfundener OCR-Text), eine eigene Person als '
            'Korrespondent, kein Datum im Text, widersprüchliche Stammdaten.',
            'Lehnt Paperless einen Wert ab, korrigiert die KI ihn selbst, bis das Schreiben gelingt.']))
        + _teil("Stammdaten der Korrespondenten", '<p>Paperless kennt zu Korrespondenten keine eigenen Felder. paperlaiss '
                'führt dafür einen eigenen Speicher (E-Mail, Domains, Telefon, Adresse, Kundennummer, USt-ID, IBAN, '
                'Aliase, Kontext), trägt Werte aus Dokumenten nach (nur in leere Felder oder als weiterer Wert, '
                'nie überschreibend) und nutzt ihn, um den Absender ohne KI-Aufruf als Kandidaten zu finden. '
                + doku("stammdaten") + '.</p>')
        + _teil("Drumherum", _liste([
            '<b>Vorab-Schritte</b> — komplett weiße Seiten entfernen, kopfüber liegende Seiten drehen, Mails mit '
            'Kopfzeile und großen Bildern als '
            'Dokument. ' + doku("vorab"),
            '<b>Export</b> in Paperless — mehrere Dokumente als ein PDF mit Lesezeichen oder einzeln (auch als ZIP).',
            '<b>Eingang</b> — <code>POST /ingest</code> für Scanner und Skripte, mit Quelle-Tag. ' + doku("ingest"),
            '<b>Routing</b> — <code>POST /route</code> als Ziel eines Paperless-Webhooks: Dokumente nach Personen-Tag '
            'übergeben oder freigeben. ' + doku("routing"),
            '<b>Garantie</b> — bei Käufen trägt die KI die Jahre ein, das Ende rechnet der Code.']))
        + '</div>')
    benutzung = (
        '<div class="grid gap-5 text-sm">'
        + _teil("Der Normalfall", '<ol class="grid gap-2">'
                '<li>1. Ein Dokument kommt an (Upload, Mail, Scanner, Eingang).</li>'
                '<li>2. Optional entfernen die Vorab-Schritte leere Seiten und drehen kopfüber liegende.</li>'
                '<li>3. Paperless importiert es und ruft paperlaiss auf (Post-Consume).</li>'
                '<li>4. paperlaiss lädt das Dokument, liest es bei Bedarf per OCR neu, sucht Kandidaten, lässt die KI '
                'analysieren, gleicht den Korrespondenten ab, trägt Stammdaten nach und schreibt zurück.</li>'
                '<li>5. Jeder Schritt steht mit Eingabe und Ausgabe unter ' + seite_("/ablauf", "Ablauf &amp; Prompt")
                + '. Ein automatischer Lauf bearbeitet jedes Dokument nur einmal (Marker-Tag oder Marke im Trace).</li></ol>')
        + _teil("Im Panel", _liste([
            seite_("/", "<b>Aktivität</b>") + ' — was lief. Die Kästen und das Diagramm filtern, eine Zeile öffnet den '
            'Lauf mit Prompt und Antwort. Oben rechts: Dok-ID eingeben und <b>Neu klassifizieren</b> oder <b>mit OCR</b>.',
            seite_("/nacharbeit", "<b>Nacharbeit</b>") + ' — was Menschen nach der KI geändert haben, je Feld, '
            'Korrespondent und Typ, jeder Fall mit Link (auch Massenbearbeitung ohne Protokoll); die Sollliste für '
            '<code>eval.py</code>.',
            seite_("/pruefen", "<b>Prüfen</b>") + ' — markierte Dokumente mit dem Grund ihres letzten Laufs; Kennungen, '
            'die wahrscheinlich eure eigenen sind, mit einem Klick in die eigenen Kennungen übernehmen.',
            seite_("/ablauf", "<b>Ablauf &amp; Prompt</b>") + ' — alle Schritte; der Prompt ist dort bearbeitbar.',
            seite_("/einstellungen", "<b>Einstellungen</b>") + ' — alle Werte mit Erklärung; gespeichert werden nur die '
            'geänderten Schlüssel. API-Schlüssel gehören in die Umgebung.']) + doku("panel", "Panel in der README"))
        + _teil("Knöpfe in Paperless (wenn eingerichtet)", _liste([
            '<b>KI</b> — in der Dokumentansicht und im Menü „Actions“ der Mehrfachauswahl: optional ein Hinweis, dann '
            'liest paperlaiss das Dokument per OCR neu und klassifiziert es neu. Verarbeitet werden nur Dokumente, die '
            'die angemeldete Person ändern darf.',
            '<b>Export</b> — im selben Menü: ein PDF aus allen markierten Dokumenten (mit Lesezeichen, Seitenzahlen, '
            'Inhaltsverzeichnis) oder jedes einzeln mit Dateinamen-Vorlage, nummeriert, als ZIP. Leserecht genügt.',
            '<b>Stammdaten vorschlagen</b> — im Korrespondenten-Dialog: paperlaiss liest dessen Dokumente und macht '
            'Vorschläge mit Fundstelle. Nichts wird geschrieben, bis man „Übernehmen“ und dann „Save“ wählt.'])
                + doku("knoepfe", "Einrichtung und Einzelheiten"))
        + _teil("Von Hand, ohne Panel", '<p>Umgebungsvariablen am Aufruf von <code>classify.py</code>: '
                '<code>CLASSIFY_DOC</code> (welches Dokument), <code>CLASSIFY_DRY</code> (nur anzeigen, nichts '
                'schreiben), <code>CLASSIFY_FORCE</code> (erneut klassifizieren), <code>CLASSIFY_FORCE_OCR</code> '
                '(OCR erzwingen), <code>CLASSIFY_KONTROLLE</code> (Prüfläufe ohne KI), <code>CLASSIFY_STAMMDATEN</code> '
                '(Stammdaten-Vorschläge), <code>CLASSIFY_GARANTIE</code> (täglicher Garantie-Abgleich). '
                + doku("von-hand", "Beispiele") + '.</p>')
        + _teil("Felder und Tags, die nur Menschen setzen", _liste([
            '<code>manual_fields</code> — die KI sieht das Feld nicht und schreibt es nicht. Ein Teil aus dem Aufteilen '
            'eines Dokuments erbt den Wert nicht.',
            '<code>reserved_fields</code> — strenger: Name und Auswahlwerte erreichen die KI nie, paperlaiss setzt, '
            'ändert und leert das Feld auf keinem Weg, auch nicht bei einem Teil aus dem Aufteilen. Ist es eines der '
            'beiden Garantiefelder, ist die Garantie-Funktion aus. Groß- und Kleinschreibung zählt nicht.',
            '<code>reserved_tags</code> — die KI vergibt diese Tags nie, und sie bleiben beim Schreiben erhalten '
            '(Status, Richtung, Marker).'])
                + '<p class="text-muted-foreground">Eintragen unter ' + seite_("/einstellungen", "Einstellungen")
                + ' (Felder bzw. Tags), ein Name je Zeile. Ohne Eintrag ändert sich nichts. '
                + doku("menschenfelder") + '.</p>')
        + _teil("Rechte und Besitzer", '<p>Der Klassifizierer vergibt keinen Besitzer und keine Rechte. Das erledigen '
                'Paperless selbst oder das Routing: Dokumente des Hub-Kontos mit genau einem Personen-Tag gehen an diese '
                'Person, bei anderen Besitzern bekommt die Person Sehen und Ändern. Rechte werden nur ergänzt, nie '
                'entzogen; ein zweiter Aufruf ändert nichts. ' + doku("routing") + '.</p>')
        + '</div>')
    konfiguration = (
        '<div class="grid gap-5 text-sm">'
        '<p>Die Konfiguration liegt in <code>classify-config.json</code> und wird unter '
        + seite_("/einstellungen", "Einstellungen") + ' bearbeitet; die Liste unten stammt aus derselben Quelle. Ohne '
        'Eintrag gilt der Vorgabewert. Geheimnisse (<code>MISTRAL_KEY</code>, <code>PAPERLESS_TOKEN</code>, '
        'Panel-Zugang, Routing- und Ingest-Token) stehen nie in dieser Datei, sondern in der Umgebung. '
        + doku("konfiguration", "Tabelle mit Vorgaben in der README") + '.</p>'
        + info_konfiguration() + '</div>')
    grenzen = (
        '<div class="grid gap-3 text-sm">'
        + _liste([
            'Stammdaten (Tags, Korrespondenten, Typen) bleiben in Paperless; das Panel ist kein Stammdaten-Editor.',
            'Keine Besitz- und Rechtevergabe durch den Klassifizierer, keine Verknüpfungen von Verträgen oder Geräten, '
            'keine Steuerautomatik — das ist installationsspezifisch (dafür gibt es das eigene Skript nach dem '
            'Schreiben).',
            'KI und Texterkennung kommen von Mistral; ohne Schlüssel und Netz läuft keine Klassifizierung. Die KI kann '
            'sich irren: Grounding und Prüfhinweise verringern das, ersetzen die Durchsicht aber nicht.',
            'Die Nacharbeit-Quote ist eine Untergrenze: Dokumente, die niemand angefasst hat, zählen als richtig.',
            'Ein bereits gesetzter Dokumenttyp wird nur bei einem echten Import, über den KI-Knopf und aus dem Panel '
            'ersetzt, nicht bei Handläufen mit <code>CLASSIFY_FORCE</code> oder Bestandsläufen.',
            'Ein erneuter Lauf nimmt nur zurück, was der vorige selbst gesetzt hat und was seither niemand geändert hat; '
            'ohne lesbare Paperless-Historie nimmt er nichts zurück.',
            'Die Knöpfe hängen an der Oberfläche von Paperless: ändert sich deren Seite, fehlen sie, Paperless läuft '
            'weiter. „Alle auswählen“ über mehrere Seiten erfasst für den KI-Knopf nur die sichtbaren Dokumente.',
            'Das Panel läuft als ein Prozess (Export-Aufträge liegen im Speicher), höchstens <code>PANEL_PARALLEL</code> '
            'Aufträge gleichzeitig.',
            'Das Projekt ist vor 1.0: Schnittstellen und Aufbau können sich noch ändern.'])
        + '</div>')
    bausteine = (
        '<ul class="grid gap-2 text-sm">'
        '<li>paperlaiss — MIT-Lizenz.</li>'
        '<li>Aussehen: <a class="underline" href="https://github.com/Ollornog/C22" rel="noopener">C22</a> '
        '(Basecoat, Tailwind; Schrift Inter unter SIL Open Font License).</li>'
        '<li>Anmeldung: <a class="underline" href="https://github.com/Ollornog/TinySesam" rel="noopener">TinySesam</a>.</li>'
        '<li>KI und Texterkennung: Mistral.</li>'
        '<li>Icon: <a class="underline" href="https://www.flaticon.com/authors/magnific" rel="noopener">'
        'Origami by Magnific – flaticon.com</a>.</li></ul>')
    inhalt = {"was": was, "benutzung": benutzung, "konfiguration": konfiguration, "grenzen": grenzen,
              "bausteine": bausteine}
    return (kopf("Info", "Was paperlaiss kann und wie man es benutzt.",
                 link(README_URL, "README auf GitHub") + link("https://github.com/Ollornog/paperlaiss", "Repository"))
            + f'<nav class="flex flex-wrap gap-1" aria-label="Abschnitte der Info-Seite">{sprung}</nav>'
            + "<div>" + "".join(abschnitt(t, inhalt[k], kennung=k) for k, t in INFO_ABSCHNITTE) + "</div>")


# ---------------------------------------------------------------- Einstellungen
# Jede Einstellung mit Gruppe, Titel und Beschreibung. Schlüssel, die hier fehlen, erscheinen
# unter „Weitere" mit ihrem rohen Namen — so geht ein neuer Schlüssel nicht verloren, fällt aber
# auf. Verschachtelte Werte (ocr_regeln.x) werden einzeln gezeigt.
GRUPPEN = ["Allgemein", "KI-Modell & Prompt", "OCR", "Tags", "Felder", "Korrespondenten", "Erweitert"]
EINSTELLUNGEN = {
    "enabled": ("Allgemein", "Klassifizierer aktiv",
                "Hauptschalter. Aus: automatisch importierte Dokumente werden übersprungen. "
                "Der KI-Knopf in Paperless und das Panel funktionieren weiter."),
    "marker_tag": ("Allgemein", "Marker-Tag",
                   "Setzt paperlaiss nach jeder Klassifizierung. Ein Dokument mit diesem Tag wird beim "
                   "automatischen Lauf nicht noch einmal klassifiziert (Schleifenschutz). Leer: kein Tag, die "
                   "Marke steht unsichtbar im Trace des Dokuments (traces/<id>.json, „klassifiziert“)."),
    "model": ("KI-Modell & Prompt", "Modell", "Mistral-Modell für die Analyse (Pass 1 und 2). Eine feste Fassung "
                                               "(z. B. mistral-small-2603), kein „-latest“: das wechselt still."),
    "temperature": ("KI-Modell & Prompt", "Temperatur",
                    "Wie frei das Modell antwortet: 0 = immer gleich, höher = kreativer. Für Klassifizierung niedrig halten (0–0,2)."),
    "content_max_len": ("KI-Modell & Prompt", "Text bis (Zeichen, gesamt)",
                        "So viel vom Dokumenttext geht an die KI — bei längeren Dokumenten der Anfang plus das Ende "
                        "(siehe unten). Mehr kostet mehr und ist selten nötig."),
    "content_end_len": ("KI-Modell & Prompt", "Davon am Ende (Zeichen)",
                        "Ist ein Dokument länger als die Gesamtlänge, bekommt die KI den Anfang und diese Zahl "
                        "Zeichen vom Ende — dort stehen oft Summe, Fälligkeit und Bankverbindung."),
    "system_prompt": ("KI-Modell & Prompt", "System-Prompt",
                      "Die Anweisung an die KI. Leer = eingebauter Prompt. Platzhalter: {TYPES} (Dokumenttypen), "
                      "{TAGBLOCK} oder {TAGS} (Tag-Liste). Fertig eingesetzt zu sehen unter „Ablauf & Prompt“."),
    "ocr_enabled": ("OCR", "OCR erlaubt", "Aus: paperlaiss liest nie per Mistral-OCR, auch nicht beim KI-Knopf."),
    "ocr_modus": ("OCR", "OCR-Modus",
                  "„rescue“: nur wenn der Text von Paperless schwach ist. „scans“: zusätzlich jeder Scan und jedes Foto "
                  "(Seitenbild ohne sichtbare Schrift; eine Scan-Seite genügt), digitale PDFs behalten ihren Text. "
                  "„immer“: jedes Dokument. Leer: „immer“, wenn „Immer OCR“ an ist, sonst „rescue“."),
    "ocr_always": ("OCR", "Immer OCR", "Jedes Dokument per Mistral-OCR neu lesen, auch wenn der Text gut ist. Kostet je Seite. "
                   "Alter Schalter, gleich OCR-Modus „immer“; ein gesetzter OCR-Modus geht vor."),
    "ocr_model": ("OCR", "OCR-Modell", "Mistral-Modell für die Texterkennung. Eine feste Fassung "
                                 "(z. B. mistral-ocr-4-1), kein „-latest“."),
    "ocr_min_len": ("OCR", "Mindestlänge (Zeichen)", "Kürzerer Text gilt als unbrauchbar und wird per OCR neu gelesen."),
    "ocr_regeln.min_schluesselwoerter": ("OCR", "Mindestens bekannte Wörter",
                                         "So viele Wörter aus der Liste „Bekannte Wörter“ muss der Text enthalten, sonst OCR."),
    "ocr_regeln.schluesselwoerter": ("OCR", "Bekannte Wörter",
                                     "Allerweltswörter, an denen lesbarer Text erkannt wird. Ein Eintrag je Zeile; "
                                     "Leerzeichen zählen („ der “ trifft nicht in „oder“)."),
    "ocr_regeln.max_zeichen_je_wort": ("OCR", "Höchstens Zeichen je echtem Wort",
                                       "Kommt auf so viele Zeichen weniger als ein echtes Wort, gilt der Text als Zeichensalat."),
    "ocr_regeln.max_muell_anteil": ("OCR", "Höchstanteil Zeichensalat",
                                    "Anteil (0–1) der Zeichen, die weder Buchstabe, Ziffer noch übliches Satzzeichen sind. Darüber: OCR."),
    "ocr_regeln.nach_ki_meldung": ("OCR", "OCR, wenn die KI unlesbaren Text meldet",
                                   "Nach der Analyse: meldet die KI Müll, wird per OCR neu gelesen und noch einmal analysiert."),
    "ocr_regeln.wenn_kein_typ": ("OCR", "OCR, wenn kein Dokumenttyp erkannt",
                                 "Nach der Analyse: ohne Typ wird per OCR neu gelesen und noch einmal analysiert."),
    "ocr_regeln.wenn_kein_korrespondent": ("OCR", "OCR, wenn kein Korrespondent erkannt",
                                           "Nach der Analyse: ohne Korrespondent wird per OCR neu gelesen und noch einmal analysiert."),
    "ocr_regeln.min_zeichen": ("OCR", "Mindestlänge (Regel)", "Wie „Mindestlänge“, hat Vorrang, wenn gesetzt."),
    "tagging_enabled": ("Tags", "KI vergibt Tags", "An: die KI wählt passende Tags aus dem Bestand. Aus: nur Typ, Korrespondent, Felder."),
    "tag_descriptions": ("Tags", "Tag-Beschreibungen",
                         "Kurze Beschreibung je Tag für die KI, als {\"Tagname\": \"Beschreibung\"}. Nur bei aktivem Tagging."),
    "type_descriptions": ("Allgemein", "Beschreibungen der Dokumenttypen",
                          "Wann ein Dokumenttyp gilt, als {\"Typname\": \"Beschreibung\"}. Steht im Prompt unter den Typen "
                          "und geht dem Wortlaut des Dokuments vor — für eigene Typen, deren Dokumente sich anders nennen."),
    "reserved_tags": ("Tags", "Reservierte Tags",
                      "Tags, die die KI nie vergibt und die beim Schreiben erhalten bleiben (Status, Richtung …). Ein Eintrag je Zeile."),
    "unsicher_tag": ("Tags", "Tag bei Unsicherheit", "Wird gesetzt, wenn die KI einen neuen Tag vorschlägt. Leer = aus."),
    "kaputt_tag": ("Tags", "Tag bei kaputtem Scan",
                   "Für leere Seiten, fehlende Seiten („Seite 2 von 3“ bei einer Seite) und erfundenen OCR-Text. "
                   "Leer = diese Fälle bekommen den Tag bei Unsicherheit."),
    "pruef_notiz": ("Tags", "Grund als Notiz",
                    "An: der Grund eines Prüfhinweises steht als Notiz am Dokument („paperlaiss: prüfen — …“), "
                    "je Wortlaut nur einmal."),
    "technische_konten": ("Korrespondenten", "Technische Konten (nur Hochladen)",
                          "Benutzernamen, die nur hochladen (Scanner, Mail-Abruf); der Besitzer kommt später. Für ihre "
                          "Dokumente gelten alle eigenen Namen als „wir“, nicht das Upload-Konto. Einer je Zeile."),
    "arbeitgeber_typen": ("Korrespondenten", "Typen vom Arbeitgeber",
                          "Dokumenttypen, die der Arbeitgeber ausstellt (Lohnabrechnung, Meldebescheinigung …). Nennt die "
                          "KI dort eine Krankenkasse oder Einzugsstelle, fragt paperlaiss nach dem Arbeitgeber. Einer je Zeile."),
    "arbeitgeber_ohne_felder": ("Felder", "Felder, die bei Typen vom Arbeitgeber leer bleiben",
                                "Custom Fields, die die KI bei den Typen vom Arbeitgeber nie füllt (Vorgabe Vertragsnummer, "
                                "Rechnungsnummer, Aktenzeichen): die Nummern im Kopf einer Lohnabrechnung gehören zur "
                                "Abrechnung, nicht zu einem Vertrag. Einer je Zeile."),
    "tag_ausschluss": ("Tags", "Tags, die andere ausschließen",
                       "Liste von Regeln {\"tag\": \"Vorsorge\", \"ohne\": [\"Versicherungen\"], \"ausser_text\": "
                       "[\"Unfall\"]}: steht der erste Tag am Dokument oder schlägt die KI ihn vor, vergibt sie die Tags "
                       "aus „ohne“ nicht — außer eines der Muster (regulärer Ausdruck, ohne Groß-/Kleinschreibung) "
                       "steht im Text. Leer = keine Regel."),
    "fremde_namen": ("Korrespondenten", "Fremde Personen",
                     "Namen von Menschen, deren Dokumente nicht ins Archiv gehören (etwa eine frühere Partnerin). Nennt "
                     "ein Dokument einen davon und keine eigene Person, wird es zum Prüfen markiert. Je Konto auch unter "
                     "konten.<Benutzer>.fremde_namen. Einer je Zeile."),
    "abrechnungsmonat_typen": ("Felder", "Datum = Erster des Abrechnungsmonats",
                               "Dokumenttypen ohne Ausstellungsdatum, deren Datum der erste Tag des Abrechnungsmonats ist "
                               "(Lohnabrechnung). paperlaiss liest den Monat aus „Abrechnungsmonat …“, „für den Zeitraum …“ "
                               "bzw. „Monat/Jahr …“ („Periode 13/14“ = Dezember), nicht aus einer Rückrechnung; ein "
                               "Ausstellungsdatum im Text bleibt. Leer = aus. Einer je Zeile."),
    "garantie_aktiv": ("Felder", "Garantie berechnen",
                       "An: bei Käufen füllt die KI das Feld „Garantie in Jahren“, und paperlaiss rechnet das Ende "
                       "(Belegdatum + Jahre) selbst aus — beim Klassifizieren und im täglichen Abgleich, auch nach einer "
                       "Änderung von Hand. Wirkt nur, wenn es beide Felder gibt."),
    "garantie_jahre_feld": ("Felder", "Feld „Garantie in Jahren“",
                            "Name des Zahlenfelds mit den Jahren (Bruchteile erlaubt, 0.5 = 6 Monate). Leer = keine Garantie."),
    "garantie_bis_feld": ("Felder", "Feld „Garantie bis“",
                          "Name des Datumsfelds mit dem Ende. Es gehört paperlaiss: die KI füllt es nie, ohne Jahre wird "
                          "es entfernt. Ein Paperless-Workflow kann davor erinnern."),
    "garantie_standard_jahre": ("Felder", "Garantie ohne Angabe (Jahre)",
                                "So viele Jahre setzt die KI bei einem Kauf, wenn das Dokument keine längere Garantie "
                                "nennt (gesetzliche Gewährleistung)."),
    "garantie_typen": ("Felder", "Typen mit Garantie",
                       "Dokumenttypen, bei denen die KI Garantie-Jahre setzen darf (Rechnung, Kaufbeleg …). Bei anderen "
                       "Typen wird ein Vorschlag verworfen. Leer = jeder Typ. Einer je Zeile."),
    "allerweltsnamen": ("Korrespondenten", "Keine Korrespondenten aus Allerweltsnamen",
                        "Wörter oder ganze Namen, aus denen paperlaiss nie einen NEUEN Korrespondenten anlegt — zusätzlich "
                        "zur eingebauten Liste (Arbeitgeber, Personalabteilung, Krankenkasse, Vermieter …). Ein Vorschlag, "
                        "der nur aus solchen Wörtern besteht, bleibt ohne Korrespondent und bekommt einen Prüfhinweis. "
                        "Einer je Zeile."),
    "korrespondent_min_zeichen": ("Korrespondenten", "Mindestlänge neuer Korrespondenten",
                                  "So viele Buchstaben und Ziffern (ohne Rechtsform) braucht ein neuer Korrespondent "
                                  "mindestens; „PA“ wird bei 3 nicht angelegt. Bestehende Korrespondenten gelten immer."),
    "einzugsstellen_muster": ("Korrespondenten", "Muster Krankenkasse/Einzugsstelle",
                              "Regulärer Ausdruck (ohne Groß-/Kleinschreibung) für Namen, die bei den Typen vom "
                              "Arbeitgeber nie Korrespondent sind."),
    "sammeldokument_ausser_typen": ("Korrespondenten", "Kein Sammeldokument bei diesen Typen",
                                    "Dokumenttypen, auf denen naturgemäß Kennungen vieler Gegenüber stehen (Kontoauszug, "
                                    "Kreditkartenabrechnung). Für sie entfällt der Prüfhinweis „Sammeldokument“. Einer je Zeile."),
    "eigene_typen": ("Korrespondenten", "Selbst verfasste Typen",
                     "Dokumenttypen, die wir selbst schreiben (Bewerbung, Brief, Kündigung, Antrag …): dort darf eine eigene "
                     "Person Korrespondent sein. Bei jedem anderen Typ wird eine eigene Person als Korrespondent zum "
                     "Prüfen markiert. Einer je Zeile."),
    "manual_fields": ("Felder", "Felder, die die KI nie anfasst",
                      "Namen von Custom Fields, die nur von Hand gepflegt werden (z. B. Bezahlt-Am). Ein Eintrag je Zeile."),
    "reserved_fields": ("Felder", "Reservierte Felder",
                        "Custom Fields, die nur ein Mensch setzt (z. B. ein Auswahlfeld für den Vorgang). Die KI sieht sie "
                        "nicht, paperlaiss setzt, ändert und leert sie nie, auch nicht bei einem Teil aus dem Aufteilen. "
                        "Ein Eintrag je Zeile."),
    "leerseiten_entfernen": ("Allgemein", "Leere Seiten entfernen",
                             "An: beim Import fallen komplett weiße Seiten aus einem PDF (nur Staub unter 1 mm zählt als "
                             "weiß; Seitenzahl, Nummer oder Strich bleiben). Nie bei signierten, verschlüsselten PDFs, "
                             "E-Rechnungen oder wenn alle Seiten leer wären. Wirkt über das Pre-Consume-Skript vorab.py."),
    "titel_kennung_je_typ": ("Allgemein", "Titel-Kennung je Typ",
                             "Was die Kennung im Titel je Dokumenttyp ist, als {\"Typname\": \"Beschreibung\"}, z. B. "
                             "{\"Einkommensteuerbescheid\": \"das Steuerjahr (JJJJ)\"} — damit eine Reihe gleich heißt. "
                             "Leer = die allgemeine Regel."),
    "kopfueber_drehen": ("OCR", "Kopfüber liegende Seiten drehen",
                         "An: beim Import liest Tesseract jede gescannte Seite einmal wie sie ist und einmal um 180° "
                         "gedreht; ist die gedrehte klar besser lesbar, wird die Seite gedreht (nur die Lage im PDF, das "
                         "Bild bleibt unverändert). Quer liegende Seiten dreht Paperless selbst. Wirkt über das "
                         "Pre-Consume-Skript vorab.py."),
    "fit_oversized_pages": ("OCR", "Übergroße Seitenbilder einpassen",
                            "An: liegt das Bild eines Scans größer als die Seite (eine Scan-App mit falscher Auflösung, "
                            "jeder Betrachter zeigt nur einen Ausschnitt), wird der Seiteninhalt beim Import auf die "
                            "Seite verkleinert und zentriert — Bild und Textebene byte-gleich, nur eine Skalierung "
                            "davor. Digitale PDFs und richtige Scans bleiben unverändert. Wirkt über das "
                            "Pre-Consume-Skript vorab.py."),
    "titel_setzen":("Allgemein", "Titel setzen",
                     "An: der Titel wird „Korrespondent – Dokumentart Kennung“, z. B. „Beispiel GmbH – Rechnung 12/2026“; "
                     "die Kennung (Nummer, Zeitraum, Betreff) bestimmt die KI. Überschrieben wie der Dokumenttyp: beim Import, "
                     "beim KI-Knopf und im Panel, nie beim Bestands-Durchlauf."),
    "summary_field": ("Felder", "Feld für die Zusammenfassung",
                      "Name eines Custom Fields (Langtext), in das die KI eine kurze Zusammenfassung schreibt. Leer = keine."),
    "mail_context_field": ("Felder", "Feld mit Mail-Kontext",
                           "Custom Field mit dem Anschreiben einer Mail; geht als Kontext an die KI. Leer = aus."),
    "mail_from_field": ("Felder", "Feld mit Absender-Mail",
                        "Custom Field mit der Absenderadresse; hilft, den Korrespondenten über die Domain zu finden. Leer = aus."),
    "korrespondent_beispiele": ("Korrespondenten", "Beispielpaare für den Abgleich",
                                "Paare [\"falsch geschrieben\", \"richtiger Name\"] — helfen der KI bei OCR-Fehlern im Absender."),
    "stammdaten_erfassen": ("Korrespondenten", "Stammdaten erfassen",
                            "An: USt-ID, IBAN, Mail, Telefon, Adresse und Kundennummer des Absenders werden beim "
                            "zugeordneten Korrespondenten nachgetragen — nur in leere Felder, nie überschreibend."),
    "kennungen_je_konto": ("Korrespondenten", "Eigene Kennungen je Konto",
                           "An: „wir“ ist nur der Besitzer des Dokuments — Name und Mail aus seinem Paperless-Konto, "
                           "dazu IBAN & Co. aus „Kennungen je Konto“. Für einen Haushalt, in dem jede Person für sich "
                           "ablegt. Aus: alle unter „Eigene …“ gelten für jedes Dokument (eine Firma)."),
    "konten": ("Korrespondenten", "Kennungen je Konto",
               "Je Paperless-Benutzername weitere eigene Kennungen, als {\"benutzer\": {\"iban\": [...], \"email\": [...], "
               "\"domains\": [...]}}; \"*\" gilt für alle Konten. Nur bei „Eigene Kennungen je Konto“."),
    "eigene_kennungen.ustid": ("Korrespondenten", "Eigene USt-IDs",
                               "Eigene USt-IDs. Stehen auf fast jedem Dokument und zählen nie als Absender. Eine je Zeile."),
    "eigene_kennungen.iban": ("Korrespondenten", "Eigene IBANs",
                              "Eigene IBANs (etwa bei Lastschriften). Zählen nie als Absender. Eine je Zeile."),
    "eigene_kennungen.domains": ("Korrespondenten", "Eigene Mail-Domains",
                                 "Mail von hier ist eine Weiterleitung und ordnet nichts zu; nie als Absender erfasst. Eine je Zeile."),
    "eigene_kennungen.nummern": ("Korrespondenten", "Eigene Nummern",
                                 "Nummern, die bei jedem Gegenüber gleich sind (Sozialversicherungsnummer, Steuer-ID). "
                                 "Werden nie als Kennnummer eines Korrespondenten gespeichert. Eine je Zeile."),
    "eigene_kennungen.namen": ("Korrespondenten", "Eigene Namen",
                               "Firma oder Personen des Haushalts. Stehen im Empfängerblock jedes Dokuments. Korrespondenten mit "
                               "diesem Namen sind bei der Namenssuche keine Kandidaten, und Pass 1 erfährt, wer „wir“ sind — "
                               "gesucht ist immer das Gegenüber. Einer je Zeile."),
    "eigene_regel": ("Korrespondenten", "Regel zum Gegenüber",
                     "Wie Pass 1 den Korrespondenten wählt, wenn eigene Namen gesetzt sind (der Satz nach „… das sind WIR.“). "
                     "Leer = eingebaute Regel für eine Firma (Kunden, Ausgangsrechnung, Lohnabrechnung). {ERSTER} = erster "
                     "eigener Name. Ein Haushalt nennt hier seine eigenen Fälle (eigener Brief, Lebenslauf, Vollmacht)."),
    "eigene_kennungen.telefon": ("Korrespondenten", "Eigene Telefonnummern",
                                 "Stehen auf Dokumenten an uns und zählen nie als Absender (Suche, Erfassung). Eine je Zeile."),
    "eigene_kennungen.email": ("Korrespondenten", "Eigene Mail-Adressen",
                               "Wie die Domains, aber als volle Adresse — für eine eigene Freemail-Adresse (gmail, gmx …), "
                               "deren Domain man nicht sperren kann. Eine je Zeile."),
    "nachbearbeitung": ("Erweitert", "Eigenes Skript danach",
                        "Pfad zu einem Skript, das nach dem Schreiben läuft — für alles, was nur diese Installation braucht. Leer = aus."),
}


def einstellungen() -> str:
    import json
    return (kopf("Einstellungen", "Alle Werte der Konfiguration. Schlüssel (API-Keys) gehören in die Umgebung, nicht hierher.",
                 '<span id="meld" class="text-muted-foreground text-sm"></span>'
                 '<button type="button" class="btn" onclick="sichern()">'
                 f'{symbol("save")}Speichern</button>')
            + '<div id="felder" class="grid gap-6"><p class="text-muted-foreground">lädt…</p></div>'
            + "<script>" + _JS_GRUND + "const META=" + json.dumps(EINSTELLUNGEN, ensure_ascii=False)
            + ";const GRUPPEN=" + json.dumps(GRUPPEN + ["Weitere"], ensure_ascii=False) + ";" + _JS_EINSTELLUNGEN + "</script>")


_JS_EINSTELLUNGEN = r"""
let WERTE={};
function flach(cfg){ const out=[];
  for(const [k,v] of Object.entries(cfg)){
    if(v&&typeof v==='object'&&!Array.isArray(v)&&Object.keys(META).some(m=>m.startsWith(k+'.')))
      for(const [u,w] of Object.entries(v)) out.push([k+'.'+u,w]);
    else out.push([k,v]);
  } return out; }
function feld(pfad,v){
  const [gruppe,titel,text]=META[pfad]||['Weitere',pfad,''], id='f_'+pfad.replace(/\W/g,'_');
  let hilfe=text?'<p class="text-muted-foreground text-sm">'+txt(text)+'</p>':'';
  if((pfad==='model'||pfad==='ocr_model')&&/-latest$/i.test(String(v||'')))
    hilfe+='<div class="alert" data-variant="warning" data-latest="'+txt(pfad)+'"><h2>Achtung: wanderndes Modell</h2>'
      +'<section>„'+txt(v)+'“ zeigt auf die jeweils neueste Fassung und kann ohne Ankündigung wechseln. Besser eine feste Fassung eintragen.</section></div>';
  if(typeof v==='boolean') return [gruppe,'<div class="field" role="group" data-orientation="horizontal"><input class="input" type="checkbox" role="switch" id="'+id+'"'+(v?' checked':'')+'><label class="label" for="'+id+'">'+txt(titel)+'</label></div>'+hilfe];
  let e;
  if(pfad==='system_prompt') e='<textarea class="textarea max-h-96 font-mono" rows="12" id="'+id+'">'+txt(v)+'</textarea>';
  else if(pfad==='eigene_regel') e='<textarea class="textarea max-h-48 font-mono" rows="5" id="'+id+'">'+txt(v??'')+'</textarea>';
  else if(Array.isArray(v)&&v.every(x=>typeof x==='string')) e='<textarea class="textarea max-h-48 font-mono" rows="4" id="'+id+'">'+txt(v.join('\n'))+'</textarea>';
  else if(v&&typeof v==='object') e='<textarea class="textarea max-h-48 font-mono" rows="4" id="'+id+'">'+txt(JSON.stringify(v,null,1))+'</textarea>';
  else if(typeof v==='number') e='<input class="input" type="number" step="any" id="'+id+'" value="'+txt(v)+'">';
  else e='<input class="input" id="'+id+'" value="'+txt(v??'')+'">';
  return [gruppe,'<div class="field" role="group"><label class="label" for="'+id+'">'+txt(titel)+'</label>'+e+hilfe+'</div>'];
}
async function laden(){
  WERTE=await holen('/api/config'); const je={};
  for(const [p,v] of flach(WERTE)){ const [g,h]=feld(p,v); (je[g]=je[g]||[]).push(h); }
  document.getElementById('felder').innerHTML=GRUPPEN.filter(g=>je[g]).map(g=>
    '<div class="card" data-size="sm"><header><h2>'+txt(g)+'</h2></header><section class="grid gap-5">'+je[g].join('')+'</section></div>').join('');
}
function lies(p,alt){ const el=document.getElementById('f_'+p.replace(/\W/g,'_'));
  if(typeof alt==='boolean') return el.checked;
  if(Array.isArray(alt)&&alt.every(x=>typeof x==='string')) return el.value.split('\n').filter(x=>x.trim()!=='');
  if(alt&&typeof alt==='object') return JSON.parse(el.value||'null');
  if(typeof alt==='number') return Number(el.value);
  return el.value; }
async function sichern(){
  const body={}, meld=document.getElementById('meld');
  try{
    for(const [p,alt] of flach(WERTE)){ const v=lies(p,alt);
      if(p.includes('.')){ const [a,b]=p.split('.'); body[a]=body[a]||{...(WERTE[a]||{})}; body[a][b]=v; } else body[p]=v; }
    const d=await senden('/api/config',body);
    meld.textContent=(d.uebergangen||[]).length?'übergangen: '+d.uebergangen.join(', '):'gespeichert';
    await laden();
  }catch(e){ meld.textContent='Fehler: '+e.message; }
}
laden();
"""


def _json(x):
    import json
    return json.dumps(x)


_JS_SCHRITTE_FERTIG = (_JS_SCHRITTE.replace("%CHEV%", _json(symbol("chevron-down")))
                       .replace("%CHEVK%", _json(symbol("chevron-down", "size-4 shrink-0 text-muted-foreground")))
                       .replace("%SYMG%", _json({n: symbol(n, "size-6 shrink-0 text-muted-foreground")
                                                 for n in ("inbox", "settings-2", "bot", "file-text", "git-branch",
                                                           "file-plus", "message-square", "layout-dashboard", "list")}))
                       .replace("%SYMA%", _json({n: symbol(n, "size-7 shrink-0 text-muted-foreground")
                                                 for n in ("bot", "file-plus", "message-square", "layout-dashboard", "list")}))
                       .replace("%SYME%", _json({"check": symbol("circle-check", "size-7 shrink-0 text-success"),
                                                 "x": symbol("x", "size-7 shrink-0 text-destructive")}))
                       .replace("%SYMK%", _json({n: symbol(n, "size-5 shrink-0 text-muted-foreground") for n in
                                                 ("circle-check", "file-text", "refresh-ccw", "circle-alert", "clock", "eye", "info")}))
                       .replace("%SYM%", _json({n: symbol(n) for n in ("inbox", "settings-2", "bot", "file-text", "git-branch",
                                                                       "circle-check", "refresh-ccw", "circle-alert", "clock",
                                                                       "eye", "info")})))
_JS_ABLAUF = _JS_ABLAUF.replace("%STIFT%", _json(symbol("pencil")))
