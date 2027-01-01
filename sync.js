/* Lectura de correos bancarios (Microsoft Graph) y lectura de cada formato. Todo corre en tu navegador. */
(function(){
const BANKS={'operaciones.agora.pe':'Agora','netinterbank.com.pe':'Interbank','scotiabank.com.pe':'Scotiabank','notificacionesbcp.com.pe':'BCP','bbva.com.pe':'BBVA','notificaciones.bancofalabella.com':'Banco Falabella'};
/* los 3 primeros dígitos de un CCI (20 dígitos) dicen a qué entidad fue el dinero — registro de códigos del BCRP */
const CCI={'002':'BCP','003':'Interbank','007':'CitiBank','009':'Scotiabank','011':'BBVA','018':'Banco de la Nación','023':'Banco de Comercio','035':'Banco Pichincha','038':'BanBif','043':'Financiera Santander Consumer','049':'MiBanco','053':'Banco GNB','054':'Banco Falabella','055':'Banco Ripley','056':'Banco Santander','058':'Alfin Banco','059':'CAT','060':'ICBC','062':'Bank of China','063':'Banco BCI','080':'SURGIR','091':'Banco Compartamos','093':'Financiera Qapaq','094':'Financiera OH!','096':'Financiera Efectiva','097':'Mitsui Auto Finance','098':'Financiera Proempresa','099':'Financiera Confianza','800':'Caja Metropolitana','801':'Caja Piura','802':'Caja Trujillo','803':'Caja Arequipa','806':'Caja Cusco','807':'Caja Del Santa','808':'Caja Huancayo','809':'Caja Ica','810':'Caja Paita','811':'Caja Maynas','813':'Caja Tacna','849':'CRAC Los Andes','850':'CRAC Prymera','852':'CRAC Incasur','853':'CRAC Del Centro','910':'COOPAC Abaco','911':'COOPAC Pacifico'};
const bkCCI=s=>{const d=String(s==null?'':s).replace(/\D/g,'');return d.length===20?(CCI[d.slice(0,3)]||null):null};
const SENDERS=['no-reply@operaciones.agora.pe','servicioalcliente@netinterbank.com.pe','bancadigital@scotiabank.com.pe','notificaciones@notificacionesbcp.com.pe','procesos@bbva.com.pe','notificaciones@pe.notificaciones.bancofalabella.com'];
const MON={ene:1,feb:2,mar:3,abr:4,may:5,jun:6,jul:7,ago:8,set:9,sep:9,oct:10,nov:11,dic:12,enero:1,febrero:2,marzo:3,abril:4,mayo:5,junio:6,julio:7,agosto:8,septiembre:9,setiembre:9,octubre:10,noviembre:11,diciembre:12};
const pad=n=>String(n).padStart(2,'0');
const mon=s=>MON[String(s).toLowerCase().replace(/\./g,'')];
function hm(h,m,ap){h=+h;if(ap){ap=ap.toLowerCase();if(ap==='pm'&&h<12)h+=12;if(ap==='am'&&h===12)h=0}return pad(h)+':'+m}
const norm=t=>String(t||'').replace(/[\u200b\u00ad]/g,'').replace(/\s+/g,' ').trim();
function amt(s,usd){const m=/(US\$|\$|S\/\.?)\s*([\d,]+(?:\.\d+)?)/.exec(s||'');if(!m)return null;let v=parseFloat(m[2].replace(/,/g,''));return v}
/* Scotiabank escribe "26 dic., 08:45 am" sin año y, en feriados, con el siguiente día hábil: un pago no puede ser posterior a su correo,
   así que en ese caso vale el día en que llegó. El año es el que deja la fecha más cerca del correo (cambio de año). */
let __fcor=0;
/* fecha en hora de Lima (UTC-5) a partir de un sello ISO con su propio desfase: 2027-01-01T00:25-03:00 es 31/12 en Lima */
const fechaLima=x=>/(?:[+-]\d\d:\d\d|Z)$/.test(x)?new Date(new Date(x).getTime()-5*3600e3).toISOString().slice(0,10):x.slice(0,10);
const fechaReal=(d,mes,iso)=>{const hoy=new Date(new Date(iso).getTime()-5*3600e3).toISOString().slice(0,10),y=+hoy.slice(0,4),t=s=>Date.parse(s+'T00:00:00Z'),f=[y-1,y,y+1].map(a=>a+'-'+pad(mes)+'-'+pad(d)).sort((a,b)=>Math.abs(t(a)-t(hoy))-Math.abs(t(b)-t(hoy)))[0];if(f>hoy){__fcor=1;return hoy}if(+f.slice(0,4)!==y)__fcor=1;return f};
const limaYear=iso=>new Date(new Date(iso).getTime()-5*3600e3).getUTCFullYear();
function cat(s){s=String(s||'').toLowerCase();
 if(/cooperativa|kashio/.test(s))return'Pago de deudas';
 if(/farmac|inkafarma|mifarma|botica|mass\b|organa/.test(s))return'Salud y farmacia';
 if(/uber|rides|cabify|beat|dlc/.test(s))return'Transporte';
 if(/\bhotel|\bhostal|\bhostel|hospedaj|airbnb|booking\.?com|\bbooking\b|despegar|^latam\b|latam (?:air|per)|sky ?airline|jet ?smart|avianca|copa ?air|aerol[ií]nea|agencia de viaje|\bviajes\b|\btours?\b/.test(s))return'Viajes';
 /* van antes que piscina y mercado: "Pasaje piscina" es transporte y "Helado piscina" es comida */
 if(/\b(?:moto)?taxis?\b|\bpasajes?\b|\bbus(?:es)?\b|\bcombis?\b/.test(s))return'Transporte';
 if(/\bhelad(?:os?|er[ií]as?)(?![a-záéíóúñ])/.test(s))return'Restaurantes y delivery';
 if(/hidrandina|luz del sur|sedapal|enel|agua/.test(s))return'Luz y agua';
 if(/entel|movistar|claro|bitel|wow ?tel|internet|inlearning/.test(s))return'Telefonía e internet';
 if(/anthropic|netflix|spotify|prime|youtube|apple|google/.test(s))return'Suscripciones';
 if(/sodimac|promart|maestro|ferreter|cocinas|muebles|colchon|colchón|limpieza/.test(s))return'Hogar';
 if(/veterinar|petshop|pet ?shop|mascota|kivet/.test(s))return'Mascotas';
 if(/seguro|rimac|rímac|la positiva|mapfre|sunarp|reniec|notari|migraciones|tramite|trámite/.test(s))return'Seguros y trámites';
 if(/gimnasio|\bgym\b|piscina|natacion|nataci[oó]n|futbol|fútbol|fulbito|smart ?fit|sportlife|bodytech|centros? recreacional(?:es)?/.test(s))return'Deporte y actividades';
 if(/supermerc|tottus|wong|vivanda|plaza ?vea|pvea|mercado|bodega|minimarket/.test(s))return'Mercado y supermercado';
 if(/universidad|colegio|instituto|curso|udemy|coursera|libreria|librería|matricula|matrícula|senati/.test(s))return'Educación';
 if(/peluquer|barber|sephora|zara|h&m|ropa|boutique/.test(s))return'Ropa y cuidado personal';
 if(/cinerama|cineplanet|cinemark|cinestar|teleticket|joinnus|\bcines?\b|parques? de diversiones|\bmuseos?\b/.test(s))return'Entretenimiento';
 if(/kfc|chicken|cevicher|restaur|pizza|tai loy|chifa|izi\*|bembos|burger|quebotana|pollo|poller|cafe|coffee|starbucks|rappi|pedidosya|delivery/.test(s))return'Restaurantes y delivery';
 if(/rex|plaza/.test(s))return'Comida y ocio';
 if(/falabella|ecommerce|tizza|carteras|compra|dp |tienda|saga|ripley/.test(s))return'Compras';
 return'Otros'}
/* "soy yo mismo" (traspaso entre tus cuentas, no gasto ni ingreso): se arma a partir del nombre de quien inició sesión, para que funcione con cualquier usuario, no solo con un nombre fijo */
const OWN_DEFAULT=/^\s*rub[eé]n(\s+g|\s+gu|\b.*ramos)|ramos[\s-]+bernardo|^ru\*+|^(?=.*\bru\*)\s*(?:(?:ru|gu|ra|be)\*+\s*){2,4}$/i;
function buildOwnRe(nombre){const W=String(nombre||'').normalize('NFC').trim().split(/\s+/).filter(Boolean);if(W.length<2)return null;
 /* las tildes no cuentan: el perfil dice "Rubén" y el banco puede escribir "Ruben" (o al revés) */const AC={a:'áàä',e:'éèë',i:'íìï',o:'óòö',u:'úùü'},acc=t=>t.normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[aeiou]/gi,c=>'['+c+AC[c.toLowerCase()]+']'),esc=s=>acc(s.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')),first=W[0],last=W[W.length-1],secondLast=W.length>2?W[W.length-2]:'';
 const alt=['^\\s*'+esc(first)+'\\b'];/* el nombre, solo o seguido de lo que sea */
 if(secondLast&&last)alt.push(esc(secondLast)+'[\\s-]+'+esc(last));/* los apellidos juntos, sin el nombre */
 const inits=W.map(w=>esc(w.slice(0,2)));alt.push('^'+inits[0]+'\\*+');/* nombre enmascarado solo: "Ru***" */
 if(inits.length>1)alt.push('^(?=.*\\b'+inits[0]+'\\*)\\s*(?:(?:'+inits.join('|')+')\\*+\\s*){2,4}$');/* nombre completo enmascarado, en cualquier orden */
 try{return new RegExp(alt.join('|'),'i')}catch(e){return null}}
/* ¿el nombre del correo es el del titular? Compara palabra por palabra con su nombre completo y responde:
   'mia' (su primer nombre y al menos un apellido, sin nada que contradiga), 'otro' (hay un nombre o apellido que no es suyo) o 'duda'.
   Tolera tildes, la letra con tilde perdida ("Rubn"), nombres pegados, iniciales y nombres cortados ("Ram***"). */
const nf=t=>String(t||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
const NPART=/^(de|del|la|las|los|san|santa|y)$/;
const NRUIDO=new Set('interbank bcp bbva scotiabank falabella banbif pichincha mibanco agora yape plin lukita tunki bim banco cuenta cta ahorro ahorros soles con de del la las los san santa y'.split(' '));
const nVar=w=>[nf(w),nf(String(w).normalize('NFC').replace(/[áéíóúüñ]/gi,''))];
const nPierde=(a,b)=>{if(a.length<4||b.length!==a.length-1)return false;for(let i=1;i<a.length;i++)if(/[aeioun]/.test(a[i])&&a.slice(0,i)+a.slice(i+1)===b)return true;return false};
const nEq=(w,x)=>{const m=/^([a-z]+)\*+$/.exec(x);if(m)return nVar(w).some(v=>v.startsWith(m[1]));if(/^[a-z]\.?$/.test(x))return nf(w)[0]===x[0];return nVar(w).includes(x)||nPierde(nf(w),x)};
/* separa nombres y apellidos: los dos últimos son apellidos (sin contar "de", "la"…) */
function nPartes(n,nom){const W=String(n||'').normalize('NFC').trim().split(/\s+/).filter(w=>w&&!NPART.test(nf(w)));if(W.length<2)return null;const c=W.length===2?1:Math.max(1,Math.min(nom||W.length-2,W.length-1));return{nom:W.slice(0,c),ape:W.slice(c),completo:W.length>=4}}
function nClas(W,s,completo){s=String(s==null?'':s).replace(/^\s*(?:plin|yape|lukita|tunki|bim|agora)\b\s*[-–:]?\s*/i,'').replace(/(\S)\s*\(.*$/,'$1');/* lo que va entre paréntesis es el banco o el medio */
 if(!/\s/.test(s.trim()))s=s.replace(/([a-záéíóúüñ])([A-ZÁÉÍÓÚÑ])/g,'$1 $2');
 const T=nf(s).replace(/[^a-z*.\s]/g,' ').split(/\s+/).filter(t=>/[a-z]/.test(t)&&!NRUIDO.has(t));const uN=new Set(),uA=new Set();let x=0;
 for(const t of T){let i=W.nom.findIndex((w,k)=>!uN.has(k)&&nEq(w,t));if(i>=0){uN.add(i);continue}i=W.ape.findIndex((w,k)=>!uA.has(k)&&nEq(w,t));if(i>=0){uA.add(i);continue}/* la última palabra puede venir cortada sin asteriscos: "RUBEN GUILLERMO RA" */if(t===T[T.length-1]&&t.length>=2&&T.length>1){const pre=w=>nVar(w).some(v=>v.startsWith(t));i=W.ape.findIndex((w,k)=>!uA.has(k)&&pre(w));if(i>=0){uA.add(i);continue}i=W.nom.findIndex((w,k)=>!uN.has(k)&&pre(w));if(i>=0){uN.add(i);continue}}x++}
 /* nombre completo con las palabras mal separadas: "RAMO S BERNARDO" */if(completo){const J=T.join(''),N=W.nom.map(nf).join(''),A=W.ape.map(nf).join('');if(J.includes(N+A)||J.includes(A+N))return'mia'}
 const n0=uN.has(0),a=uA.size;
 if(n0&&W.ape.length>1&&a===W.ape.length&&x<2)return'mia';
 if(x)return n0&&a&&!completo?'duda':'otro';
 if(n0&&a)return'mia';return n0||(uN.size&&a)?'duda':'otro'}
const LSJ=k=>{try{return JSON.parse(localStorage.getItem(k)||'null')}catch(e){return null}};
/* nombre completo: el que saluda el banco en sus correos; si no hay, el del Perfil si trae al menos 3 palabras; si no, el de la cuenta de Microsoft */
function titular(){const c=LSJ('perfil.cta')||{},t=LSJ('perfil.tit');if(t&&t.full&&(!t.correo||!c.correo||t.correo===c.correo))return{n:t.full,nom:t.nom||0,ok:1};
 let p='';try{p=(localStorage.getItem('perfil.nombre')||'').trim()}catch(e){}if(p.split(/\s+/).length>=3)return{n:p,nom:0,ok:p.split(/\s+/).length>=4};
 return{n:c.nombre||'',nom:0,ok:String(c.nombre||'').trim().split(/\s+/).length>=4}}
/* aprende el nombre del saludo: Falabella lo escribe completo y BCP trae solo los nombres (sirve para saber dónde empiezan los apellidos) */
function aprender(mails){const c=LSJ('perfil.cta')||{},cw=String(c.nombre||'').trim().split(/\s+/).filter(Boolean);let t=LSJ('perfil.tit')||{};if(t.correo&&c.correo&&t.correo!==c.correo)t={};let ch=0;
 (mails||[]).forEach(m=>{const b=bankOf(m.from);if(b!=='Banco Falabella'&&b!=='BCP')return;const x=norm(m.text).slice(0,3000);
  if(b==='Banco Falabella'){const q=/(?:^|[.\]!]\s*|\s)((?:[A-ZÁÉÍÓÚÜÑ]{2,}\s+){2,6}[A-ZÁÉÍÓÚÜÑ]{2,}),\s*tu transferencia est[aá] lista/.exec(x);if(!q)return;const f=q[1].trim();
   /* si la cuenta de Microsoft tiene otro nombre, ese correo es de otra persona: no se aprende */if(cw.length>1&&!f.split(/\s+/).some(w=>nEq(w,nf(cw[0]))))return;if(t.full!==f&&!t.full){t.full=f;ch=1}}
  else{const q=/Hola,?\s+([A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+(?:\s+[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+){0,3}),/.exec(x);if(q&&!t.dado){t.dado=q[1].trim();ch=1}}});
 if(t.full&&t.dado){const F=t.full.split(/\s+/),G=t.dado.split(/\s+/);const n=G.every((g,i)=>F[i]&&nEq(F[i],nf(g)))?G.length:0;if(n&&n!==t.nom){t.nom=n;ch=1}}
 if(ch){if(c.correo)t.correo=c.correo;try{localStorage.setItem('perfil.tit',JSON.stringify(t))}catch(e){}}return ch}
let __oK,__oW=null,__oC=false,__aK,__aR=null;
const OWN={last:null,cls(s){const t=titular(),k=t.n+'|'+t.nom;if(k!==__oK){__oK=k;__oW=nPartes(t.n,t.nom);__oC=!!t.ok}return __oW?nClas(__oW,s,__oC):'otro'},
 test(s){const r=OWN.cls(s)==='mia';if(r)OWN.last=String(s);return r},
 /* cómo lo decidía la regla anterior: solo para detectar qué movimientos guardados cambian de lado */
 antes(s){const n=(LSJ('perfil.cta')||{}).nombre||'';if(n!==__aK){__aK=n;__aR=(n&&buildOwnRe(n))||OWN_DEFAULT}return __aR.test(String(s==null?'':s).replace(/^\s*(?:plin|yape|lukita|tunki|bim|agora)\b\s*[-–:]?\s*/i,''))}};
const bkName=v=>{v=String(v||'').trim();if(!v)return '';if(/agora|\bsip\b|\boh!?(\b|$)/i.test(v))return 'Agora';const K=[[/interbank/i,'Interbank'],[/\bbcp\b|cr[eé]dito del per/i,'BCP'],[/bbva|continental/i,'BBVA'],[/scotia/i,'Scotiabank'],[/falabella/i,'Banco Falabella'],[/ripley/i,'Banco Ripley'],[/pichincha/i,'Banco Pichincha'],[/banbif|interamericano/i,'BanBif'],[/mibanco/i,'Mibanco'],[/naci[oó]n/i,'Banco de la Nación'],[/gnb/i,'Banco GNB']];for(const[r,n]of K)if(r.test(v))return n;/* banco que no está en la lista: el nombre del correo, sin S.A. y con mayúscula inicial */return v.replace(/\s*S\.?\s*A\.?\s*A?\.?$/i,'').replace(/\s+/g,' ').toLowerCase().replace(/(^|\s)\S/g,c=>c.toUpperCase()).slice(0,40)};
const mk=(o)=>Object.assign({origen:null,nro:null,comision:0,porConfirmar:0},o);
const first=(re,t)=>{const m=re.exec(t);return m?m[1].trim():null};
const IGNORE=/configuraci|estado de cuenta|on\/off|prender|apagar|modo calle|cambio de banco|clave|contrase|bienvenid|promoci|consentimiento|solicitud de retiro|actualiz|token|afiliaci|seguridad|límite|limite|recordatorio|tus movimientos con|bloque/i;

function agora(s,t){const op=first(/Operación realizada:\s*(.+?)\s+Monto/,t);if(!op)return null;
 const monto=amt(first(/Monto\s+(S\/\s*[\d,.]+)/,t));const fh=/Fecha y Hora\s+(\d\d)\/(\d\d)\/(\d{4})\s*-\s*(\d\d:\d\d)/.exec(t);if(monto==null||!fh)return null;
 const fecha=fh[3]+'-'+fh[2]+'-'+fh[1],hora=fh[4],nro=first(/Nro\. de Operación\s+(\d+)/,t);
 const cm=/Comisión\s+(Gratis|S\/\s*[\d.,]+)/.exec(t),com=cm&&cm[1]!=='Gratis'?parseFloat(cm[1].replace(/[^\d.]/g,''))||0:0;
 const base={banco:'Agora',monto,fecha,hora,nro,comision:com};
 if(/^Transferencia a mis cuentas/i.test(op))return mk(Object.assign(base,{tipo:'propia',destino:first(/Destino\s+(.+?)\s+Fecha y Hora/,t)||'',origen:first(/Origen\s+(.+?)\s+Destino/,t)}));
 if(/^Transferencia a otro banco/i.test(op)){const d=(first(/Destino\s+(.+?)\s+Fecha y Hora/,t)||'').replace(/\s+\d[\d-]{8,}\d\s*$/,'').trim(),or=first(/Origen\s+(.+?)\s+Destino/,t)||'';const it=/ITF\s+(Gratis|S\/\s*[\d.,]+)/.exec(t);if(it&&it[1]!=='Gratis')base.comision=(base.comision||0)+(parseFloat(it[1].replace(/[^\d.]/g,''))||0);
  if(OWN.test(d)){const bk=(/\b(interbank|bcp|bbva|scotiabank|falabella|agora)\b/i.exec(d)||[])[1];return mk(Object.assign(base,{tipo:'propia',origen:or,destino:bk?{interbank:'Interbank',bcp:'BCP',bbva:'BBVA',scotiabank:'Scotiabank',falabella:'Banco Falabella',agora:'Agora'}[bk.toLowerCase()]:'Otro banco'}))}
  {const bk=(/\s+(interbank|bcp|bbva|scotiabank|falabella|banbif|pichincha|caja\s+\S+|mibanco)\s*$/i.exec(d)||[]);return mk(Object.assign(base,{tipo:'gasto',origen:or,destino:bk[0]?d.slice(0,-bk[0].length).trim():d,categoria:'Transferencias a terceros',medio:bk[1]?bk[1].replace(/\b\w/g,c=>c.toUpperCase()).replace(/^(Bcp|Bbva)$/,x=>x.toUpperCase()):'Otro banco'}))}}
 if(/^Recarga celular/i.test(op)){const cel=first(/Celular\s+(\d{6,})/,t)||'',em=(first(/Empresa\s+(.+?)\s+Fecha y Hora/,t)||'').trim();return mk(Object.assign(base,{tipo:'gasto',destino:(em?em.replace(/\b\w/g,c=>c.toUpperCase()):'Recarga')+(cel?' · '+cel:''),categoria:'Telefonía e internet',medio:'Recarga'}))}
 if(/^Transferencia a cuentas/i.test(op)){const d0=(first(/Destino\s+(.+?)\s+Fecha y Hora/,t)||'').replace(/\s+(Tarjeta|Cuenta)\b.*$/i,'').trim(),or=first(/Origen\s+(.+?)\s+Destino/,t)||'';if(d0&&OWN.test(d0))return mk(Object.assign(base,{tipo:'propia',origen:or,destino:'Agora'}));return mk(Object.assign(base,{tipo:'gasto',destino:d0||'Sin nombre',categoria:'Transferencias a terceros',medio:'Agora'}))}
 if(/^Enviar a celular/i.test(op)){let me=first(/Destino\s+(.+?)\s+Fecha y Hora/,t)||'Sin indicar';/* el correo no dice a qué banco fue, pero sí que se envió a un celular: ese es el medio real */if(/^entidad financiera$/i.test(me))me='Celular';
  const ea=first(/Enviado a\s+(.+?)\s+\*/,t)||first(/Enviado a\s+(.+?)\s+Destino/,t)||'';/* a tu propio Yape o cuenta: es entre tus cuentas */if(ea&&OWN.test(ea))return mk(Object.assign(base,{tipo:'propia',destino:me}));
  return mk(Object.assign(base,{tipo:'gasto',destino:ea,categoria:'Transferencias a terceros',medio:me}))}
 if(/^Pago (a comercios|de servicios)/i.test(op)){const e=first(/Empresa\s+(.+?)\s+Fecha y Hora/,t)||'';return mk(Object.assign(base,{tipo:'gasto',destino:e,categoria:cat(e)}))}
 if(/^Recarga/i.test(op)){const e=first(/Empresa\s+(.+?)\s+Fecha y Hora/,t)||'Recarga celular';return mk(Object.assign(base,{tipo:'gasto',destino:e,categoria:'Telefonía e internet'}))}
 {const e=first(/Empresa\s+(.+?)\s+Fecha y Hora/,t);if(e)return mk(Object.assign(base,{tipo:'gasto',destino:e,categoria:cat(e)}))}
 return null}

function interbank(s,t){
 /* "Ruben, realizaste un consumo con tu Tarjeta ...": consumo con tarjeta de débito/crédito, con Tarjeta/Comercio/Monto/Fecha/Hora como campos separados */
 if(/realizaste un consumo con tu tarjeta/i.test(s)){
  const tj=first(/Tarjeta:?\s+(\*+\d+)/,t),com=(first(/Comercio:?\s+(.+?)\s+Monto:/,t)||'').trim(),monto=amt(first(/Monto:?\s+(S\/\.?\s*[\d,.]+|US\$\s*[\d,.]+)/,t));
  const fd=/Fecha:?\s+(\d{1,2})\/(\d{1,2})\/(\d{4})/.exec(t),hr=/Hora:?\s+(\d{1,2}):(\d\d)\s*([AP]M)/i.exec(t);
  if(monto==null||!fd||!hr||!com)return null;
  const bim=/^BIM-(.+)$/i.exec(com),nombre=(bim?bim[1]:com).trim(),base={banco:'Interbank',monto,fecha:fd[3]+'-'+pad(fd[2])+'-'+pad(fd[1]),hora:hm(hr[1],hr[2],hr[3]),origen:tj?'Tarjeta '+tj:null};
  /* un consumo "BIM-<nombre>" es en realidad un envío a una persona por BIM, no una compra en un comercio */
  if(bim)return mk(Object.assign(base,{tipo:'gasto',destino:nombre,categoria:'Transferencias a terceros',medio:'BIM'}));
  return mk(Object.assign(base,{tipo:'gasto',destino:nombre,categoria:cat(nombre)}))}
 if(/Constancia de Pago Plin/i.test(s)){const fh=/(?:Fecha y hora:?\s+)?\b(\d{1,2})\s+([A-Za-zñ]{3,})\.?\s+(\d{4})\s+(\d{1,2}):(\d\d)\s*([AP]M)/i.exec(t);const monto=amt(first(/Monto y moneda:?\s+(.+)$/,t)||first(/Moneda y monto:?\s+(S\/\s*[\d,.]+|US\$\s*[\d,.]+)/,t));if(!fh||monto==null||!mon(fh[2]))return null;
  const dest=first(/Destinatario:?\s+(.+?)\s+Destino\b/,t)||'';const base={banco:'Interbank',monto,fecha:fh[3]+'-'+pad(mon(fh[2]))+'-'+pad(fh[1]),hora:hm(fh[4],fh[5],fh[6]),nro:first(/Código de operación:?\s+(\d+)/,t),origen:first(/Cuenta cargo:?\s+(.+?)\s+Destinatario/,t),destino:dest};
  const bd=first(/Destino:?\s+(.+?)\s+(?:Monto y moneda|Moneda y monto)/,t);
  if(OWN.test(dest))return mk(Object.assign(base,{tipo:'propia',destino:bkName(bd)||bd||'Tus cuentas'}));
  return mk(Object.assign(base,{tipo:'gasto',categoria:'Transferencias a terceros',medio:bd||'Sin indicar'}))}
 if(/^Constancia de (pago|recarga)/i.test(s)){
  const fh=/(?:Fecha y hora:?\s+)?\b(\d{1,2})\s+([A-Za-zñ]{3,})\.?\s+(\d{4})\s+(\d{1,2}):(\d\d)\s*([AP]M)/i.exec(t);const monto=amt(first(/Moneda y monto:?\s+(.+?)(?:\s+Realiza|$)/,t));if(!fh||monto==null||!mon(fh[2]))return null;
  const e=first(/Empresa:?\s+(.+?)\s+(?:Recibo|Tel[eé]fono|Datos|Moneda y monto)/,t)||first(/Comercio:?\s+(.+?)\s+Moneda y monto/,t)||'';
  /* pago con tarjeta (QR o POS): el origen viene en "Medio de pago" */const mp=first(/Medio de pago:?\s+(.+?)\s+Comercio/,t);
  return mk({tipo:'gasto',banco:'Interbank',monto,fecha:fh[3]+'-'+pad(mon(fh[2]))+'-'+pad(fh[1]),hora:hm(fh[4],fh[5],fh[6]),nro:first(/Código de operación:?\s+(\d+)/,t),origen:first(/Cuenta cargo:?\s+(.+?)\s+Empresa/,t)||(mp?mp.replace(/\s*\d{4,6}\*+(\d{4})$/,' ****$1'):null),destino:e.replace(/^(.+?)\s+\1$/i,'$1'),categoria:/recarga/i.test(s)?'Telefonía e internet':cat(e)})}
 if(/^Constancia de transferencia/i.test(s)){
  const fh=/(?:Fecha y hora:?\s+)?\b(\d{1,2})\s+([A-Za-zñ]{3,})\.?\s+(\d{4})\s+(\d{1,2}):(\d\d)\s*([AP]M)/i.exec(t);/* el monto se lee quedándose solo con la cifra: en algunas constancias viene al final y le sigue más texto */const monto=amt(first(/(?:Moneda y monto|Monto y moneda):?\s+((?:S\/|US\$)\s*[\d,.]+)/,t));if(!fh||monto==null||!mon(fh[2]))return null;
  /* dos plantillas de la misma constancia: unas traen "Cuenta destino" y otras "Destinatario" */
  const dest=first(/(?:Cuenta destino|Destinatario):?\s+(.+?)\s+(?:Tipo de operaci|Moneda y monto|Monto y moneda)/,t)||'';
  const base={banco:'Interbank',monto,fecha:fh[3]+'-'+pad(mon(fh[2]))+'-'+pad(fh[1]),hora:hm(fh[4],fh[5],fh[6]),nro:first(/Código de operación:?\s+(\d+)/,t),origen:first(/Cuenta (?:a )?cargo:?\s+(.+?)\s+(?:Cuenta destino|Destinatario)/,t),destino:dest.replace(/\s+\d{8,}.*$/,'').replace(/\s+Soles\s*$/,'')};
  if(/^(Cuenta\s+)?(Simple|Sueldo|Ahorro|Corriente|Digital|Millonaria)\b/i.test(dest)||OWN.test(dest))return mk(Object.assign(base,{tipo:'propia'}));
  /* Interbank pone el CCI de 20 dígitos cuando el dinero sale a otro banco y el número de cuenta de 13 cuando se queda en casa */
  const dg=String(dest||'').replace(/\D/g,'');
  return mk(Object.assign(base,{tipo:'gasto',categoria:'Transferencias a terceros',medio:bkCCI(dest)||(dg.length===13?'Interbank':'Entidad financiera')}))}
 return null}

function scotia(s,t,rcv){
 /* Plin, formato nuevo: "Pagaste con Plin <destinatario> S/ N  Fecha y hora 28 oct. 2026 - 08:13 p. m." */
 if(/Pagaste con Plin/i.test(t)){const pm=/Pagaste con Plin\s+(.+?)\s+(S\/\s*[\d,.]+|US\$\s*[\d,.]+)/i.exec(t),fh=/Fecha y hora\s+(\d{1,2})\s+([a-zñ]{3,})\.?\s+(\d{4})\s*-\s*(\d{1,2}):(\d\d)\s*([ap])\.?\s*m\.?/i.exec(t);if(!pm||!fh||!mon(fh[2]))return null;
  const monto=amt(pm[2]);if(monto==null)return null;const dest=pm[1].trim(),og=/Origen\s+(.+?)\s+\*+\s*\*+\s*(\d{4})/.exec(t),md=first(/Destino\s+(?:\*+\s*)+\d+\s+(.+?)\s+Comisi[oó]n/i,t);
  const cm=/Comisión\s+(Gratis|S\/\s*[\d.,]+)/.exec(t),com=cm&&cm[1]!=='Gratis'?parseFloat(cm[1].replace(/[^\d.]/g,''))||0:0;
  const base={banco:'Scotiabank',monto,fecha:fh[3]+'-'+pad(mon(fh[2]))+'-'+pad(fh[1]),hora:hm(fh[4],fh[5],fh[6]+'m'),nro:first(/N[°º]\s*de operación\s+([\d.]+)/i,t),origen:og?og[1]+' ***'+og[2]:null,comision:com,destino:dest};
  if(OWN.test(dest))return mk(Object.assign(base,{tipo:'propia'}));
  return mk(Object.assign(base,{tipo:'gasto',categoria:'Transferencias a terceros',medio:md||'Plin'}))}
 /* Plin recibido: "Constancia de operación - Recepción Transferencia Plin", sin remitente visible */
 if(/Recepci[oó]n Transferencia Plin/i.test(s)){const fh=/Fecha y hora:\s*(\d{1,2})\/(\d{1,2})\/(\d{4})\s+a las\s+(\d{1,2}):(\d\d)/i.exec(t);const m=amt(first(/Monto recibido:\s*(S\/\s*[\d,.]+|US\$\s*[\d,.]+)/,t));if(!fh||m==null)return null;
  return mk({tipo:'ingreso',banco:'Scotiabank',monto:m,fecha:fh[3]+'-'+pad(fh[2])+'-'+pad(fh[1]),hora:pad(fh[4])+':'+fh[5],nro:first(/N[uú]mero de operaci[oó]n:?\s*(\S+)/,t),categoria:'Yape y Plin recibidos',medio:'Plin'})}
 const fh=/(\d{1,2})\s+([a-zñ]{3})\.?,\s*(\d{1,2}):(\d\d)\s*([ap]m)/i.exec(t);if(!fh||!mon(fh[2]))return null;
 const fecha=fechaReal(fh[1],mon(fh[2]),rcv),hora=hm(fh[3],fh[4],fh[5]);const nro=first(/Número de operación\s+([\d.]+)/,t);
 if(/Pago de servicio/i.test(t)&&/Monto pagado:/.test(t)){const m=amt(first(/Monto pagado:\s*(S\/\s*[\d,.]+|US\$\s*[\d,.]+)/,t));if(m==null)return null;const e=first(/Empresa o institución:\s*(.+?)\s+Servicio:/,t)||'';
  return mk({tipo:'gasto',banco:'Scotiabank',monto:m,fecha,hora,nro,origen:first(/Pagado con:\s*(.+?)\s+\*+/,t),destino:e,categoria:cat(e)})}
 if(/Recarga de celular/i.test(t)&&/Monto de recarga:/.test(t)){const m=amt(first(/Monto de recarga:\s*(S\/\s*[\d,.]+|US\$\s*[\d,.]+)/,t));if(m==null)return null;const op=first(/Operador:\s*(.+?)\s+N[uú]mero de celular/,t)||'',cel=first(/N[uú]mero de celular:\s*(\d+)/,t)||'';
  return mk({tipo:'gasto',banco:'Scotiabank',monto:m,fecha,hora,nro,origen:first(/Pagado con:\s*(.+?)\s+\*+/,t),destino:(op||'Recarga celular')+(cel?' · '+cel:''),categoria:'Telefonía e internet'})}
 if(/Pago con QR/i.test(t)&&/Pagaste a:/.test(t)){const m=amt(first(/Monto:\s*(S\/\s*[\d,.]+|US\$\s*[\d,.]+)/,t));if(m==null)return null;const e=first(/Pagaste a:\s*(.+?)(?:\s+(?:Con Plin|Con Yape|Muchas|Nota:|https?:)|$)/,t)||'';const tj=first(/Pagaste con:\s*(.+?)\s+\*+\s*\*+\s*\*+\s*\*+\s*(\d{4})/,t);const n4=/\*{4}\s*(\d{4})\s+Monto:/.exec(t);
  return mk({tipo:'gasto',banco:'Scotiabank',monto:m,fecha,hora,nro,origen:tj?tj+(n4?' ****'+n4[1]:''):'Tarjeta de Débito',destino:e,categoria:cat(e)})}
 let origen=first(/Cuenta de origen:\s*(.+?)\s+Monto enviado:/,t);if(origen)origen=origen.replace(/\*+\s*\*+/,'***');
 const monto=amt(first(/Monto enviado:\s*(S\/\s*[\d,.]+|US\$\s*[\d,.]+)/,t));if(monto==null)return null;
 const cm=/Comisión:\s*(Gratis|S\/\s*[\d.,]+)/.exec(t),com=cm&&cm[1]!=='Gratis'?parseFloat(cm[1].replace(/[^\d.]/g,''))||0:0;
 const base={banco:'Scotiabank',monto,fecha,hora,nro,origen,comision:com};
 if(/Transferencia Plin/i.test(s)){const dest=first(/Enviado a:\s*(.+?)\s+\*\*\*\s+\*\*\*/,t)||first(/Enviado a:\s*(.+?)\s+(?:Descripci[oó]n:|Con Plin|Muchas|Nota:|https?:)/,t)||'';
  /* a veces "Destino" trae el código de la entidad (lista del BCRP) en vez del nombre */const dr=first(/Destino:\s*(.+?)\s+(?:Comisión|Enviado a)/,t)||'',ENT={'0002':'BCP','0003':'Interbank','0009':'Scotiabank','0011':'BBVA','0018':'Banco de la Nación','0035':'Banco Pichincha','0038':'BanBif','0049':'Mibanco','0053':'Banco GNB','0054':'Banco Falabella','0055':'Banco Ripley','0094':'Agora'},med=/^\d{3,4}$/.test(dr)?(ENT[dr.padStart(4,'0')]||'Entidad '+dr):(dr||'Sin indicar');
  /* a tu nombre (completo o enmascarado): es un traspaso a tu cuenta en esa entidad */if(OWN.test(dest))return mk(Object.assign(base,{tipo:'propia',destino:bkName(med)||med}));
  return mk(Object.assign(base,{tipo:'gasto',categoria:'Transferencias a terceros',destino:dest,medio:med}))}
 if(/otro banco/i.test(s)){const cd=first(/Cuenta de destino:\s*(.+?)\s+(?:Descripci[oó]n|Muchas gracias|Aviso de Confidencialidad|Nota:)/,t)||first(/Cuenta de destino:\s*(.+?)(?:\s+\d{3}-|\s+Muchas)/,t)||'',nm=cd.replace(/\s+\d{3}-[\d-]+.*$/,'').trim(),bt=(/\d{3}-[\d-]+\s+(.+)$/.exec(cd)||[])[1]||'',bk=bkName(bt);
  /* a tu nombre (completo o enmascarado): es tuya, con el banco de destino */if(nm&&OWN.test(nm))return mk(Object.assign(base,{tipo:'propia',porConfirmar:0,destino:bk||'Otro banco'}));
  return mk(Object.assign(base,{tipo:'propia',porConfirmar:1,destino:(nm||'Otro banco').slice(0,60)}))}
 if(/entre mis cuentas/i.test(s))return mk(Object.assign(base,{tipo:'propia',destino:first(/Cuenta de destino:\s*(.+?)\s+Muchas/,t)||'Tus cuentas'}));
 return null}

function bcp(s,t){
 const fh=/(\d{1,2}) de ([A-Za-záéíóú]+) de (\d{4}) - (\d{1,2}):(\d\d) ([AP]M)/i.exec(t);if(!fh||!mon(fh[2]))return null;
 const fecha=fh[3]+'-'+pad(mon(fh[2]))+'-'+pad(fh[1]),hora=hm(fh[4],fh[5],fh[6]),nro=first(/Número de operación\s+(\d+)/,t);
 /* el pago con QR llega con la misma estructura que el yapeo: solo cambia que el nombre no termina en asteriscos */
 if(/Yapeo a Celular|Pago con QR/i.test(s)){const monto=amt(first(/Monto enviado\s+(S\/\s*[\d,.]+)/,t));if(monto==null)return null;const dest=(first(/Enviado a\s+(.+?)\s+Destino/,t)||first(/Enviado a\s+(.+?)\s+\*+/,t)||'').replace(/\s*\*+\s*\d*\s*$/,'').trim();
  const base={banco:'BCP',monto,fecha,hora,nro,origen:first(/Desde\s+(.+?)\s+Moneda/,t),destino:dest};
  if(OWN.test(dest))return mk(Object.assign(base,{tipo:'propia'}));
  return mk(Object.assign(base,{tipo:'gasto',categoria:'Transferencias a terceros',medio:first(/Destino\s+(.+?)\s+Desde/,t)||'Sin indicar'}))}
 if(/Transferencia a Otros Bancos/i.test(s)){const monto=amt(first(/Monto enviado\s+(S\/\s*[\d,.]+|US\$\s*[\d,.]+)/,t));if(monto==null)return null;const dest=first(/Enviado a\s+(.+?)\s+\*{4}/,t)||'';
  const base={banco:'BCP',monto,fecha,hora,nro,origen:first(/Desde\s+(.+?)\s+(?:Mensaje|Canal)/,t),destino:dest,comision:parseFloat((first(/Comisión\s+S\/\s*([\d.]+)/,t)||'0'))||0};
  /* a tu nombre en otro banco: llega a ese banco (p. ej. Scotiabank Peru S.a.a → Scotiabank) */const bd=(first(/Banco destino\s+(.+?)\s+(?:Moneda|Tipo de env)/,t)||'').trim();
  if(OWN.test(dest))return mk(Object.assign(base,{tipo:'propia'},bd?{destino:bkName(bd)}:{}));
  /* el correo trae "Banco destino": se usa también cuando el dinero va a otra persona, igual que en los demás bancos */
  return mk(Object.assign(base,{tipo:'gasto',categoria:'Transferencias a terceros',medio:bkName(bd)||(bd?bd.toLowerCase().replace(/(^|\s)\S/g,c=>c.toUpperCase()):(bkCCI(dest)||'Entidad financiera'))}))}
 if(/Entre mis Cuentas/i.test(s)){const monto=amt(first(/Monto transferido\s+(S\/\s*[\d,.]+)/,t));if(monto==null)return null;
  return mk({tipo:'propia',banco:'BCP',monto,fecha,hora,nro,origen:first(/Desde\s+(.+?)\s+Enviado a/,t),destino:first(/Enviado a\s+(.+?)\s+Canal/,t)||'Tus cuentas'})}
 if(/Realizaste un consumo/i.test(s)){const monto=amt(first(/Total del consumo\s+(S\/\s*[\d,.]+|US\$\s*[\d,.]+)/,t));if(monto==null)return null;const e=first(/Empresa\s+(.+?)\s+Número de operación/,t)||'';
  const tj=first(/Número de Tarjeta de Débito\s+\*+(\d{4})/,t);
  return mk({tipo:'gasto',banco:'BCP',monto,fecha,hora,nro,origen:tj?'Tarjeta de Débito BCP ****'+tj:'Tarjeta de Débito BCP',destino:e,categoria:/^plin-|^yape/i.test(e)?'Transferencias a terceros':cat(e),medio:/^plin-/i.test(e)?'Plin':(/^yape/i.test(e)?'Yape':undefined)})}
 return null}

function bbva(s,t){
 /* Retiro sin tarjeta: formato antiguo (Importe enviado …) y nuevo (Tu retiro sin tarjeta de S/ N está listo) */
 if(/Retiro sin tarjeta/i.test(s)){const monto=amt(first(/Importe (?:enviado|cargado)\s+(S\/\s*[\d,.]+)/,t)||first(/retiro sin tarjeta de\s+(S\/\s*[\d,.]+)/i,t));const fh=/Fecha y hora de la operación:?\s+(\d{1,2})(?: de)? ([a-zñáé]+),?(?: de)? (\d{4}),? (\d{1,2}):(\d\d)/i.exec(t);if(monto==null||!fh||!mon(fh[2]))return null;
  const og=first(/Cuenta de origen:?\s+(.+?)\s+(?:Celular|Titular)/i,t);
  return mk({tipo:'gasto',banco:'BBVA',monto,fecha:fh[3]+'-'+pad(mon(fh[2]))+'-'+pad(fh[1]),hora:pad(fh[4])+':'+fh[5],nro:first(/N[uú]mero de operación:?\s+(\d+)/i,t),origen:og?og.replace(/^•\s*/,'****'):null,destino:'Retiro sin tarjeta',categoria:'Efectivo'})}
 if(/Transf\. Interbancaria|Transf\. a ctas\. propias/i.test(s)){const monto=amt(first(/Importe transferido\s*(S\/\s*[\d,.]+|US\$\s*[\d,.]+)/,t));const fh=/Fecha y hora de la operación\s*(\d{1,2}) ([a-zñáé]+),? (\d{4}),? (\d{1,2}):(\d\d)/i.exec(t);if(monto==null||!fh||!mon(fh[2]))return null;
  /* el correo a veces llega sin espacio entre una etiqueta y su valor (p. ej. "Banco de destinoBANCO DE CRÉDITO DEL PERÚ"); por eso aquí se exige solo \s* (cero o más), no \s+, entre cada etiqueta y su valor */
  const dest=first(/Nombre del beneficiario\s*(.+?)(?:\s*Esta cuenta|\s*Recuerda|$)/,t)||'';
  const base={banco:'BBVA',monto,fecha:fh[3]+'-'+pad(mon(fh[2]))+'-'+pad(fh[1]),hora:pad(fh[4])+':'+fh[5],nro:first(/Número de operación\s*(\d+)/,t),origen:first(/Cuenta de origen\s*(.+?)\s*Cuenta de destino/,t),destino:dest||first(/Banco de destino\s*(.+?)\s*Nombre/,t)||'',comision:parseFloat((first(/Comisi[oó]n(?: otra plaza)?\s*S\/\s*([\d.]+)/,t)||'0'))||0};
  /* banco que recibe (p. ej. BANCO DE CRÉDITO DEL PERÚ → BCP; BANCO INTERAMERICANO DE FINANZ → BanBif) */const bd=(first(/Banco de destino\s*(.+?)\s*Nombre/,t)||'').trim();
  /* BBVA ya dice en el propio correo si la cuenta de destino es tuya o no ("Esta cuenta es propia" / "Esta cuenta NO ES PROPIA"); eso es más confiable que comparar nombres, así que manda sobre eso cuando aparece */
  const noEsPropia=/Esta cuenta\s*NO\s*ES\s*PROPIA/i.test(t),esPropia=/Esta cuenta\s*es\s*propia/i.test(t);
  /* a tu nombre en otro banco: es tuya, y llega a ese banco (no a tu nombre) */if(/ctas\. propias/i.test(s)||esPropia||(!noEsPropia&&OWN.test(dest)))return mk(Object.assign(base,{tipo:'propia'},!/ctas\. propias/i.test(s)&&bd?{destino:bkName(bd)}:{}));
  return mk(Object.assign(base,{tipo:'gasto',categoria:'Transferencias a terceros',medio:bkName(bd)||(bd?bd.toLowerCase().replace(/(^|\s)\S/g,c=>c.toUpperCase()):(bkCCI(dest)||'Entidad financiera'))}))}
 if(/transferencia PLIN/i.test(s)){const monto=amt(first(/Plineaste\s+(S\/\s*[\d,.]+)/,t));const fh=/Fecha y hora:\s*(\d{1,2}) de ([a-zñáé]+),? (\d{4}) (\d{1,2}):(\d\d)/i.exec(t);if(monto==null||!fh||!mon(fh[2]))return null;
  return mk({tipo:'gasto',banco:'BBVA',monto,fecha:fh[3]+'-'+pad(mon(fh[2]))+'-'+pad(fh[1]),hora:pad(fh[4])+':'+fh[5],nro:first(/Número de operación:\s*(\S+)/,t),destino:first(/Plineaste\s+S\/\s*[\d,.]+\s+a\s+(.+?)\s+Detalles/,t)||'',categoria:'Transferencias a terceros',medio:first(/Destino:\s*(.+?)\s+ITF/,t)||'Sin indicar',comision:parseFloat((first(/ITF:\s*S\/\s*([\d.]+)/,t)||'0'))||0})}
 return null}

const SKIP={skip:1};
function falabella(s,t){
 if(/ha[sz] realizado una transferencia/i.test(s)){const monto=amt(first(/(?:Moviste|Transferiste)\s+(S\/\s*[\d,.]+|US\$\s*[\d,.]+)/,t));const f=/Fecha\s+(\d\d)\/(\d\d)\/(\d{4})/.exec(t),h=/Hora\s+(\d\d):(\d\d)/.exec(t);if(monto==null||!f||!h)return null;
  const hacia=first(/Hacia\s+(.+?)\s+(?:Número de cuenta|Fecha)/,t)||'',ctas=[...t.matchAll(/Número de cuenta\s+(\d+)/g)].map(x=>x[1]);
  const base={banco:'Banco Falabella',monto,fecha:f[3]+'-'+f[2]+'-'+f[1],hora:h[1]+':'+h[2],nro:first(/Número de operación\s+(\d+)/,t),origen:(first(/Desde\s+(.+?)\s+Número de cuenta/,t)||'Cta Banco Falabella')+(ctas[0]?' ****'+ctas[0].slice(-4):''),destino:hacia+(ctas[1]?' ****'+ctas[1].slice(-4):'')};
  if(/^cta\b|^cuenta\b/i.test(hacia)||OWN.test(hacia))return mk(Object.assign(base,{tipo:'propia'}));
  return mk(Object.assign(base,{tipo:'gasto',categoria:'Transferencias a terceros',medio:bkCCI(ctas[1])||'Entidad financiera'}))}
 /* "Movimientos en cuentas" por una operación hecha desde la app (no un consumo): es el mismo movimiento que llega en otro correo */
 if(/Movimientos en cuentas/i.test(s)&&/realizado una operaci[oó]n/i.test(t)&&/Comercio:\s*(Mobile|App|Banca)/i.test(t))return SKIP;
 if(/Comprobante de transferencia/i.test(s)){const monto=amt(first(/Monto de transferencia\s+(S\/\s*[\d,.]+|US\$\s*[\d,.]+)/,t));const f=/Fecha\s+(\d{4}-\d\d-\d\dT[\d:.]+(?:[+-]\d\d:\d\d|Z)?)/.exec(t),h=/Hora\s+(\d\d):(\d\d)/.exec(t);if(monto==null||!f||!h)return null;
  const dest=first(/Destinatario\s+(.+?)\s+CCI/,t)||'';const base={banco:'Banco Falabella',monto,fecha:fechaLima(f[1]),hora:h[1]+':'+h[2],nro:first(/Nro\. de operación\s+(\d+)/,t),origen:first(/Cuenta Cargo\s+(.+?)\s+Nro\. de cuenta/,t),destino:dest,comision:parseFloat((first(/Comisión\s+S\/\s*([\d.]+)/,t)||'0'))||0};
  if(OWN.test(dest))return mk(Object.assign(base,{tipo:'propia'}));
  return mk(Object.assign(base,{tipo:'gasto',categoria:'Transferencias a terceros',medio:/número celular/i.test(t)?'Celular':(bkCCI(first(/CCI\s+([\d\s-]{18,})/,t))||'Entidad financiera')}))}
 if(/Transferencia entre mis cuentas/i.test(s)){const monto=amt(first(/Monto cargado:\s*(S\/\s*[\d,.]+|US\$\s*[\d,.]+)/,t));const fh=/Fecha:\s*(\d\d)-(\d\d)-(\d{4})\s+Hora:\s*(\d\d):(\d\d)/.exec(t);if(monto==null||!fh)return null;
  return mk({tipo:'propia',banco:'Banco Falabella',monto,fecha:fh[3]+'-'+fh[2]+'-'+fh[1],hora:fh[4]+':'+fh[5],nro:first(/Nº operación:\s*(\d+)/,t),origen:first(/Cuenta de origen Cuenta:\s*(.+?)\s+Monto cargado/,t),destino:first(/Cuenta de destino Cuenta:\s*(.+?)\s+Monto transferido/,t)||'Tus cuentas'})}
 if(!/Movimientos en cuentas/i.test(s))return null;const fh=/Fecha:\s*(\d{1,2})-([a-zñáé]+)-(\d{4})\s+Hora:\s*(\d{1,2}):(\d\d)/i.exec(t);const monto=amt(first(/Monto:\s*(S\/\s*[\d,.]+|US\$\s*[\d,.]+)/,t));if(!fh||monto==null||!mon(fh[2]))return null;
 const e=first(/Comercio:\s*(.+?)\s+Monto:/,t)||'';const tj=first(/Tarjeta:\s*\d+\*+(\d{4})/,t);
 return mk({tipo:'gasto',banco:'Banco Falabella',monto,fecha:fh[3]+'-'+pad(mon(fh[2]))+'-'+pad(fh[1]),hora:pad(fh[4])+':'+fh[5],nro:first(/Número de operación:\s*(\d+)/,t),origen:tj?'Cuenta de Ahorros ****'+tj:null,destino:e,categoria:cat(e)})}

const PARSE={Agora:agora,Interbank:interbank,Scotiabank:scotia,BCP:bcp,BBVA:bbva,'Banco Falabella':falabella};
function bankOf(addr){addr=String(addr||'').toLowerCase();for(const k in BANKS)if(addr.endsWith(k))return BANKS[k];return null}
/* m: {subject, from, received, text}  →  {row} | {skip} | {unrec} */
function parseMail(m){OWN.last=null;__fcor=0;const p=parseMail0(m),x=p&&p.row;if(!x)return p;if(__fcor)x.fcor=1;
 if(x.tipo==='propia'){if(OWN.last)x.nm=OWN.last;return p}
 if(x.tipo==='gasto'&&x.categoria==='Transferencias a terceros'&&x.destino&&x.destino!=='Sin nombre'){const c=OWN.cls(x.destino);
  /* el nombre no alcanza para saber si es tuyo: queda por confirmar, salvo que el banco diga que la cuenta no es propia */
  if(c==='duda'&&!/Esta cuenta\s*NO\s*ES\s*PROPIA/i.test(m.text||'')){x.tipo='propia';x.porConfirmar=1;x.nm=x.destino}
  else if(OWN.antes(x.destino)){x.nm=x.destino;x.cambia=1}}
 return p}
function parseMail0(m){const bank=bankOf(m.from);if(!bank)return{skip:1};const t=norm(m.text).replace(/\[(?:https?:\/\/[^\]]*|cid:[^\]]*|[^\]]{0,60}\b(?:logo|logotipo|imagen|image|icono|banner)\b[^\]]{0,60})\]/gi,' ').replace(/\s+/g,' ').trim(),s=m.subject||'';
 if(IGNORE.test(s)&&!/entre mis cuentas|constancia de pago|transferencia/i.test(s))return{skip:1};
 /* correos publicitarios del banco (campañas, sorteos): traen montos en la letra chica pero no son movimientos */if(/ley n.{0,3}\s*28493|t[eé]rminos y condiciones de la campa|si no deseas recibir estos correos|participa por/i.test(t)&&!/n[uú]mero de operaci[oó]n|nro\.? de operaci[oó]n|c[oó]digo de operaci[oó]n/i.test(t))return{skip:1};
 /* dinero recibido por Yape en el BCP: es un ingreso, salvo que lo envíes tú mismo (ya figura como traspaso desde tu otra cuenta) */if(bank==='BCP'&&/recepci[oó]n de yapeo/i.test(s)){const monto=amt(first(/Monto recibido\s+(S\/\s*[\d,.]+)/,t)),fh=/Fecha y hora\s+(\d{1,2}) de ([a-záéíóú]+) de (\d{4})\s*-\s*(\d{1,2}):(\d{2})\s*(AM|PM)?/i.exec(t),de=(first(/Enviado por\s+(.+?)\s+(?:¿No reconoces|Comun[ií]cate|Juntos somos)/,t)||first(/Recibiste un yapeo de S\/\s*[\d,.]+ de (.+?)\.\s/,t)||'').trim();if(monto==null||!fh||!mon(fh[2]))return{unrec:{id:m.id,banco:bank,asunto:s+' (datos incompletos)',recibido:m.received}};if(de&&OWN.test(de))return{skip:1};return{row:{tipo:'ingreso',banco:'BCP',monto,fecha:fh[3]+'-'+pad(mon(fh[2]))+'-'+pad(fh[1]),hora:hm(fh[4],fh[5],fh[6]),destino:de||'Sin nombre',categoria:'Yape y Plin recibidos',medio:'Yape',nro:first(/N[uú]mero de operaci[oó]n\s+(\d+)/,t),origen:null}}}
 /* avisos de afiliación/desafiliación y dinero recibido: no son gastos */if(/constancia de (des)?afiliaci[oó]n|recepci[oó]n de yapeo|^constancia de recepci[oó]n/i.test(s))return{skip:1};
 let r=null;try{r=PARSE[bank](s,t,m.received)}catch(e){r=null}
 if(r&&r.skip)return{skip:1};
 if(r&&/(?:Monto y moneda|Monto(?: enviado| transferido| pagado| de transferencia)?|Importe transferido|Total del consumo)\s*:?\s*(?:US\$|\$)/i.test(t))r.moneda='USD';
 if(r&&(!(r.monto>0)||!r.fecha||(r.tipo==='gasto'&&!r.destino)))return{unrec:{id:m.id,banco:bank,asunto:s+' (datos incompletos)',recibido:m.received}};
 if(r){const mg=first(/\bMensaje\s+(?!Canal\b)(.{1,200}?)\s+Canal\b/,t)||first(/\b(?:Descripci[oó]n(?: de la operaci[oó]n)?|Motivo)\s*:?\s+(?!Con Plin|Muchas gracias|Nota\b|Canal\b)(.{1,200}?)\s+(?:Con Plin|Muchas gracias|Nota:|Canal\b|Aviso de Confidencialidad|Notice of Confidentiality|$)/,t);if(mg)r.mensaje=mg;return{row:r}}
 if(/constancia|operación|consumo|movimientos|transferencia|retiro|pago/i.test(s))return{unrec:{id:m.id,banco:bank,asunto:s,recibido:m.received}};
 return{skip:1}}

/* ---------- Microsoft: inicio de sesión (PKCE) y Graph ---------- */
const LS=localStorage;
const AUTH='https://login.microsoftonline.com/common/oauth2/v2.0/';
const SCOPE='openid profile email https://graph.microsoft.com/Mail.Read https://graph.microsoft.com/Files.ReadWrite.AppFolder offline_access';
const redirect=()=>location.origin+location.pathname.replace(/index\.html$/,'');
const clientId=()=>(window.CFG&&window.CFG.clientId)||LS.getItem('cfg.clientId')||'';
const b64=a=>btoa(String.fromCharCode.apply(null,new Uint8Array(a))).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');
const HOME=(window.CFG&&window.CFG.home)||'https://rubengrb.github.io/sift/';
const okHost=()=>/^(rubengrb\.github\.io|localhost|127\.0\.0\.1)$/.test(location.hostname);
async function login(){if(!okHost()){try{window.open(HOME,'_blank','noopener')}catch(e){}throw new Error('El ingreso con Outlook funciona desde la dirección oficial de Sift. Te la abrí en otra pestaña: rubengrb.github.io/sift')}
 const cid=clientId();if(!cid)throw new Error('Falta el Client ID de Microsoft (Ajustes).');
 const ver=b64(crypto.getRandomValues(new Uint8Array(32))),st=b64(crypto.getRandomValues(new Uint8Array(16)));
 const ch=b64(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(ver)));
 LS.setItem('ms.ver',ver);LS.setItem('ms.state',st);
 location.replace(AUTH+'authorize?'+new URLSearchParams({client_id:cid,response_type:'code',redirect_uri:redirect(),response_mode:'query',scope:SCOPE,state:st,code_challenge:ch,code_challenge_method:'S256',prompt:'select_account'}))}
