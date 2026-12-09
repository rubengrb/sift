"""Prueba fija de comportamiento de Sift. Corre antes de cada publicación.
Uso: python3 tests/comportamiento.py http://localhost:8921/index.html
Sale con código 1 si algo falla (bloquea la publicación)."""
import sys,datetime
from playwright.sync_api import sync_playwright
URL=sys.argv[1] if len(sys.argv)>1 else 'http://localhost:8921/index.html'
FALLOS=[];OK=[]
def chk(nombre,cond,det=''):
    (OK if cond else FALLOS).append(nombre+('' if cond else f'  → {det}'))
VISIBLE=r"""(sel)=>{const p=document.querySelector('#pop');const els=[...p.querySelectorAll(sel)];if(!els.length)return 'sin elemento';const r=els[els.length-1].getBoundingClientRect(),b=p.getBoundingClientRect();return (r.top>=b.top-2&&r.bottom<=b.bottom+2)?'ok':`fuera: el ${Math.round(r.top)}-${Math.round(r.bottom)} vent ${Math.round(b.top)}-${Math.round(b.bottom)}`}"""
SCROLLBAR="""()=>{const q=[document.documentElement,document.body,document.querySelector('#pop')].filter(Boolean);return q.map(e=>{const s=getComputedStyle(e);const hid=s.scrollbarWidth==='none'||(e.offsetWidth-e.clientWidth)===0;return hid?0:1}).reduce((a,b)=>a+b,0)}"""
OVERX="()=>{const w=document.documentElement.clientWidth;return [...document.querySelectorAll('body *')].filter(e=>{const r=e.getBoundingClientRect();return r.width&&r.right>w+1&&getComputedStyle(e).position!=='fixed'&&!e.closest('.hsc,[data-hscroll]')}).slice(0,3).map(e=>e.className||e.tagName)}"
def popOpen(pg): return pg.evaluate("!!document.querySelector('#pov.on #pop')")
with sync_playwright() as p:
    b=p.chromium.launch()
    for modo in ('hoja',):
        ctx=b.new_context(viewport={'width':360,'height':804},is_mobile=True,has_touch=True);pg=ctx.new_page()
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        # Sin reloj congelado: los cierres usan temporizadores reales
        pg.goto(URL);pg.wait_for_timeout(250)
        if modo=='hoja':
            v=pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--vb1').trim()")
            chk('Arranque: ícono con colores de la paleta',bool(v),'--vb1 vacío (vicuña negra)')
        pg.wait_for_timeout(1500)
        chk(f'[{modo}] Sin desborde horizontal en Hoy',not pg.evaluate(OVERX),pg.evaluate(OVERX))
        chk(f'[{modo}] Sin barras de scroll visibles',pg.evaluate(SCROLLBAR)==0)
        pg.evaluate("window.__pg=%s"%('true' if modo=='pagina' else 'false'))
        # 1) Ajustes: expandir "Sobre Sift" debe mostrar su contenido
        pg.evaluate("openCfg(false,'ajustes')");pg.wait_for_timeout(800)
        pg.evaluate("[...document.querySelectorAll('#pop .ajs-row')].pop().click()");pg.wait_for_timeout(1300)
        r=pg.evaluate(VISIBLE,'.ajs-more');chk(f'[{modo}] Expandir "Sobre Sift" se desplaza al contenido',r=='ok',r)
        chk(f'[{modo}] Ajustes sin barra de scroll',pg.evaluate(SCROLLBAR)==0)
        # 2) Ventanas apiladas: abrir lista y detalle, cerrar detalle → vuelve a la anterior
        pg.evaluate("closeAll()");pg.wait_for_timeout(600)
        pg.evaluate("openCfg(false,'ajustes')");pg.wait_for_timeout(800)
        pg.evaluate("document.querySelector('#pop .ajs-row').click()");pg.wait_for_timeout(900)
        pg.evaluate("document.querySelectorAll('#pop button.cc-r')[1].click()");pg.wait_for_timeout(900)
        n0=pg.evaluate("document.querySelectorAll('#pop .mv').length")
        if n0:
            pg.evaluate("document.querySelector('#pop .mv').click()");pg.wait_for_timeout(900)
            antes=pg.evaluate("(window.__ps||[]).length")
            chk(f'[{modo}] Con el detalle abierto, la lista de atrás sigue visible',pg.evaluate("(()=>{const o=document.querySelector('#pov #pop.shold');if(!o)return false;const r=o.getBoundingClientRect(),c=getComputedStyle(o);return r.height>100&&c.display!=='none'&&+c.opacity>0.9})()"))
            chk(f'[{modo}] El detalle se abre encima de la lista (apilado)',antes>0,'no se apiló')
            pg.evaluate("closePop()");pg.wait_for_timeout(1100)
            chk(f'[{modo}] Cerrar detalle vuelve a la lista (no cierra todo)',popOpen(pg) and pg.evaluate("document.querySelectorAll('#pop .mv').length")>0,'se cerró todo o no volvió a la lista')
            pg.evaluate("document.querySelectorAll('#pop .mv')[2].click()");pg.wait_for_timeout(900)
            pg.evaluate("setTimeout(()=>closePop(),10)")
            rep=pg.evaluate("""()=>new Promise(res=>{const seen=new Set(),t0=performance.now();const f=()=>{const c=document.querySelector('#pov.on #pop');if(c&&c.querySelector('.mv'))c.getAnimations({subtree:true}).filter(a=>a.playState==='running'&&a.animationName&&!(a.effect.target.closest&&a.effect.target.closest('.vic-live'))).forEach(a=>seen.add((a.animationName||a.transitionProperty)+'@'+String(a.effect.target.className).slice(0,16)));if(performance.now()-t0<800)requestAnimationFrame(f);else res([...seen])};requestAnimationFrame(f)})""")
            chk(f'[{modo}] Al cerrar el detalle, la ventana de atrás no repite animaciones (sin parpadeo)',not rep,rep)
            pg.wait_for_timeout(300)
            chk(f'[{modo}] Al volver, la lista queda normal (sin estilos temporales)',pg.evaluate("(()=>{const p=document.querySelector('#pov.on #pop');return document.querySelectorAll('#pov #pop').length===1&&!p.classList.contains('shold')&&!p.style.position})()"))
            chk(f'[{modo}] Cierre apilado termina limpio',pg.evaluate("(()=>{const c=document.querySelector('#pop');return !!c&&!c._closing&&!c._anim})()"))
        else: chk(f'[{modo}] Lista de movimientos de la categoría',False,'la lista no tiene movimientos')
        pg.evaluate("closeAll()");pg.wait_for_timeout(700)
        chk(f'[{modo}] Cerrar todo deja la pantalla limpia',not popOpen(pg))
        # 3) Perfil: expandir "Cerrar sesión" y "Copia de seguridad"
        pg.evaluate("window.__pg=%s;openCfg(false)"%('true' if modo=='pagina' else 'false'));pg.wait_for_timeout(900)
        for i,nom in ((1,'Cerrar sesión'),(2,'Copia de seguridad')):
            ok=pg.evaluate(f"(()=>{{const x=document.querySelectorAll('#pop .fr .sch')[{i}];if(!x)return 0;x.click();return 1}})()")
            pg.wait_for_timeout(1300)
            if ok:
                r=pg.evaluate(VISIBLE,'.fr.open + *, .fr.open');chk(f'[{modo}] Expandir "{nom}" se desplaza al contenido',r=='ok',r)
        pg.evaluate("closeAll()");pg.wait_for_timeout(700)
        # 4) Cambio de color sin parpadeo ni repetición de animación
        pg.evaluate("openCfg(false,'ajustes')");pg.wait_for_timeout(900)
        h=pg.evaluate("""(()=>{const s=[...document.querySelectorAll('#pop button[aria-label^=Color]')];if(s.length<2)return 'sin';s[1].click();return 'ok'})()""")
        chk(f'[{modo}] Botones de color presentes',h=='ok','no se encontraron')
        if h=='ok':
            pg.wait_for_timeout(40)
            an=pg.evaluate("document.querySelector('#pop').getAnimations({subtree:true}).filter(x=>x.playState==='running'&&!x.effect.target.closest('.vic-live')).length")
            pos=[pg.evaluate("[Math.round(document.querySelector('#pop').getBoundingClientRect().top),getComputedStyle(document.querySelector('#pop')).opacity]") for _ in range(4) if not pg.wait_for_timeout(70)]
            chk(f'[{modo}] Cambiar color no hace parpadear ni repetir la ventana',an==0 and len(set(map(tuple,pos)))==1 and pos[0][1]=='1',f'anim {an}, posiciones {pos}')
            pg.wait_for_timeout(600)
            pg.evaluate("(()=>{const s=[...document.querySelectorAll('#pop button[aria-label^=Color]')];s[0]&&s[0].click()})()")
        pg.evaluate("closeAll()");pg.wait_for_timeout(500)
        chk(f'[{modo}] Sin errores de JavaScript',not errs,errs[:2])
        ctx.close()
    # 5) Sesión: borrar datos muestra el tour; conservar va directo al inicio; volver de Microsoft no deja el botón colgado
    for modo_s,txt in (('conservar','conservarlos'),('borrar','borrarlos')):
        ctx=b.new_context(viewport={'width':360,'height':804},is_mobile=True,has_touch=True);pg=ctx.new_page()
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.goto(URL);pg.wait_for_timeout(1600)
        pg.evaluate("openCfg(false)");pg.wait_for_timeout(900)
        pg.evaluate("document.querySelectorAll('#pop .fr .sch')[1].click()");pg.wait_for_timeout(900)
        pg.evaluate("[...document.querySelectorAll('#pop button')].find(x=>x.textContent.trim()==='Cerrar sesión').click()");pg.wait_for_timeout(700)
        with pg.expect_navigation():
            pg.evaluate("[...document.querySelectorAll('#pop button')].find(x=>x.textContent.includes('%s')).click()"%txt)
        pg.wait_for_timeout(2000)
        tour=pg.evaluate("(document.querySelector('#lg')||{}).className||''").find('tour')>=0
        if modo_s=='borrar':
            chk('[sesión] Salir y borrar datos muestra el tour',tour,'no apareció el tour')
            pg.evaluate("window.SYNC.login=()=>new Promise(()=>{});0")
            sel=pg.evaluate("document.querySelector('#tn')?'#tn':(document.querySelector('#lgo')?'#lgo':'')")
            cargando=ok=False
            if sel=='#tn': pg.evaluate("for(let k=0;k<2;k++)document.querySelector('#tn').click();0");pg.wait_for_timeout(500)
            if sel:
                pg.evaluate(f"document.querySelector('{sel}').click();0");pg.wait_for_timeout(200)
                cargando=pg.evaluate(f"document.querySelector('{sel}').classList.contains('ld2')")
                pg.evaluate("Object.defineProperty(document,'visibilityState',{value:'hidden',configurable:true});document.dispatchEvent(new Event('visibilitychange'));Object.defineProperty(document,'visibilityState',{value:'visible',configurable:true});document.dispatchEvent(new Event('visibilitychange'));0")
                pg.wait_for_timeout(700)
                ok=pg.evaluate(f"(()=>{{const b=document.querySelector('{sel}');return !b.classList.contains('ld2')&&b.textContent.indexOf('Conectando')<0}})()")
            chk('[sesión] Volver desde Microsoft sin entrar no deja el botón cargando',cargando and ok,f'cargando={cargando} restaurado={ok}')
        else:
            chk('[sesión] Salir conservando datos va directo al inicio de sesión',not tour,'mostró el tour')
        chk(f'[sesión] Sin errores de JavaScript ({modo_s})',not errs,errs[:2])
        ctx.close()
    # 7) Con la sesión abierta, volver atrás nunca muestra el tour ni el inicio de sesión
    src=open(__import__('os').path.join(__import__('os').path.dirname(__file__),'..','sync.js')).read() if __import__('os').path.exists(__import__('os').path.join(__import__('os').path.dirname(__file__),'..','sync.js')) else ''
    chk('[sesión] Ir a Microsoft no deja el tour en el historial',bool(src) and 'location.href=AUTH' not in src and src.count("location.replace(AUTH+'authorize?'")==2,'sync.js usa location.href')
    ctx=b.new_context(viewport={'width':360,'height':804},is_mobile=True,has_touch=True);pg=ctx.new_page()
    pg.goto(URL);pg.wait_for_timeout(1500)
    pg.evaluate("localStorage.setItem('sess.out','1');localStorage.removeItem('ms.tok');0")
    pg.reload();pg.wait_for_timeout(1800)
    vio=pg.evaluate("!!document.querySelector('#lg.on.tour,#lg.on #lgo')")
    if vio:
        pg.evaluate("localStorage.setItem('ms.tok',JSON.stringify({a:'x',r:'x',e:Date.now()+3600000}));localStorage.removeItem('sess.out');0")
        try:
            with pg.expect_navigation(timeout=4000):
                pg.evaluate("window.dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true}));0")
            pg.wait_for_timeout(1500)
            ok=not pg.evaluate("!!document.querySelector('#lg.on.tour,#lg.on #lgo')")
        except Exception as e: ok=False
        chk('[sesión] Volver atrás con la sesión abierta entra directo a la app (sin tour)',ok,'se quedó en el tour')
    else: chk('[sesión] Preparar el caso de volver atrás',False,'no apareció el inicio de sesión para probar')
    ctx.close()
    # 9) Pendientes de "Estado de tus datos": filas tocables que llevan a resolverlos
    ctx=b.new_context(viewport={'width':360,'height':804},is_mobile=True,has_touch=True);pg=ctx.new_page()
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto(URL);pg.wait_for_timeout(1600);pg.click('#updts');pg.wait_for_timeout(900)
    n=pg.evaluate("document.querySelectorAll('#pop .hv.bad').length");tp=pg.evaluate("document.querySelectorAll('#pop .hlr.tap').length")
    chk('[pendientes] Las filas por revisar se pueden tocar y explican qué hacer',tp>0 and pg.evaluate("[...document.querySelectorAll('#pop .hlr.tap')].every(w=>w.querySelector('.hls')&&w.querySelector('.ajs-ch'))"),f'{tp} tocables de {n}')
    if pg.evaluate("!![...document.querySelectorAll('#pop .hlr.tap')].find(w=>/categor/i.test(w.textContent))"):
        pg.evaluate("[...document.querySelectorAll('#pop .hlr.tap')].find(w=>/categor/i.test(w.textContent)).click()");pg.wait_for_timeout(900)
        chk('[pendientes] Sin categoría abre la lista de esos movimientos',pg.evaluate("document.querySelector('#pop .pt').textContent")=='Sin categoría' and pg.evaluate("document.querySelectorAll('#pop .mv').length")>0)
        pg.evaluate("document.querySelector('#pop .ph .cc-hb').click()");pg.wait_for_timeout(900)
        chk('[pendientes] Regresar vuelve al estado de tus datos',pg.evaluate("document.querySelector('#pop .pt').textContent")=='Estado de tus datos')
    chk('[pendientes] "Otros gastos" no cuenta como pendiente',pg.evaluate("(()=>{const a=healthInfo();return !a.bad.includes('categorias')})()"))
    pg.evaluate("unrecSheet()");pg.wait_for_timeout(800)
    chk('[pendientes] Los avisos sin reconocer se pueden tocar para ver el correo',pg.evaluate("[...document.querySelectorAll('#pop .cc-r')].every(b=>b.tagName==='BUTTON'&&typeof b.onclick==='function')"))
    chk('[pendientes] Avisos sin reconocer abre su lista',pg.evaluate("document.querySelector('#pop .pt').textContent")=='Avisos sin reconocer')
    chk('[pendientes] Sin errores de JavaScript',not errs,errs[:2])
    ctx.close()
    # 10) Perfil y Ajustes en ventana flotante (como antes), con sus funciones
    ctx=b.new_context(viewport={'width':360,'height':804},is_mobile=True,has_touch=True);pg=ctx.new_page()
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto(URL);pg.wait_for_timeout(1600);pg.click('#prf');pg.wait_for_timeout(900)
    chk('[perfil] Perfil se abre en ventana flotante, no en página',pg.evaluate("!!document.querySelector('#pov.on.sheet:not(.pgm) #pop')") and not pg.evaluate("document.documentElement.classList.contains('pgon')"))
    pg.evaluate("document.querySelectorAll('#pop .fr .sch')[0].click()");pg.wait_for_timeout(900)
    chk('[perfil] Ajustes se abre encima con regreso',pg.evaluate("document.querySelector('#pop .pt').textContent")=='Ajustes' and pg.evaluate("!!document.querySelector('#pop .ph .cc-hb')"))
    pg.evaluate("document.querySelector('#pop .ph .cc-hb').click()");pg.wait_for_timeout(900)
    chk('[perfil] Regresar de Ajustes vuelve a Perfil',pg.evaluate("document.querySelector('#pop .pt').textContent")=='Perfil')
    pg.evaluate("closePop()");pg.wait_for_timeout(700)
    chk('[perfil] Cerrar deja la pantalla limpia',not pg.evaluate("!!document.querySelector('#pov.on')"))
    # 11) Metas (opción B)
    pg.evaluate("localStorage.setItem('gastos.metas',JSON.stringify({cats:{},goals:[]}));0");pg.reload();pg.wait_for_timeout(1600)
    pg.click('#bn button[data-n=met]');pg.wait_for_timeout(700)
    txt=pg.evaluate("document.getElementById('p-met').textContent")
    chk('[metas] Sin "Resumen" ni "Pagos que se repiten"','Pagos que se repiten' not in txt and 'Resumen de' not in txt)
    m0=pg.evaluate("st.meta");pg.evaluate("document.querySelector('#mt-bud .hb1k').click()");pg.wait_for_timeout(200)
    pg.evaluate("document.querySelectorAll('#mt-bud .step button')[1].click()");pg.wait_for_timeout(200)
    chk('[metas] El presupuesto se cambia ahí mismo',pg.evaluate("st.meta")==m0+500 and 'S/ '+format(m0+500,',') in pg.evaluate("document.querySelector('#mt-bud').textContent"))
    pg.evaluate("document.querySelectorAll('#mt-bud .step button')[0].click()");pg.wait_for_timeout(200)
    pg.evaluate("[...document.querySelectorAll('#mt-cat .hb1k')].find(b=>b.textContent=='Poner límite').click()");pg.wait_for_timeout(200)
    k=pg.evaluate("Object.keys(MT.cats)[0]||''")
    chk('[metas] Poner límite crea el límite y lo abre para ajustarlo',bool(k) and pg.evaluate("!!document.querySelector('#mt-cat .hb1e.on')"))
    l0=pg.evaluate("MT.cats[Object.keys(MT.cats)[0]]");pg.evaluate("document.querySelectorAll('#mt-cat .hb1e .step button')[1].click()");pg.wait_for_timeout(200)
    chk('[metas] El límite sube con +',pg.evaluate("MT.cats[Object.keys(MT.cats)[0]]")==l0+50)
    chk('[metas] Muestra asignado y libre del presupuesto','Asignado' in pg.evaluate("document.querySelector('#mt-cat').textContent"))
    pg.evaluate("[...document.querySelectorAll('#mt-cat .hb1k')].find(b=>b.textContent=='Quitar límite').click()");pg.wait_for_timeout(200)
    chk('[metas] Quitar límite lo elimina',pg.evaluate("Object.keys(MT.cats).length")==0)
    pg.evaluate("document.querySelector('#mt-goal .chip').click()");pg.wait_for_timeout(200)
    pg.fill('#mt-goal .mtn input:nth-child(1)','Prueba');pg.fill('#mt-goal .mtn input:nth-child(2)','1000')
    pg.evaluate("[...document.querySelectorAll('#mt-goal .hb1k')].find(b=>b.textContent=='Crear meta').click()");pg.wait_for_timeout(200)
    pg.evaluate("document.querySelector('#mt-goal .cc-r.mtr').click()");pg.wait_for_timeout(200)
    pg.evaluate("[...document.querySelectorAll('#mt-goal .hb1k')].find(b=>/^Agregar/.test(b.textContent)).click()");pg.wait_for_timeout(200)
    chk('[metas] Crear meta y agregarle ahorro',pg.evaluate("MT.goals.length===1&&MT.goals[0].sav===100"))
    chk('[metas] Sin errores de JavaScript',not errs,errs[:2])
    r=pg.evaluate("""async()=>{const calls=[];SYNC.signedIn=()=>true;SYNC.clientId=()=>'x';window.fillNames=null;SYNC.cloudPut=async()=>({ok:true});SYNC.cloudGet=async()=>({same:true});
      SYNC.fetchMails=async(a,cb,b)=>{calls.push([a,b||''].join(' a '));return []};SYNC.fetchModified=async()=>[];const bt=document.getElementById('upd');delete bt.dataset.busy;await updateNow(false,true);return calls}""")
    mes=pg.evaluate("new Date().getUTCMonth()+1")
    chk('[correos] Revisar todo el año se hace mes por mes hasta el mes actual (no se corta antes)',len(r)>=mes and all(' a 20' in c for c in r) and r[0].startswith('2026-01-01'),r[:2]+['…']+r[-1:])
    r=pg.evaluate("""()=>{D.unrec=[{id:'U1',banco:'Interbank',asunto:'Constancia de Pago Plin',recibido:'2026-05-26T20:57:45Z'}];const n0=D.G.length;
      const text="Hola RUBEN,\\r\\n\\r\\nA continuación te enviamos el detalle de tu operación\\r\\n\\r\\nConstancia de Pago Plin\\r\\n\\r\\n26 May 2026  03:57 PM\\r\\n\\r\\nCódigo de operación:    69448286\\r\\n\\r\\nCuenta cargo:   Cuenta Simple   Soles\\r\\n898 3400783979\\r\\n\\r\\nDestinatario:   Fermin Quinto S\\r\\n\\r\\nDestino:   Yape\\r\\n\\r\\nMoneda y monto:   S/   23.80\\r\\n\\r\\n¡No pierdas tiempo!";
      const res=mergeMails([{id:'U1',subject:'Constancia de Pago Plin',from:'servicioalcliente@netinterbank.com.pe',received:'2026-05-26T20:57:45Z',text}]);return [D.unrec.length,res.nG.length+(D.G.length-n0>=0?0:0),!!D.G.find(r=>r[8]==='69448286')]}""")
    chk('[correos] Plin de Interbank con formato antiguo se lee y sale de los avisos sin reconocer',r[0]==0 and r[2],r)
    # 15) Metas: lo que tocas se queda bajo tu dedo y se abre/cierra con animación
    try:
        pg.evaluate("localStorage.setItem('gastos.metas',JSON.stringify({cats:{},goals:[]}));0");pg.reload();pg.wait_for_timeout(1600)
        pg.click('#bn button[data-n=met]');pg.wait_for_timeout(700)
        k=pg.evaluate("(()=>{const rs=[...document.querySelectorAll('#mt-cat .cc-r.mtr')].filter(r=>r.querySelector('.hb1k'));const r=rs[Math.min(4,rs.length-1)];r.scrollIntoView({block:'center'});return r.dataset.k})()");pg.wait_for_timeout(300)
        y0=pg.evaluate("(k)=>document.querySelector('[data-k=\"'+k+'\"]').getBoundingClientRect().top",k)
        an=pg.evaluate("(k)=>{document.querySelector('[data-k=\"'+k+'\"] .hb1k').click();return document.querySelector('[data-k=\"'+k+'\"]').getAnimations({subtree:true}).filter(a=>a.playState==='running').length}",k)
        y1=pg.evaluate("(k)=>document.querySelector('[data-k=\"'+k+'\"]').getBoundingClientRect().top",k)
        chk('[metas] Al poner un límite, la fila se queda donde la tocaste',abs(y1-y0)<=4,f'{y0} -> {y1}')
        chk('[metas] El control del límite se abre con animación',an>0,an)
        pg.wait_for_timeout(700)
        chk('[metas] El control abierto queda a la vista',pg.evaluate("(k)=>{const r=document.querySelector('[data-k=\"'+k+'\"]').getBoundingClientRect();return r.bottom<=innerHeight}",k))
        pg.evaluate("document.querySelector('[data-k=new] .chip').click()");pg.wait_for_timeout(600)
        ok1=pg.evaluate("!!document.querySelector('[data-k=new] .mtn')&&document.querySelector('[data-k=new] .chip').textContent==='Cancelar'")
        pg.evaluate("document.querySelector('[data-k=new] .chip').click()");pg.wait_for_timeout(600)
        ok2=pg.evaluate("!document.querySelector('[data-k=new] .mtn')&&document.querySelector('[data-k=new] .chip').textContent==='Nueva meta'")
        chk('[metas] Nueva meta se puede cancelar y se cierran las cajas',ok1 and ok2,[ok1,ok2])
    except Exception as e:
        chk('[metas] Comportamiento al tocar (fila fija, animación, cancelar)',False,str(e).split(chr(10))[0][:120])
    # 16) Cuentas en tarjetas (opción B) y envíos sin destino en Estado
    pg.reload();pg.wait_for_timeout(1600);pg.click('#bn button[data-n=pro]');pg.wait_for_timeout(700)
    chk('[cuentas] Total consolidado y tarjetas por cuenta',pg.evaluate("!!document.querySelector('#ct-box .cctot')&&document.querySelectorAll('#ct-box .ccg .ccd').length>0"))
    t0=pg.evaluate("document.querySelector('#ct-box .ccg .ccd .bk').textContent")
    pg.evaluate("document.querySelector('#ct-box .ccg .ccd').click()");pg.wait_for_timeout(900)
    chk('[cuentas] Tocar una tarjeta abre la ventana con sus movimientos',pg.evaluate("(document.querySelector('#pov.on #pop .pt')||{}).textContent||''").startswith(t0) and pg.evaluate("document.querySelectorAll('#pop .mv').length")>0)
    pg.evaluate("closeAll()");pg.wait_for_timeout(500)
    if pg.evaluate("(D.P||[]).some(r=>r[5])"):
        pg.click('#updts');pg.wait_for_timeout(800)
        pg.evaluate("[...document.querySelectorAll('#pop .hlr.tap')].find(w=>/sin destino/.test(w.textContent)).click()");pg.wait_for_timeout(900)
        chk('[cuentas] Los envíos sin destino están en Estado y abren su lista para confirmar',pg.evaluate("document.querySelector('#pop .pt').textContent")=='Envíos sin destino' and pg.evaluate("document.querySelectorAll('#pop .mv').length")>0)
        pg.evaluate("closeAll()");pg.wait_for_timeout(400)
    # 12) Respaldo: no se sube si solo cambió la hora de actualización
    k1=pg.evaluate("cloudKey()");pg.evaluate("D.ts='2099-01-01 00:00';D.actualizado='2099-01-01';0");k2=pg.evaluate("cloudKey()")
    chk('[respaldo] Refrescar sin cambios no vuelve a subir el respaldo',k1==k2)
    pg.evaluate("D.G[0][4]+=1;0");chk('[respaldo] Un cambio real sí se sube',pg.evaluate("cloudKey()")!=k1)
    pg.evaluate("D.G[0][4]-=1;0")
    chk('[respaldo] Si la nube ya tiene lo mismo (al volver a entrar), no se sube',pg.evaluate("(()=>{const b=cloudBlob();const c=JSON.parse(JSON.stringify(b));const r={};Object.keys(c).reverse().forEach(k=>r[k]=c[k]);r.ts='x';return keyOf(r)===cloudKey()})()"))
    # 13) Copia diaria solo cuando se van a subir cambios
    SIM="""async(cfg)=>{const calls=[];const cloud=JSON.parse(JSON.stringify(cloudBlob()));
      SYNC.signedIn=()=>true;SYNC.cloudGet=async(o)=>{calls.push('get'+(o&&o.force?'F':''));return cfg.same?{same:true}:{data:JSON.parse(JSON.stringify(cloud))}};
      SYNC.cloudPut=async(obj,nm)=>{calls.push('put'+(nm?':copia':''));return{ok:true}};window.__cloudOff=false;window.__np=0;
      localStorage.setItem('cloud.k',cfg.marked?cloudKey():'x');if(cfg.copied)localStorage.setItem('bk.day',limaDay(new Date().toISOString()));else localStorage.removeItem('bk.day');
      if(cfg.change)D.G[0][4]+=1;cloudPush(true);await new Promise(r=>setTimeout(r,600));if(cfg.change)D.G[0][4]-=1;return calls}"""
    c=pg.evaluate(SIM,{'marked':True,'copied':False,'change':False,'same':True})
    chk('[respaldo] Solo consultando: no copia ni sube nada',not any(x.startswith('put') for x in c) and 'getF' not in c,c)
    c=pg.evaluate(SIM,{'marked':True,'copied':False,'change':True,'same':False})
    chk('[respaldo] Con cambios, primera vez en el día: guarda la versión anterior y luego sube',c.count('put:copia')==1 and c.count('put')==1 and c.index('put:copia')<c.index('put'),c)
    c=pg.evaluate(SIM,{'marked':True,'copied':True,'change':True,'same':False})
    chk('[respaldo] Con cambios, ya hubo copia hoy: solo sube los cambios',c.count('put:copia')==0 and c.count('put')==1,c)
    # 14) Lectura de correos: modificados/restaurados y relectura semanal de 30 días
    SIMU="""async(cfg)=>{const calls=[];SYNC.signedIn=()=>true;SYNC.clientId=()=>'x';window.fillNames=null;SYNC.cloudPut=async()=>({ok:true});SYNC.cloudGet=async()=>({same:true});
      SYNC.fetchMails=async(since)=>{calls.push(['rec',since]);return []};SYNC.fetchModified=async(since,before)=>{calls.push(['mod',since,before]);return cfg.restored?[cfg.restored]:[]};
      if(cfg.mod)localStorage.setItem('mail.mod',cfg.mod);else localStorage.removeItem('mail.mod');if(cfg.wk)localStorage.setItem('mail.wk',String(Date.now()));else localStorage.removeItem('mail.wk');
      const b=document.getElementById('upd');delete b.dataset.busy;await updateNow(false);return [calls,localStorage.getItem('mail.mod'),localStorage.getItem('mail.wk')]}"""
    r=pg.evaluate(SIMU,{'mod':'2026-12-01T00:00:00Z','wk':True})
    rec=[c for c in r[0] if c[0]=='rec'];mod=[c for c in r[0] if c[0]=='mod']
    chk('[correos] Además de los nuevos, busca los correos modificados o restaurados desde la última revisión',len(rec)==1 and len(mod)==1 and mod[0][1]=='2026-12-01T00:00:00Z',r[0])
    chk('[correos] Guarda la hora de la revisión para la próxima vez',bool(r[1]) and r[1]!='2026-12-01T00:00:00Z',r[1])
    r=pg.evaluate(SIMU,{'mod':'2026-12-01T00:00:00Z','wk':False})
    since=[c for c in r[0] if c[0]=='rec'][0][1]
    import datetime as _dt
    d=(_dt.datetime.utcnow()-_dt.datetime.strptime(since,'%Y-%m-%dT%H:%M:%SZ')).days
    chk('[correos] Una vez por semana relee los últimos 30 días',29<=d<=31 and bool(r[2]),f'desde {since} ({d} días)')
    ctx.close()
    b.close()
print('\n'.join('✔ '+x for x in OK))
if FALLOS:
    print('\n'.join('✘ '+x for x in FALLOS));print(f'\nBLOQUEADO: {len(FALLOS)} falla(s). No se publica.');sys.exit(1)
print(f'\nTodo correcto ({len(OK)} comprobaciones).')
