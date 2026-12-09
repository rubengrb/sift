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
    for modo in ('hoja','pagina'):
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
            chk(f'[{modo}] El detalle se abre encima de la lista (apilado)',antes>0,'no se apiló')
            pg.evaluate("closePop()");pg.wait_for_timeout(1100)
            chk(f'[{modo}] Cerrar detalle vuelve a la lista (no cierra todo)',popOpen(pg) and pg.evaluate("document.querySelectorAll('#pop .mv').length")>0,'se cerró todo o no volvió a la lista')
            pg.evaluate("document.querySelectorAll('#pop .mv')[2].click()");pg.wait_for_timeout(900)
            pg.evaluate("setTimeout(()=>closePop(),10)")
            rep=pg.evaluate("""()=>new Promise(res=>{const seen=new Set(),t0=performance.now();const f=()=>{const c=document.querySelector('#pov.on #pop');if(c&&c.querySelector('.mv'))c.getAnimations({subtree:true}).filter(a=>a.playState==='running'&&a.animationName&&!(a.effect.target.closest&&a.effect.target.closest('.vic-live'))).forEach(a=>seen.add((a.animationName||a.transitionProperty)+'@'+String(a.effect.target.className).slice(0,16)));if(performance.now()-t0<800)requestAnimationFrame(f);else res([...seen])};requestAnimationFrame(f)})""")
            chk(f'[{modo}] Al cerrar el detalle, la ventana de atrás no repite animaciones (sin parpadeo)',not rep,rep)
            pg.wait_for_timeout(300)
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
    # 6) Perfil como página integrada: encabezado de la app, barra inferior visible, regreso y salida por pestañas
    ctx=b.new_context(viewport={'width':360,'height':804},is_mobile=True,has_touch=True);pg=ctx.new_page()
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto(URL);pg.wait_for_timeout(1600)
    pg.click('#prf');pg.wait_for_timeout(900)
    vis="(s)=>{const e=document.querySelector(s);if(!e)return false;const r=e.getBoundingClientRect();return r.width>0&&r.height>0&&getComputedStyle(e).display!=='none'}"
    chk('[página] Perfil muestra la vicuña y el nombre de la app',pg.evaluate(vis,'#pov.on #pop .pgh .hlg') and 'Sift' in pg.evaluate("document.querySelector('#pov.on #pop .pgh .bn2').textContent"))
    chk('[página] Perfil sin filtro y con título Perfil',not pg.evaluate("!!document.querySelector('#pov.on #pop .pgh .vr2 .ib:not(.av)')") and pg.evaluate("document.querySelector('#pov.on #pop .pgh .vt').textContent")=='Perfil')
    chk('[página] Barra inferior visible encima de la página y sin pestaña marcada',pg.evaluate("(()=>{const r=document.querySelector('#bn button').getBoundingClientRect();const e=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return !!(e&&e.closest('#bn'))&&!document.querySelector('#bn button.on')})()"))
    chk('[página] Sin encabezado antiguo duplicado',not pg.evaluate(vis,'#pov.on #pop>.ph'))
    pg.evaluate("document.querySelectorAll('#pop .fr .sch')[0].click()");pg.wait_for_timeout(900)
    chk('[página] Ajustes: regreso a la izquierda y "Sift · Perfil"',pg.evaluate("(()=>{const h=document.querySelector('#pov.on #pop .pgh');return !!h&&h.firstElementChild.classList.contains('ib')&&/Perfil/.test(h.querySelector('.bn2').textContent)})()"))
    pg.evaluate("document.querySelector('#pop .ajs-row').click()");pg.wait_for_timeout(900)
    pg.evaluate("document.querySelectorAll('#pop button.cc-r')[1].click()");pg.wait_for_timeout(900)
    pg.evaluate("document.querySelector('#pop .mv').click()");pg.wait_for_timeout(900)
    chk('[página] Con detalle encima, la página de atrás no muestra el encabezado antiguo',not pg.evaluate(vis,'#pgbg #pop>.ph'))
    pg.evaluate("closePop()");pg.wait_for_timeout(1000)
    pg.evaluate("document.querySelector('#pov.on #pop .pgh .ib').click()");pg.wait_for_timeout(900)
    chk('[página] Regresar vuelve a la página anterior',pg.evaluate("(document.querySelector('#pov.on #pop .pgh .vt')||{}).textContent")=='Categorías')
    pg.click('#bn button[data-n=mes]');pg.wait_for_timeout(900)
    chk('[página] Tocar una pestaña cierra el perfil y abre esa sección',not pg.evaluate("!!document.querySelector('#pov.on')") and pg.evaluate("[...document.querySelectorAll('#bn button.on')].map(b=>b.dataset.n).join()")=='mes' and not pg.evaluate("document.documentElement.classList.contains('pgon')"))
    chk('[página] Sin errores de JavaScript',not errs,errs[:2])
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
    # 8) Transiciones de página: de lado, sin parpadeo, sin cierre de ventana flotante
    ctx=b.new_context(viewport={'width':360,'height':804},is_mobile=True,has_touch=True);pg=ctx.new_page()
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto(URL);pg.wait_for_timeout(1600);pg.click('#prf');pg.wait_for_timeout(900)
    chk('[transición] Perfil tiene botón de regreso a la izquierda',pg.evaluate("(()=>{const h=document.querySelector('#pov.on #pop .pgh');return !!h&&h.firstElementChild.classList.contains('ib')&&h.firstElementChild.getAttribute('aria-label')==='Volver'})()"))
    SAMP="""(js)=>new Promise(res=>{const bad=new Set();let both=0;const t0=performance.now();setTimeout(()=>eval(js),10);const f=()=>{const ov=document.querySelector('#pov');const ps=[...document.querySelectorAll('#pov #pop')];if(ps.length>1)both=1;
      ps.forEach(p=>{if(getComputedStyle(ov).visibility==='hidden')return;p.getAnimations({subtree:true}).filter(a=>a.playState==='running'&&a.animationName&&/popkid|popdn|popin|popup/.test(a.animationName)).forEach(a=>bad.add(a.animationName));const m=getComputedStyle(p).transform.match(/matrix\(([^)]+)\)/);if(m&&Math.abs(+m[1].split(',')[5])>1)bad.add('vertical')});
      if(ov&&getComputedStyle(ov).visibility!=='hidden'&&/rgba\(17, 14, 40/.test(getComputedStyle(ov).backgroundColor)&&ov.classList.contains('pgm'))bad.add('fondo oscuro');
      if(performance.now()-t0<900)requestAnimationFrame(f);else res([[...bad],both])};requestAnimationFrame(f)})"""
    r=pg.evaluate(SAMP,"document.querySelectorAll('#pop .fr .sch')[0].click()")
    chk('[transición] Avanzar: la página anterior se ve mientras entra la nueva, sin parpadeo',r[1]==1 and not r[0],r)
    r=pg.evaluate(SAMP,"document.querySelector('#pov.on #pop .pgh .ib').click()")
    chk('[transición] Regresar: de lado, sin parpadeo',r[1]==1 and not r[0],r)
    pg.wait_for_timeout(300)
    r=pg.evaluate("""(js)=>new Promise(res=>{const bad=new Set();const t0=performance.now();setTimeout(()=>eval(js),10);const f=()=>{const ov=document.querySelector('#pov');if(ov&&getComputedStyle(ov).visibility!=='hidden'){const p=ov.querySelector('#pop');if(p){p.getAnimations().filter(a=>a.playState==='running'&&a.animationName==='popdn').forEach(()=>bad.add('desliza hacia abajo'));const m=getComputedStyle(p).transform.match(/matrix\(([^)]+)\)/);if(m&&Math.abs(+m[1].split(',')[5])>1)bad.add('vertical')}if(/rgba\(17, 14, 40/.test(getComputedStyle(ov).backgroundColor)&&+getComputedStyle(ov).opacity>0)bad.add('fondo oscuro')}if(performance.now()-t0<1200)requestAnimationFrame(f);else res([...bad])};requestAnimationFrame(f)})""","document.querySelector('#pov.on #pop .pgh .ib').click()")
    chk('[transición] Cerrar Perfil: sale de lado, sin deslizarse hacia abajo ni oscurecer',not r,r)
    chk('[transición] Al cerrar Perfil se ve la sección de atrás',not pg.evaluate("!!document.querySelector('#pov.on')") and pg.evaluate("!!document.querySelector('.pan.on')"))
    chk('[transición] Sin errores de JavaScript',not errs,errs[:2])
    ctx.close()
    b.close()
print('\n'.join('✔ '+x for x in OK))
if FALLOS:
    print('\n'.join('✘ '+x for x in FALLOS));print(f'\nBLOQUEADO: {len(FALLOS)} falla(s). No se publica.');sys.exit(1)
print(f'\nTodo correcto ({len(OK)} comprobaciones).')