async function tokenReq(body){const r=await gf(AUTH+'token',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:new URLSearchParams(Object.assign({client_id:clientId(),scope:SCOPE},body))});
 const j=await r.json();if(!r.ok){const er=new Error(j.error_description||j.error||'No se pudo iniciar sesión');er.code=j.error||'';throw er}
 try{if(j.id_token){const c=JSON.parse(decodeURIComponent(escape(atob(j.id_token.split('.')[1].replace(/-/g,'+').replace(/_/g,'/')))));const o={nombre:(c.name||'').trim(),correo:(c.email||c.preferred_username||'').trim()};if(o.nombre||o.correo)LS.setItem('perfil.cta',JSON.stringify(o))}}catch(e){}
 try{if(j.scope)LS.setItem('ms.scope',j.scope)}catch(e){}
 LS.setItem('ms.tok',JSON.stringify({a:j.access_token,r:j.refresh_token||(JSON.parse(LS.getItem('ms.tok')||'{}').r),e:Date.now()+(j.expires_in-120)*1000}));return j.access_token}
async function handleRedirect(){const p=new URLSearchParams(location.search);if(!p.get('code')&&!p.get('error'))return null;
 const clean=()=>history.replaceState(null,'',location.pathname+location.hash);
 if(p.get('error')){const e=p.get('error_description')||p.get('error'),sl=LS.getItem('ms.silent');LS.removeItem('ms.silent');clean();if(sl&&/^(interaction_required|login_required|consent_required|account_selection_required)$/.test(p.get('error')||''))return null;throw new Error(e)}
 if(p.get('state')!==LS.getItem('ms.state')){clean();throw new Error('Respuesta de inicio de sesión no válida.')}
 const code=p.get('code');LS.removeItem('ms.silent');clean();await tokenReq({grant_type:'authorization_code',code,redirect_uri:redirect(),code_verifier:LS.getItem('ms.ver')});return true}
async function silent(){const em=(()=>{try{return (JSON.parse(LS.getItem('perfil.cta')||'null')||{}).correo||''}catch(e){return ''}})();
 if(!em||!okHost()||LS.getItem('sess.out')||!clientId())return false;
 let last=0;try{last=+(sessionStorage.getItem('ms.sil')||0)}catch(e){}if(Date.now()-last<180000)return false;try{sessionStorage.setItem('ms.sil',String(Date.now()))}catch(e){}
 const ver=b64(crypto.getRandomValues(new Uint8Array(32))),st=b64(crypto.getRandomValues(new Uint8Array(16))),ch=b64(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(ver)));
 LS.setItem('ms.ver',ver);LS.setItem('ms.state',st);LS.setItem('ms.silent','1');
 location.replace(AUTH+'authorize?'+new URLSearchParams({client_id:clientId(),response_type:'code',redirect_uri:redirect(),response_mode:'query',scope:SCOPE,state:st,code_challenge:ch,code_challenge_method:'S256',prompt:'none',login_hint:em}));return true}
async function token(){let t=null;try{t=JSON.parse(LS.getItem('ms.tok')||'null')}catch(e){}
 if(t&&t.a&&t.e>Date.now())return t.a;
 if(t&&t.r){try{return await tokenReq({grant_type:'refresh_token',refresh_token:t.r})}catch(e){
  const perm=/^(invalid_grant|interaction_required|invalid_client|unauthorized_client)$/.test(e.code||'')||/AADSTS(700084|70008|50173|700082|50076|50079)/.test(e.message||'');
  if(!perm)return null;
  LS.removeItem('ms.tok');try{await silent()}catch(x){}}}
 return null}
function logout(){['ms.tok','ms.ver','ms.state','cloud.tag','cloud.h','cloud.k'].forEach(k=>LS.removeItem(k))}
const signedIn=()=>{try{const t=JSON.parse(LS.getItem('ms.tok')||'null');return !!(t&&(t.r||t.e>Date.now()))}catch(e){return false}};

/* Cada pedido a Outlook tiene tiempo límite: si la red se cuelga, se avisa en vez de quedarse cargando */
const TOUT=30000;
async function gf(url,opt){const c=new AbortController(),t=setTimeout(()=>c.abort(),window.__tout||TOUT);try{return await fetch(url,Object.assign({},opt||{},{signal:c.signal}))}catch(e){if(e&&e.name==='AbortError'){const er=new Error('Outlook no respondió a tiempo');er.code='timeout';throw er}throw e}finally{clearTimeout(t)}}
const BODY_PREF='outlook.body-content-type="text", IdType="ImmutableId"',GRAPH='https://graph.microsoft.com/v1.0';
const packMail=m=>({id:m.id,subject:m.subject,from:m.from&&m.from.emailAddress&&m.from.emailAddress.address,received:m.receivedDateTime,text:(m.body&&m.body.content)||''});
/* Paso 1: lista liviana (solo remitente y fecha) para saber cuáles son del banco */
async function listBank(filter,orderby,tk,onPage,beforeISO){let url=GRAPH+'/me/messages?'+new URLSearchParams({'$filter':filter,'$orderby':orderby,'$top':'500','$select':'id,from,receivedDateTime'}).toString().replace(/\+/g,'%20');
 const ids=[];let n=0;
 while(url&&n<60){const r=await gf(url,{headers:{Authorization:'Bearer '+tk,Prefer:'IdType="ImmutableId"'}});
  if(r.status===401){LS.removeItem('ms.tok');return null}
  if(!r.ok){let e='';try{e=(await r.json()).error.message}catch(x){}throw new Error('Outlook respondió '+r.status+(e?': '+e:''))}
  const j=await r.json();(j.value||[]).forEach(m=>{const a=m.from&&m.from.emailAddress&&m.from.emailAddress.address;if(bankOf(a)&&(!beforeISO||m.receivedDateTime<beforeISO))ids.push({id:m.id,r:m.receivedDateTime||''})});
  url=j['@odata.nextLink'];n++;if(onPage)onPage(ids.length)}
 return ids}
/* Paso 2: el texto completo solo de los correos del banco, de 20 en 20 en un mismo pedido */
async function bodies(ids,tk,onProg){const out=[];let pend=ids.slice(),round=0;const sl=ms=>new Promise(r=>setTimeout(r,ms));
 /* de 20 en 20 en un mismo pedido; los que Outlook pide esperar (exceso de pedidos) se vuelven a pedir en lote tras una pausa */
 while(pend.length&&round<4){const again=[];let wait=0;
  for(let i=0;i<pend.length;i+=20){const part=pend.slice(i,i+20);
   const r=await gf(GRAPH+'/$batch',{method:'POST',headers:{Authorization:'Bearer '+tk,'Content-Type':'application/json'},body:JSON.stringify({requests:part.map((id,k)=>({id:String(k),method:'GET',url:'/me/messages/'+encodeURIComponent(id)+'?$select=id,subject,from,receivedDateTime,body',headers:{Prefer:BODY_PREF}}))})});
   if(r.status===401){LS.removeItem('ms.tok');return null}
   if(!r.ok){part.forEach(id=>again.push(id));wait=Math.max(wait,(+r.headers.get('Retry-After')||1)*1000)}
   else{const j=await r.json(),got=new Map();(j.responses||[]).forEach(x=>got.set(+x.id,x));part.forEach((id,k)=>{const x=got.get(k);if(x&&x.status===200&&x.body)out.push(packMail(x.body));else if(x&&x.status===404)return;else{again.push(id);const ra=x&&x.headers&&(x.headers['Retry-After']||x.headers['retry-after']);wait=Math.max(wait,(+ra||1)*1000)}})}
   if(onProg)onProg(out.length,ids.length)}
  pend=again;round++;if(pend.length){if(onProg)onProg(out.length,ids.length,true);await sl(Math.min(wait,8000))}}
 /* los que Outlook no alcanzó a entregar se devuelven aparte para reintentarlos en la siguiente lectura, en vez de perderse en silencio */
 out.sort((a,b)=>a.received<b.received?-1:a.received>b.received?1:0);try{Object.defineProperty(out,'pend',{value:pend.slice(),enumerable:false})}catch(e){}return out}

async function fetchMails(sinceISO,onProg,untilISO){const tk=await token();if(!tk)return null;
 const li=await listBank('receivedDateTime ge '+sinceISO+(untilISO?' and receivedDateTime lt '+untilISO:''),'receivedDateTime asc',tk,n=>onProg&&onProg(0,0,n));if(li===null)return null;
 const ids=li.map(x=>x.id);if(onProg)onProg(0,0,ids.length);
 return bodies(ids,tk,(d,t)=>onProg&&onProg(d,d,t))}

/* recuperación rápida: la lista liviana dice cuáles son del banco y solo se descargan los que la app todavía no tiene */
async function fetchMissing(sinceISO,untilISO,tieneId,onProg,max,forzarDesde){const tk=await token();if(!tk)return null;
 const li=await listBank('receivedDateTime ge '+sinceISO+(untilISO?' and receivedDateTime lt '+untilISO:''),'receivedDateTime asc',tk,null);if(li===null)return null;
 /* los días más recientes se releen completos aunque la app crea tenerlos: así ningún correo se queda atascado en una lista interna */
 const ids=li.map(x=>x.id),fz=forzarDesde||'';
 /* si faltan muchos, se toman los más recientes y el resto queda en espera: así una recuperación nunca se vuelve una descarga eterna */
 /* los forzados entran siempre; de los demás que falten se toman los más recientes hasta el tope y el resto queda en espera */
 const forzados=fz?li.filter(x=>x.r>=fz).map(x=>x.id):[],fset=new Set(forzados);
 const otros=li.filter(x=>!fset.has(x.id)&&!tieneId(x.id)).map(x=>x.id),tope=max||80;
 const toma=forzados.concat(otros.length>tope?otros.slice(-tope):otros),resto=otros.length>tope?otros.slice(0,otros.length-tope):[];
 if(onProg)onProg(0,toma.length,false,ids.length);
 const out=toma.length?await bodies(toma,tk,(d,t,w)=>onProg&&onProg(d,t,w,ids.length)):[];
 if(out&&resto.length)try{Object.defineProperty(out,'resto',{value:resto,enumerable:false})}catch(e){}
 return out}

async function fetchModified(sinceISO,beforeISO){const tk=await token();if(!tk)return null;
 const li=await listBank('lastModifiedDateTime ge '+sinceISO,'lastModifiedDateTime asc',tk,null,beforeISO);if(li===null)return null;
 return bodies(li.map(x=>x.id).slice(0,40),tk)}

async function getMail(id,nro,fecha,hora){if(!signedIn())return{err:'auth'};const tk=await token();if(!tk)return{err:'auth'};
 const H={Authorization:'Bearer '+tk,Prefer:'outlook.body-content-type="text", IdType="ImmutableId"'},SEL='id,subject,from,receivedDateTime,body,webLink',B='https://graph.microsoft.com/v1.0/me/messages';
 const pack=m=>({id:m.id,subject:m.subject,from:m.from&&m.from.emailAddress&&m.from.emailAddress.address,received:m.receivedDateTime,text:(m.body&&m.body.content)||'',link:m.webLink});
 try{
  if(id){const r=await fetch(B+'/'+encodeURIComponent(id)+'?$select='+SEL,{headers:H});if(r.status===401){LS.removeItem('ms.tok');return{err:'auth'}}if(r.ok)return{mail:pack(await r.json())}}
  const isB=m=>{const a=m.from&&m.from.emailAddress&&m.from.emailAddress.address;return !!bankOf(a)};
  let list=[];
  if(nro){const r=await fetch(B+'?'+new URLSearchParams({'$search':'"'+nro+'"','$select':SEL,'$top':'15'}).toString().replace(/\+/g,'%20'),{headers:H});if(r.status===401){LS.removeItem('ms.tok');return{err:'auth'}}
   if(r.ok){const dg=String(nro).replace(/\D/g,'');list=((await r.json()).value||[]).filter(m=>isB(m)&&String((m.body&&m.body.content)||'').replace(/\D/g,'').includes(dg))}}
  if(!list.length&&fecha){const t=new Date(fecha+'T'+(hora||'00:00')+':00-05:00').getTime();
   const r=await fetch(B+'?'+new URLSearchParams({'$filter':'receivedDateTime ge '+new Date(t-2*60000).toISOString().slice(0,19)+'Z and receivedDateTime lt '+new Date(t+10*60000).toISOString().slice(0,19)+'Z','$select':SEL,'$top':'15'}).toString().replace(/\+/g,'%20'),{headers:H});
   if(r.status===401){LS.removeItem('ms.tok');return{err:'auth'}}if(r.ok)list=((await r.json()).value||[]).filter(isB)}
  return list.length?{mail:pack(list[0])}:{err:'none'}
 }catch(e){return{err:'net'}}}
const CLOUD='https://graph.microsoft.com/v1.0/me/drive/special/approot:/sift.json:/content';
const CZ='https://graph.microsoft.com/v1.0/me/drive/special/approot:/sift.json.gz';
const canGz=()=>typeof CompressionStream==='function'&&typeof DecompressionStream==='function';
const gz=async str=>await new Response(new Blob([str]).stream().pipeThrough(new CompressionStream('gzip'))).blob();
const gunz=async buf=>await new Response(new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip'))).text();
const hsh=str=>{let h=2166136261>>>0;for(let i=0;i<str.length;i++){h^=str.charCodeAt(i);h=Math.imul(h,16777619)>>>0}return str.length+'-'+h};
async function cloudGet(o){try{const tk=await token();if(!tk)return{err:'auth'};const A={Authorization:'Bearer '+tk};
 if(canGz()){const m=await fetch(CZ+'?$select=cTag,size',{headers:A});
  if(m.status===401||m.status===403)return{err:'scope'};
  if(m.ok){const mj=await m.json(),tag=mj.cTag||'';if(!(o&&o.force)&&tag&&tag===LS.getItem('cloud.tag'))return{same:true};
   const r=await fetch(CZ+':/content',{headers:A});if(r.status===401||r.status===403)return{err:'scope'};if(!r.ok)return{err:'http'};
   const data=JSON.parse(await gunz(await r.arrayBuffer()));try{LS.setItem('cloud.tag',tag)}catch(e){}return{data}}
  if(m.status!==404)return{err:'http'}}
 const r=await fetch(CLOUD,{headers:A});if(r.status===404)return{none:true};if(r.status===401||r.status===403)return{err:'scope'};if(!r.ok)return{err:'http'};return{data:await r.json()}}catch(e){return{err:'net'}}}
async function cloudPut(obj,nm){try{const tk=await token();if(!tk)return{err:'auth'};const str=JSON.stringify(obj),main=!nm;
 if(canGz()){const h=hsh(str);if(main&&LS.getItem('cloud.h')===h&&LS.getItem('cloud.tag'))return{ok:true,skipped:true};
  const url=nm?CZ.replace('sift.json.gz','sift-respaldo-'+nm+'.json.gz'):CZ,r=await fetch(url+':/content',{method:'PUT',headers:{Authorization:'Bearer '+tk,'Content-Type':'application/octet-stream'},body:await gz(str)});
  if(r.status===401||r.status===403)return{err:'scope'};if(!r.ok)return{err:'http'};
  if(main){try{const j=await r.json();LS.setItem('cloud.h',h);if(j&&j.cTag)LS.setItem('cloud.tag',j.cTag);else LS.removeItem('cloud.tag')}catch(e){}}return{ok:true}}
 const r=await fetch(nm?CLOUD.replace('sift.json','sift-respaldo-'+nm+'.json'):CLOUD,{method:'PUT',headers:{Authorization:'Bearer '+tk,'Content-Type':'application/json'},body:str});if(r.status===401||r.status===403)return{err:'scope'};return r.ok?{ok:true}:{err:'http'}}catch(e){return{err:'net'}}}
async function myProfile(){try{return JSON.parse(LS.getItem('perfil.cta')||'null')}catch(e){return null}}
/* vuelve a leer correos puntuales (avisos sin reconocer) cuando mejora la lectura */async function fetchByIds(ids){if(!ids||!ids.length)return [];const tk=await token();if(!tk)return null;return bodies(ids,tk)}
window.SYNC={isOwn:s=>OWN.test(s),ownCls:s=>OWN.cls(s),titular,aprender,bankOf,fetchByIds,fetchMissing,getMail,fetchModified,myProfile,cloudGet,cloudPut,SENDERS,parseMail,login,logout,handleRedirect,fetchMails,signedIn,clientId,redirect,cat,norm};
})();
