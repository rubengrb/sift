import os
"""Prueba fija de comportamiento de Sift. Corre antes de cada publicación.
Uso: python3 tests/comportamiento.py http://localhost:8921/index.html
Sale con código 1 si algo falla (bloquea la publicación)."""
import sys,datetime
from playwright.sync_api import sync_playwright
URL=sys.argv[1] if len(sys.argv)>1 else 'http://localhost:8921/index.html'
# titular de los datos de prueba (la app lo aprende del saludo del banco); la relectura única se prueba aparte
TIT="""(()=>{const R=Date,k=Math.min(0,R.parse('2026-12-31T17:00:00Z')-R.now());if(!k)return;window.Date=class extends R{constructor(...a){a.length?super(...a):super(R.now()+k)}static now(){return R.now()+k}}})();try{if(!localStorage.getItem('perfil.tit'))localStorage.setItem('perfil.tit',JSON.stringify({full:'RUBEN GUILLERMO RAMOS BERNARDO',nom:2}));localStorage.setItem('nm.v','1');localStorage.setItem('fch.v','1')}catch(e){}"""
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
        ctx=b.new_context(viewport={'width':360,'height':804},is_mobile=True,has_touch=True);ctx.add_init_script(TIT);pg=ctx.new_page()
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
            chk(f'[{modo}] La ventana de atrás queda oscurecida completa, encabezado incluido, con el fondo de siempre',pg.evaluate("(()=>{const o=document.querySelector('#pov #pop.shold'),d=document.querySelector('#pov>.shdim');if(!o||!d)return false;const a=o.getBoundingClientRect(),b=d.getBoundingClientRect(),hd=o.querySelector('.ph').getBoundingClientRect();const cov=Math.abs(a.top-b.top)<1&&Math.abs(a.left-b.left)<1&&Math.abs(a.width-b.width)<1&&Math.abs(a.height-b.height)<1;d.style.pointerEvents='auto';const top=document.elementFromPoint(hd.left+hd.width/2,hd.top+hd.height/2);d.style.pointerEvents='';return cov&&top===d&&getComputedStyle(d).backgroundColor==='rgba(17, 14, 40, 0.5)'})()"))
            chk(f'[{modo}] Ventanas apiladas: la de atrás conserva su tamaño',pg.evaluate("(()=>{const o=document.querySelector('#pov #pop.shold');return !!o&&Math.abs(o.getBoundingClientRect().width-innerWidth)<2})()"))
            chk(f'[{modo}] Con el detalle abierto, la lista de atrás sigue visible',pg.evaluate("(()=>{const o=document.querySelector('#pov #pop.shold');if(!o)return false;const r=o.getBoundingClientRect(),c=getComputedStyle(o);return r.height>100&&c.display!=='none'&&+c.opacity>0.9})()"))
            chk(f'[{modo}] El detalle se abre encima de la lista (apilado)',antes>0,'no se apiló')
            FADE="""()=>new Promise(res=>{const out=[],t0=performance.now();const f=()=>{const d=document.querySelector('#pov>.shdim'),o=document.getElementById('pov');out.push([d?parseFloat(getComputedStyle(d).backgroundColor.split(',')[3]):-1,parseFloat(getComputedStyle(o).backgroundColor.split(',')[3])]);if(performance.now()-t0<450)requestAnimationFrame(f);else res(out)};requestAnimationFrame(f)})"""
            pg.evaluate("setTimeout(()=>closePop(),5)");fz=pg.evaluate(FADE);pg.wait_for_timeout(700)
            mid=[a for a,o in fz if 0.05<a<0.45]
            chk(f'[{modo}] Al cerrar el detalle, la capa oscura se desvanece suave (como las otras ventanas)',len(mid)>=2,fz[:8])
            chk(f'[{modo}] Al cerrar el detalle, el fondo de afuera no parpadea',all(abs(o-0.5)<0.01 for a,o in fz),[o for a,o in fz][:10])
            pg.evaluate("setTimeout(()=>document.querySelector('#pop .mv').click(),5)");fz=pg.evaluate(FADE);pg.wait_for_timeout(500)
            mid=[a for a,o in fz if 0.05<a<0.45]
            chk(f'[{modo}] Al abrir el detalle, la capa oscura aparece suave',len(mid)>=2 and fz[-1][0]>0.49,fz[:8])
            pg.evaluate("closePop()");pg.wait_for_timeout(1100)
            chk(f'[{modo}] Cerrar detalle vuelve a la lista (no cierra todo)',popOpen(pg) and pg.evaluate("document.querySelectorAll('#pop .mv').length")>0,'se cerró todo o no volvió a la lista')
            pg.evaluate("document.querySelectorAll('#pop .mv')[2].click()");pg.wait_for_timeout(900)
            pg.evaluate("setTimeout(()=>closePop(),10)")
            rep=pg.evaluate("""()=>new Promise(res=>{const seen=new Set(),t0=performance.now();const f=()=>{const c=document.querySelector('#pov.on #pop');if(c&&c.querySelector('.mv'))c.getAnimations({subtree:true}).filter(a=>a.playState==='running'&&a.animationName&&!(a.effect.target.closest&&a.effect.target.closest('.vic-live'))).forEach(a=>seen.add((a.animationName||a.transitionProperty)+'@'+String(a.effect.target.className).slice(0,16)));if(performance.now()-t0<800)requestAnimationFrame(f);else res([...seen])};requestAnimationFrame(f)})""")
            chk(f'[{modo}] Al cerrar el detalle, la ventana de atrás no repite animaciones (sin parpadeo)',not rep,rep)
            pg.wait_for_timeout(300)
            chk(f'[{modo}] Al volver, la ventana recupera su tamaño completo',pg.evaluate("Math.abs(document.querySelector('#pov.on #pop').getBoundingClientRect().width-innerWidth)<2"))
            chk(f'[{modo}] Al volver, la lista queda normal (sin estilos temporales ni capa)',pg.evaluate("(()=>{const p=document.querySelector('#pov.on #pop');return document.querySelectorAll('#pov #pop').length===1&&!p.classList.contains('shold')&&!p.style.position&&!document.querySelector('#pov>.shdim')})()"))
            chk(f'[{modo}] Cierre apilado termina limpio',pg.evaluate("(()=>{const c=document.querySelector('#pop');return !!c&&!c._closing&&!c._anim})()"))
        else: chk(f'[{modo}] Lista de movimientos de la categoría',False,'la lista no tiene movimientos')
        pg.evaluate("closeAll()");pg.wait_for_timeout(700)
        chk(f'[{modo}] Cerrar todo deja la pantalla limpia',not popOpen(pg))
        # 3) Perfil: expandir "Cerrar sesión" y "Copia de seguridad"
        pg.evaluate("window.__pg=%s;openCfg(false)"%('true' if modo=='pagina' else 'false'));pg.wait_for_timeout(900)
        for nom in ('Cerrar sesión','Copia de seguridad'):
            ok=pg.evaluate("((n)=>{const x=[...document.querySelectorAll('#pov.on #pop .fr .sch')].find(h=>h.textContent.includes(n));if(!x)return 0;x.click();return 1})(%r)"%nom)
            pg.wait_for_timeout(1300)
            if ok and nom=='Cerrar sesión':
                chk(f'[{modo}] "Cerrar sesión" abre su ventana de aviso',pg.evaluate("!!document.querySelector('#pov.on #pop.pout')"))
                pg.evaluate("closePop()");pg.wait_for_timeout(1000)
            elif ok:
                chk(f'[{modo}] "Copia de seguridad" abre su ventana sin franja',pg.evaluate("(()=>{const p=document.querySelector('#pov.on #pop.pbk');return !!p&&getComputedStyle(p).borderTopWidth==='0px'&&/Exportar copia/.test(p.innerText)})()"))
                pg.evaluate("closePop()");pg.wait_for_timeout(1000)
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
        ctx=b.new_context(viewport={'width':360,'height':804},is_mobile=True,has_touch=True);ctx.add_init_script(TIT);pg=ctx.new_page()
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.goto(URL);pg.wait_for_timeout(1600)
        pg.evaluate("openCfg(false)");pg.wait_for_timeout(900)
        pg.evaluate("[...document.querySelectorAll('#pop .fr .sch')].find(h=>/Cerrar sesión/.test(h.textContent)).click()");pg.wait_for_timeout(900)
        if modo_s=='borrar':
            pg.evaluate("[...document.querySelectorAll('#pop button')].find(x=>x.textContent.includes('%s')).click()"%txt);pg.wait_for_timeout(900)
            chk('[sesión] Borrar datos pide confirmar y dice cuántos movimientos se borran',pg.evaluate("/movimiento/.test((document.querySelector('#pov.on #pop.pask .note')||{}).textContent||'')"))
        with pg.expect_navigation():
            if modo_s=='borrar': pg.evaluate("document.querySelector('#pov.on #pop.pask .pc1').click()")
            else: pg.evaluate("[...document.querySelectorAll('#pop button')].find(x=>x.textContent.includes('%s')).click()"%txt)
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
    ctx=b.new_context(viewport={'width':360,'height':804},is_mobile=True,has_touch=True);ctx.add_init_script(TIT);pg=ctx.new_page()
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
    ctx=b.new_context(viewport={'width':360,'height':804},is_mobile=True,has_touch=True);ctx.add_init_script(TIT);pg=ctx.new_page()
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
    ctx=b.new_context(viewport={'width':360,'height':804},is_mobile=True,has_touch=True);ctx.add_init_script(TIT);pg=ctx.new_page()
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
    pg.evaluate("[...document.querySelectorAll('#mt-cat .hb1k')].find(b=>b.textContent=='Quitar límite').click()");pg.wait_for_timeout(800)
    chk('[metas] Quitar límite pide confirmar y dice el monto',pg.evaluate("/Ya no te avisaré cuando pases S\\/ [\\d,]+\\.\\d\\d/.test((document.querySelector('#pov.on #pop.pask .note')||{}).textContent||'')"))
    pg.evaluate("document.querySelector('#pov.on #pop.pask .pc1').click()");pg.wait_for_timeout(600)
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
      if(cfg.fix)localStorage.removeItem('rr.y26b');else localStorage.setItem('rr.y26b','1');if(cfg.mod)localStorage.setItem('mail.mod',cfg.mod);else localStorage.removeItem('mail.mod');if(cfg.wk)localStorage.setItem('mail.wk',String(Date.now()));else localStorage.removeItem('mail.wk');
      const b=document.getElementById('upd');delete b.dataset.busy;await updateNow(false);return [calls,localStorage.getItem('mail.mod'),localStorage.getItem('mail.wk')]}"""
    r=pg.evaluate(SIMU,{'mod':'2026-12-01T00:00:00Z','wk':True})
    rec=[c for c in r[0] if c[0]=='rec'];mod=[c for c in r[0] if c[0]=='mod']
    chk('[correos] Además de los nuevos, busca los correos modificados o restaurados desde la última revisión',len(rec)==1 and len(mod)==1 and mod[0][1]=='2026-12-01T00:00:00Z',r[0])
    r=pg.evaluate(SIMU,{'mod':'2026-12-01T00:00:00Z','wk':True,'fix':True});r2=pg.evaluate(SIMU,{'mod':'2026-12-01T00:00:00Z','wk':True})
    chk('[correos] Relee una sola vez todos los correos del año (enero a hoy) y luego vuelve a lo normal',any(c[0]=='rec' and c[1].startswith('2026-01-01') for c in r[0]) and len([c for c in r[0] if c[0]=='rec'])>=12 and len([c for c in r2[0] if c[0]=='rec'])==1 and pg.evaluate("localStorage.getItem('rr.y26b')")=='1',[len(r[0]),len(r2[0])])
    chk('[correos] Guarda la hora de la revisión para la próxima vez',bool(r[1]) and r[1]!='2026-12-01T00:00:00Z',r[1])
    r=pg.evaluate(SIMU,{'mod':'2026-12-01T00:00:00Z','wk':False})
    since=[c for c in r[0] if c[0]=='rec'][0][1]
    import datetime as _dt
    d=(_dt.datetime.utcnow()-_dt.datetime.strptime(since,'%Y-%m-%dT%H:%M:%SZ')).days
    chk('[correos] Una vez por semana relee los últimos 30 días',29<=d<=31 and bool(r[2]),f'desde {since} ({d} días)')
    # 16) Búsqueda de correos rápida: lista liviana y texto solo de los del banco, con tiempo límite y reanudación
    pg.reload();pg.wait_for_timeout(1500)
    r=pg.evaluate("""async()=>{localStorage.setItem('ms.tok',JSON.stringify({a:'t',r:'r',e:Date.now()+3600e3}));const log=[];const of=window.fetch;
      const L=[['A','servicioalcliente@netinterbank.com.pe'],['B','news@tienda.com'],['C','promos@otra.com'],['D','servicioalcliente@netinterbank.com.pe'],['E','x@y.com']];
      window.fetch=async(u,o)=>{u=String(u);if(u.includes('/$batch')){const q=JSON.parse(o.body).requests;log.push(['batch',q.length]);return new Response(JSON.stringify({responses:q.map(x=>({id:x.id,status:200,body:{id:decodeURIComponent(x.url.split('/')[3].split('?')[0]),subject:'s',from:{emailAddress:{address:'servicioalcliente@netinterbank.com.pe'}},receivedDateTime:'2026-12-01T10:00:00Z',body:{content:'texto'}}}))}),{status:200})}
        if(u.includes('/me/messages?')){log.push(['list',decodeURIComponent(u).match(/select=([^&]*)/)[1]]);return new Response(JSON.stringify({value:L.map(([id,a])=>({id,from:{emailAddress:{address:a}},receivedDateTime:'2026-12-01T10:00:00Z'}))}),{status:200})}return of(u,o)};
      try{const m=await SYNC.fetchMails('2026-12-01T00:00:00Z');return [log,m.map(x=>x.id)]}finally{window.fetch=of}}""")
    lst=[x for x in r[0] if x[0]=='list'];bt=[x for x in r[0] if x[0]=='batch']
    chk('[correos] Primero pide una lista liviana (sin el texto de los correos)',len(lst)==1 and 'body' not in lst[0][1],r[0])
    chk('[correos] Solo descarga el texto de los correos del banco, en un mismo pedido',len(bt)==1 and bt[0][1]==2 and r[1]==['A','D'],r)
    r=pg.evaluate("""async()=>{localStorage.setItem('ms.tok',JSON.stringify({a:'t',r:'r',e:Date.now()+3600e3}));const of=window.fetch;let nb=0;const sz=[];document.getElementById('upd').dataset.busy=1;
      window.fetch=async(u,o)=>{u=String(u);if(u.includes('/$batch')){nb++;const q=JSON.parse(o.body).requests;sz.push(q.length);return new Response(JSON.stringify({responses:q.map((x,i)=>nb===1&&i%2?{id:x.id,status:429,headers:{'Retry-After':'0'}}:{id:x.id,status:200,body:{id:decodeURIComponent(x.url.split('/')[3].split('?')[0]),subject:'s',from:{emailAddress:{address:'servicioalcliente@netinterbank.com.pe'}},receivedDateTime:'2026-12-01T10:00:00Z',body:{content:'t'}}})}),{status:200})}
        if(u.includes('/me/messages?'))return new Response(JSON.stringify({value:['A','B','C','D'].map(id=>({id,from:{emailAddress:{address:'servicioalcliente@netinterbank.com.pe'}},receivedDateTime:'2026-12-01T10:00:00Z'}))}),{status:200});return of(u,o)};
      try{const m=await SYNC.fetchMails('2026-12-01T00:00:00Z');return [sz,m.map(x=>x.id).sort().join('')]}finally{window.fetch=of;delete document.getElementById('upd').dataset.busy}}""")
    chk('[correos] Si Outlook pide esperar, reintenta en lote y no pierde correos',r==[[4,2],'ABCD'],r)
    r=pg.evaluate("""async()=>{const of=window.fetch;window.__tout=300;window.fetch=(u,o)=>new Promise((res,rej)=>{if(o&&o.signal)o.signal.addEventListener('abort',()=>rej(Object.assign(new Error('a'),{name:'AbortError'})))});
      const t0=performance.now();try{await SYNC.fetchMails('2026-12-01T00:00:00Z');return ['sin error',0]}catch(e){return [e.code,performance.now()-t0]}finally{window.fetch=of;window.__tout=0}}""")
    chk('[correos] Si Outlook no responde, se detiene con aviso en vez de quedarse cargando',r[0]=='timeout' and r[1]<2000,r)
    r=pg.evaluate("""async()=>{const calls=[];SYNC.signedIn=()=>true;SYNC.clientId=()=>'x';window.fillNames=null;SYNC.cloudPut=async()=>({ok:true});SYNC.cloudGet=async()=>({same:true});localStorage.removeItem('rec.mo');
      let k=0;SYNC.fetchMails=async(a,cb,b)=>{calls.push(a);if(++k===3)throw new Error('corte');return []};SYNC.fetchModified=async()=>[];const bt=document.getElementById('upd');delete bt.dataset.busy;await updateNow(false,true);const mid=localStorage.getItem('rec.mo');
      const c2=[];SYNC.fetchMails=async(a)=>{c2.push(a);return []};delete bt.dataset.busy;await updateNow(false,true);return [calls,mid,c2,localStorage.getItem('rec.mo')]}""")
    chk('[correos] Si la relectura del año se corta, la próxima vez sigue donde quedó',r[1]=='2' and r[2] and r[2][0].startswith('2026-03-01') and r[3] is None,[r[1],r[2][:1],r[3]])
    r=pg.evaluate("""async()=>{const st=[];const ps=PILL.step;PILL.step=(t,p)=>{st.push([t,p]);return ps.call(PILL,t,p)};SYNC.signedIn=()=>true;SYNC.clientId=()=>'x';window.fillNames=null;SYNC.cloudPut=async()=>({ok:true});SYNC.cloudGet=async()=>({same:true});
      SYNC.fetchMails=async(a,cb)=>{cb(0,0,0);cb(0,0,40);for(let d=10;d<=40;d+=10)cb(d,d,40);return []};SYNC.fetchModified=async()=>[];const bt=document.getElementById('upd');delete bt.dataset.busy;await updateNow(true);PILL.step=ps;return st}""")
    pc=[p for t,p in r if 'Leyendo' in t]
    chk('[correos] La barra muestra el avance real mientras lee los correos',len(pc)>=4 and pc==sorted(pc) and pc[-1]>pc[0] and any('40 de 40' in t for t,p in r),r)
    # 17) Movimientos entre mis cuentas: Limpiar en la misma fila
    pg.evaluate("document.querySelector('#tabs button[data-t=mov]').click()");pg.wait_for_timeout(600)
    pg.evaluate("[...document.querySelectorAll('#mvbar .chip')].find(b=>b.textContent==='Cuentas propias').click()");pg.wait_for_timeout(400)
    chk('[filtros] La fila queda solo con Gastos, Ingresos y Cuentas propias (sin "Ver:" ni Limpiar)',pg.evaluate("!document.getElementById('mvclr')&&!document.querySelector('#mvbar .lb')&&!/Ver:/.test(document.getElementById('mvbar').textContent)&&document.querySelectorAll('#mvbar button').length===3"))
    pg.evaluate("[...document.querySelectorAll('#mvbar .chip')].find(b=>b.textContent==='Cuentas propias').click()");pg.wait_for_timeout(300);pg.evaluate("document.getElementById('fclr').click()");pg.wait_for_timeout(400)
    chk('[filtros] "Limpiar" del panel de filtros también quita "Cuentas propias"',pg.evaluate("window.__mvP===0&&document.querySelector('#mvs button.on').dataset.v==='g'"))
    ys=[]
    for t in ('met','mov','res','met'):
        pg.evaluate("window.scrollTo(0,document.documentElement.scrollHeight)");pg.wait_for_timeout(120)
        pg.evaluate(f"document.querySelector('#bn button[data-n={t}]').click()");pg.wait_for_timeout(200);ys.append(pg.evaluate("scrollY"))
    chk('[pestañas] Al cambiar de pestaña, se muestra desde arriba',all(y==0 for y in ys),ys)
    # 18) Transiciones: pantalla A → B dentro de la ventana, Volver, pestañas y esqueleto solo si tarda
    pg.evaluate("closeAll()");pg.wait_for_timeout(600)
    SW="""()=>new Promise(res=>{const out=[],t0=performance.now();const f=()=>{const n=document.querySelector('#pov #pop:not(.swold)'),h=n&&n.querySelector('.ph');out.push([n?Math.round(new DOMMatrix(getComputedStyle(n).transform).m41):0,h?Math.round(new DOMMatrix(getComputedStyle(h).transform).m41):0,!!document.querySelector('#pov .swold')]);if(performance.now()-t0<550)requestAnimationFrame(f);else res(out)};requestAnimationFrame(f)})"""
    AN="""()=>new Promise(res=>{const out=new Set(),t0=performance.now();const f=()=>{document.getAnimations().forEach(a=>{const t=a.effect&&a.effect.target;if(!t||!t.closest||!t.closest('#pov'))return;if(a.animationName==='popup'||a.animationName==='popkid'||a.animationName==='popdn')return;try{a.effect.getKeyframes().forEach(k=>{if(/translateX|scale\(/.test(k.transform||''))out.add(String(t.className).slice(0,20)+':'+k.transform)})}catch(e){}});if(performance.now()-t0<500)requestAnimationFrame(f);else res([...out])};requestAnimationFrame(f)})"""
    pg.evaluate("window.__pg=false;openCfg(false,'perfil')");pg.wait_for_timeout(900)
    pg.evaluate("setTimeout(()=>[...document.querySelectorAll('#pop button, #pop .sch')].find(b=>/Ajustes/.test(b.textContent)).click(),5)");r=pg.evaluate(AN);pg.wait_for_timeout(300)
    chk('[ventanas] Perfil → Ajustes usa el comportamiento definido (sin deslizar de lado)',not r,r[:3])
    pg.evaluate("setTimeout(()=>document.querySelector('#pop .ph .cc-hb').click(),5)");r=pg.evaluate(AN);pg.wait_for_timeout(300)
    chk('[ventanas] Ajustes → Perfil (Volver) usa el comportamiento definido (sin deslizar de lado)',not r,r[:3])
    pg.evaluate("closeAll()");pg.wait_for_timeout(600)
    pg.evaluate("document.querySelector('#bn button[data-n=pro]').click()");pg.wait_for_timeout(600)
    pg.evaluate("document.querySelector('#ct-box button.ccd').click()");pg.wait_for_timeout(900)
    w0=pg.evaluate("document.querySelector('#pop').getBoundingClientRect().width")
    pg.evaluate("setTimeout(()=>document.querySelector('#pop .mv').click(),5)");r=pg.evaluate(AN);pg.wait_for_timeout(300)
    w1=pg.evaluate("(document.querySelector('#pov #pop.shold')||{getBoundingClientRect:()=>({width:-1})}).getBoundingClientRect().width")
    chk('[ventanas] Cuentas: al abrir un movimiento, la ventana de atrás no se encoge',abs(w0-w1)<1 and not r,[w0,w1,r[:3]])
    pg.evaluate("closeAll()");pg.wait_for_timeout(600)
    pg.evaluate("closeAll()");pg.wait_for_timeout(700)
    BK="""()=>new Promise(res=>{const out=[],t0=performance.now();const f=()=>{const o=document.getElementById('pov');out.push(o?parseFloat((getComputedStyle(o).backgroundColor.split(',')[3]||'1')):-1);if(performance.now()-t0<450)requestAnimationFrame(f);else res(out)};requestAnimationFrame(f)})"""
    pg.evaluate("setTimeout(()=>document.getElementById('prf').click(),5)");fz=pg.evaluate(BK);pg.wait_for_timeout(300)
    chk('[ventanas] Al abrir una ventana, el fondo oscuro aparece suave',fz[0]<0.1 and any(0.1<a<0.45 for a in fz) and fz[-1]>0.49,fz[:8])
    pg.evaluate("setTimeout(()=>closePop(),5)");fz=pg.evaluate(BK)
    chk('[ventanas] Al cerrar una ventana, el fondo oscuro se desvanece suave',any(0.05<a<0.45 for a in fz) and fz[-1]<0.05,fz[:8])
    pg.evaluate("closeAll()");pg.wait_for_timeout(600)
    pg.evaluate("document.querySelector('#bn button[data-n=res]').click()");pg.wait_for_timeout(500)
    pg.evaluate("setTimeout(()=>document.querySelector('#bn button[data-n=met]').click(),5)")
    fz=pg.evaluate("""()=>new Promise(res=>{const out=[],t0=performance.now();const f=()=>{const e=[...document.querySelector('#p-met').children].find(c=>c.offsetParent);out.push(e?Math.round(new DOMMatrix(getComputedStyle(e).transform).m41):0);if(performance.now()-t0<500)requestAnimationFrame(f);else res(out)};requestAnimationFrame(f)})""")
    chk('[transición] Pestañas: el contenido entra desde el lado hacia donde vas',max(fz)>10 and fz[-1]==0,fz[:8])
    r=pg.evaluate("""async()=>{const og=SYNC.getMail;const run=async ms=>{SYNC.getMail=()=>new Promise(r=>setTimeout(()=>r({err:'none'}),ms));const row=D.G.find(x=>x[11])||D.G[0];const pr=mailSheet(row,'g');let saw=false;const t0=performance.now();while(performance.now()-t0<ms+100){if(document.querySelector('#msc .sb2'))saw=true;await new Promise(r=>setTimeout(r,20))}await pr;const left=!!document.querySelector('#msc .sb2');closeMail();await new Promise(r=>setTimeout(r,300));return [saw,left]};try{return [await run(60),await run(700)]}finally{SYNC.getMail=og}}""")
    chk('[transición] Si el correo llega rápido, no se muestra esqueleto',r[0]==[False,False],r)
    chk('[transición] Si el correo tarda, se muestra el esqueleto y luego se quita',r[1]==[True,False],r)
    pg.evaluate("closeAll()");pg.wait_for_timeout(500)
    r=pg.evaluate("""async()=>{const n=localStorage.getItem('perfil.nombre'),c=localStorage.getItem('perfil.cta');localStorage.removeItem('perfil.nombre');localStorage.removeItem('perfil.cta');openCfg(false);await new Promise(r=>setTimeout(r,800));const a=document.querySelector('#pop .avl'),res=[!!(a&&a.querySelector('svg')),a&&getComputedStyle(a).backgroundColor===getComputedStyle(document.getElementById('prf')).backgroundColor];if(n)localStorage.setItem('perfil.nombre',n);if(c)localStorage.setItem('perfil.cta',c);closeAll();return res}""")
    chk('[perfil] Sin nombre, el avatar del Perfil muestra el ícono de usuario con el color de la paleta',r==[True,True],r)
    # 19) Entrada del contenido en ventanas (filas que suben escalonadas) y filtros de Hoy
    pg.evaluate("closeAll()");pg.wait_for_timeout(600)
    KS="""()=>new Promise(res=>{const out=[],t0=performance.now();const op=e=>{let v=1;for(let x=e;x&&x!==document.body;x=x.parentElement)v*=+getComputedStyle(x).opacity;return v};const f=()=>{const n=document.querySelector('#pov.on #pop:not(.kold):not(.shold)'),o=document.querySelector('#pov .kold');if(n){const ks=kidsList(n).slice(0,3).map(k=>[op(k),new DOMMatrix(getComputedStyle(k).transform).m42,new DOMMatrix(getComputedStyle(k).transform).m41]);out.push([ks,o?Math.max(...[...o.children].map(op)):0])}if(performance.now()-t0<600)requestAnimationFrame(f);else res(out)};requestAnimationFrame(f)})"""
    pg.evaluate("setTimeout(()=>document.getElementById('prf').click(),5)");fz=pg.evaluate(KS);pg.wait_for_timeout(300)
    stag=any(len(k)>=2 and k[0][0]>0.5 and k[1][0]<0.5 for k,o in fz)
    chk('[ventanas] Al abrir, las filas suben escalonadas (sin moverse de lado)',stag and any(any(x[1]>2 for x in k) for k,o in fz) and all(abs(x[2])<1 for k,o in fz for x in k) and all(x[0]>0.99 for x in fz[-1][0]),fz[:3])
    pg.evaluate("setTimeout(()=>[...document.querySelectorAll('#pop button, #pop .sch')].find(b=>/Ajustes/.test(b.textContent)).click(),5)");fz=pg.evaluate(KS);pg.wait_for_timeout(300)
    chk('[ventanas] Al cambiar de pantalla, el contenido anterior se va antes de que suban las filas nuevas',fz and not [x for x in fz if x[1]>0.05 and any(k[0]>0.05 for k in x[0])] and all(k[0]>0.99 for k in fz[-1][0]),[x for x in fz if x[1]>0.05 and any(k[0]>0.05 for k in x[0])][:2] or fz[:2])
    pg.evaluate("closeAll()");pg.wait_for_timeout(600);pg.evaluate("window.__pg=false;openCfg(false,'perfil')");pg.wait_for_timeout(900)
    pg.evaluate("setTimeout(()=>[...document.querySelectorAll('#pop button, #pop .sch')].find(b=>/Ajustes/.test(b.textContent)).click(),5)")
    gp=pg.evaluate("""()=>new Promise(res=>{let n=0,t0=performance.now();const f=()=>{const o=document.querySelector('#pov>.kold');if(o){const c=getComputedStyle(o,'::before'),q=getComputedStyle(o);if(c.content!=='none'&&c.display!=='none')n++;if(parseFloat(q.borderTopWidth)>0&&q.borderTopStyle!=='none')n++}if(performance.now()-t0<300)requestAnimationFrame(f);else res(n)};requestAnimationFrame(f)})""");pg.wait_for_timeout(400)
    chk('[ventanas] Al cambiar de pantalla solo se ve una barrita arriba y ningún borde de la pantalla anterior',gp==0,gp)
    chk('[ventanas] Al terminar el cambio de pantalla no quedan restos',pg.evaluate("document.querySelectorAll('#pov #pop').length===1&&!document.querySelector('.kold')"))
    pg.evaluate("closeAll()");pg.wait_for_timeout(600)
    pg.evaluate("document.querySelector('#bn button[data-n=mov]').click()");pg.wait_for_timeout(400)
    m0=pg.evaluate("months().slice(-3)[0]")
    pg.evaluate(f"st.mes='{m0}';$('#fm').set('{m0}');refresh()");pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('#bn button[data-n=res]').click()");pg.wait_for_timeout(600)
    r=pg.evaluate("({chips:[...document.querySelectorAll('#fchips .ch')].map(c=>c.textContent),txt:document.getElementById('p-res').textContent,mes:st.mes})")
    chk('[hoy] Hoy muestra el día de hoy aunque haya un mes elegido en otra pantalla',r['mes']==m0 and ('Te quedan para hoy' in r['txt'] or 'Hoy te pasaste por' in r['txt']) and not r['chips'],[r['mes'],r['chips'],r['txt'][:60]])
    pg.evaluate("document.getElementById('ftog').click()");pg.wait_for_timeout(500)
    chk('[hoy] En Hoy, el panel de filtros no muestra Año ni Mes',pg.evaluate("['#fy','#fm'].every(s=>getComputedStyle(document.querySelector(s)).display==='none')&&['#fb','#fc'].every(s=>getComputedStyle(document.querySelector(s)).display!=='none')"))
    pg.evaluate("fopen(false)");pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('#bn button[data-n=mov]').click()");pg.wait_for_timeout(500)
    chk('[hoy] En Movimientos el mes elegido se mantiene y se ve su filtro',pg.evaluate("st.mes")==m0 and pg.evaluate("[...document.querySelectorAll('#fchips .ch')].length>0"))
    pg.evaluate("clearAll()");pg.wait_for_timeout(300)
    # 20) Cuentas para decidir
    pg.evaluate("closeAll()");pg.wait_for_timeout(500)
    pg.evaluate("document.querySelector('#bn button[data-n=pro]').click()");pg.wait_for_timeout(800)
    hs=pg.evaluate("[...document.querySelectorAll('#ct-box .sec h2')].map(x=>x.textContent)")
    chk('[cuentas] Muestra qué cambió, por dónde pasa tu dinero, gasto por cuenta y cuentas sin uso',all(x in hs for x in ['Por dónde pasa tu dinero','Total de este mes','Gasto por cuenta este mes']) and hs.index('Total de este mes')<hs.index('Gasto por cuenta este mes'),hs)
    r=pg.evaluate("""(()=>{const m=curM(),n=nodeu(D.G).filter(r=>r[0].startsWith(m)).reduce((a,r)=>a+r[4],0),P=D.P.filter(r=>r[0].startsWith(m)).reduce((a,r)=>a+r[3],0);const t=document.querySelector('#ct-box').innerText;return [t.includes(f2(n)),!P||t.includes(f2(P)+' entre tus cuentas')]})()""")
    chk('[cuentas] Los totales de gasto y traspasos coinciden con los datos',r==[True,True],r)
    r=pg.evaluate("""(()=>{const s=[...document.querySelectorAll('#ct-box .sec')].find(x=>x.querySelector('h2').textContent==='Cuentas que casi no usas');if(!s)return 'sin sección';const lim=new Date(Date.parse(D.actualizado+'T00:00:00Z')-90*864e5).toISOString().slice(0,10);const bad=[...s.querySelectorAll('.cc-n>span')].map(e=>e.textContent).filter(t=>{const dg=(t.match(/(\\d{4})$/)||[])[1];if(!dg)return true;return nodeu(D.G).some(r=>(r[7]||'').replace(/\\s+/g,'').match(new RegExp(dg+'\\\\D*$'))&&r[0]>=lim)});return bad})()""")
    chk('[cuentas] "Cuentas que casi no usas" solo lista cuentas identificadas y sin gastos en 90 días',r==[] or r=='sin sección',r)
    if pg.evaluate("!!document.querySelector('#ct-box .hb1k')"):
        pg.evaluate("document.querySelector('#ct-box .hb1k').click()");pg.wait_for_timeout(800)
        chk('[cuentas] "Ver movimientos" abre los movimientos de esa cuenta',pg.evaluate("!!document.querySelector('#pov.on #pop')"))
        pg.evaluate("closeAll()");pg.wait_for_timeout(500)
    # 21) Análisis con un mes elegido: cambiar de vista o pasar por Hoy no lo lleva a todo el año
    pg.evaluate("closeAll()");pg.wait_for_timeout(400)
    pg.evaluate("document.querySelector('#bn button[data-n=mes]').click()");pg.wait_for_timeout(700)
    pg.evaluate("[...document.querySelectorAll('#mbars .mb')].slice(-2)[0].click()");pg.wait_for_timeout(600)
    mm=pg.evaluate("st.mes");ttl=lambda: pg.evaluate("document.getElementById('t-dia').textContent")
    res=[]
    for i in (1,0):
        pg.evaluate(f"(document.querySelectorAll('#wz button')[{i}]||{{click(){{}}}}).click()");pg.wait_for_timeout(500);res.append(ttl())
    chk('[análisis] Con un mes elegido, cambiar entre Calendario y Línea mantiene el mes',all('semana a semana' not in t and t for t in res) and pg.evaluate("st.mes")==mm,res)
    pg.evaluate("document.querySelector('#bn button[data-n=res]').click()");pg.wait_for_timeout(500)
    pg.evaluate("document.querySelector('#bn button[data-n=mes]').click()");pg.wait_for_timeout(700)
    chk('[análisis] Al volver desde Hoy, Análisis sigue mostrando el mes elegido','semana a semana' not in ttl() and pg.evaluate("st.mes")==mm and pg.evaluate("!!document.querySelector('#wz button')"),ttl())
    pg.evaluate("clearAll()");pg.wait_for_timeout(300)
    # 22) El respaldo en OneDrive se hace en silencio: el aviso muestra solo lo nuevo
    r=pg.evaluate("""async()=>{const st0=[];const ps=PILL.step,pd=PILL.done;PILL.step=(t,p)=>{st0.push('step:'+t);return ps.call(PILL,t,p)};PILL.done=t=>{st0.push('done:'+t);return pd.call(PILL,t)};
      SYNC.signedIn=()=>true;SYNC.clientId=()=>'x';window.fillNames=null;window.__cloudOff=false;SYNC.cloudGet=async()=>({data:null});SYNC.cloudPut=async()=>({ok:true});SYNC.fetchModified=async()=>[];
      const row=D.G[D.G.length-1];SYNC.fetchMails=async()=>[];const n0=D.G.length;
      const bt=document.getElementById('upd');delete bt.dataset.busy;window.__chain=Date.now();await updateNow(true);cloudPush(true);await new Promise(r=>setTimeout(r,700));PILL.step=ps;PILL.done=pd;return st0}""")
    chk('[respaldo] El aviso de actualización no menciona el respaldo en OneDrive',r and not [x for x in r if 'OneDrive' in x or 'respaldo' in x.lower()],r)
    # 23) Cuentas: la misma cuenta nombrada por la cuenta o por la tarjeta se une; solo cuentas con gastos
    r=pg.evaluate("""(()=>{const a=acctId(acctKey('BCP','Cuenta de ahorro Soles 191-12345678-0-6090')),b=acctId(acctKey('BCP','Clasica **** 6090')),c=acctId(acctKey('BCP','Cuenta de ahorro Soles 191-1035')),d=acctId(acctKey('Agora','')),e=acctId(acctKey('Agora','Cuenta AhorraMás'));return [a===b,a!==c,d!==e]})()""")
    chk('[cuentas] Misma cuenta con nombre de cuenta o de tarjeta (mismo banco y últimos 4 dígitos) se une; las distintas no',r==[True,True,True],r)
    pg.evaluate("closeAll()");pg.wait_for_timeout(400);pg.evaluate("document.querySelector('#bn button[data-n=pro]').click()");pg.wait_for_timeout(700)
    r=pg.evaluate("""(()=>{const cs=[...document.querySelectorAll('#ct-box .ccg .ccd')];const ids=cs.map(c=>c.querySelector('.bk').textContent+'|'+((c.querySelector('.dg')||{}).textContent||c.querySelector('.ty').textContent));return [cs.every(c=>!/sin gastos/.test(c.textContent)),new Set(ids).size===ids.length]})()""")
    chk('[cuentas] "Gasto por cuenta" muestra solo cuentas con gastos y sin repetidas',r==[True,True],r)
    pg.evaluate("closeAll()");pg.wait_for_timeout(300);pg.evaluate("document.querySelector('#bn button[data-n=pro]').click()");pg.wait_for_timeout(700)
    r=pg.evaluate("""(()=>{const cs=[...document.querySelectorAll('#ct-box .ccg .ccd')],bk=cs.map(c=>c.querySelector('.bk').textContent),m=curM(),G=nodeu(D.G).filter(r=>r[0].startsWith(m)),tot={};G.forEach(r=>tot[r[2]]=(tot[r[2]]||0)+r[4]);return [new Set(bk).size===bk.length,cs.every(c=>c.querySelector('.am').firstChild.textContent===f2(tot[c.querySelector('.bk').textContent]||0))]})()""")
    chk('[cuentas] Una tarjeta por banco con la suma de sus cuentas',r==[True,True],r)
    chk('[cuentas] Las tarjetas no muestran la diferencia frente al mes anterior',pg.evaluate("![...document.querySelectorAll('#ct-box .ccg .ccd')].some(c=>/ vs /.test(c.textContent))"))
    # 24) Cuentas: selector de mes y títulos con el mes
    pg.evaluate("clearAll()");pg.wait_for_timeout(300);pg.evaluate("closeAll()");pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('#bn button[data-n=pro]').click()");pg.wait_for_timeout(700)
    r=pg.evaluate("[document.querySelector('#ct-box .ctm h2').textContent,document.querySelector('#ct-box .ctm .note').textContent,document.querySelector('#ct-box .sec h2').textContent]")
    chk('[cuentas] Arriba se ve el mes y que es el mes en curso',r[0]==pg.evaluate("mlabel(curM())") and 'en curso' in r[1] and 'este mes' in r[2],r)
    pg.evaluate("document.querySelector('#ct-box .ctm .cn').click()");pg.wait_for_timeout(500)
    r=pg.evaluate("[st.mes,document.querySelector('#ct-box .ctm h2').textContent,mlabel(st.mes),[...document.querySelectorAll('#ct-box .sec h2')].map(x=>x.textContent),[...document.querySelectorAll('#fchips .ch')].map(c=>c.textContent)]")
    mn=pg.evaluate("MF[+st.mes.slice(5)-1]")
    chk('[cuentas] La flecha cambia de mes, el filtro de Mes se actualiza y cada título dice el mes',r[0] and r[1]==r[2] and all(('en '+mn) in t or t=='Cuentas que casi no usas' or t=='Total de '+mn for t in r[3]) and any(r[2] in c for c in r[4]),r)
    pg.evaluate("clearAll()");pg.wait_for_timeout(300)
    # 25) La nota del movimiento se ve solo en el detalle, no en las listas
    pg.evaluate("closeAll()");pg.wait_for_timeout(300)
    r=pg.evaluate("""(()=>{const row=D.G.find(r=>r[10]&&r[10].length>2);if(!row)return 'sin nota';const el=card(row,'g');const inList=el.textContent.includes(row[10]);popup(row,'g');const inDet=document.querySelector('#pov.on #pop').textContent.includes(row[10]);closeAll();return [inList,inDet]})()""")
    chk('[movimientos] La nota no aparece en la lista y sí en el detalle',r==[False,True] or r=='sin nota',r)
    # 26) Ventana de un banco: enlaces Gastos · Cuentas propias
    pg.evaluate("clearAll()");pg.wait_for_timeout(300);pg.evaluate("closeAll()");pg.wait_for_timeout(400)
    pg.evaluate("document.querySelector('#bn button[data-n=pro]').click()");pg.wait_for_timeout(700)
    pg.evaluate("""(()=>{const m=curM(),bk=[...document.querySelectorAll('#ct-box .ccg .ccd')].find(c=>D.P.some(r=>r[0].startsWith(m)&&r[2]===c.querySelector('.bk').textContent));(bk||document.querySelector('#ct-box .ccg .ccd')).click()})()""");pg.wait_for_timeout(900)
    r=pg.evaluate("""(()=>{const b=[...document.querySelectorAll('#pop .sb .chip')];if(!b.length)return 'sin enlaces';const w=innerWidth,vis=()=>[...document.querySelectorAll('#pop .mv')].filter(x=>x.offsetParent);const a=[b.map(x=>x.textContent).join('|'),!document.querySelector('#pop .sb .lb'),vis().every(x=>x.getBoundingClientRect().right<=w+1)];b[1].click();a.push(b[1].classList.contains('on')&&vis().length>0&&!/no cuentan/.test(document.querySelector('#pop p.note').textContent));return a})()""")
    chk('[cuentas] La ventana del banco tiene los enlaces Gastos y Cuentas propias, sin "Ver:", y alterna la lista',r==['Gastos|Cuentas propias',True,True,True],r)
    pg.evaluate("closeAll()");pg.wait_for_timeout(400)
    # 27) Hoy con filtro de banco o categoría: toda la pantalla respeta el filtro
    pg.evaluate("clearAll()");pg.wait_for_timeout(300);pg.evaluate("closeAll()");pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('#bn button[data-n=res]').click()");pg.wait_for_timeout(500)
    sinf=pg.evaluate("document.getElementById('p-res').innerText")
    cat=pg.evaluate("(()=>{const td=limaDay(new Date().toISOString()),c={};D.G.forEach(r=>{c[r[3]]=c[r[3]]||{n:0,h:0};c[r[3]].n++;if(r[0]===td)c[r[3]].h++});return Object.keys(c).find(k=>c[k].h===0&&k!=='Pago de deudas')})()")
    pg.evaluate(f"st.cat={cat!r};$('#fc').set({cat!r});refresh()");pg.wait_for_timeout(400)
    r=pg.evaluate("""(()=>{const p=document.getElementById('p-res'),t=p.innerText,ds=(()=>{const t=limaDay(new Date().toISOString()),d=[];for(let k=6;k>=0;k--)d.push(new Date(new Date(t+'T00:00:00Z').getTime()-k*864e5).toISOString().slice(0,10));return d})(),R=D.G.filter(r=>ds.includes(r[0])&&r[3]===st.cat),c=document.querySelector('#hoy .mhoy');return [!/Te quedan para hoy|Hoy te pasaste/.test(t),!!c&&c.innerText.includes('Últimos 7 días')&&c.innerText.includes(f2(R.reduce((a,r)=>a+r[4],0))),/Aún no gastaste hoy/.test(t),!document.querySelector('#hoy .mv')]})()""")
    chk('[hoy] Con un filtro sin gastos hoy: sin presupuesto, tarjeta con el total de los últimos 7 días y "Aún no gastaste hoy"',r==[True,True,True,True],r)
    pg.evaluate("document.getElementById('ftog').click()");pg.wait_for_timeout(400)
    r=pg.evaluate("""(()=>{const out=[];for(const k of ['day','7']){document.querySelector('#qh button[data-h="'+k+'"]').click();const ds=k==='day'?(()=>{const t=limaDay(new Date().toISOString()),d=[];for(let k=6;k>=0;k--)d.push(new Date(new Date(t+'T00:00:00Z').getTime()-k*864e5).toISOString().slice(0,10));return d})().slice(-1):(()=>{const t=limaDay(new Date().toISOString()),d=[];for(let k=6;k>=0;k--)d.push(new Date(new Date(t+'T00:00:00Z').getTime()-k*864e5).toISOString().slice(0,10));return d})(),R=D.G.filter(r=>ds.includes(r[0])&&r[3]===st.cat),c=document.querySelector('#hoy .mhoy').innerText,n=R.length;out.push(c.includes(k==='day'?'Hoy':'Últimos 7 días')&&c.includes(f2(R.reduce((a,r)=>a+r[4],0)))&&document.getElementById('fok2').textContent==='Ver '+n+(n===1?' resultado':' resultados'))}return out})()""")
    pg.evaluate("fopen(false)");pg.wait_for_timeout(300)
    chk('[hoy] La tarjeta y el contador coinciden en "El día" y en "Últimos 7 días"',r==[True,True],r)
    pg.evaluate("clearAll()");pg.wait_for_timeout(300)
    chk('[hoy] Al quitar el filtro, Hoy vuelve a verse igual que antes',pg.evaluate("document.getElementById('p-res').innerText")==sinf)
    # 28) Los títulos de sección dentro de ventanas usan un mismo estilo (Ajustes y Categorías)
    pg.evaluate("closeAll()");pg.wait_for_timeout(300);pg.evaluate("window.__pg=false;openCfg(false,'ajustes')");pg.wait_for_timeout(800)
    sa=pg.evaluate("(()=>{const e=document.querySelector('#pop .ajs-sec'),c=getComputedStyle(e);return [c.fontSize,c.fontWeight,c.letterSpacing,c.color,e.textContent===e.textContent.toUpperCase()||c.textTransform==='uppercase']})()")
    pg.evaluate("document.querySelector('#pop .ajs-row').click()");pg.wait_for_timeout(900)
    sc=pg.evaluate("[...document.querySelectorAll('#pop .cc-sec')].map(e=>{const c=getComputedStyle(e);return [c.fontSize,c.fontWeight,c.letterSpacing,c.color,c.textTransform==='uppercase']})")
    chk('[ventanas] Títulos de sección iguales en Ajustes y Categorías',bool(sc) and all(x==sa for x in sc),[sa,sc[:2]])
    pg.evaluate("closeAll()");pg.wait_for_timeout(400)
    # 29) Búsqueda en Hoy: se queda en Hoy y abarca los últimos 7 días; en Movimientos sigue igual
    pg.evaluate("clearAll()");pg.wait_for_timeout(300);pg.evaluate("closeAll()");pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('#bn button[data-n=res]').click()");pg.wait_for_timeout(500)
    w=pg.evaluate("(()=>{const ds=[];const t=limaDay(new Date().toISOString());for(let k=6;k>=0;k--)ds.push(new Date(new Date(t+'T00:00:00Z').getTime()-k*864e5).toISOString().slice(0,10));const r=D.G.find(x=>ds.includes(x[0])&&x[5]&&x[5].length>3);return r?r[5].split(' ')[0].toLowerCase():'yape'})()")
    pg.evaluate("document.getElementById('ftog').click()");pg.wait_for_timeout(500);pg.fill('#q',w);pg.wait_for_timeout(900)
    r=pg.evaluate("""(()=>{const ds=[];const t=limaDay(new Date().toISOString());for(let k=6;k>=0;k--)ds.push(new Date(new Date(t+'T00:00:00Z').getTime()-k*864e5).toISOString().slice(0,10));const q=document.getElementById('q').value.toLowerCase(),n=D.G.filter(x=>ds.includes(x[0])&&rowTx(x).includes(q)).length;return [document.querySelector('.pan.on').id,document.getElementById('fok2').textContent==='Ver '+n+(n===1?' resultado':' resultados'),getComputedStyle(document.getElementById('qs')).display,[...document.querySelectorAll('#fchips .ch')].some(c=>c.textContent.trim()==='“'+q+'” · últimos 7 días ✕'),getComputedStyle(document.getElementById('qh')).display!=='none']})()""")
    chk('[hoy] La búsqueda se queda en Hoy y cuenta los últimos 7 días; selector El día / Últimos 7 días en lugar de El día/El mes/Todo el año',r==['p-res',True,'none',True,True],r)
    pg.evaluate("document.querySelector('#qh button[data-h=day]').click()");pg.wait_for_timeout(300)
    r=pg.evaluate("""(()=>{const t=limaDay(new Date().toISOString()),q=document.getElementById('q').value.toLowerCase(),n=D.G.filter(x=>x[0]===t&&rowTx(x).includes(q)).length;return [document.getElementById('fok2').textContent==='Ver '+n+(n===1?' resultado':' resultados'),[...document.querySelectorAll('#fchips .ch')].some(c=>c.textContent.trim()==='“'+q+'” · el día ✕')]})()""")
    chk('[hoy] Con "El día" el contador y el chip cuentan solo lo de hoy',r==[True,True],r)
    pg.evaluate("fopen(false)");pg.wait_for_timeout(300);pg.evaluate("clearAll()");pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('#bn button[data-n=mov]').click()");pg.wait_for_timeout(500)
    pg.evaluate("document.getElementById('ftog').click()");pg.wait_for_timeout(500);pg.fill('#q',w);pg.wait_for_timeout(900)
    r=pg.evaluate("[getComputedStyle(document.getElementById('qs')).display!=='none',[...document.querySelectorAll('#fchips .ch')].some(c=>/ · (el día|el mes|todo el año)/.test(c.textContent))]")
    chk('[movimientos] La búsqueda en Movimientos sigue igual (con El día/El mes/Todo el año)',r==[True,True],r)
    pg.evaluate("fopen(false)");pg.wait_for_timeout(300);pg.evaluate("clearAll()");pg.wait_for_timeout(300)
    # 30) Hoy con filtro: sin aviso de límite; con búsqueda, sin promedio
    pg.evaluate("clearAll()");pg.wait_for_timeout(300);pg.evaluate("closeAll()");pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('#bn button[data-n=res]').click()");pg.wait_for_timeout(400)
    pg.evaluate("window.__mtBk=JSON.stringify(MT);MT.cats['Transferencias a terceros']=100;saveMT();refresh()");pg.wait_for_timeout(300)
    S="[(()=>{const a=document.getElementById('alr');return !!a&&a.style.display!=='none'&&a.textContent.length>0})(),!!document.querySelector('#hoy .avt7'),!!document.querySelector('#hoy .avln')]"
    r0=pg.evaluate(S)
    pg.evaluate("st.cat='Comida y ocio';$('#fc').set('Comida y ocio');refresh()");pg.wait_for_timeout(300);r1=pg.evaluate(S)
    pg.evaluate("clearAll()");pg.wait_for_timeout(200);pg.evaluate("document.getElementById('q').value='huevo';refresh()");pg.wait_for_timeout(300);r2=pg.evaluate(S)
    pg.evaluate("document.getElementById('q').value='';clearAll()");pg.wait_for_timeout(300);r3=pg.evaluate(S)
    pg.evaluate("MT=JSON.parse(window.__mtBk);saveMT();refresh()");pg.wait_for_timeout(300)
    chk('[hoy] Con filtro se oculta el aviso de límite; con búsqueda también el promedio; sin filtro vuelve todo',r0==[True,True,True] and r1==[False,True,True] and r2==[False,False,False] and r3==[True,True,True],[r0,r1,r2,r3])
    # 31) Hoy con filtro y "El día": solo la barra de hoy, sin promedio
    pg.evaluate("clearAll()");pg.wait_for_timeout(300);pg.evaluate("closeAll()");pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('#bn button[data-n=res]').click()");pg.wait_for_timeout(400)
    bk=pg.evaluate("(()=>{const t=limaDay(new Date().toISOString()),ds=[];for(let k=6;k>=1;k--)ds.push(new Date(new Date(t+'T00:00:00Z').getTime()-k*864e5).toISOString().slice(0,10));const r=D.G.find(x=>ds.includes(x[0]));return r?r[2]:''})()")
    if bk:
        pg.evaluate(f"st.banco={bk!r};$('#fb').set({bk!r});refresh()");pg.wait_for_timeout(300)
        pg.evaluate("document.getElementById('ftog').click()");pg.wait_for_timeout(300)
        pg.evaluate("document.querySelector('#qh button[data-h=day]').click()");pg.wait_for_timeout(300)
        r=pg.evaluate("(()=>{const bs=[...document.querySelectorAll('#hoy .h7 button')];return [bs.slice(0,6).every(b=>b.textContent.trim()==='—'),!document.querySelector('#hoy .avt7'),!document.querySelector('#hoy .avln')]})()")
        pg.evaluate("document.querySelector('#qh button[data-h=\"7\"]').click()");pg.wait_for_timeout(300)
        r2=pg.evaluate("[[...document.querySelectorAll('#hoy .h7 button')].slice(0,6).some(b=>b.textContent.trim()!=='—'),!!document.querySelector('#hoy .avt7')]")
        pg.evaluate("fopen(false)");pg.wait_for_timeout(300);pg.evaluate("clearAll()");pg.wait_for_timeout(300)
        chk('[hoy] Con filtro y "El día" solo se ve la barra de hoy y sin promedio; con "Últimos 7 días" vuelven',r==[True,True,True] and r2==[True,True],[r,r2])
    # 32) Ventana del banco: alternar Gastos / Cuentas propias cambia de altura suave
    pg.evaluate("clearAll()");pg.wait_for_timeout(300);pg.evaluate("closeAll()");pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('#bn button[data-n=pro]').click()");pg.wait_for_timeout(700)
    pg.evaluate("""(()=>{const m=curM(),bk=[...document.querySelectorAll('#ct-box .ccg .ccd')].find(c=>D.P.some(r=>r[0].startsWith(m)&&r[2]===c.querySelector('.bk').textContent));(bk||document.querySelector('#ct-box .ccg .ccd')).click()})()""");pg.wait_for_timeout(900)
    if pg.evaluate("document.querySelectorAll('#pop .sb .chip').length===2"):
        pg.evaluate("setTimeout(()=>document.querySelectorAll('#pop .sb .chip')[1].click(),5)")
        tops=pg.evaluate("""()=>new Promise(res=>{const o=[],t0=performance.now();const f=()=>{o.push(Math.round(document.querySelector('#pov.on #pop').getBoundingClientRect().top));if(performance.now()-t0<450)requestAnimationFrame(f);else res(o)};requestAnimationFrame(f)})""")
        mid=len(set(tops))
        chk('[cuentas] Al alternar Gastos y Cuentas propias, la ventana cambia de altura suave',tops[0]==tops[-1] or mid>=4,tops[:10])
    pg.evaluate("closeAll()");pg.wait_for_timeout(400)
    # 33) Envíos sin destino: confirmar vuelve a la lista (no cierra todo); el último vuelve a Estado de tus datos
    pg.evaluate("closeAll()");pg.wait_for_timeout(400);pg.evaluate("healthSheet()");pg.wait_for_timeout(800)
    pg.evaluate("(()=>{const seen=new Set(),R=D.P.filter(r=>{if(!r[5])return false;const k=key(r[0],r[1],r[2],r[3]);if(seen.has(k))return false;seen.add(k);return true}).slice(0,2);rowsSheet('Envíos sin destino',[],'nota',()=>healthSheet(),R)})()");pg.wait_for_timeout(900)
    res=[]
    for btn in ('pc1','pc3'):
        pg.evaluate("document.querySelector('#pov.on #pop .mvg>*').click()");pg.wait_for_timeout(900)
        pg.evaluate(f"document.querySelector('#pop .{btn}').click()");pg.wait_for_timeout(1500)
        res.append(pg.evaluate("[!!document.querySelector('#pov.on'),(document.querySelector('#pov.on #pop .ph')||{}).textContent||'',document.querySelectorAll('#pov.on #pop .mvg>*').length]"))
    chk('[envíos] Al confirmar uno vuelve a la lista sin ese envío',res[0][0] and 'Envíos sin destino' in res[0][1] and res[0][2]==1,res)
    chk('[envíos] Al confirmar el último vuelve a Estado de tus datos',res[1][0] and 'Estado de tus datos' in res[1][1],res)
    pg.evaluate("closeAll()");pg.wait_for_timeout(400)
    # 34) Envíos sin destino: mantener presionada una tarjeta activa la selección; luego cada toque marca
    pg.evaluate("closeAll()");pg.wait_for_timeout(400);pg.evaluate("healthSheet()");pg.wait_for_timeout(700)
    pg.evaluate("(()=>{const i=healthInfo();rowsSheet('Envíos sin destino',[],'nota',()=>healthSheet(),i.pc)})()");pg.wait_for_timeout(900)
    t0=pg.evaluate("parseInt(document.querySelector('#pop .pmore .note').textContent.replace(/\\D/g,''))")
    bb=pg.locator('#pop .mvg>.mv').nth(0).bounding_box();pg.mouse.move(bb['x']+bb['width']/2,bb['y']+bb['height']/2);pg.mouse.down();pg.wait_for_timeout(650);pg.mouse.up();pg.wait_for_timeout(400)
    for i in (1,2): pg.locator('#pop .mvg>.mv').nth(i).click();pg.wait_for_timeout(250)
    st=pg.evaluate("[document.querySelectorAll('#pop .mv.msk').length,document.querySelector('#pop .pcs .pc1').textContent,!document.querySelector('#pov.on #pop .pl')]")
    chk('[envíos] Mantener presionado y tocar marca varias tarjetas sin abrir el detalle',st[0]==3 and '(3)' in st[1] and st[2],st)
    pg.evaluate("document.querySelector('#pop .pcs .pc1').click()");pg.wait_for_timeout(900)
    t1=pg.evaluate("[!!document.querySelector('#pov.on'),parseInt(document.querySelector('#pov.on #pop .pmore .note').textContent.replace(/\\D/g,'')),document.querySelectorAll('#pop .mv.msk').length]")
    chk('[envíos] Confirmar varios los quita de la lista y la ventana sigue abierta',t1[0] and t1[1]<=t0-3 and t1[2]==0,[t0,t1])
    pg.evaluate("closeAll()");pg.wait_for_timeout(400)
    # 35) Perfil: Cerrar sesión abre una ventana con franja roja; la X vuelve a Perfil
    pg.evaluate("closeAll()");pg.wait_for_timeout(400)
    pg.evaluate("window.__sy=[SYNC.clientId,SYNC.signedIn];SYNC.clientId=()=>'x';SYNC.signedIn=()=>true")
    pg.evaluate("openCfg(false,'perfil')");pg.wait_for_timeout(1200)
    pg.evaluate("[...document.querySelectorAll('#pop .scd .sch')].find(x=>/Cerrar sesión/.test(x.textContent)).click()");pg.wait_for_timeout(900)
    o=pg.evaluate("(()=>{const p=document.querySelector('#pov.on #pop.pout');return p?[getComputedStyle(p).borderTopWidth,p.querySelectorAll('.pc1,.pc2,.pc3').length,/Cancelar/.test(p.innerText)]:null})()")
    chk('[perfil] Cerrar sesión abre ventana con franja roja y dos opciones',o and o[0]=='5px' and o[1]==2 and not o[2],o)
    pg.evaluate("document.querySelector('#pov.on #pop.pout .px').click()");pg.wait_for_timeout(900)
    chk('[perfil] Cerrar la ventana de Cerrar sesión vuelve a Perfil',pg.evaluate("(document.querySelector('#pov.on #pop .pt')||{}).textContent")=='Perfil')
    pg.evaluate("SYNC.clientId=__sy[0];SYNC.signedIn=__sy[1];closeAll()");pg.wait_for_timeout(400)
    # 36) Copia de seguridad: importar pide confirmar antes de reemplazar; Cancelar no toca los datos
    pg.evaluate("closeAll()");pg.wait_for_timeout(400);pg.evaluate("openCfg(false,'perfil')");pg.wait_for_timeout(900)
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop .scd .sch')].find(x=>/Copia de seguridad/.test(x.textContent)).click()");pg.wait_for_timeout(900)
    import tempfile,os
    tf=os.path.join(tempfile.gettempdir(),'copia-prueba.json');open(tf,'w').write('{"G":[],"P":[]}')
    n0=pg.evaluate("D.G.length")
    with pg.expect_file_chooser() as fc: pg.evaluate("[...document.querySelectorAll('#pov.on #pop button')].find(x=>x.textContent==='Importar copia').click()")
    fc.value.set_files(tf);pg.wait_for_timeout(800)
    cq=pg.evaluate("[/Reemplazar los datos/.test(document.querySelector('#pov.on #pop').innerText),!!document.querySelector('#pov.on #pop .pc1')]")
    chk('[copia] Importar pide confirmar antes de reemplazar',cq[0] and cq[1],cq)
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop:not(.shold) .pcf button')].pop().click()");pg.wait_for_timeout(700)
    chk('[copia] Cancelar vuelve a las opciones sin tocar los datos',pg.evaluate("/Exportar copia/.test(document.querySelector('#pov.on #pop').innerText)") and pg.evaluate("D.G.length")==n0)
    pg.evaluate("closeAll()");pg.wait_for_timeout(400)
    # 37) Estado de tus datos: los valores caben en una línea y el monto lleva céntimos
    pg.evaluate("closeAll()");pg.wait_for_timeout(400);pg.evaluate("healthSheet()");pg.wait_for_timeout(900)
    hv=pg.evaluate("[...document.querySelectorAll('#pov.on #pop .hlr .hv')].map(v=>[v.textContent,v.getClientRects().length===1&&v.getBoundingClientRect().height<parseFloat(getComputedStyle(v).fontSize)*1.9])")
    chk('[estado] Cada valor cabe en una sola línea',all(x[1] for x in hv),hv)
    chk('[estado] El monto de Envíos sin destino lleva céntimos',any(__import__('re').search(r'S/ [\d,]+\.\d\d$',x[0]) for x in hv),hv)
    pg.evaluate("closeAll()");pg.wait_for_timeout(400)
    # 38) Botones ✕ dentro de listas usan el mismo estilo de cierre (no el botón Volver)
    _src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','index.html'),encoding='utf-8').read()
    chk('[estilo] Ningún ✕ usa la clase del botón Volver',"'cc-hb','✕'" not in _src)
    # 39) Lectura de correos: Interbank pago con tarjeta, BBVA retiro sin tarjeta, recordatorios ignorados
    PM="([s,f,t])=>JSON.stringify(SYNC.parseMail({subject:s,from:f,text:t,received:'2026-10-23T21:09:26Z',id:'x'}))"
    import json as _j
    r1=_j.loads(pg.evaluate(PM,['Constancia de Pago','servicioalcliente@netinterbank.com.pe',"Constancia de Pago Código de operación 9109140279 Fecha y hora 23 Oct 2026 04:09 PM Medio de pago Débito Clásica 421355******1584 Comercio Culqi QR MM*CEVICHERIA EL Moneda y monto S/ 106.00"]))
    chk('[lectura] Interbank pago con tarjeta lee monto y comercio',r1.get('row',{}).get('monto')==106 and 'CEVICHERIA' in r1.get('row',{}).get('destino',''),r1)
    r2=_j.loads(pg.evaluate(PM,['BBVA - Constancia Retiro sin tarjeta','procesos@bbva.com.pe',"Retiro sin tarjeta Importe enviado S/ 200.00 Total comisiones S/ 0.00 Número de operación 0030663466 Fecha y hora de la operación 29 marzo, 2026 18:39 Cuenta de origen • 9856 Celular del beneficiario 950111159"]))
    r3=_j.loads(pg.evaluate(PM,['BBVA - Constancia Retiro sin tarjeta','procesos@bbva.com.pe',"Tu retiro sin tarjeta de S/ 40 está listo Cuenta de Origen: Cuenta Digital *9856 Titular de la Cuenta: RUBEN Fecha y hora de la operación: 31 de octubre de 2026 20:00 Numero de operación: 33059248"]))
    chk('[lectura] BBVA retiro sin tarjeta (dos formatos) va a Retiros de efectivo',r2.get('row',{}).get('monto')==200 and r3.get('row',{}).get('monto')==40 and r3['row'].get('categoria')=='Efectivo' and r3['row'].get('fecha')=='2026-10-31',[r2,r3])
    r4=_j.loads(pg.evaluate(PM,['BBVA - Recordatorio Programado de Operación frecuente','procesos@bbva.com.pe',"Tienes una alerta"]));r5=_j.loads(pg.evaluate(PM,['Rubén Guillermo, aquí están tus movimientos con AhorraMás soles','no-reply@operaciones.agora.pe',"Te enviamos los movimientos"]))
    chk('[lectura] Recordatorios y envíos de movimientos no cuentan como avisos sin reconocer',r4.get('skip')==1 and r5.get('skip')==1,[r4,r5])
    # BBVA transferencia interbancaria a otro banco: el correo real a veces llega sin espacio entre cada etiqueta y su valor
    # (p. ej. "Banco de destinoBANCO DE CRÉDITO DEL PERÚ"), y antes eso hacía que quedara como "Entidad financiera" en vez del banco real
    r6=_j.loads(pg.evaluate(PM,['BBVA - Constancia Transf. Interbancaria','procesos@bbva.com.pe',
      "Hola, Ruben Has realizado con éxito la operación: Transferencia interbancaria Importe transferidoS/ 69.00 Comisión S/ 0.00 ITF S/ 0.00 Importe cargado S/ 69.00 Importe abonado S/ 69.00 "
      "DETALLES DE LA OPERACIÓN Titular de la cuentaRuben Guillermo Ramos Bernardo Tipo de operaciónTransferencia interbancaria Número de operación00000080000000000 "
      "Fecha y hora de la operación10 diciembre, 2026 18:09 Cuenta de origenAhorros Cuenta de destino• 8454 Banco de destinoBANCO DE CRÉDITO DEL PERÚ "
      "Nombre del beneficiarioJose Antonio Rimari Perez Esta cuenta NO ES PROPIA, la operación no será exonerada del ITF."]))
    chk('[lectura] BBVA transferencia interbancaria identifica el banco de destino (BCP) aunque el correo no traiga espacios entre etiquetas',r6.get('row',{}).get('medio')=='BCP' and r6['row'].get('destino')=='Jose Antonio Rimari Perez' and r6['row'].get('monto')==69,r6)
    # BBVA transferencia interbancaria a una cuenta PROPIA en otro banco: el correo mismo dice "Esta cuenta es propia",
    # eso debe mandar sobre comparar nombres (que puede fallar si el nombre del perfil no coincide exacto) para que no quede
    # como gasto a un "tercero" que en realidad eres tú mismo
    r7=_j.loads(pg.evaluate(PM,['BBVA - Constancia Transf. Interbancaria','procesos@bbva.com.pe',
      "Hola, Ruben Has realizado con éxito la operación: Transferencia interbancaria Importe transferidoS/ 900.00 Comisión S/ 0.00 ITF S/ 0.00 Importe cargado S/ 900.00 Importe abonado S/ 900.00 "
      "DETALLES DE LA OPERACIÓN Titular de la cuentaRuben Guillermo Ramos Bernardo Tipo de operaciónTransferencia interbancaria Número de operación00000086000000000 "
      "Fecha y hora de la operación12 diciembre, 2026 10:05 Cuenta de origenAhorros Cuenta de destino• 1003 Banco de destinoBANCO INTERAMERICANO DE FINANZ "
      "Nombre del beneficiarioRuben Guillermo Ramos Bernardo Esta cuenta es propia, la operación será exonerada del ITF."]))
    chk('[lectura] BBVA transferencia interbancaria a cuenta propia en otro banco no queda como gasto a un tercero',r7.get('row',{}).get('tipo')=='propia' and r7['row'].get('destino')=='BanBif' and r7['row'].get('monto')==900,r7)
    # Dos traspasos reales distintos en el mismo minuto, mismo banco y mismo monto, pero con distinto número de operación
    # (p. ej. dos envíos iguales seguidos): antes se perdía el segundo porque la clave día/hora/banco/monto los igualaba;
    # ahora el número de operación los distingue, y volver a leer el mismo correo no debe crear una tercera fila
    T_BCP=("Hola Ruben Guillermo, Realizaste una transferencia de S/ 500.00 desde tu Clasica. A continuación, te enviamos los datos de tu operación. "
      "Montos Monto enviado S/ 500.00 Comisión S/ 0.00 Total cobrado S/ 500.00 Datos de la operación Operación realizada Transferencia a otros bancos "
      "Fecha y hora 12 de Diciembre de 2026 - 10:03 AM Enviado a Ru*** Gu*** Ra*** B. **** 4190 Banco destino Scotiabank Peru S.a.a Moneda Soles "
      "Tipo de envío Inmediato Desde Clasica **** 6090 Mensaje Canal Banca Móvil BCP Número de operación {}")
    r8=pg.evaluate("""([t1,t2])=>{
      window.__bkDosMov=JSON.stringify(D.P);const p0=D.P.length;
      mergeMails([{id:'dm1',subject:'Constancia de Transferencia a Otros Bancos - Servicio de Notificaciones BCP',from:'notificaciones@notificacionesbcp.com.pe',received:'2026-12-12T15:03:13Z',text:t1}]);
      mergeMails([{id:'dm2',subject:'Constancia de Transferencia a Otros Bancos - Servicio de Notificaciones BCP',from:'notificaciones@notificacionesbcp.com.pe',received:'2026-12-12T15:03:37Z',text:t2}]);
      const added=D.P.length-p0;
      mergeMails([{id:'dm1',subject:'Constancia de Transferencia a Otros Bancos - Servicio de Notificaciones BCP',from:'notificaciones@notificacionesbcp.com.pe',received:'2026-12-12T15:03:13Z',text:t1}]);
      const addedAgain=D.P.length-p0-added;
      D.P=JSON.parse(window.__bkDosMov);
      return [added,addedAgain];
    }""",[T_BCP.format('01398518'),T_BCP.format('01401788')])
    chk('[lectura] Dos traspasos iguales en el mismo minuto (distinto número de operación) se registran los dos, y releer uno no crea un tercero',r8==[2,0],r8)
    # 40) Perfil → Ajustes: la barrita no aparece durante el cambio de ventana
    pg.evaluate("closeAll()");pg.wait_for_timeout(400);pg.evaluate("openCfg(false,'perfil')");pg.wait_for_timeout(1000)
    pg.evaluate("setTimeout(()=>[...document.querySelectorAll('#pov.on #pop .scd .sch')].find(x=>/Ajustes/.test(x.textContent)).click(),5)")
    gv=pg.evaluate("""()=>new Promise(res=>{const o=new Set(),t0=performance.now();const f=()=>{document.querySelectorAll('#pov > #pop').forEach(e=>{const c=getComputedStyle(e,'::before');if(c.display!=='none'&&c.content!=='none')o.add(e.className)});if(performance.now()-t0<600)requestAnimationFrame(f);else res([...o])};requestAnimationFrame(f)})""")
    chk('[hoja] Perfil → Ajustes sin barrita que aparece y desaparece',not gv,gv)
    pg.evaluate("closeAll()");pg.wait_for_timeout(400)
    # 41) Categorías: al volver de una categoría, la lista queda donde estabas; al entrar de nuevo, arriba
    pg.evaluate("closeAll()");pg.wait_for_timeout(400);pg.evaluate("openCfg(false,'ajustes')");pg.wait_for_timeout(900)
    _op="[...document.querySelectorAll('#pov.on #pop *')].filter(x=>x.onclick&&/^Categorías/.test(x.textContent.trim()))[0].click()"
    pg.evaluate(_op);pg.wait_for_timeout(1000);pg.evaluate("document.querySelector('#pov.on #pop').scrollTop=600");pg.wait_for_timeout(300)
    y0=pg.evaluate("document.querySelector('#pov.on #pop').scrollTop")
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop .cc-r')].find(r=>/Transporte/.test(r.textContent)).click()");pg.wait_for_timeout(1000)
    pg.evaluate("document.querySelector('#pov.on #pop .ph .cc-hb').click()");pg.wait_for_timeout(1000)
    y1=pg.evaluate("document.querySelector('#pov.on #pop').scrollTop")
    pg.evaluate("document.querySelector('#pov.on #pop .ph .cc-hb').click()");pg.wait_for_timeout(1000);pg.evaluate(_op);pg.wait_for_timeout(1000)
    y2=pg.evaluate("document.querySelector('#pov.on #pop').scrollTop")
    chk('[categorías] Volver deja la lista donde estabas',y0>100 and abs(y1-y0)<4,[y0,y1])
    chk('[categorías] Entrar de nuevo empieza arriba',y2==0,y2)
    pg.evaluate("closeAll()");pg.wait_for_timeout(400)
    # 42) Confirmaciones: salir sin guardar, eliminar categoría, quitar regla
    _OPC="[...document.querySelectorAll('#pov.on #pop *')].filter(x=>x.onclick&&/^Categorías/.test(x.textContent.trim()))[0].click()"
    _T="(document.querySelector('#pov.on #pop .pt')||{}).textContent"
    pg.evaluate("closeAll()");pg.wait_for_timeout(400);pg.evaluate("openCfg(false,'ajustes')");pg.wait_for_timeout(900);pg.evaluate(_OPC);pg.wait_for_timeout(1000)
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop button')].find(x=>/Nueva categoría/.test(x.textContent)).click()");pg.wait_for_timeout(900)
    pg.fill('#pov.on #pop input.cc-i >> nth=0','Prueba confirm');pg.wait_for_timeout(200)
    pg.evaluate("document.querySelector('#pov.on #pop .ph .cc-hb').click()");pg.wait_for_timeout(900)
    t1=pg.evaluate(_T);pg.evaluate("document.querySelector('#pov.on #pop .pc1').click()");pg.wait_for_timeout(900);t2=pg.evaluate(_T)
    chk('[confirmar] Salir con cambios pregunta y "Seguir editando" conserva lo escrito',t1=='Cambios sin guardar' and t2=='Nueva categoría' and pg.evaluate("document.querySelector('#pov.on #pop input.cc-i').value")=='Prueba confirm',[t1,t2])
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop .cc-b')][0].click()");pg.wait_for_timeout(1000)
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop .cc-r')].find(r=>/Prueba confirm/.test(r.textContent)&&r.tagName==='BUTTON').click()");pg.wait_for_timeout(900)
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop p.note button')].find(b=>b.textContent==='Editar categoría').click()");pg.wait_for_timeout(900)
    pg.evaluate("document.querySelector('#pov.on #pop .cc-del').click()");pg.wait_for_timeout(900)
    t3=pg.evaluate(_T);pg.evaluate("[...document.querySelectorAll('#pov.on #pop:not(.shold) .pcf button')].pop().click()");pg.wait_for_timeout(900);t4=pg.evaluate(_T)
    chk('[confirmar] Eliminar categoría pregunta y Cancelar no borra',t3=='Eliminar «Prueba confirm»' and t4=='Editar categoría',[t3,t4])
    pg.evaluate("document.querySelector('#pov.on #pop .cc-del').click()");pg.wait_for_timeout(900);pg.evaluate("document.querySelector('#pov.on #pop .pc1').click()");pg.wait_for_timeout(1200)
    chk('[confirmar] "Sí, eliminar" borra y vuelve a Categorías',pg.evaluate(_T)=='Categorías' and not pg.evaluate("/Prueba confirm/.test(document.querySelector('#pov.on #pop').innerText)"))
    pg.evaluate("closeAll()");pg.wait_for_timeout(400)
    # 43) Avisos sin reconocer: ocultar (uno, iguales y varios), no vuelven y se consultan en Ajustes
    pg.evaluate("closeAll()");pg.wait_for_timeout(400)
    pg.evaluate("D.hid={ids:[],pats:[]};D.unrec=[{id:'t1',banco:'BBVA',asunto:'BBVA - Recordatorio Programado',recibido:'2026-10-30T11:19:00Z'},{id:'t2',banco:'BBVA',asunto:'BBVA - Recordatorio Programado',recibido:'2026-09-30T11:19:00Z'},{id:'t3',banco:'Agora',asunto:'Tus movimientos con AhorraMás',recibido:'2026-10-22T12:05:00Z'}]")
    pg.evaluate("healthSheet()");pg.wait_for_timeout(600);pg.evaluate("unrecSheet()");pg.wait_for_timeout(900)
    pg.evaluate("window.__m0=window.mailSheet;window.mailSheet=(r,k,xo)=>{window.__xo=xo}")
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop .cc-r')].find(r=>/Recordatorio/.test(r.textContent)).click()");pg.wait_for_timeout(300)
    pg.evaluate("window.__xo.find(q=>/Ocultar aviso/.test(q.label)).fn()");pg.wait_for_timeout(900)
    chk('[ocultar] El correo ofrece ocultarlo y confirma con dos opciones',pg.evaluate("document.querySelector('#pov.on #pop.pask .pt').textContent")=='Ocultar aviso' and pg.evaluate("document.querySelectorAll('#pov.on #pop.pask .pc2,#pov.on #pop.pask .pc3').length")==2)
    pg.evaluate("document.querySelector('#pov.on #pop.pask .pc1').click()");pg.wait_for_timeout(1200)
    chk('[ocultar] "Este y los próximos iguales" oculta los dos recordatorios',pg.evaluate("D.unrec.map(u=>u.id).join()")=='t3' and pg.evaluate("document.querySelectorAll('#pov.on #pop .cc-r').length")==1)
    pg.evaluate("D.unrec.push({id:'t4',banco:'BBVA',asunto:'BBVA - Recordatorio Programado',recibido:'2026-11-30T11:19:00Z'});mergeMails([])")
    chk('[ocultar] Los próximos iguales no vuelven a la lista',pg.evaluate("D.unrec.map(u=>u.id).join()")=='t3')
    bb=pg.locator('#pov.on #pop .cc-r').nth(0).bounding_box();pg.mouse.move(bb['x']+30,bb['y']+20);pg.mouse.down();pg.wait_for_timeout(650);pg.mouse.up();pg.wait_for_timeout(400)
    pg.evaluate("document.querySelector('#pov.on #pop .pcs .pc1').click()");pg.wait_for_timeout(900);pg.evaluate("document.querySelector('#pov.on #pop.pask .pc1').click()");pg.wait_for_timeout(1200)
    chk('[ocultar] Mantener presionado y "Ocultar (N)" oculta en lote',pg.evaluate("D.unrec.length")==0 and pg.evaluate("D.hid.ids.length")==4,pg.evaluate("D.hid.ids.map(x=>x.id)"))
    pg.evaluate("closeAll()");pg.wait_for_timeout(400);pg.evaluate("openCfg(false,'ajustes')");pg.wait_for_timeout(900)
    rh=pg.evaluate("([...document.querySelectorAll('#pov.on #pop .ajs-row')].find(r=>/Avisos descartados/.test(r.textContent))||{}).innerText||''")
    chk('[ocultar] Ajustes muestra Avisos descartados con su conteo','4 ocultos' in rh and '1 tipo' in rh,rh)
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop .ajs-row')].find(r=>/Avisos descartados/.test(r.textContent)).click()");pg.wait_for_timeout(1000)
    pg.evaluate("document.querySelectorAll('#pov.on #pop button.cc-r')[0].click()");pg.wait_for_timeout(300);pg.evaluate("window.__xo.fn()");pg.wait_for_timeout(900)
    chk('[ocultar] "Volver a mostrar" lo devuelve a Avisos sin reconocer',pg.evaluate("D.unrec.length")==1 and pg.evaluate("D.hid.ids.length")==3)
    pg.evaluate("window.mailSheet=window.__m0;D.unrec=[];D.hid={ids:[],pats:[]};save();closeAll()");pg.wait_for_timeout(400)
    # 44) Permisos se muestran como estado (✓ / Falta), sin "Activo"
    pg.evaluate("closeAll()");pg.wait_for_timeout(400)
    pg.evaluate("window.__sy2=[SYNC.clientId,SYNC.signedIn,localStorage.getItem('ms.scope')];localStorage.setItem('ms.scope','Mail.Read openid profile');SYNC.clientId=()=>'x';SYNC.signedIn=()=>true;openCfg(false,'perfil')");pg.wait_for_timeout(1000)
    pt=pg.evaluate("([...document.querySelectorAll('#pov.on #pop .scd')].find(x=>/Permisos/.test(x.textContent))||{}).textContent||''")
    chk('[permisos] Estado en la fila y "Falta" solo en lo que falta','Falta 1 permiso' in pt and 'Activo' not in pt and pt.count('Falta')==2,pt)
    pg.evaluate("SYNC.clientId=__sy2[0];SYNC.signedIn=__sy2[1];if(__sy2[2])localStorage.setItem('ms.scope',__sy2[2]);else localStorage.removeItem('ms.scope');closeAll()");pg.wait_for_timeout(400)
    # 45) Color propio: séptimo círculo, ventana con barra y vista previa; se aplica y se recuerda
    pg.evaluate("closeAll()");pg.wait_for_timeout(400);_pal0=pg.evaluate("LOOK.pal")
    pg.evaluate("openCfg(false,'ajustes')");pg.wait_for_timeout(900)
    chk('[color] Ajustes muestra 6 colores y el círculo de tu color',pg.evaluate("document.querySelectorAll('#pov.on #pop .ajs-cir button').length")==7 and pg.evaluate("!!document.querySelector('#pov.on #pop .ajs-cus')"))
    pg.evaluate("document.querySelector('#pov.on #pop .ajs-cus').click()");pg.wait_for_timeout(900)
    pg.evaluate("const r=document.querySelector('#pov.on #pop .chue');r.value=55;r.dispatchEvent(new Event('input'))");pg.wait_for_timeout(200)
    tv=pg.evaluate("[...document.querySelectorAll('#pov.on #pop .ctn button')].map(b=>getComputedStyle(b).backgroundColor)")
    chk('[color] Tres intensidades distintas aunque el tono sea claro',len(set(tv))==3,tv)
    pg.evaluate("document.querySelector('#pov.on #pop.pcol .pc1').click()");pg.wait_for_timeout(1200)
    cc=pg.evaluate("[LOOK.pal,localStorage.getItem('pal.c'),getComputedStyle(document.documentElement).getPropertyValue('--cf').trim()]")
    chk('[color] "Usar este color" lo aplica y lo guarda',cc[0]==6 and cc[1]==cc[2] and pg.evaluate("document.querySelector('#pov.on #pop .ajs-cus').classList.contains('on')"),cc)
    pg.evaluate(f"LOOK.set({{pal:{_pal0}}});closeAll()");pg.wait_for_timeout(400)
    # 46) Color claro propio: botones con el color real y letra oscura; textos con versión legible; paletas normales sin --cf
    pg.evaluate("LOOK.custom('#e6bd19')");pg.wait_for_timeout(300)
    v=pg.evaluate("['--c','--cf','--on'].map(k=>getComputedStyle(document.documentElement).getPropertyValue(k).trim())")
    chk('[color] Amarillo real en botones, letra oscura y texto legible',v[1]=='#e6bd19' and v[0]!=v[1] and v[2]!='#ffffff',v)
    pg.evaluate(f"LOOK.set({{pal:{_pal0}}})");pg.wait_for_timeout(300)
    chk('[color] Las paletas normales no cambian (sin color de relleno aparte)',pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--cf').trim()")=='')
    mp=pg.evaluate("""()=>{if(typeof mailParse!=='function')return null;const t='Transferencia a otro banco\\n\\nMonto:\\n\\nS/ 50.00\\n\\nDescripción de la operación:\\n\\nramos\\n\\nAviso de Confidencialidad: Este mensaje es confidencial y para uso exclusivo del destinatario.\\n\\nNotice of Confidentiality: This message is confidential.\\n\\nSi usted no es el destinatario, elimínelo.\\n\\nMuchas gracias.\\n\\nNota: Mensaje automático';const P=mailParse(t);if(!P)return null;const r=P.rows.find(x=>/Descripci/.test(x[0]));return {v:r?r[1].join('|'):'',f:(P.foot||[]).join('|')}}""")
    chk('[correos] Descripción sin aviso de confidencialidad',mp and mp['v']=='ramos' and 'Confiden' not in mp['f'] and 'Muchas gracias' in mp['f'],mp)
    # Registrar a mano un aviso sin reconocer
    pg.evaluate("closeAll()");pg.wait_for_timeout(400)
    pg.evaluate("""window.__g0=SYNC.getMail;D.hid={ids:[],pats:[]};D.unrec=[{id:'r1',banco:'Agora',asunto:'Realizaste una operación',recibido:'2026-10-22T00:35:10Z'}];window.__np=D.P.length;
      SYNC.getMail=async()=>({mail:{received:'2026-10-22T00:35:10Z',subject:'Realizaste una operación',text:'Hola Rubén Guillermo\\n\\nOperación realizada: Transferencia a otro banco\\n\\nMonto\\nS/ 812.34\\n\\nOrigen\\nCuenta Ahorramás Soles\\n\\nDestino\\nRubén Guillermo Ramos Bernardo interbank 003-898-013400783979-45\\n\\nFecha y Hora\\n21/10/2026 - 19:35\\n\\nITF\\nGratis\\n\\nNro. de Operación\\n325213567',link:'https://outlook.live.com/x'}})""")
    pg.evaluate("healthSheet()");pg.wait_for_timeout(600);pg.evaluate("unrecSheet()");pg.wait_for_timeout(900)
    pg.evaluate("document.querySelector('#pov.on #pop .cc-r').click()");pg.wait_for_timeout(900)
    lk=pg.evaluate("[...document.querySelectorAll('#msc .mxb button, #msc > .mtx > a, #msc a')].map(b=>b.className+':'+b.textContent)")
    chk('[registrar] Botón principal, secundario y enlace a Outlook',lk[:3]==['pc1:Registrar movimiento','pc3:Ocultar aviso',':Abrir en Outlook'],lk)
    pg.screenshot(path='/tmp/reg1.png')
    pg.evaluate("document.querySelector('#msc .mxb .pc1').click()");pg.wait_for_timeout(1000)
    st=pg.evaluate("(()=>{const p=document.querySelector('#pov.on #pop.pask');return p?[p.querySelector('.pt').textContent,p.querySelector('.note').textContent,[...p.querySelectorAll('.rgo')].map(b=>b.querySelector('b').textContent+(b.classList.contains('on')?'*':''))]:null})()")
    chk('[registrar] La ventana trae monto y fecha del correo y sugiere Cuentas propias',bool(st) and st[0]=='Registrar movimiento' and 'S/ 812.34' in st[1] and '21/10/2026 7:35 p. m.' in st[1] and st[2]==['Cuentas propias*','Gasto'],st)
    pg.screenshot(path='/tmp/reg2.png')
    pg.evaluate("document.querySelector('#pov.on #pop.pask .pc1').click()");pg.wait_for_timeout(1300)
    r=pg.evaluate("(()=>{const q=D.P.find(x=>x[8]==='r1');return [D.P.length-window.__np,q?[q[0],q[1],q[2],q[3],q[4],q[7]]:null,D.unrec.length]})()")
    chk('[registrar] Queda en Cuentas propias y sale de Avisos sin reconocer',r[0]==1 and r[1]==['2026-10-21','19:35','Agora',812.34,'Interbank','325213567'] and r[2]==0,r)
    r=pg.evaluate("(()=>{D.unrec.push({id:'r1',banco:'Agora',asunto:'Realizaste una operación',recibido:'2026-10-22T00:35:10Z'});mergeMails([]);const a=D.unrec.length;const n=D.P.length;mergeMails([{id:'r1',subject:'Realizaste una operación',from:'no-reply@operaciones.agora.pe',received:'2026-10-22T00:35:10Z',text:'Operación realizada: Transferencia a otro banco Monto S/ 812.34 Origen Cuenta Ahorramás Soles Destino Rubén Guillermo Ramos Bernardo interbank 003-898-013400783979-45 Fecha y Hora 21/10/2026 - 19:35 ITF Gratis Nro. de Operación 325213567'}]);return [a,D.P.length-n]})()")
    chk('[registrar] No vuelve a la lista ni se duplica cuando la app lo lee',r==[0,0],r)
    r=pg.evaluate("(()=>{const q=D.P.find(x=>x[3]===800&&x[0]==='2026-10-21'&&x[1]==='19:35'&&x[2]==='Agora');if(!q)return 'sin dato';const old=q[8];q[8]=undefined;regInfo&&0;const I={monto:800,fecha:'2026-10-21',hora:'19:35',banco:'Agora',destino:'',nro:null,origen:null,own:true,id:'r2'};const u={id:'r2',banco:'Agora',asunto:'X',recibido:'2026-10-22T00:35:10Z'};D.unrec=[u];askReg(u,I);return 'ok'})()");pg.wait_for_timeout(700)
    if r=='ok':
        pg.evaluate("document.querySelector('#pov.on #pop.pask .pc1').click()");pg.wait_for_timeout(1300)
        r=pg.evaluate("(()=>{const n=D.P.filter(x=>x[3]===800&&x[0]==='2026-10-21'&&x[1]==='19:35').length;D.unrec.push({id:'r2',banco:'Agora',asunto:'X',recibido:'2026-10-22T00:35:10Z'});mergeMails([]);return [n,D.unrec.length,!!D.P.find(x=>x[8]==='r2')]})()")
    chk('[registrar] Si ya estaba registrado no lo duplica y no vuelve a la lista',r=='sin dato' or r==[1,0,True],r)
    pg.evaluate("SYNC.getMail=window.__g0;D.P=D.P.filter(x=>x[8]!=='r1'&&x[8]!=='r2');D.unrec=[];save();closeAll()");pg.wait_for_timeout(400)
    # Sin "Registrar movimiento" disponible (p.ej. un consumo de tarjeta ya registrado): quedan solo Ocultar aviso y Abrir en Outlook, uno primario y el otro secundario (nunca los dos iguales)
    pg.evaluate("""window.__g0=SYNC.getMail;D.hid={ids:[],pats:[]};D.unrec=[{id:'r3',banco:'Interbank',asunto:'Consumo con tarjeta',recibido:'2026-05-10T17:44:00Z'}];
      SYNC.getMail=async()=>({mail:{received:'2026-05-10T17:44:00Z',subject:'Consumo con tarjeta',text:'Ruben, realizaste un consumo sin datos reconocibles de monto ni fecha.',link:'https://outlook.live.com/x'}})""")
    pg.evaluate("healthSheet()");pg.wait_for_timeout(600);pg.evaluate("unrecSheet()");pg.wait_for_timeout(900)
    pg.evaluate("document.querySelector('#pov.on #pop .cc-r').click()");pg.wait_for_timeout(900)
    lk2=pg.evaluate("[...document.querySelectorAll('#msc .mxb button, #msc > .mtx > a, #msc a')].map(b=>b.className+':'+b.textContent)")
    chk('[registrar] Sin "Registrar movimiento": Ocultar aviso y Abrir en Outlook quedan uno primario y otro secundario',lk2==['pc1:Ocultar aviso','pc3:Abrir en Outlook'],lk2)
    pg.evaluate("try{closeMail()}catch(e){};SYNC.getMail=window.__g0;D.unrec=[];save();closeAll()");pg.wait_for_timeout(400)
    # Scotiabank a otro banco a tu nombre: queda tuyo con destino Agora (y solo esa operación)
    r=pg.evaluate("""(()=>{const bk=JSON.stringify(D.P);const T='Hola Ruben, Esta es la constancia de tu transferencia: 03 jun., 04:20 pm Transferencia a otro banco Número de operación 784.465.197.3025 Cuenta de origen: Cuenta Sueldo *** ***7341 Monto enviado: S/ 500.00 Total cargado: S/ 500.00 Cuenta de destino: Ru*** Gu*** Ra*** Be*** 094-001-410000965450-54 Sip/Agora/Oh! Descripción de la operación: AGORA RUBEN Muchas gracias.';
      const had=D.P.some(x=>x[7]==='784.465.197.3025');if(!had)D.P.push(['2026-06-03','16:20','Scotiabank',500,'',1,'Cuenta Sueldo ***7341','784.465.197.3025'],['2026-06-03','16:20','Scotiabank',500,'',1,'Cuenta Sueldo ***7341','784.465.197.3037']);
      mergeMails([{id:'sc1',subject:'Constancia de operación - Transferencia a otro banco',from:'bancadigital@scotiabank.com.pe',received:'2026-06-03T21:20:30Z',text:T}]);
      const a=D.P.find(x=>x[7]==='784.465.197.3025'),b=D.P.find(x=>x[7]==='784.465.197.3037');const out=[a[4],a[5],b?b[4]:'-',b?b[5]:'-'];D.P=JSON.parse(bk);return out})()""")
    chk('[scotiabank] Traspaso a otro banco a tu nombre queda con destino Agora y sin "por confirmar"',r==['Agora',0,'',1],r)
    # La frase de cada pantalla va al inicio del contenido (no en la cabecera)
    pg.evaluate("closeAll()");pg.wait_for_timeout(300);fr={}
    for tb in ['res','mov','mes','pro','met','pro','res']:
        pg.evaluate(f"show('{tb}')");pg.wait_for_timeout(500)
        fr[tb]=pg.evaluate("(()=>{const l=document.getElementById('lead');if(!l)return null;const pn=document.querySelector('.pan.on');return [pn.contains(l),!document.querySelector('.sum').contains(l),l.textContent]})()")
    chk('[cabecera] La frase de la pantalla está en el contenido en todas las pestañas',all(v and v[0] and v[1] and v[2] for v in fr.values()),fr)
    # Aviso de límite en Hoy: debajo de la tarjeta principal, sin línea divisoria
    pg.evaluate("closeAll()");pg.evaluate("show('res')");pg.wait_for_timeout(500)
    r=pg.evaluate("""(()=>{const m=D.actualizado.slice(0,7),R=nodeu(D.G).filter(r=>r[0].startsWith(m));const k=R.length?R[0][3]:null;if(!k)return 'sin datos';const c0=MT.cats[k];MT.cats[k]=Math.max(1,R.filter(r=>r[3]===k).reduce((x,r)=>x+r[4],0)*1.05);alertas();const a=document.getElementById('alr'),hb=document.querySelector('#hoy .hb1');const res=[!!a&&a.style.display!=='none',!!hb&&hb.nextElementSibling===a,getComputedStyle(a).borderBottomWidth];if(c0==null)delete MT.cats[k];else MT.cats[k]=c0;alertas();return res})()""")
    chk('[hoy] El aviso de límite queda debajo de la tarjeta principal y sin línea',r=='sin datos' or r==[True,True,'0px'],r)
    r=pg.evaluate("""async()=>{const m=D.actualizado.slice(0,7),R=nodeu(D.G).filter(r=>r[0].startsWith(m));const k=R.length?R[0][3]:null;if(!k)return 'sin datos';const c0=MT.cats[k];MT.cats[k]=Math.max(1,R.filter(r=>r[3]===k).reduce((x,r)=>x+r[4],0)*1.05);
      document.getElementById('hoy').replaceChildren();alertas();const before=[...document.querySelectorAll('#alr')].filter(e=>e.isConnected).length;hoyView();await new Promise(r=>setTimeout(r,300));
      const a=document.getElementById('alr'),hb=document.querySelector('#hoy .hb1');const res=[before,!!hb&&hb.nextElementSibling===a,document.querySelectorAll('#alr').length];if(c0==null)delete MT.cats[k];else MT.cats[k]=c0;alertas();return res}""")
    chk('[hoy] Si el aviso se calcula antes de dibujar la tarjeta, igual queda debajo (nunca arriba)',r=='sin datos' or r==[0,True,1],r)
    # Releer: nombre enmascarado en otro orden, banco que no está en la lista, y gasto que en realidad fue a tu cuenta
    r=pg.evaluate("""(()=>{const bk=[JSON.stringify(D.P),JSON.stringify(D.G)];const base='Hola Ruben, Esta es la constancia de tu transferencia: 11 may., 02:27 pm Transferencia a otro banco Número de operación 784.465.198.1148 Cuenta de origen: Cuenta Sueldo *** ***7341 Monto enviado: S/ 20.00 Total cargado: S/ 20.00 Cuenta de destino: ';
      D.P=D.P.filter(x=>x[7]!=='784.465.198.1148');D.G=D.G.filter(x=>x[8]!=='784.465.198.1148');D.G.push(['2026-05-11','14:27','Scotiabank','Transferencias a terceros',20,'Sin nombre','',null,'784.465.198.1148',0]);
      mergeMails([{id:'rp1',subject:'Constancia de operación - Transferencia a otro banco',from:'bancadigital@scotiabank.com.pe',received:'2026-05-11T19:27:00Z',text:base+'Ra*** Be*** Ru*** Gu*** 055-024-001024292238-42 BANCO RIPLEY S.A. Muchas gracias.'}]);
      const p=D.P.find(x=>x[7]==='784.465.198.1148'),g=D.G.find(x=>x[8]==='784.465.198.1148');const o=[p?[p[4],p[5]]:null,!!g];D.P=JSON.parse(bk[0]);D.G=JSON.parse(bk[1]);return o})()""")
    chk('[releer] "Ra*** Be*** Ru*** Gu***" a Banco Ripley pasa de gasto a Cuentas propias con destino Banco Ripley',r==[['Banco Ripley',0],False],r)
    r=pg.evaluate("""(()=>{const P=n=>SYNC.parseMail({from:'no-reply@operaciones.agora.pe',subject:'Realizaste una operación',text:'Operación realizada: Enviar a celular Monto S/ 4.00 Enviado a '+n+' Destino Yape Fecha y Hora 09/12/2026 - 19:55 Nro. de Operación 1',id:'y',received:'2026-12-10T00:55:00Z'}).row;const a=P('Ajalmar David Manuyama *** ***381'),b=P('Rubén Guillermo Ramos Bernardo *** ***123');return [a.tipo,a.medio,a.destino,b.tipo,b.destino]})()""")
    chk('[agora] Yape a otra persona es gasto con medio Yape; a tu propio Yape es Cuentas propias',r==['gasto','Yape','Ajalmar David Manuyama','propia','Yape'],r)
    # Scotiabank: Pago con QR por Plin no debe arrastrar el texto promocional ("Con Plin envías...") al destino
    r=pg.evaluate("""(()=>SYNC.parseMail({from:'bancadigital@scotiabank.com.pe',subject:'Pago con QR',
      text:'Hola Ruben, Esta es la constancia de tu operación: Scotiabank 11 dic., 06:45 pm Pago con QR Pagaste con: Plin Monto: S/ 137.90 Pagaste a: FOOTLOOSE CHIMBOTE Con Plin envías dinero gratis, de inmediato y a toda hora. Muchas gracias. Nota: Mensaje automático, por favor no responder.',
      id:'qr1',received:'2026-12-11T23:45:00Z'}).row)()""")
    chk('[scotiabank] Pago con QR: el destino no arrastra el texto promocional del correo',r['destino']=='FOOTLOOSE CHIMBOTE',r)
    # Avisos descartados: cada aviso de "Se ocultan siempre" se puede abrir para ver sus correos; la ✕ pide confirmación y no abre el detalle.
    _hd=pg.evaluate("""async ()=>{const esp=ms=>new Promise(r=>setTimeout(r,ms));
      const g=D.hid;const T='BBVA - Has guardado una operación frecuente';
      const mk=(id,d)=>({id,banco:'BBVA',asunto:T,recibido:d});
      D.hid={ids:[mk('a1','2026-12-17T23:22:12Z'),mk('a2','2026-12-10T10:00:00Z')],pats:[{banco:'BBVA',asunto:T.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/\\s+/g,' ').trim(),t:T}]};
      closeAll();await esp(300);hidSheet();await esp(700);
      const fila=document.querySelector('#pop .cc-r.mtr');
      fila.querySelector('.px').click();await esp(800);
      const conf=/Dejar de ocultar/.test(document.querySelector('#pov.on #pop').innerText);
      const aun=D.hid.pats.length===1;
      closeAll();await esp(500);hidSheet();await esp(700);
      document.querySelector('#pop .cc-r.mtr').click();await esp(900);
      const t=document.querySelector('#pov.on #pop').innerText;
      const detalle=/Se ocultan siempre los correos de BBVA/.test(t)&&document.querySelectorAll('#pop button.cc-r').length===2;
      closeAll();await esp(400);D.hid=g;
      return {conf,aun,detalle}}""")
    chk('[avisos] Un aviso que se oculta siempre se abre para ver sus correos, y la ✕ pide confirmación antes de quitarlo',
        _hd=={'conf':True,'aun':True,'detalle':True},_hd)
    # Un envío a tu propio nombre es entre tus cuentas aunque el perfil lleve tilde ("Rubén") y el banco no ("Ruben Ram***").
    _po=pg.evaluate("""async ()=>{const esp=ms=>new Promise(r=>setTimeout(r,ms));
      const old=localStorage.getItem('perfil.cta');localStorage.setItem('perfil.cta',JSON.stringify({nombre:'Rubén Guillermo Ramos Bernardo'}));
      const mail=n=>SYNC.parseMail({from:'bancadigital@scotiabank.com.pe',subject:'Constancia de operación - Transferencia Plin',text:'Hola Ruben, Esta es la constancia de tu transferencia Plin: Pagaste con Plin '+n+' S/ 50.00 Fecha y hora 19 dic. 2026 - 11:06 a. m. Origen Cuenta Sueldo *** ***7341 Destino *** *** 159 Plin Comisión Gratis N° de operación 784.444.019.6735 Muchas gracias.',id:'po1',received:'2026-12-19T16:06:00Z'}).row;
      const a=mail('Ruben Ram***'),b=mail('Rubén Ramos B***'),c=mail('Carmen Ros***');
      const gG=D.G,gP=D.P,gC=D.conf;D.conf={};
      D.G=[['2026-12-19','11:06','Scotiabank','Transferencias a terceros',50,'Ruben Ram***','Plin','Cuenta Sueldo ***7341','784.444.019.6735',0,'','po1'],['2026-12-19','11:07','Scotiabank','Transferencias a terceros',1.5,'Carmen Ros***','Plin',null,'9',0,'','po2']];D.P=[];
      fixMedio();applyConf();const antes=D.G.length,lst=nmList().map(o=>o.id+o.to).join();D.nmv={po1:{to:'P'}};applyNmv();delete D.nmv;const rep={antes,lst,g:D.G.map(r=>r[5]).join('|'),p:D.P.map(r=>r[4]+':'+r[3]+':'+r[8]).join('|')};
      D.G=gG;D.P=gP;D.conf=gC;if(old===null)localStorage.removeItem('perfil.cta');else localStorage.setItem('perfil.cta',old);
      return {a:a.tipo,b:b.tipo,c:c.tipo,rep}}""")
    chk('[scotiabank] Un envío a tu propio nombre es entre tus cuentas aunque el banco omita la tilde, y lo ya guardado como gasto se corrige',
        _po=={'a':'propia','b':'propia','c':'gasto','rep':{'antes':2,'lst':'po1P','g':'Carmen Ros***','p':'Ruben Ram***:50:po1'}},_po)
    # Interbank: consumo con tarjeta (campos Tarjeta/Comercio/Monto/Fecha/Hora separados); "BIM-<nombre>" es un envío a una persona, no una compra
    r=pg.evaluate("""(()=>SYNC.parseMail({from:'servicioalcliente@netinterbank.com.pe',subject:'Ruben, realizaste un consumo con tu Tarjeta Interbank Visa Débito Clásica',
      text:'Ruben, realizaste un consumo con tu Tarjeta Interbank Visa Débito Clásica Conoce el detalle: Tarjeta: ****7148 Comercio: BIM-DORIS MARGARITA RON Monto: S/. 10.00 Fecha: 05/05/2026 Hora: 02:03 PM',
      id:'cx1',received:'2026-05-05T19:03:00Z'}).row)()""")
    chk('[interbank] Consumo con tarjeta "BIM-<nombre>" se registra como gasto (Transferencias a terceros), no como aviso sin reconocer',
        r=={'origen':'Tarjeta ****7148','nro':None,'comision':0,'porConfirmar':0,'banco':'Interbank','monto':10,'fecha':'2026-05-05','hora':'14:03','tipo':'gasto','destino':'DORIS MARGARITA RON','categoria':'Transferencias a terceros','medio':'BIM'},r)
    # Análisis: mantener presionado y sumar (un bloque a la vez, suma exacta)
    pg.evaluate("closeAll()");pg.evaluate("show('mes')");pg.wait_for_timeout(900)
    def _xy(sel,i):
        return pg.evaluate(f"(()=>{{const e=document.querySelectorAll('{sel}')[{i}];e.scrollIntoView({{block:'center'}});const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}})()")
    def _lp(sel,i):
        x,y=_xy(sel,i);pg.mouse.move(x,y);pg.mouse.down();pg.wait_for_timeout(650);pg.mouse.up();pg.wait_for_timeout(250)
    def _tap(sel,i):
        x,y=_xy(sel,i);pg.wait_for_timeout(80);x,y=_xy(sel,i);pg.mouse.click(x,y);pg.wait_for_timeout(250)
    _lp('#cdm .hmc:not(.e)',0);_tap('#cdm .hmc:not(.e)',2);_tap('#cdm .hmc:not(.e)',5)
    r=pg.evaluate("""(()=>{const sel=[...document.querySelectorAll('#cdm .sumsel')];const ex=sel.reduce((a,e)=>a+parseFloat((e.title.match(/S\\/\\s*([\\d,]+\\.\\d{2})/)||[0,'0'])[1].replace(/,/g,'')),0);const b=document.querySelector('#sumbar b').textContent;return [sel.length,document.getElementById('sumbar').classList.contains('on'),b,f2(Math.round(ex*100)/100),document.querySelector('#sumbar small').textContent]})()""")
    chk('[sumar] Semanas: mantener presionado y tocar suma exacto (con céntimos) lo que muestran los cuadros',r[0]==3 and r[1] and r[2]==r[3] and r[4]=='3 semanas seleccionadas',r)
    _lp('#ml .mlr',0);_tap('#ml .mlr',3)
    r=pg.evaluate("""(()=>{const sel=[...document.querySelectorAll('#p-mes .sumsel')];const ex=sel.reduce((a,e)=>a+parseFloat(e.querySelector('.ma').textContent.replace(/[^\\d.]/g,'')),0);return [sel.length,sel.every(e=>e.classList.contains('mlr')),document.querySelector('#sumbar b').textContent,f2(Math.round(ex*100)/100)]})()""")
    chk('[sumar] Meses: otro bloque limpia la selección anterior y suma los meses exactos',r[0]==2 and r[1] and r[2]==r[3],r)
    pg.evaluate("document.querySelector('#sumbar .sbl').click()");pg.wait_for_timeout(500)
    r=pg.evaluate("(()=>{const t=document.getElementById('dt');return t?t.textContent:''})()")
    chk('[sumar] "Ver movimientos" abre la lista de lo seleccionado',r=='2 meses seleccionados',r)
    pg.evaluate("closeDr();closeAll()");pg.wait_for_timeout(500);pg.evaluate("sumClear()");pg.wait_for_timeout(200)
    _lp('#mcat .mcr',0);_tap('#mcat .mcr',1)
    r=pg.evaluate("[document.querySelectorAll('#mcat .sumsel').length,document.querySelector('#sumbar small').textContent]")
    chk('[sumar] Categorías también se pueden sumar',r==[2,'2 categorías seleccionadas'],r)
    pg.evaluate("document.querySelector('#sumbar .sbx').click()");pg.wait_for_timeout(300)
    r=pg.evaluate("[document.querySelectorAll('.sumsel').length,document.getElementById('sumbar').classList.contains('on')]")
    chk('[sumar] La ✕ quita la selección y oculta la barra',r==[0,False],r)
    # Ajustes de la suma: ✕ redonda, marca sin mover nada, sin selección de texto, Medio de envío, calendario centrado
    r=pg.evaluate("(()=>{const r=document.querySelector('#sumbar .sbx').getBoundingClientRect();return [Math.round(r.width),Math.round(r.height)]})()")
    chk('[sumar] La ✕ de la barra es redonda (40 × 40)',r==[40,40],r)
    pg.evaluate("sumClear()");pg.wait_for_timeout(200)
    b0=pg.evaluate("(()=>{const e=document.querySelectorAll('#mtt .rk')[0].getBoundingClientRect(),f=document.querySelectorAll('#mtt .rk')[1].getBoundingClientRect();return [e.x,e.y,e.width,e.height,f.y]})()")
    _lp('#mtt .rk',0);_tap('#mtt .rk',1)
    r=pg.evaluate("""(()=>{const a=document.querySelectorAll('#mtt .rk'),e=a[0].getBoundingClientRect(),f=a[1].getBoundingClientRect(),cs=getComputedStyle(a[0]),af=getComputedStyle(a[0],'::after').content;return [document.querySelectorAll('#mtt .sumsel').length,cs.outlineStyle,af,f.y-e.y,e.width,e.height]})()""")
    b1=pg.evaluate("(()=>{const e=document.querySelectorAll('#mtt .rk')[0].getBoundingClientRect(),f=document.querySelectorAll('#mtt .rk')[1].getBoundingClientRect();return [e.width,e.height,f.y-e.y]})()")
    chk('[sumar] La marca de seleccionado no tiene borde exterior ni check y no cambia tamaños ni espacios',r[0]==2 and r[1]=='none' and r[2] in ('none','normal') and abs(b1[0]-b0[2])<0.5 and abs(b1[1]-b0[3])<0.5 and abs(b1[2]-(b0[4]-b0[1]))<0.5,[r,b0,b1])
    pg.evaluate("sumClear()");pg.wait_for_timeout(200)
    r=pg.evaluate("[getComputedStyle(document.body).userSelect||getComputedStyle(document.body).webkitUserSelect,getComputedStyle(document.querySelector('#mtt .rk')).userSelect||getComputedStyle(document.querySelector('#mtt .rk')).webkitUserSelect]")
    chk('[texto] Los elementos tocables no permiten seleccionar texto',r==['none','none'],r)
    if pg.evaluate("!!document.querySelector('#cmdp .plr')"):
        _lp('#cmdp .plr',0)
        r=pg.evaluate("[document.querySelectorAll('#cmdp .sumsel').length,document.querySelector('#sumbar small').textContent]")
        chk('[sumar] Medio de envío también se puede sumar',r==[1,'1 medio seleccionado'],r)
        pg.evaluate("sumClear()")
    # Calendario de Análisis (un mes elegido): también se suman días
    pg.evaluate("sumClear();st.mes=months().slice(-2)[0];refresh()");pg.wait_for_timeout(900)
    if pg.evaluate("document.querySelectorAll('#cdl .cal2c:not(.cal2o)').length")>3:
        _lp('#cdl .cal2c:not(.cal2o)',0);_tap('#cdl .cal2c:not(.cal2o)',2);_tap('#cdl .cal2c:not(.cal2o)',3)
        r=pg.evaluate("""(()=>{const sel=[...document.querySelectorAll('#cdl .sumsel')];const ex=sel.reduce((a,e)=>a+parseFloat((e.title.match(/S\\/\\s*([\\d,]+\\.\\d{2})/)||[0,'0'])[1].replace(/,/g,'')),0);return [sel.length,document.querySelector('#sumbar small').textContent,document.querySelector('#sumbar b').textContent,f2(Math.round(ex*100)/100)]})()""")
        chk('[sumar] Calendario de Análisis: se suman días con el monto exacto',r[0]==3 and r[1]=='3 días seleccionados' and r[2]==r[3],r)
    pg.evaluate("sumClear();st.mes='';refresh()");pg.wait_for_timeout(500)
    # "Subir al inicio" no tapa la barra de suma (en web y en celular)
    for vw in [(1280,800),(400,860)]:
        pg.set_viewport_size({'width':vw[0],'height':vw[1]});pg.evaluate("sumClear();show('mes')");pg.wait_for_timeout(500)
        pg.evaluate("window.scrollTo(0,document.body.scrollHeight/2)");pg.wait_for_timeout(400)
        _lp('#ml .mlr',0);pg.evaluate("window.scrollBy(0,400);window.dispatchEvent(new Event('scroll'))");pg.wait_for_timeout(600)
        r=pg.evaluate("""(()=>{const u=document.getElementById('up'),b=document.getElementById('sumbar');const a=u.getBoundingClientRect(),c=b.getBoundingClientRect();const over=u.classList.contains('show')&&!(a.bottom<=c.top||a.top>=c.bottom||a.right<=c.left||a.left>=c.right);return [b.classList.contains('on'),over]})()""")
        pg.evaluate("sumClear()");pg.wait_for_timeout(400)
        r2=pg.evaluate("getComputedStyle(document.getElementById('up')).getPropertyValue('--lift').trim()")
        chk(f'[sumar] {vw[0]}px: "Subir al inicio" queda encima de la barra sin taparla y vuelve a su lugar al cerrar',r==[True,False] and r2 in ('0px',''),[r,r2])
    pg.set_viewport_size({'width':400,'height':860});pg.wait_for_timeout(300)
    pg.evaluate("sumClear();show('mes')");pg.wait_for_timeout(500)
    _lp('#ml .mlr',0)
    r=pg.evaluate("(()=>{const e=document.querySelector('#ml .sumsel');const a=getComputedStyle(e,'::after');return [a.content!=='none',a.position,parseFloat(a.top)>=0&&parseFloat(a.right)>=0]})()")
    chk('[sumar] Meses seleccionados muestran el check dentro de la esquina',r==[True,'absolute',True],r)
    pg.evaluate("sumClear()");pg.wait_for_timeout(200)
    if pg.evaluate("!!document.querySelector('#cmdp .plr')"):
        _lp('#cmdp .plr',0)
        r=pg.evaluate("(()=>{const e=document.querySelector('#cmdp .sumsel'),c=getComputedStyle(e);return [c.boxShadow,c.borderTopLeftRadius]})()")
        chk('[sumar] En listas con líneas el fondo no se sale de la fila',r==['none','0px'],r)
        pg.evaluate("sumClear()")
    pg.evaluate("sumClear();show('mes')");pg.wait_for_timeout(400)
    _lp('#mtt .rk',0)
    r=pg.evaluate("getComputedStyle(document.querySelector('#mtt .sumsel')).boxShadow")
    chk('[sumar] El fondo de la fila seleccionada no se sale de la fila (no lo tapa la fila vecina)',r=='none',r)
    pg.evaluate("sumClear()")
    pg.evaluate("sumClear();show('mes');st.mes=months()[0];refresh()");pg.wait_for_timeout(600)
    r=pg.evaluate("(()=>{const e=document.querySelector('#ml .mlr.on');if(!e)return null;const sh=getComputedStyle(e).boxShadow,tmp=document.createElement('i');tmp.style.color='var(--c)';document.body.appendChild(tmp);const c=getComputedStyle(tmp).color;tmp.remove();return [sh.includes(c),sh]})()")
    chk('[meses] El mes elegido lleva el borde del color de la paleta',r is not None and r[0],r)
    pg.evaluate("st.mes='';refresh()");pg.wait_for_timeout(300)
    # Análisis: "El día" y "El mes" del filtro deben filtrar de una vez, sin escribir nada en el buscador
    pg.evaluate("closeAll();show('mes');document.querySelector('#ftog').click()");pg.wait_for_timeout(500)
    pg.evaluate("document.querySelector('#qs button[data-s=day]').click()");pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('#fok2').click()");pg.wait_for_timeout(500)
    r=pg.evaluate("""(()=>{const esperado=sum(F({month:false}).filter(x=>x[0]===D.actualizado));return [/Hoy/.test(document.querySelector('#mh-l').textContent),document.querySelector('#mh-n').textContent===f2(esperado),!!document.querySelector('#fchips button.ch')&&/Hoy/.test(document.querySelector('#fchips').textContent)]})()""")
    chk('[análisis] "El día" filtra Análisis al día de hoy sin escribir nada en el buscador',r==[True,True,True],r)
    r=pg.evaluate("(()=>{document.querySelector('#fchips button.ch').click();return [st.qs,/Todos? (el año|los años)/.test(document.querySelector('#mh-l').textContent)]})()");pg.wait_for_timeout(400)
    chk('[análisis] Quitar el chip "Hoy" vuelve a Todo el año y resincroniza el selector',r==['all',True],r)
    pg.evaluate("document.querySelector('#ftog').click()");pg.wait_for_timeout(400)
    pg.evaluate("document.querySelector('#qs button[data-s=mes]').click()");pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('#fok2').click()");pg.wait_for_timeout(500)
    r=pg.evaluate("[st.mes===curM(),document.querySelector('#mh-l').textContent===mlabel(curM())]")
    chk('[análisis] "El mes" del filtro pasa a ver solo el mes en curso',r==[True,True],r)
    pg.evaluate("closeAll();st.mes='';st.qs='all';refresh()");pg.wait_for_timeout(300)
    pg.evaluate("show('mov')");pg.wait_for_timeout(600)
    r=pg.evaluate("(()=>{const e=document.querySelector('#cal button.sel');return e?getComputedStyle(e).boxShadow:null})()")
    chk('[movimientos] El día elegido lleva el borde por dentro (no se ve más grande)',r is None or 'inset' in r,r)
    # Envíos sin destino: con la selección activa, los círculos quedan alineados
    pg.evaluate("closeAll()");pg.wait_for_timeout(300)
    pg.evaluate("rowsSheet('Envíos sin destino',[],'',null,D.P.filter(r=>r[5]).slice(0,8))");pg.wait_for_timeout(900)
    if pg.evaluate("document.querySelectorAll('#pop .mvg .mv').length")>2:
        x,y=pg.evaluate("(()=>{const r=document.querySelector('#pop .mvg .mv').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()")
        pg.mouse.move(x,y);pg.mouse.down();pg.wait_for_timeout(650);pg.mouse.up();pg.wait_for_timeout(400)
        r=pg.evaluate("(()=>{const L=[...document.querySelectorAll('#pop .mvg .mv .cc-ck')].filter(e=>e.offsetParent).map(e=>e.getBoundingClientRect().left);return [L.length,Math.max(...L)-Math.min(...L)]})()")
        chk('[envíos] Al seleccionar, los círculos quedan alineados en una sola columna',r[0]>1 and r[1]<1.01,r)
    pg.evaluate("closeAll()");pg.wait_for_timeout(300)
    r=pg.evaluate("""(()=>{const A=t=>SYNC.parseMail({from:'no-reply@operaciones.agora.pe',subject:'Realizaste una operación',text:t,id:'z',received:'2026-12-07T20:31:46Z'});const a=A('Operación realizada: Recarga celular Monto S/ 3.00 Celular 932951354 Empresa telf del peru Fecha y Hora 07/12/2026 - 15:31 Nro. de Operación 1').row,b=A('Operación realizada: Transferencia a cuentas Monto S/ 5.00 Origen Tarjeta de Débito Sip Destino Yoisy Tiani Shupingahua Romero Tarjeta de Débito Sip Fecha y Hora 06/12/2026 - 15:46 Comisión Gratis Nro. de Operación 372122327').row;
      const B=s=>!!SYNC.parseMail({from:'notificaciones@notificacionesbcp.com.pe',subject:s,text:'x',id:'y',received:'2026-11-19T00:00:00Z'}).skip;
      return [a.categoria,a.monto,b.tipo,b.destino,B('Constancia de desafiliación: Recepción de transferencias interbancarias por celular'),B('Constancia de afiliación: Recepción de transferencias interbancarias por celular'),!SYNC.parseMail({from:'notificaciones@notificacionesbcp.com.pe',subject:'Constancia de recepción de Yapeo a celular BCP - Servicio de Notificaciones BCP',text:'x',id:'y',received:'2026-11-19T00:00:00Z'}).row]})()""")
    chk('[avisos] Agora Recarga celular y Transferencia a cuentas se leen; avisos de BCP sin monto no se registran',r==['Telefonía e internet',3,'gasto','Yoisy Tiani Shupingahua Romero',True,True,True],r)
    r=pg.evaluate("""(()=>{const bp=JSON.stringify(D.P),bg=JSON.stringify(D.G),bc=JSON.stringify(D.conf||{});
      D.P.push(['2026-10-19','15:48','Scotiabank',85.7,'Jo*** An*** Ri*** Pe***',1,'Cuenta Sueldo ***7341','784.465.192.9703']);D.conf=D.conf||{};D.conf[key('2026-10-19','15:48','Scotiabank',85.7)]='n';applyConf();
      const g=D.G.find(x=>x[8]==='784.465.192.9703');D.G.push(['2026-10-20','10:00','Scotiabank','Transferencias a terceros',10,'Sin nombre','','Ma*** Lo***','x1',0]);applyConf();const h=D.G.find(x=>x[8]==='x1');
      const out=[g&&g[5],g&&g[7],h[5],h[7]];D.P=JSON.parse(bp);D.G=JSON.parse(bg);D.conf=JSON.parse(bc);return out})()""")
    chk('[envíos] "No son míos" guarda el nombre como destino (no como origen) y repara los ya guardados',r==['Jo*** An*** Ri*** Pe***','Cuenta Sueldo ***7341','Ma*** Lo***',None],r)
    # Ponerle nombre a un destinatario enmascarado
    pg.evaluate("closeAll()");pg.wait_for_timeout(300)
    r=pg.evaluate("""(()=>{window.__bk2=[JSON.stringify(D.G),JSON.stringify(D.alias||{})];D.G.push(['2026-10-19','15:48','Scotiabank','Transferencias a terceros',85.7,'Jo*** An*** Ri*** Pe***','','Cuenta Sueldo ***7341','al1',0],['2026-10-21','10:00','Scotiabank','Transferencias a terceros',20,'Jo*** An*** Ri*** Pe***','','Cuenta Sueldo ***7341','al2',0]);const q=D.G.find(x=>x[8]==='al1');popup(q,'g');const b=document.querySelector('#pop .pb2 .pnm2');return !!b&&b.getAttribute('aria-label')})()""");pg.wait_for_timeout(700)
    chk('[nombre] El detalle ofrece "Ponerle nombre" (como ícono, sin agrandar la tarjeta) a un destinatario enmascarado',r=='Ponerle nombre',r)
    pg.evaluate("document.querySelector('#pop .pb2 .pnm2').click()");pg.wait_for_timeout(800)
    pg.evaluate("(()=>{const i=document.querySelector('#pov.on #pop.pask input');i.value='Jorge Antonio Ríos Pérez';document.querySelector('#pov.on #pop.pask .pc1').click()})()");pg.wait_for_timeout(900)
    r=pg.evaluate("""(()=>{const a=D.G.filter(x=>x[8]==='al1'||x[8]==='al2').map(x=>x[5]);const al=D.alias['Jo*** An*** Ri*** Pe***'];mergeMails([]);return [a,al]})()""")
    chk('[nombre] Guardar el nombre lo aplica a todos los movimientos con ese destinatario',r==[['Jorge Antonio Ríos Pérez','Jorge Antonio Ríos Pérez'],'Jorge Antonio Ríos Pérez'],r)
    pg.evaluate("closeAll();D.G=JSON.parse(window.__bk2[0]);D.alias=JSON.parse(window.__bk2[1]);save()");pg.wait_for_timeout(400)
    # Corregir un destino normal (no enmascarado) con texto de más: también se puede editar y se aplica a los que tengan el mismo texto
    r=pg.evaluate("""(()=>{window.__bk3=[JSON.stringify(D.G),JSON.stringify(D.alias||{})];
      const t='FOOTLOOSE CHIMBOTE Con Plin envías dinero gratis, de inmediato y a toda hora.';
      D.G.push(['2026-09-05','09:00','Scotiabank','Otros gastos',137.9,t,'Plin',null,'fl1',0],['2026-09-06','10:00','Scotiabank','Otros gastos',20,t,'Plin',null,'fl2',0]);
      const q=D.G.find(x=>x[8]==='fl1');popup(q,'g');const b=document.querySelector('#pop .pb2 .pnm2');return !!b&&b.getAttribute('aria-label')})()""");pg.wait_for_timeout(700)
    chk('[nombre] Un destino normal con texto de más también ofrece "Cambiar nombre" (como ícono)',r=='Cambiar nombre',r)
    pg.evaluate("document.querySelector('#pop .pb2 .pnm2').click()");pg.wait_for_timeout(800)
    pg.evaluate("(()=>{const i=document.querySelector('#pov.on #pop.pask input');i.value='FOOTLOOSE CHIMBOTE';document.querySelector('#pov.on #pop.pask .pc1').click()})()");pg.wait_for_timeout(900)
    r=pg.evaluate("""(()=>{const a=D.G.filter(x=>x[8]==='fl1'||x[8]==='fl2').map(x=>x[5]);const al=D.alias['FOOTLOOSE CHIMBOTE Con Plin envías dinero gratis, de inmediato y a toda hora.'];return [a,al]})()""")
    chk('[nombre] Corregir un destino normal lo aplica a todos los que tengan ese mismo texto y a los que lleguen después',r==[['FOOTLOOSE CHIMBOTE','FOOTLOOSE CHIMBOTE'],'FOOTLOOSE CHIMBOTE'],r)
    pg.evaluate("closeAll();D.G=JSON.parse(window.__bk3[0]);D.alias=JSON.parse(window.__bk3[1]);save()");pg.wait_for_timeout(400)
    # Cambiar categoría desde el detalle: al confirmar no debe quedar una ventana fantasma (en blanco) detrás
    pg.evaluate("""(()=>{window.__bk4=JSON.stringify(D.G);
      D.G.push(['2026-09-05','09:00','Scotiabank','Otros gastos',10,'Prueba Fantasma','Yape',null,'fa1',0]);
      closeAll();popup(D.G.find(r=>r[8]==='fa1'),'g')})()""");pg.wait_for_timeout(600)
    # En el detalle de un gasto, "Cambiar categoría" va como botón secundario (con borde), no primario.
    _cb=pg.evaluate("""()=>{const b=[...document.querySelectorAll('#pov.on #pop button')].find(x=>/Cambiar categoría/.test(x.textContent));
      if(!b)return 'sin botón';const cs=getComputedStyle(b);
      return {secundario:b.classList.contains('pc3'),conBorde:parseFloat(cs.borderTopWidth)>0,
              sinRelleno:/rgba\\(0, 0, 0, 0\\)|transparent/.test(cs.backgroundColor)}}""")
    chk('[movimiento] "Cambiar categoría" usa el botón secundario, no el primario',
        _cb=={'secundario':True,'conBorde':True,'sinRelleno':True},_cb)
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop button')].find(b=>/Cambiar categoría/.test(b.textContent)).click()");pg.wait_for_timeout(500)
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop .cc-r')].find(b=>/Comida y ocio/i.test(b.textContent)).click()");pg.wait_for_timeout(500)
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop button')].find(b=>b.textContent==='Solo este movimiento').click()");pg.wait_for_timeout(1000)
    r=pg.evaluate("document.getElementById('pov').children.length")
    pg.evaluate("closeAll();D.G=JSON.parse(window.__bk4)");pg.wait_for_timeout(300)
    chk('[categorías] Al confirmar el cambio no queda una ventana fantasma detrás del detalle',r==1,r)
    # Correos que la app descarta quedan a la vista
    r=pg.evaluate("""(()=>{const b=JSON.stringify(D.desc||[]);D.desc=[];mergeMails([{id:'ds1',subject:'Constancia de afiliación: Recepción de transferencias interbancarias por celular',from:'notificaciones@notificacionesbcp.com.pe',received:'2026-11-19T15:00:00Z',text:'x'}]);const d=(D.desc||[]).map(x=>[x.banco,x.motivo]);hidSheet();const t=document.querySelector('#pov.on #pop').innerText;D.desc=JSON.parse(b);return [d,/los que la app descartó · 1/i.test(t),/Aviso de afiliación, sin monto/.test(t)]})()""");pg.wait_for_timeout(500)
    chk('[descartados] Los correos que la app descarta se guardan con su motivo y se ven en Ajustes',r==[[['BCP','Aviso de afiliación, sin monto']],True,True],r)
    pg.evaluate("closeAll()");pg.wait_for_timeout(300)
    r=pg.evaluate("""(()=>{const b=JSON.stringify(D.desc||[]);D.desc=[];const T='Hola, Ruben Cambia tus dólares hoy y participa por: ¡La devolución de tu operación más alta en dólares! Cuenta Digital: TREA referencial. Para una cuenta con saldo promedio mensual de S/ 1000 sin movimientos. TÉRMINOS Y CONDICIONES DE LA CAMPAÑA: Promoción válida... Información enviada de conformidad con la legislación sobre correo electrónico comercial no solicitado – SPAM según Ley N° 28493.';const p=SYNC.parseMail({from:'bancadigital@scotiabank.com.pe',subject:'Ruben, cambia tus dólares y gana',text:T,id:'pr1',received:'2026-08-19T18:02:00Z'});mergeMails([{from:'bancadigital@scotiabank.com.pe',subject:'Ruben, cambia tus dólares y gana',text:T,id:'pr1',received:'2026-08-19T18:02:00Z'}]);const d=(D.desc||[]).map(x=>x.motivo);D.desc=JSON.parse(b);return [!!p.skip,d]})()""")
    chk('[avisos] Correos publicitarios del banco se descartan como "Publicidad del banco"',r==[True,['Publicidad del banco']],r)
    # Modo Calle (activar/desactivar): aviso de seguridad, no es un movimiento, no debe caer en "sin reconocer"
    r=pg.evaluate("""(()=>{const b=JSON.stringify(D.desc||[]);D.desc=[];const T='Hola Ruben, A continuación te enviamos el detalle de tu desactivación de Modo Calle Constancia de desactivación Modo Calle 09 Set 2026 1:43 AM Listo, se desactivó con éxito tu Modo Calle en tu Interbank APP. Si no reconoces esta operación, puedes llamar a banca telefónica al (01) 311-9000.';const p=SYNC.parseMail({from:'servicioalcliente@netinterbank.com.pe',subject:'Constancia de desactivación Modo Calle',text:T,id:'mc1',received:'2026-09-09T06:43:00Z'});mergeMails([{from:'servicioalcliente@netinterbank.com.pe',subject:'Constancia de desactivación Modo Calle',text:T,id:'mc1',received:'2026-09-09T06:43:00Z'}]);const un=D.unrec.some(u=>u.id==='mc1'),d=(D.desc||[]).map(x=>x.motivo);D.desc=JSON.parse(b);return [!!p.skip,un,d]})()""")
    chk('[avisos] Activar/desactivar Modo Calle se descarta como "Aviso de seguridad o configuración", no queda sin reconocer',r==[True,False,['Aviso de seguridad o configuración']],r)
    pg.evaluate("closeAll();openCfg(false,'ajustes')");pg.wait_for_timeout(800)
    r=pg.evaluate("[...document.querySelectorAll('#pov.on #pop .ajs-row')].map(x=>x.querySelector('b,.ajs-t')?x.innerText.split('\\n')[0]:'')")
    chk('[ajustes] Un solo acceso a Estado de tus datos (sin Actualizar ni Revisar repetidos)','Estado de tus datos' in r and not any('Revisar' in x for x in r) and 'Datos' not in r,r)
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop .ajs-row')].find(x=>/Estado de tus datos/.test(x.innerText)).click()");pg.wait_for_timeout(900)
    r=pg.evaluate("(()=>{const t=document.querySelector('#pov.on #pop').innerText;return [/Última actualización/.test(t),/Actualizar ahora/.test(t),/Trae los correos nuevos/.test(t)]})()")
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop button')].find(b=>b.textContent==='Actualizar ahora').click()");pg.wait_for_timeout(700)
    r.append(pg.evaluate("(()=>{const p=document.querySelector('#pov.on #pop.pask');return p?[p.querySelector('.pt').textContent,/Trae los correos nuevos/.test(p.innerText),[...p.querySelectorAll('.pcf button')].map(b=>b.className).join(' ')]:null})()"))
    chk('[estado] Actualizar ahora pide confirmación y explica qué hace (dentro de la confirmación)',r==[True,True,False,['¿Actualizar ahora?',True,'pc1 pc3']],r)
    pg.evaluate("closeAll()");pg.wait_for_timeout(300)
    # Categoría propia: tocarla abre sus movimientos, con enlace a editar y vuelta a los movimientos
    pg.evaluate("()=>{closeAll();openCats()}");pg.wait_for_timeout(800)
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop button')].find(x=>/Nueva categoría/.test(x.textContent)).click()");pg.wait_for_timeout(800)
    pg.fill('#pov.on #pop input.cc-i >> nth=0','Prueba mov');pg.wait_for_timeout(200)
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop .cc-b')][0].click()");pg.wait_for_timeout(1000)
    pg.evaluate("()=>[...document.querySelectorAll('#pov.on #pop .cc-r')].find(b=>/Prueba mov/.test(b.textContent)).click()");pg.wait_for_timeout(600)
    _a=pg.evaluate("()=>[document.querySelector('#pov.on #pop .pt').textContent,!![...document.querySelectorAll('#pov.on #pop p.note button')].find(b=>b.textContent==='Editar categoría')]")
    pg.evaluate("()=>[...document.querySelectorAll('#pov.on #pop p.note button')].find(b=>b.textContent==='Editar categoría').click()");pg.wait_for_timeout(600)
    _b=pg.evaluate("()=>document.querySelector('#pov.on #pop .pt').textContent")
    pg.evaluate("()=>document.querySelector('#pov.on #pop .cc-hb').click()");pg.wait_for_timeout(600)
    _c=pg.evaluate("()=>document.querySelector('#pov.on #pop .pt').textContent")
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop p.note button')].find(b=>b.textContent==='Editar categoría').click()");pg.wait_for_timeout(700)
    pg.evaluate("document.querySelector('#pov.on #pop .cc-del').click()");pg.wait_for_timeout(700)
    pg.evaluate("document.querySelector('#pov.on #pop .pc1').click()");pg.wait_for_timeout(900);pg.evaluate("closeAll()");pg.wait_for_timeout(400)
    chk('[categorías] La propia abre sus movimientos, edita y vuelve',[_a,_b,_c]==[['Prueba mov',True],'Editar categoría','Prueba mov'],[_a,_b,_c])
    # Regla aprendida: al abrirla, corrige la categoría de cualquier movimiento rezagado que no la tenga
    pg.evaluate("""(()=>{window.__bkR=JSON.stringify(D.G);
 D.G.push(['2026-09-03','10:00','Scotiabank','Comida y ocio',23,'Prueba Regla Test','Yape',null,'rt1',0,'','rt1']);
 D.G.push(['2026-09-04','11:00','Scotiabank','Transferencias a terceros',15,'Prueba Regla Test','Yape',null,'rt2',0,'','rt2']);
 window.__setRule('prueba regla test','Comida y ocio')})()""");pg.wait_for_timeout(300)
    pg.evaluate("closeAll();openCats()");pg.wait_for_timeout(800)
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop .cc-r')].find(b=>/prueba regla test/i.test(b.textContent)).click()");pg.wait_for_timeout(600)
    r=pg.evaluate("(()=>{const cats=D.G.filter(x=>x[8]==='rt1'||x[8]==='rt2').map(x=>x[3]);const pill=(document.querySelector('#pill .pt')||{}).textContent||'';return [cats,pill]})()")
    chk('[categorías] Al abrir una regla aprendida, corrige la categoría de sus movimientos rezagados',r[0]==['Comida y ocio','Comida y ocio'] and 'Comida y ocio' in r[1],r)
    pg.evaluate("closeAll();D.G=JSON.parse(window.__bkR);window.__setRule('prueba regla test',null)");pg.wait_for_timeout(300)
    # Un movimiento cambiado a mano ("Solo este movimiento") queda protegido: la regla no lo revierte al reabrirla
    pg.evaluate("""(()=>{window.__bkPM=JSON.stringify(D.G);
      D.G.push(['2026-09-05','09:00','Scotiabank','Transferencias a terceros',10,'Prueba Manual','Yape',null,'pm1',0],['2026-09-06','09:00','Scotiabank','Transferencias a terceros',10,'Prueba Manual','Yape',null,'pm2',0]);
      window.__setRule('prueba manual','Transferencias a terceros');
      closeAll();popup(D.G.find(r=>r[8]==='pm1'),'g')})()""");pg.wait_for_timeout(600)
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop button')].find(b=>/Cambiar categoría/.test(b.textContent)).click()");pg.wait_for_timeout(500)
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop .cc-r')].find(b=>/Comida y ocio/i.test(b.textContent)).click()");pg.wait_for_timeout(500)
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop button')].find(b=>b.textContent==='Solo este movimiento').click()");pg.wait_for_timeout(800)
    pg.evaluate("closeAll();openCats()");pg.wait_for_timeout(700)
    conteo=pg.evaluate("[...document.querySelectorAll('#pov.on #pop .cc-r')].find(b=>/prueba manual/i.test(b.textContent)).innerText")
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop .cc-r')].find(b=>/prueba manual/i.test(b.textContent)).click()");pg.wait_for_timeout(600)
    enLista=pg.evaluate("document.querySelectorAll('#pov.on #pop .mv').length")
    r=pg.evaluate("[D.G.find(r=>r[8]==='pm1')[3],D.G.find(r=>r[8]==='pm2')[3]]")
    pg.evaluate("closeAll();D.G=JSON.parse(window.__bkPM);window.__setRule('prueba manual',null)");pg.wait_for_timeout(300)
    chk('[categorías] Un movimiento cambiado a mano ("Solo este movimiento") no lo revierte la regla al reabrirla',r==['Comida y ocio','Transferencias a terceros'],r)
    chk('[categorías] El movimiento cambiado a mano ya no cuenta ni aparece dentro de la regla',('· 1 movimientos' in conteo) and enLista==1,[conteo,enLista])
    # Si cambio la categoría ENTRANDO por la propia lista de la regla (Ajustes > Categorías > tocar la regla > tocar un movimiento),
    # al volver a esa lista (✕/gesto) debe verse ya actualizada (sin el movimiento protegido), no la foto vieja de antes del cambio
    pg.evaluate("""(()=>{window.__bkPL=JSON.stringify(D.G);
      D.G.push(['2026-10-07','09:00','Scotiabank','Transferencias a terceros',11.11,'Prueba Lista Regla','Yape',null,'pl1',0],['2026-10-08','09:00','Scotiabank','Transferencias a terceros',11.11,'Prueba Lista Regla','Yape',null,'pl2',0]);
      window.__setRule('prueba lista regla','Transferencias a terceros');closeAll();openCats()})()""");pg.wait_for_timeout(700)
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop [role=button].cc-r')].find(b=>/prueba lista regla/i.test(b.textContent)).click()");pg.wait_for_timeout(600)
    pg.evaluate("document.querySelector('#pov.on #pop .mv').click()");pg.wait_for_timeout(600)
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop button,#pov.on #pop a,#pov.on #pop span')].find(e=>/Cambiar categor.a/i.test(e.textContent)).click()");pg.wait_for_timeout(500)
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop .cc-r')].find(b=>/Comida y ocio/i.test(b.textContent)).click()");pg.wait_for_timeout(500)
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop button')].find(b=>b.textContent==='Solo este movimiento').click()");pg.wait_for_timeout(900)
    pg.evaluate("document.querySelector('#pov.on #pop button.px[aria-label=Cerrar]').click()");pg.wait_for_timeout(700)
    notaLista=pg.evaluate("document.querySelector('#pov.on #pop .note')?.textContent")
    mvEnLista=pg.evaluate("document.querySelectorAll('#pov.on #pop .mv').length")
    povOk=pg.evaluate("document.getElementById('pov').children.length")
    pg.evaluate("closeAll();D.G=JSON.parse(window.__bkPL);window.__setRule('prueba lista regla',null)");pg.wait_for_timeout(300)
    chk('[categorías] Cambiar categoría desde la lista de una regla y volver a ella la muestra ya actualizada (no la foto vieja)',notaLista=='1 movimiento · S/ 11.11 en total' and mvEnLista==1 and povOk==1,[notaLista,mvEnLista,povOk])
    # Cambiar categoría desde el detalle: cerrar con ✕/gesto en "Elegir categoría" vuelve SOLO al detalle, no cierra todo
    pg.evaluate("""(()=>{window.__bkN=JSON.stringify(D.G);
 D.G.push(['2026-09-05','09:00','Scotiabank','Comida y ocio',12,'Prueba Cambio Test','Yape',null,'ct1',0,'','ct1']);
 window.__setRule('prueba cambio test','Comida y ocio')})()""");pg.wait_for_timeout(300)
    pg.evaluate("closeAll();openCats()");pg.wait_for_timeout(800)
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop .cc-r')].find(b=>/prueba cambio test/i.test(b.textContent)).click()");pg.wait_for_timeout(600)
    pg.evaluate("document.querySelector('#pov.on #pop .mvg .mv').click()");pg.wait_for_timeout(500)
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop button')].find(b=>/Cambiar categor/i.test(b.textContent)).click()");pg.wait_for_timeout(500)
    _n1=pg.evaluate("document.querySelector('#pov.on #pop .ph .pt').textContent")
    pg.evaluate("document.querySelector('#pov.on #pop .ph .px').click()");pg.wait_for_timeout(500)
    r=pg.evaluate("""(()=>({open:!!document.querySelector('#pov.on'),hasCambiarCat:[...document.querySelectorAll('#pov.on #pop button')].some(b=>/Cambiar categor/i.test(b.textContent)),hasMovList:!!document.querySelector('#pov.on #pop .mvg')}))()""")
    pg.evaluate("closeAll();D.G=JSON.parse(window.__bkN);window.__setRule('prueba cambio test',null)");pg.wait_for_timeout(300)
    chk('[categorías] Cerrar "Elegir categoría" (✕/gesto) vuelve solo al detalle del movimiento, no cierra todo',_n1=='Elegir categoría' and r=={'open':True,'hasCambiarCat':True,'hasMovList':False},[_n1,r])
    # Navegación con '‹' entre pantallas de Categorías no deja una pantalla vieja asomando al cerrar después
    pg.evaluate("closeAll();openCats()");pg.wait_for_timeout(800)
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop .cc-r')][0].click()");pg.wait_for_timeout(600)
    pg.evaluate("document.querySelector('#pov.on #pop .cc-hb').click()");pg.wait_for_timeout(600)
    _t3=pg.evaluate("document.querySelector('#pov.on #pop .ph .pt').textContent")
    pg.evaluate("document.querySelector('#pov.on #pop .ph .px').click()");pg.wait_for_timeout(500)
    r=pg.evaluate("(()=>({open:!!document.querySelector('#pov.on')}))()")
    chk('[categorías] Volver con \'‹\' y luego cerrar no deja una pantalla anterior asomando',_t3=='Categorías' and r=={'open':False},[_t3,r])
    # Estado de tus datos: "Volver a leer…" abre las opciones (hoy, ayer, este mes, todo el año)
    # y la del año sigue pidiendo confirmación.
    pg.evaluate("()=>{closeAll();healthSheet()}");pg.wait_for_timeout(700)
    _h=pg.evaluate("()=>{const b=[...document.querySelectorAll('#pov.on #pop button')].find(x=>x.textContent==='Volver a leer…');if(!b)return null;b.click();return 1}");pg.wait_for_timeout(700)
    _ops=pg.evaluate("()=>[...document.querySelectorAll('#pov.on #pop .cc-r .cc-n span:first-child')].map(x=>x.textContent)")
    pg.evaluate("()=>{const r=[...document.querySelectorAll('#pov.on #pop .cc-r')].find(x=>/Todo el año/.test(x.textContent));r&&r.click()}");pg.wait_for_timeout(700)
    _t=pg.evaluate("(document.querySelector('#pov.on #pop .pt')||{}).textContent")
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop:not(.shold) .pcf button')].pop().click()");pg.wait_for_timeout(700)
    pg.evaluate("closeAll()");pg.wait_for_timeout(300)
    chk('[estado] Volver a leer ofrece hoy, ayer, este mes y el año, y el año pide confirmación',
        [_h,_ops,_t]==[1,['Hoy','Ayer','Este mes','Todo el año'],'¿Volver a leer todo el año?'],[_h,_ops,_t])
    # Ingresos: el Yape recibido de otra persona se guarda como ingreso; el tuyo no; nunca suma a gastos
    _r=pg.evaluate("""()=>{const T=(n,de)=>({id:'inc'+n,from:'notificaciones@notificacionesbcp.com.pe',subject:'Constancia de recepción de Yapeo a celular BCP - Servicio de Notificaciones BCP',received:'2026-02-14T20:2'+n+':00Z',text:'Hola Ruben Guillermo, Recibiste un yapeo de S/ 26.0'+n+' de '+de+'. Monto Monto recibido S/ 26.0'+n+' Datos de la operación Operación realizada Yapeo a celular Fecha y hora 14 de febrero de 2026 - 03:2'+n+' PM Enviado por '+de+' ¿No reconoces esta operación?'});
      const g0=D.G.length,p0=D.P.length,i0=(D.I||[]).length;const r=mergeMails([T(1,'Ayrac Moreno Dick Fernando'),T(2,'Rubén Guillermo Ramos Bernardo')]);
      const again=mergeMails([T(1,'Ayrac Moreno Dick Fernando')]);return [D.G.length-g0,D.P.length-p0,D.I.length-i0,r.nI.length,again.nI.length,D.I[D.I.length-1][4],D.I[D.I.length-1][5]]}""")
    chk('[ingresos] Yape recibido de otra persona va a ingresos, el tuyo no y no se duplica',_r==[0,0,1,1,0,'Ayrac Moreno Dick Fernando','Yape y Plin recibidos'],_r)
    pg.evaluate("()=>{closeAll();show('mov')}");pg.wait_for_timeout(700)
    pg.evaluate("()=>[...document.querySelectorAll('#mvbar button')].find(b=>b.textContent==='Ingresos').click()");pg.wait_for_timeout(700)
    pg.evaluate("()=>{st.mes='2026-02';st.sel='2026-02-14';refresh()}");pg.wait_for_timeout(900)
    _v=pg.evaluate("()=>[!!document.querySelector('#mvbar .chip.on')&&document.querySelector('#mvbar .chip.on').textContent,[...document.querySelectorAll('#dayd .mv')].some(x=>/Ayrac/.test(x.textContent)),!!document.querySelector('#dayd .dtot')&&/Ingresos/.test(document.querySelector('#dayd .dtot').textContent)]")
    chk('[ingresos] La vista Ingresos muestra el ingreso del día',_v==['Ingresos',True,True],_v)
    pg.evaluate("()=>[...document.querySelectorAll('#dayd .mv')].find(x=>/Ayrac/.test(x.textContent)).click()");pg.wait_for_timeout(800)
    _b=pg.evaluate("()=>[...document.querySelectorAll('#pov.on #pop .pcf button')].map(b=>b.className+':'+b.textContent)")
    chk('[ingresos] El detalle tiene Cambiar tipo (primario) y Quitar de ingresos (secundario)',_b==['pc1:Cambiar tipo','pc3:Quitar de ingresos'],_b)
    pg.evaluate("()=>document.querySelector('#pov.on #pop .pcf .pc3').click()");pg.wait_for_timeout(700)
    _t=pg.evaluate("(document.querySelector('#pov.on #pop .pt')||{}).textContent")
    pg.evaluate("()=>document.querySelector('#pov.on #pop .pc1').click()");pg.wait_for_timeout(900)
    _q=pg.evaluate("""()=>{const has=()=>(D.I||[]).some(r=>r[4]==='Ayrac Moreno Dick Fernando');const a=has();mergeMails([{id:'inc1',from:'notificaciones@notificacionesbcp.com.pe',subject:'Constancia de recepción de Yapeo a celular BCP',received:'2026-02-14T20:21:00Z',text:'Monto recibido S/ 26.01 Fecha y hora 14 de febrero de 2026 - 03:21 PM Enviado por Ayrac Moreno Dick Fernando ¿No reconoces'}]);return [a,has()]}""")
    chk('[ingresos] "Quitar de ingresos" pide confirmación, lo quita y no vuelve al releer',_t=='Quitar de ingresos' and _q==[False,False],[_t,_q])
    pg.evaluate("()=>{D.I=(D.I||[]).filter(x=>x[4]!=='Empleador Prueba');window.__mvP=0;st.mes='';save();closeAll();refresh()}");pg.wait_for_timeout(500)
    # Registro rápido: el + abre su menú, registra un gasto en efectivo y un ingreso, y los manuales se editan y eliminan
    pg.evaluate("()=>{closeAll();show('res')}");pg.wait_for_timeout(500)
    _f=pg.evaluate("()=>{const f=document.getElementById('fab');if(!f)return null;const r=f.getBoundingClientRect(),cs=getComputedStyle(f);return [Math.round(r.width),Math.round(r.height),cs.borderRadius]}")
    pg.evaluate("()=>document.getElementById('fab').click()");pg.wait_for_timeout(600)
    _m=pg.evaluate("()=>[document.getElementById('fabm').classList.contains('on'),[...document.querySelectorAll('#fabm button span')].map(s=>s.textContent),!!document.querySelector('#fabm button svg')]")
    chk('[registro] El + es redondo y abre Registrar ingreso / Registrar gasto / Escanear comprobante con íconos',_f and _f[0]==_f[1] and _f[2]=='50%' and _m==[True,['Registrar ingreso','Registrar gasto','Escanear comprobante'],True],[_f,_m])
    pg.evaluate("()=>document.querySelectorAll('#fabm button')[1].click()");pg.wait_for_timeout(800)
    pg.fill('#pov.on #pop .qa','18.50');pg.fill('#pov.on #pop input.cc-i >> nth=0','Pollería Prueba')
    _c=pg.evaluate("()=>[document.querySelector('#pov.on #pop .pt').textContent,document.querySelectorAll('#pov.on #pop .qk')[0].querySelectorAll('button:not(.qm) svg').length>=3,!!document.querySelector('#pov.on #pop .qk .qm')]")
    pg.evaluate("()=>{document.querySelector('#pov.on #pop .qk .qm').click()}");pg.wait_for_timeout(500)
    _x=pg.evaluate("()=>document.querySelector('#pov.on #pop .qx').classList.contains('on')&&document.querySelectorAll('#pov.on #pop .qx .qk button').length>0")
    pg.evaluate("()=>{const b=[...document.querySelectorAll('#pov.on #pop .qx .qk button')].find(b=>/Comida/.test(b.textContent));b&&b.click()}");pg.wait_for_timeout(300)
    pg.evaluate("()=>document.querySelector('#pov.on #pop .pcf .pc1').click()");pg.wait_for_timeout(900)
    _g=pg.evaluate("()=>{const r=D.G.find(x=>x[5]==='Pollería Prueba');return r?[r[2],r[3],r[4],/^man:/.test(r[11])]:null}")
    chk('[registro] Registrar gasto: opciones con ícono, "Más" despliega el resto y se guarda en efectivo',_c==['Registrar gasto',True,True] and _x and _g==['Efectivo','Comida y ocio',18.5,True],[_c,_x,_g])
    pg.evaluate("()=>{const r=D.G.find(x=>x[5]==='Pollería Prueba');popup(r,'g')}");pg.wait_for_timeout(800)
    _a=pg.evaluate("()=>[[...document.querySelectorAll('#pov.on #pop .pcf button')].map(b=>b.className+':'+b.textContent),!document.querySelector('#pov.on #pop .ph .px.mb')]")
    pg.evaluate("()=>document.querySelector('#pov.on #pop .pcf .pc3').click()");pg.wait_for_timeout(700)
    pg.evaluate("()=>document.querySelector('#pov.on #pop .pc1').click()");pg.wait_for_timeout(900)
    _d=pg.evaluate("()=>D.G.some(x=>x[5]==='Pollería Prueba')")
    chk('[registro] Un gasto registrado a mano tiene Editar y Eliminar (con confirmación)',_a==[['pc1:Editar','pc3:Eliminar'],True] and _d is False,[_a,_d])
    pg.evaluate("()=>{closeAll();quickForm('i')}");pg.wait_for_timeout(800)
    pg.fill('#pov.on #pop .qa','4500');pg.fill('#pov.on #pop input.cc-i >> nth=0','Empresa Prueba')
    pg.evaluate("()=>document.querySelector('#pov.on #pop .pcf .pc1').click()");pg.wait_for_timeout(900)
    _i=pg.evaluate("()=>{const r=(D.I||[]).find(x=>x[4]==='Empresa Prueba');return r?[r[3],r[5],r[10]]:null}")
    chk('[registro] Registrar ingreso lo guarda como Sueldo',_i==[4500,'Sueldo',1],_i)
    _ls=pg.evaluate("()=>{try{return (JSON.parse(localStorage.getItem('gastos.v1')).I||[]).some(x=>x[4]==='Empresa Prueba')}catch(e){return false}}")
    chk('[registro] Lo registrado queda guardado en el teléfono (sobrevive al recargar)',_ls,_ls)
    pg.evaluate("()=>{closeAll();window.BarcodeDetector=class{constructor(o){}async detect(v){return [{rawValue:'20123456789|03|B001|00000123|4.50|24.50|10/12/2026|1|12345678'}]}};navigator.mediaDevices.getUserMedia=async()=>{const c=document.createElement('canvas');c.width=2;c.height=2;return c.captureStream?c.captureStream():new MediaStream()}}")
    pg.evaluate("()=>scanReceipt()");pg.wait_for_timeout(900)
    _sc=pg.evaluate("()=>[(document.querySelector('#pov.on #pop .pt')||{}).textContent,(document.querySelector('#pov.on #pop .qa')||{}).value]")
    chk('[registro] Escanear comprobante: lee el QR y llega a Registrar gasto con el monto listo',_sc==['Registrar gasto','24.50'],_sc)
    pg.evaluate("()=>closeAll()");pg.wait_for_timeout(300)
    pg.evaluate("()=>delete window.BarcodeDetector");pg.evaluate("()=>scanReceipt()");pg.wait_for_timeout(300)
    _sf=pg.evaluate("()=>(document.querySelector('#pov.on #pop p.note')||{}).textContent")
    pg.wait_for_timeout(1500)
    _sf2=pg.evaluate("()=>[(document.querySelector('#pov.on #pop .pt')||{}).textContent,(document.querySelector('#pov.on #pop .qa')||{}).value]")
    chk('[registro] Escanear comprobante: si el navegador no puede leer QR, avisa y pasa al formulario manual',bool(_sf) and 'no puede leer' in _sf and _sf2==['Registrar gasto',''],[_sf,_sf2])
    pg.evaluate("()=>closeAll()");pg.wait_for_timeout(300)
    pg.evaluate("()=>{closeAll();quickForm('g')}");pg.wait_for_timeout(700)
    _v=[]
    for t in ['12a.5b','1,5','00012.345','-20']:
        pg.fill('#pov.on #pop .qa','');pg.type('#pov.on #pop .qa',t,delay=5);_v.append(pg.input_value('#pov.on #pop .qa'))
    chk('[registro] El monto solo acepta números, un decimal y hasta 2 decimales mientras escribes',_v==['12.5','1.5','12.34','20'],_v)
    pg.evaluate("()=>closeAll()");pg.wait_for_timeout(300)
    pg.evaluate("()=>{quickForm('i')}");pg.wait_for_timeout(700)
    pg.evaluate("()=>[...document.querySelectorAll('#pov.on #pop .qk button')].find(b=>/Otra fecha/.test(b.textContent)).click()");pg.wait_for_timeout(500)
    _o=pg.evaluate("()=>{const B=[...document.querySelectorAll('.qcalp .cal button:not(.e)')];if(B.length<9)return null;return B[8].getBoundingClientRect().left-B[7].getBoundingClientRect().right}")
    chk('[registro] Los días del calendario no se montan unos sobre otros',_o is not None and _o>=2,_o)
    pg.evaluate("()=>{document.querySelector('.qcov')&&document.querySelector('.qcov').click();closeAll()}");pg.wait_for_timeout(300)
    pg.evaluate("()=>{D.I=(D.I||[]).filter(x=>x[4]!=='Empresa Prueba');save();closeAll();refresh()}");pg.wait_for_timeout(400)
    # Sin nombre: se le puede poner nombre a mano desde el detalle
    _n=pg.evaluate("""()=>{const r=D.G.find(x=>x[5]==='Sin nombre');if(!r)return 'no-hay';popup(r,'g');return 'ok'}""");pg.wait_for_timeout(700)
    if _n=='ok':
        pg.evaluate("()=>[...document.querySelectorAll('#pov.on #pop .pb2 .pnm2')].find(b=>b.getAttribute('aria-label')==='Ponerle nombre').click()");pg.wait_for_timeout(700)
        pg.fill('#pov.on #pop input.cc-i','Nombre Prueba');pg.evaluate("()=>document.querySelector('#pov.on #pop .pc1').click()");pg.wait_for_timeout(900)
        _n=pg.evaluate("()=>{const r=D.G.find(x=>x[5]==='Nombre Prueba');if(!r)return 'no-guardo';r[5]='Sin nombre';save();return (JSON.parse(localStorage.getItem('gastos.v1')).G||[]).some(x=>x[5]==='Sin nombre')?'ok':'no-guardo-local'}")
    pg.evaluate("()=>closeAll()");pg.wait_for_timeout(300)
    chk('[nombres] Un movimiento Sin nombre se puede nombrar desde su detalle',_n in('ok','no-hay'),_n)
    # Al salir de "Cambiar nombre"/"Ponerle nombre" habiendo escrito algo, avisa antes de perderlo (igual que
    # Registrar gasto y las categorías); si no escribiste nada, cierra sin molestar, y guardar no dispara el aviso.
    pg.evaluate("""()=>{D.G.push(['2024-02-02','11:00','BCP','Transferencias a terceros',70,'Ana Prueba Aviso','Yape','','nro-av','',0,'mail-av']);save()}""")
    _T="()=>{const p=document.querySelector('#pov.on #pop');return p?((p.querySelector('.pt')||{}).textContent||''):'cerrado'}"
    _abrir="()=>{closeAll();popup(D.G.find(x=>x[11]==='mail-av'),'g')}"
    _av=[]
    pg.evaluate(_abrir);pg.wait_for_timeout(600)
    pg.evaluate("()=>document.querySelector('#pop .pnm2').click()");pg.wait_for_timeout(700);_av.append(pg.evaluate(_T))
    pg.evaluate("()=>closePop()");pg.wait_for_timeout(800);_av.append(pg.evaluate(_T))          # sin escribir: no avisa
    pg.evaluate(_abrir);pg.wait_for_timeout(600)
    pg.evaluate("()=>document.querySelector('#pop .pnm2').click()");pg.wait_for_timeout(700)
    pg.fill('#pov.on #pop input.cc-i','A medias');pg.wait_for_timeout(200)
    pg.evaluate("()=>closePop()");pg.wait_for_timeout(800);_av.append(pg.evaluate(_T))          # con texto: avisa
    pg.evaluate("()=>document.querySelector('#pov.on #pop .pc1').click()");pg.wait_for_timeout(800)
    _av.append(pg.evaluate(_T)+'|'+str(pg.evaluate("()=>{const i=document.querySelector('#pov.on #pop input.cc-i');return i?i.value:null}")))
    pg.evaluate("()=>closePop()");pg.wait_for_timeout(800)
    pg.evaluate("()=>{const b=[...document.querySelectorAll('#pov.on #pop .pcf button')].find(x=>/Salir/.test(x.textContent));b&&b.click()}");pg.wait_for_timeout(900)
    _av.append(pg.evaluate(_T)+'|'+str(pg.evaluate("()=>D.G.find(x=>x[11]==='mail-av')[5]")))   # salir sin guardar
    pg.evaluate("()=>{closeAll();D.G=D.G.filter(x=>x[11]!=='mail-av');save();try{refresh()}catch(e){}}");pg.wait_for_timeout(400)
    chk('[nombres] Salir sin guardar avisa solo si escribiste, y "Seguir editando" conserva el texto',
        _av==['Ponerle nombre','S/ 70.00','Cambios sin guardar','Ponerle nombre|A medias','S/ 70.00|Ana Prueba Aviso'],_av)
    # Lápiz de renombrar: va siempre en la tarjeta "Llega a" (pb2), en Gastos y en Ingresos por igual,
    # nunca en la de la izquierda; y nunca sobre un banco ya identificado (solo sobre personas o destinos
    # sin nombre, que en Ingresos ofrecen "Ponerle nombre" en vez de "Cambiar nombre")
    pg.evaluate("""()=>{
        D.G.push(['2024-01-01','10:00','BCP','Transferencias a terceros',50,'Juan Prueba Lápiz','Yape','','lapiz-nro-g','',0,'lapiz-id-g']);
        D.I.push(['2024-01-01','10:00','BCP',50,'Maria Prueba Lápiz','Otros ingresos','acc','','lapiz-id-i1','',0]);
        D.I.push(['2024-01-01','10:05','BCP',50,'BBVA','Otros ingresos','acc','','lapiz-id-i2','',0])
    }""")
    _lp=pg.evaluate("""()=>{
        const g=D.G.find(x=>x[11]==='lapiz-id-g');popup(g,'g');
        const r=[document.querySelector('#pop .pb2 .pnm2')?.getAttribute('aria-label')||null,!!document.querySelector('#pop .pb1 .pnm2')];
        closeAll();
        const i=D.I.find(x=>x[8]==='lapiz-id-i1');popup(i,'i');
        r.push(document.querySelector('#pop .pb2 .pnm2')?.getAttribute('aria-label')||null,!!document.querySelector('#pop .pb1 .pnm2'));
        closeAll();
        const i2=D.I.find(x=>x[8]==='lapiz-id-i2');popup(i2,'i');
        r.push(document.querySelector('#pop .pb2 .pnm2')?.getAttribute('aria-label')||null);
        closeAll();
        return r;
    }""")
    pg.evaluate("""()=>{D.G=D.G.filter(x=>x[11]!=='lapiz-id-g');D.I=D.I.filter(x=>!['lapiz-id-i1','lapiz-id-i2'].includes(x[8]));save();refresh()}""")
    chk('[lápiz] Renombrar: siempre en la tarjeta "Llega a" (gastos e ingresos), nunca en la otra ni sobre un banco identificado',_lp==['Cambiar nombre',False,'Cambiar nombre',False,'Ponerle nombre'],_lp)
    pg.evaluate("closeAll()");pg.evaluate("show('res')");pg.wait_for_timeout(600)
    pg.evaluate("[...document.querySelectorAll('#hoybar .chip')].find(b=>b.textContent==='Ingresos').click()");pg.wait_for_timeout(300)
    pg.evaluate("show('mov')");pg.wait_for_timeout(600);_a=pg.evaluate("(document.querySelector('#mvbar .chip.on')||{}).textContent")
    pg.evaluate("[...document.querySelectorAll('#mvbar .chip')].find(b=>b.textContent==='Cuentas propias').click()");pg.wait_for_timeout(300)
    pg.evaluate("show('res')");pg.wait_for_timeout(600);_b=pg.evaluate("(document.querySelector('#hoybar .chip.on')||{}).textContent")
    pg.evaluate("[...document.querySelectorAll('#hoybar .chip')].find(b=>b.textContent==='Gastos').click()");pg.wait_for_timeout(300)
    chk('[selector] Gastos/Ingresos/Cuentas propias se mantiene entre Hoy y Movimientos',[_a,_b]==['Ingresos','Cuentas propias'],[_a,_b])
    # Todos los campos de escritura usan el color de la paleta al escribir (nunca el anillo del navegador), sea cual sea su tipo
    pg.evaluate("closeAll()");pg.wait_for_timeout(400);pg.evaluate("()=>quickForm('g')");pg.wait_for_timeout(700)
    pg.evaluate("(()=>{const q=document.querySelector('#pop input[type=search]');if(q)q.style.display=''})()")
    _f=pg.evaluate("""(()=>{const c=getComputedStyle(document.body).getPropertyValue('--c').trim(),toRgb=x=>{const d=document.createElement('i');d.style.color=x;document.body.appendChild(d);const v=getComputedStyle(d).color;d.remove();return v},cc=toRgb(c),bad=[];document.querySelectorAll('#pop input:not(.qa):not([type=range]):not([type=file])').forEach(e=>{e.focus();const s=getComputedStyle(e);if(s.outlineStyle!=='none'||s.borderTopColor!==cc||!/inset/.test(s.boxShadow))bad.push(e.type+':'+(e.placeholder||''))});return bad})()""")
    pg.evaluate("closeAll()");pg.wait_for_timeout(400)
    chk('[paleta] Todos los campos de escritura del registro usan el color de la paleta al escribir',_f==[],_f)
    pg.evaluate("closeAll()");pg.evaluate("show('pro')");pg.wait_for_timeout(800)
    _r=pg.evaluate("(()=>{const s=[...document.querySelectorAll('#ct-box .sec')].find(x=>/Por dónde pas/.test(x.textContent));if(!s)return 'sin sección';const r=s.querySelector('.cc-r');const n=parseInt((r.innerText.match(/(\\d+) traspaso/)||[])[1]||'0');r.click();return n})()");pg.wait_for_timeout(900)
    _d=pg.evaluate("document.getElementById('dr').classList.contains('on')?parseInt((document.querySelector('#db .dtot').innerText.match(/(\\d+) movimiento/)||[])[1]||'-1'):null");pg.evaluate("closeAll()");pg.wait_for_timeout(300)
    chk('[cuentas] Tocar una ruta de "Por dónde pasa tu dinero" abre sus traspasos',_r=='sin sección' or _r==_d,[_r,_d])
    # Todo lo editable tiene que pedir la copia a la nube al guardarse. Las metas y la meta del mes viven
    # fuera del bloque principal y se quedaban solo en el dispositivo donde las editabas, así que aquí se
    # comprueba acción por acción, contando las llamadas reales a cloudPush.
    _sync=pg.evaluate("""()=>{
      const snap=JSON.stringify(D),mt=JSON.stringify(MT),mes=localStorage.getItem('meta');
      let n=0;const orig=window.cloudPush;window.cloudPush=function(){n++;return orig.apply(this,arguments)};
      const probar=f=>{n=0;try{f()}catch(e){return 'error'}return n>0?'sube':'NO SUBE'};
      const out={
        categoria:probar(()=>{D.G[0][3]='Comida';save()}),
        nombre:probar(()=>{D.G[0][5]='Nombre Prueba';save()}),
        confirmar:probar(()=>{D.conf=D.conf||{};D.conf.__p='y';save()}),
        limite:probar(()=>{MT.cats.__p=300;saveMT()}),
        metaAhorro:probar(()=>{MT.goals.push({n:'__p',obj:500,sav:0});saveMT()}),
        ahorro:probar(()=>{const g=MT.goals.find(x=>x.n==='__p');if(g)g.sav+=100;saveMT()}),
        metaDelMes:probar(()=>setMeta(st.meta+500))};
      window.cloudPush=orig;
      D=JSON.parse(snap);MT=JSON.parse(mt);if(mes)localStorage.setItem('meta',mes);
      try{localStorage.setItem('gastos.metas',mt);save();refresh()}catch(e){}
      return out}""")
    chk('[nube] Cada cambio editable pide la copia a OneDrive (metas y meta del mes incluidas)',
        all(v=='sube' for v in _sync.values()),_sync)
    # Al bajar la copia, metas y meta del mes se adoptan solo si el cambio de la nube es más nuevo que el de
    # este dispositivo: antes el que ya tenía metas ignoraba para siempre las del otro.
    _mrg=pg.evaluate("""()=>{
      const snap=JSON.stringify(D),mt=JSON.stringify(MT),mes=localStorage.getItem('meta'),mts=localStorage.getItem('meta.ts');
      MT={cats:{},goals:[{n:'Mia',obj:500,sav:0}],ts:1000};localStorage.setItem('gastos.metas',JSON.stringify(MT));
      applyCloud({G:D.G,metas:{cats:{},goals:[{n:'Mia',obj:500,sav:0},{n:'De la nube',obj:900,sav:0}],ts:2000}},true);
      const nueva=MT.goals.map(g=>g.n).join(',');
      applyCloud({G:D.G,metas:{cats:{},goals:[{n:'Vieja',obj:100,sav:0}],ts:500}},true);
      const vieja=MT.goals.map(g=>g.n).join(',');
      localStorage.setItem('meta',2000);localStorage.setItem('meta.ts',1000);
      applyCloud({G:D.G,meta:3500,metaTs:2000},true);const mNueva=localStorage.getItem('meta');
      applyCloud({G:D.G,meta:9999,metaTs:1500},true);const mVieja=localStorage.getItem('meta');
      D=JSON.parse(snap);MT=JSON.parse(mt);localStorage.setItem('gastos.metas',mt);
      if(mes)localStorage.setItem('meta',mes);if(mts)localStorage.setItem('meta.ts',mts);else localStorage.removeItem('meta.ts');
      try{st.meta=+(mes||st.meta);save();refresh()}catch(e){}
      return [nueva,vieja,mNueva,mVieja]}""")
    chk('[nube] Metas y meta del mes: gana el cambio más nuevo y el más viejo no pisa al actual',
        _mrg==['Mia,De la nube','Mia,De la nube','3500','3500'],_mrg)
    # Al volver a la app debe releer la copia de OneDrive (si no, una pestaña abierta se queda con lo de hace
    # rato cuando cambiaste algo en el otro dispositivo), pero espaciado para no pedirla a cada rato.
    _vis=pg.evaluate("""()=>{let n=0;const o=window.cloudSync;window.cloudSync=function(){n++;return};
      window.__vsync=0;
      document.dispatchEvent(new Event('visibilitychange'));const uno=n;
      document.dispatchEvent(new Event('visibilitychange'));const dos=n;
      window.__vsync=0;document.dispatchEvent(new Event('visibilitychange'));const tres=n;
      window.cloudSync=o;return [uno,dos,tres]}""")
    chk('[nube] Al volver a la app vuelve a leer la copia de OneDrive, sin pedirla repetidamente',_vis==[1,1,2],_vis)
    # La imagen que se comparte no puede tener zonas transparentes: las apps que no manejan transparencia
    # (WhatsApp, varias galerías) pintan de negro las esquinas redondeadas.
    pg.evaluate("""()=>{closeAll();const r=(D.G||[])[0];if(r)popup(r,'g')}""");pg.wait_for_timeout(700)
    _img=pg.evaluate("""async ()=>{
      const b=document.querySelector('#pop .px.shr');if(!b)return 'sin boton';
      const orig=HTMLCanvasElement.prototype.toBlob;let cv=null;
      HTMLCanvasElement.prototype.toBlob=function(){cv=this};
      b.click();await new Promise(r=>setTimeout(r,1200));
      HTMLCanvasElement.prototype.toBlob=orig;
      if(!cv)return 'sin imagen';
      const g=cv.getContext('2d'),w=cv.width,h=cv.height,p=(x,y)=>g.getImageData(x,y,1,1).data[3];
      return [p(1,1),p(w-2,1),p(1,h-2),p(w-2,h-2)].join(',')}""")
    pg.evaluate("()=>closeAll()");pg.wait_for_timeout(400)
    chk('[compartir] La imagen sale con el fondo relleno, sin esquinas transparentes',_img=='255,255,255,255',_img)
    # El gráfico de Hoy se elige en Ajustes: "Actual" (por defecto) arma la tarjeta de siempre y "Medidor"
    # dibuja el semicírculo del mes. Cambiar la meta desde el medidor debe actualizarlo sin rehacer la pantalla.
    _gf=pg.evaluate("""()=>{const out={};
      const ver=()=>{const c=document.querySelector('#hoy .hb1');return c?(c.querySelector('svg .gv')?'medidor':(c.querySelector('.hb1n')?'actual':'?')):'sin tarjeta'};
      try{localStorage.setItem('hoy.graf','actual')}catch(e){}; show('res'); out.pordefecto=ver();
      /* se cambia desde Ajustes, como lo hace el usuario, no tocando el guardado a mano */
      closeAll();openCfg(0,'ajustes');
      const fila=[...document.querySelectorAll('#pov.on #pop .ajs-opt')].find(x=>x.firstChild&&x.firstChild.textContent==='Hoy');
      out.filaEnAjustes=!!fila;
      if(fila){const b=[...fila.querySelectorAll('button')].find(x=>x.textContent==='Medidor');b&&b.click()}
      closeAll(); show('res'); out.medidor=ver();
      const metaAntes=document.querySelector('#hoy .hb1 .gg').textContent;
      const nodo=document.querySelector('#hoy .hb1');
      document.querySelector('#hoy .hb1 .hb1k').click();
      document.querySelectorAll('#hoy .hb1 .step button')[1].click();
      out.metaSube=document.querySelector('#hoy .hb1 .gg').textContent!==metaAntes;
      out.sinRehacer=document.querySelector('#hoy .hb1')===nodo;
      document.querySelectorAll('#hoy .hb1 .step button')[0].click();
      try{localStorage.setItem('hoy.graf','actual')}catch(e){}; show('res');
      out.vuelve=ver();
      /* las etiquetas de los extremos no deben quedar debajo del trazo del medidor */
      try{localStorage.setItem('hoy.graf','medidor')}catch(e){}; show('res');
      {const sv=document.querySelector('#hoy .hb1 svg'),tx=[...sv.querySelectorAll('text')].filter(t=>/^S\//.test(t.textContent.trim())&&!t.classList.contains('gv'));
       const arco=sv.querySelector('path').getBoundingClientRect();
       out.sinSolape=tx.length>0&&tx.every(t=>t.getBoundingClientRect().top>=arco.bottom-1)}
      try{localStorage.setItem('hoy.graf','actual')}catch(e){}; show('res');
      return out}""")
    chk('[Hoy] El gráfico se elige en Ajustes y el medidor se actualiza al cambiar la meta',
        _gf=={'pordefecto':'actual','filaEnAjustes':True,'medidor':'medidor','metaSube':True,'sinRehacer':True,'vuelve':'actual','sinSolape':True},_gf)
    # "Cambiar meta" debe abrirse y cerrarse con animación, no aparecer de golpe: a mitad del gesto la fila
    # tiene que estar a media altura, no en 0 ni en su alto final.
    _an=pg.evaluate("""async ()=>{window.__metaOpen=0;show('res');const H=()=>Math.round(document.querySelector('#hoy .hb1e').getBoundingClientRect().height);
      const esperar=ms=>new Promise(r=>setTimeout(r,ms));
      const k=document.querySelector('#hoy .hb1 .hb1k');if(!k)return 'sin boton';
      const cerrado=H();k.click();await esperar(90);const medio=H();await esperar(500);const abierto=H();
      k.click();await esperar(90);const medioCierre=H();await esperar(500);const final=H();
      return {cerrado,abierto,final,abriendo:medio>2&&medio<abierto,cerrando:medioCierre>2&&medioCierre<abierto}}""")
    chk('[Hoy] "Cambiar meta" se abre y se cierra con animación suave',
        isinstance(_an,dict) and _an.get('cerrado')==0 and _an.get('final')==0 and _an.get('abierto')>40 and _an.get('abriendo') and _an.get('cerrando'),_an)
    # El medidor es interactivo: al abrir la app el arco se dibuja solo una vez (no cada vez que se vuelve a Hoy)
    # y al tocarlo abre el mismo detalle del ritmo que el enlace "A este ritmo".
    _gi=pg.evaluate("""async ()=>{const out={};const esperar=ms=>new Promise(r=>setTimeout(r,ms));
      try{localStorage.setItem('hoy.graf','medidor')}catch(e){}
      window.__gfill=0;show('res');
      const arco=()=>document.querySelector('#hoy .hb1 .gf');
      const dib=()=>parseFloat(arco().getAttribute('stroke-dasharray'))||0;
      /* recién empieza: lo dibujado tiene que ser menor que al terminar */
      await esperar(90);const alEmpezar=dib();
      await esperar(1100);const alFinal=dib();
      out.seDibuja=alEmpezar<alFinal;
      show('mov');show('res');await esperar(120);
      out.noRepite=Math.abs(dib()-alFinal)<1e-6;
      const zona=document.querySelector('#hoy .hb1 .gsv');
      out.esTocable=!!zona&&zona.getAttribute('role')==='button';
      if(zona)zona.click();
      await esperar(500);
      const m=document.querySelector('#msc');
      out.abreRitmo=!!m&&/ritmo/i.test(m.textContent||'');
      closeAll();await esperar(400);
      try{localStorage.setItem('hoy.graf','actual')}catch(e){};show('res');
      return out}""")
    chk('[Hoy] El medidor se dibuja al abrir la app y al tocarlo muestra el detalle del ritmo',
        _gi=={'seDibuja':True,'noRepite':True,'esTocable':True,'abreRitmo':True},_gi)
    # Al abrir la app, el punto sube montado en la punta del arco: no aparece puesto al final.
    _an=pg.evaluate("""async ()=>{const esp=ms=>new Promise(r=>setTimeout(r,ms));
      localStorage.setItem('hoy.graf','medidor');window.__gfill=0;show('res');
      const pos=[];for(let i=0;i<12;i++){await esp(60);const g=document.querySelector('#hoy .hb1 .gm');if(g)pos.push(+(+g.getAttribute('cx')).toFixed(0))}
      await esp(500);const g=document.querySelector('#hoy .hb1 .gm'),f=document.querySelector('#hoy .hb1 .gf');
      const cx=+(+g.getAttribute('cx')).toFixed(0),dib=parseFloat(f.getAttribute('stroke-dasharray'));
      /* la punta del arco, con la media línea redondeada que se descuenta al dibujar */
      const GR=118,pm=Math.min(1,dib+9/(Math.PI*GR)),tip=Math.round(150+GR*Math.cos(Math.PI*(1-pm)));
      localStorage.setItem('hoy.graf','actual');show('res');await esp(200);
      return {recorre:new Set(pos).size>=4,empiezaAtras:pos[0]<cx-20,terminaEnLaPunta:Math.abs(cx-tip)<=3}}""")
    chk('[Hoy] El punto del medidor sube con la punta del arco, no aparece puesto al final',
        _an=={'recorre':True,'empiezaAtras':True,'terminaEnLaPunta':True},_an)

    # El punto del medidor va en la punta del arco y dice cuánto llevas, con el tooltip propio de la app,
    # sin abrir el detalle del ritmo (ese es el arco).
    _gt=pg.evaluate("""async ()=>{const out={};const esperar=ms=>new Promise(r=>setTimeout(r,ms));
      try{localStorage.setItem('hoy.graf','medidor')}catch(e){};show('res');await esperar(200);
      const p=document.querySelector('#hoy .hb1 .gmh'),t=document.getElementById('tip');
      out.hayPunto=!!p;
      if(p)p.dispatchEvent(new MouseEvent('click',{bubbles:true}));
      await esperar(200);
      out.sale=!!t&&getComputedStyle(t).display==='block';
      out.explica=!!t&&/llevas.*meta/i.test(t.textContent||'');
      out.dentroDePantalla=!!t&&t.getBoundingClientRect().right<=window.innerWidth&&t.getBoundingClientRect().left>=0;
      const m=document.querySelector('#msc');
      out.noAbreLaHoja=!(m&&m.className.indexOf('on')>=0);
      if(p)p.dispatchEvent(new MouseEvent('click',{bubbles:true}));
      await esperar(200);
      out.seCierra=!!t&&getComputedStyle(t).display==='none';
      try{localStorage.setItem('hoy.graf','actual')}catch(e){};show('res');
      return out}""")
    chk('[Hoy] El punto del medidor dice cuánto llevas y no abre el detalle',
        _gt=={'hayPunto':True,'sale':True,'explica':True,'dentroDePantalla':True,'noAbreLaHoja':True,'seCierra':True},_gt)
    # El ícono de información junto a "A este ritmo" explica el mes en palabras, en las dos tarjetas de Hoy,
    # y la ventana de números incluye cuánto se puede gastar al día para llegar a la meta.
    _ri=pg.evaluate("""async ()=>{const out={};const esperar=ms=>new Promise(r=>setTimeout(r,ms));
      const ico=()=>document.querySelectorAll('#hoy .hb1 [aria-label=\"Qué significa\"]');
      try{localStorage.setItem('hoy.graf','actual')}catch(e){};show('res');await esperar(200);
      out.enActual=ico().length;
      ico()[0].click();await esperar(500);
      const m=document.querySelector('#msc');
      out.titulo=m?(m.querySelector('.pt')||{}).textContent:'sin ventana';
      out.frases=m?m.querySelectorAll('p').length:0;
      out.diceAlDia=!!m&&/al día/.test(m.textContent||'');
      const b=m?[...m.querySelectorAll('button')].find(x=>x.textContent==='Entendido'):null;
      out.tieneEntendido=!!b;if(b)b.click();await esperar(500);
      out.cierra=!document.querySelector('#msh.on');
      try{localStorage.setItem('hoy.graf','medidor')}catch(e){};show('res');await esperar(200);
      out.enMedidor=ico().length;
      document.querySelector('#hoy .hb1 .hb1q').click();await esperar(500);
      const n=document.querySelector('#msc');
      out.filaEnLista=!!n&&/Para llegar a tu meta/.test(n.textContent||'');
      closeAll();await esperar(400);
      try{localStorage.setItem('hoy.graf','actual')}catch(e){};show('res');
      return out}""")
    chk('[Hoy] El ícono de información cuenta el mes en palabras y la lista incluye el gasto diario para la meta',
        _ri=={'enActual':1,'enMedidor':1,'titulo':'Cómo vas este mes','frases':3,'diceAlDia':True,
              'tieneEntendido':True,'cierra':True,'filaEnLista':True},_ri)
    # La hora se muestra siempre en formato de 12 horas: corta en la lista (donde la columna es angosta)
    # y completa en el resto; en la lista la fecha lleva el año.
    _hr=pg.evaluate("""async ()=>{const out={};const esperar=ms=>new Promise(r=>setTimeout(r,ms));
      show('mov');await esperar(700);
      const tm=document.querySelector('.mv .tm');
      const b=tm?tm.querySelector('b'):null,sp=tm?tm.querySelector('span'):null;
      out.horaCorta=!!b&&/^\\d{1,2}:\\d{2} (am|pm)$/.test(b.textContent.trim());
      out.enUnaLinea=!!b&&b.getBoundingClientRect().height<=26;
      out.fechaConAnio=!!sp&&/^\\d{2}\\/\\d{2}\\/\\d{4}$/.test(sp.textContent.trim());
      out.sinHora24=![...document.querySelectorAll('.mv .tm b')].some(x=>/^(1[3-9]|2[0-3]):/.test(x.textContent.trim()));
      (tm.closest('[class]')||tm).click();await esperar(800);
      const pd=document.querySelector('#pop .pd');
      out.detalleLargo=!!pd&&/\\d{1,2}:\\d{2} (a|p)\\. m\\./.test(pd.textContent||'');
      closeAll();await esperar(400);show('res');
      return out}""")
    chk('[hora] Se muestra en 12 horas en toda la app y la lista trae el año',
        _hr=={'horaCorta':True,'enUnaLinea':True,'fechaConAnio':True,'sinHora24':True,'detalleLargo':True},_hr)
    # El punto del medidor sigue la paleta elegida, sea cual sea, y no un color fijo.
    _pc=pg.evaluate("""async ()=>{const out={};const esperar=ms=>new Promise(r=>setTimeout(r,ms));
      try{localStorage.setItem('hoy.graf','medidor')}catch(e){};show('res');await esperar(300);
      const col=()=>{const m=document.querySelector('#hoy .hb1 .gm');return m?getComputedStyle(m).stroke:''};
      const pal=()=>getComputedStyle(document.documentElement).getPropertyValue('--c').trim();
      const mismo=()=>{const c=col(),p=pal();const n=s=>s.replace(/\\s/g,'').toLowerCase();
        const rgb=s=>{const m=/rgba?\\((\\d+),(\\d+),(\\d+)/.exec(s);return m?m[1]+','+m[2]+','+m[3]:n(s)};
        const d=document.createElement('span');d.style.color=p;document.body.append(d);
        const ref=rgb(getComputedStyle(d).color);d.remove();return rgb(c)===ref};
      out.conPaleta1=mismo();
      const an=(window.PAL||[]).length;
      try{localStorage.setItem('pal','3')}catch(e){};document.documentElement.style.setProperty('--c',(window.PAL||['#2f6fd6'])[3]||'#d4537e');
      await esperar(300);show('res');await esperar(300);
      out.conPaleta2=mismo();
      document.documentElement.style.removeProperty('--c');
      try{localStorage.setItem('pal','2')}catch(e){};show('res');await esperar(200);
      try{localStorage.setItem('hoy.graf','actual')}catch(e){};show('res');
      return out}""")
    chk('[Hoy] El aro del punto del medidor usa el color de la paleta elegida',
        _pc=={'conPaleta1':True,'conPaleta2':True},_pc)
    # El arco del medidor acaba donde dice el gasto (la punta redondeada no se come lo que falta),
    # y el ícono de información queda alineado con el enlace en las dos tarjetas de Hoy.
    _ar=pg.evaluate("""async ()=>{const out={};const esperar=ms=>new Promise(r=>setTimeout(r,ms));
      const metaAnt=st.meta;setMeta(8000);
      try{localStorage.setItem('hoy.graf','medidor')}catch(e){};show('res');await esperar(900);
      const f=document.querySelector('#hoy .hb1 .gf');
      const dib=parseFloat(f.getAttribute('stroke-dasharray'));
      const pm=Math.min(1,(window.__tot||0)/8000);
      out.quedaEspacio=dib<0.99;
      const des=()=>{const l=document.querySelector('#hoy .hb1 .hb1d'),i=document.querySelector('#hoy .hb1 [aria-label=\"Qué significa\"]');
        if(!l||!i)return 99;const a=l.getBoundingClientRect(),b=i.getBoundingClientRect();
        return Math.abs((b.top+b.bottom)/2-(a.top+a.bottom)/2)};
      out.alineadoMedidor=des()<=1.5;
      out.colorDePaleta=!/rgb\\(209, 67, 47\\)/.test(getComputedStyle(document.querySelector('#hoy .hb1 .hb1d')).color);
      try{localStorage.setItem('hoy.graf','actual')}catch(e){};show('res');await esperar(600);
      out.alineadoActual=des()<=1.5;
      setMeta(metaAnt);show('res');
      return out}""")
    chk('[Hoy] El arco deja ver lo que falta y el ícono queda alineado con el enlace',
        _ar=={'quedaEspacio':True,'alineadoMedidor':True,'colorDePaleta':True,'alineadoActual':True},_ar)
    # El detalle de un gasto cierra con el botón primario estándar (no con el del selector de categorías)
    # y el estado de los datos refleja la relectura real de descripciones.
    _bt=pg.evaluate("""async ()=>{const out={};const esperar=ms=>new Promise(r=>setTimeout(r,ms));
      closeAll();await esperar(300);popup(D.G[0],'g');await esperar(700);
      const b=[...document.querySelectorAll('#pop button')].find(x=>/Cambiar categoría/.test(x.textContent));
      out.esSecundario=!!b&&b.className==='pc3';
      out.enPiePropio=!!b&&!!b.closest('.pcf');
      if(b)b.click();await esperar(800);
      const p=document.querySelector('#pov.on #pop .pt');
      out.abreCategorias=!!p&&/categoría/i.test(p.textContent||'');
      closeAll();await esperar(400);show('res');
      try{localStorage.removeItem(window.REC_KEY||'rec.v12')}catch(e){}
      out.pendienteSinMarca=!healthInfo().recOk;
      try{localStorage.setItem(window.REC_KEY||'rec.v12','1')}catch(e){}
      out.alDiaConMarca=healthInfo().recOk;
      return out}""")
    chk('[detalle] Cambiar categoría usa el botón secundario y el estado de datos sigue la relectura real',
        _bt=={'esSecundario':True,'enPiePropio':True,'abreCategorias':True,'pendienteSinMarca':True,'alDiaConMarca':True},_bt)
    # Un envío a celular queda con su medio real aunque el correo no diga a qué banco fue;
    # una transferencia a cuenta cuyo correo no trae el banco sí sigue como "Entidad financiera".
    _ec=pg.evaluate("""()=>{const out={};
      const cel='Hola Rubén Guillermo Por tu seguridad, te enviamos los datos de tu operación. Operación realizada: Enviar a celular Monto S/ 60.00 Enviado a Elsy Elizabeth Anton Callirgos *** ***535 Destino Entidad Financiera Fecha y Hora 09/12/2026 - 19:46 Comisión Gratis Nro. de Operación 375455783';
      const a=SYNC.parseMail({id:'c1',subject:'Realizaste una operación',from:'no-reply@operaciones.agora.pe',received:'2026-12-10T00:46:00Z',text:cel});
      out.medioCelular=a&&a.row?a.row.medio:'no lo leyó';
      out.destinoPersona=a&&a.row?a.row.destino:'';
      const bco='Hola Realizaste una operación Operación realizada: Enviar a celular Monto S/ 20.00 Enviado a Juan Perez *** ***123 Destino Interbank Fecha y Hora 09/12/2026 - 10:00 Comisión Gratis Nro. de Operación 1';
      const b=SYNC.parseMail({id:'c2',subject:'Realizaste una operación',from:'no-reply@operaciones.agora.pe',received:'2026-12-10T00:46:00Z',text:bco});
      out.respetaElBanco=b&&b.row?b.row.medio:'';
      const bcp='Transferencia exitosa 9 de Diciembre de 2026 - 10:33 AM Monto enviado S/ 150.00 Enviado a Hebert Daniel La Rosa Ferre ****7788 Desde Cuenta Soles ****6090 Mensaje Pago Banco destino Interbank Moneda Soles Comisión S/ 0.00 Número de operación 998877';
      const c=SYNC.parseMail({id:'c3',subject:'Transferencia a Otros Bancos',from:'notificaciones@notificacionesbcp.com.pe',received:'2026-12-09T15:33:00Z',text:bcp});
      out.bcpTomaElBanco=c&&c.row?c.row.medio:'';
      out.bcpDestinoPersona=c&&c.row?c.row.destino:'';
      return out}""")
    chk('[correos] El envío a celular guarda su medio real y el BCP toma el banco de destino',
        _ec=={'medioCelular':'Celular','destinoPersona':'Elsy Elizabeth Anton Callirgos','respetaElBanco':'Interbank',
              'bcpTomaElBanco':'Interbank','bcpDestinoPersona':'Hebert Daniel La Rosa Ferre'},_ec)
    # Cuando el correo no nombra el banco pero sí trae la cuenta de destino con sus 20 dígitos,
    # los tres primeros dicen a qué entidad fue (registro de códigos del BCRP).
    _cci=pg.evaluate("""()=>{const P=(s,f,t)=>{const x=SYNC.parseMail({id:'x',subject:s,from:f,received:'2026-12-10T00:00:00Z',text:t});return x&&x.row?x.row.medio:'no lo leyó'};
      return {
       interbank:P('Constancia de transferencia','servicioalcliente@netinterbank.com.pe','Constancia de transferencia Código de operación: 00891062 Fecha y hora: 30 Oct 2026 07:43 PM Cuenta a cargo: Cuenta Simple 898 3400783979 Cuenta destino: Inmobiliaria San Andres S A C 00231000181407308213 Tipo de operación: Transferencia inmediata Moneda y monto: S/ 138.00 Comisión S/ 0.00'),
       falabella:P('Has realizado una transferencia','notificaciones@pe.notificaciones.bancofalabella.com','Has realizado una transferencia Moviste S/ 80.00 Desde Cuenta Sueldo Número de cuenta 123456789 Hacia Maria Lopez Número de cuenta 00900100012345678901 Fecha 09/12/2026 Hora 11:20 Número de operación 5544'),
       comprobante:P('Comprobante de transferencia','notificaciones@pe.notificaciones.bancofalabella.com','Comprobante de transferencia Monto de transferencia S/ 45.00 Fecha 2026-12-09T00:00 Hora 09:15 Destinatario Luis Diaz CCI 01111000123456789012 Cuenta Cargo Cuenta Sueldo Nro. de cuenta 123 Nro. de operación 7788 Comisión S/ 0.00'),
       sinCCI:P('Constancia de transferencia','servicioalcliente@netinterbank.com.pe','Constancia de transferencia Código de operación: 00891064 Fecha y hora: 30 Oct 2026 07:43 PM Cuenta a cargo: Cuenta Simple 898 3400783979 Cuenta destino: Juan Perez 12345678 Tipo de operación: Transferencia inmediata Moneda y monto: S/ 20.00')}}""")
    chk('[correos] La cuenta de destino identifica el banco cuando el correo no lo nombra',
        _cci=={'interbank':'BCP','falabella':'Scotiabank','comprobante':'BBVA','sinCCI':'Entidad financiera'},_cci)
    # Las constancias de Interbank vienen en dos plantillas ("Cuenta destino" y "Destinatario") y a veces
    # el monto va al final con texto detrás: las dos se leen y ninguna queda sin reconocer.
    _ib=pg.evaluate("""()=>{const P=t=>{const x=SYNC.parseMail({id:'i',subject:'Constancia de transferencia',from:'servicioalcliente@netinterbank.com.pe',received:'2026-10-05T16:16:00Z',text:t});
        if(!x)return 'no lo leyó';if(x.unrec)return 'sin reconocer';return x.row.tipo+'|'+x.row.monto+'|'+(x.row.destino||'')};
      return {
       destinatario:P('Hola RUBEN, te enviamos tu Constancia de transferencia Código de operación 02464876 Fecha y hora 05 Oct 2026 11:16 AM Cuenta cargo Cuenta Simple Soles 898 3400783979 Destinatario AYRA HID** EST** LIS** 8983166102040 Moneda y monto S/ 900.00 Descarga tu constancia Interbank'),
       cuentaDestino:P('Constancia de transferencia Código de operación: 00891062 Fecha y hora: 30 Oct 2026 07:43 PM Cuenta a cargo: Cuenta Simple 898 3400783979 Cuenta destino: Inmobiliaria San Andres S A C 00231000181407308213 Tipo de operación: Transferencia inmediata Moneda y monto: S/ 138.00 Comisión S/ 0.00'),
       propia:P('Constancia de transferencia Código de operación 1 Fecha y hora 30 Oct 2026 07:43 PM Cuenta cargo Cuenta Simple 898 3400783979 Destinatario Cuenta Simple Soles 898 1234567890 Moneda y monto S/ 50.00 Descarga tu constancia')}}""")
    chk('[correos] Las dos plantillas de constancia de Interbank se leen completas',
        _ib=={'destinatario':'gasto|900|AYRA HID** EST** LIS**','cuentaDestino':'gasto|138|Inmobiliaria San Andres S A C','propia':'propia|50|Cuenta Simple Soles 898'},_ib)
    # Mientras los correos se están leyendo, el estado de datos lo dice en vez de pedir que los leas,
    # y al terminar la fila se actualiza sola.
    _ly=pg.evaluate("""async ()=>{const out={};const esperar=ms=>new Promise(r=>setTimeout(r,ms));
      try{localStorage.removeItem(window.REC_KEY||'rec.v15')}catch(e){}
      const b=document.getElementById('upd');
      const fila=()=>{const f=document.querySelector('#pov.on #pop [data-k=\"Descripciones\"]');return f?f.textContent.replace(/\\s+/g,' ').trim():'no está'};
      healthSheet();await esperar(500);
      /* ya no invita a tocar: la relectura la dispara el botón Actualizar */
      out.quieto=/Relectura pendiente/.test(fila())&&!/Toca para leerlas/.test(fila());
      closePop();await esperar(400);
      b.dataset.busy=1;healthSheet();await esperar(500);
      out.leyendo=/Leyéndolas ahora/.test(fila());
      out.sinInvitacion=!/Toca para leerlas/.test(fila());
      out.sinFlecha=!document.querySelector('#pov.on #pop [data-k=\"Descripciones\"] .ajs-ch');
      delete b.dataset.busy;await esperar(2200);
      out.vuelveSolo=/Relectura pendiente/.test(fila());
      closePop();await esperar(400);
      return out}""")
    chk('[datos] Mientras se leen los correos el estado lo dice y no pide volver a leerlos',
        _ly=={'quieto':True,'leyendo':True,'sinInvitacion':True,'sinFlecha':True,'vuelveSolo':True},_ly)
    # El pago con QR del BCP se lee como gasto, con el mismo formato que el yapeo, y el yapeo no cambia.
    _qr=pg.evaluate("""()=>{const P=(s,t)=>{const x=SYNC.parseMail({id:'q',subject:s,from:'notificaciones@notificacionesbcp.com.pe',received:'2026-12-16T00:08:00Z',text:t});
        if(!x)return 'no lo leyó';if(x.unrec)return 'sin reconocer';return x.row.tipo+'|'+x.row.monto+'|'+x.row.destino+'|'+(x.row.medio||'')};
      return {
       qr:P('Pago con QR','Pago con QR Monto enviado S/ 4.00 Fecha y hora 15 de diciembre de 2026 - 07:08 PM Enviado a Delia R Pirgo E. Destino Yape Desde Cuenta de ahorro **** 6090 Moneda Soles Mensaje Canal Banca Móvil BCP Número de operación 06921166'),
       yapeo:P('Yapeo a Celular','Yapeo a Celular Monto enviado S/ 25.00 Fecha y hora 14 de diciembre de 2026 - 10:00 AM Enviado a Juan Perez ****1234 Destino Yape Desde Cuenta de ahorro **** 6090 Moneda Soles Número de operación 555')}}""")
    chk('[correos] El pago con QR del BCP se lee como gasto y el yapeo sigue igual',
        _qr=={'qr':'gasto|4|Delia R Pirgo E.|Yape','yapeo':'gasto|25|Juan Perez|Yape'},_qr)
    # Un Yape o Plin a ti mismo es entre tus cuentas aunque el banco anteponga el medio al nombre,
    # y el prefijo no debe confundir a nombres de otras personas.
    _mio=pg.evaluate("""()=>{let prev=null;try{prev=localStorage.getItem('perfil.cta')}catch(e){}
      try{localStorage.setItem('perfil.cta',JSON.stringify({nombre:'RUBEN GUILLERMO RAMOS BERNARDO'}))}catch(e){}
      const P=x=>{const m=SYNC.parseMail({id:'t',subject:'Yapeo a Celular',from:'notificaciones@notificacionesbcp.com.pe',received:'2026-01-06T12:34:00Z',
        text:'Yapeo a Celular Monto enviado S/ 100.00 Fecha y hora 6 de Enero de 2026 - 07:34 AM Enviado a '+x+' Destino Plin Desde Tarjeta de Débito BCP ****8594 Moneda Soles Número de operación 829891'});
        return m&&m.row?m.row.tipo:'no lo leyó'};
      const out={conPlin:P('PLIN-RUBEN GUILLERMO RA'),conYape:P('YAPE RUBEN GUILLERMO'),sinPrefijo:P('RUBEN GUILLERMO RA'),
                 otraPersona:P('PLIN-CARMEN ROSALES'),nombreParecido:P('Plinio Ruben Vargas')};
      try{prev==null?localStorage.removeItem('perfil.cta'):localStorage.setItem('perfil.cta',prev)}catch(e){}
      return out}""")
    chk('[correos] Un Yape o Plin a ti mismo va a Cuentas propias aunque el banco anteponga el medio',
        _mio=={'conPlin':'propia','conYape':'propia','sinPrefijo':'propia','otraPersona':'gasto','nombreParecido':'gasto'},_mio)
    # En Perfil, cerrar sesión va al final; y en Ajustes, mantener pulsado un color dice su nombre sin aplicarlo.
    _pf=pg.evaluate("""async ()=>{const out={};const esperar=ms=>new Promise(r=>setTimeout(r,ms));
      let prev=null;try{prev=localStorage.getItem('cfg.clientId');localStorage.setItem('cfg.clientId','x')}catch(e){}
      closeAll();await esperar(300);openCfg(false);await esperar(700);
      const t=[...document.querySelectorAll('#pov.on #pop .scd .sch b')].map(e=>e.textContent);
      out.ultima=t.length?t[t.length-1]:'sin opciones';
      try{prev==null?localStorage.removeItem('cfg.clientId'):localStorage.setItem('cfg.clientId',prev)}catch(e){}
      closeAll();await esperar(400);openCfg(0,'ajustes');await esperar(700);
      const bs=[...document.querySelectorAll('#pov.on #pop .ajs-cir button')];
      const otro=bs.find((b,i)=>i!==LOOK.pal&&/^Color /.test(b.getAttribute('aria-label')||''));
      const antes=LOOK.pal;
      otro.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true}));
      await esperar(600);
      const tp=document.getElementById('ctip');
      out.diceNombre=!!tp&&(otro.getAttribute('aria-label')||'').endsWith(tp.textContent);
      out.noLoAplica=LOOK.pal===antes;
      otro.dispatchEvent(new PointerEvent('pointerup',{bubbles:true}));otro.click();await esperar(400);
      out.noCambiaTrasPulsarLargo=LOOK.pal===antes;
      otro.click();await esperar(400);
      out.alTocarSiCambia=LOOK.pal!==antes;
      LOOK.set({pal:antes});closeAll();await esperar(400);
      return out}""")
    chk('[perfil] Cerrar sesión va al final y el color dice su nombre al mantenerlo pulsado',
        _pf=={'ultima':'Cerrar sesión','diceNombre':True,'noLoAplica':True,'noCambiaTrasPulsarLargo':True,'alTocarSiCambia':True},_pf)
    # Volver a leer el mismo correo no duplica el movimiento: lo reconoce y actualiza la fila que ya existe.
    _dup=pg.evaluate("""()=>{const out={};const copia=D.G.slice();
      const txt='Hola RUBEN, te enviamos tu Constancia de transferencia Código de operación 02468460 Fecha y hora 05 Oct 2026 11:19 AM Cuenta cargo Cuenta Simple Soles 898 3400783979 Destinatario AYRA HID** EST** LIS** 8983166102040 Moneda y monto S/ 500.00 Descarga tu constancia';
      const correo={id:'dup1',subject:'Constancia de transferencia',from:'servicioalcliente@netinterbank.com.pe',received:'2026-10-05T16:19:00Z',text:txt};
      const antes=D.G.length;
      mergeMails([correo]);const tras1=D.G.length;
      mergeMails([correo]);mergeMails([Object.assign({},correo,{id:'dup2'})]);const tras2=D.G.length;
      out.alMaximoUnaFilaNueva=(tras1-antes)<=1;
      out.noSeDuplica=tras2===tras1;
      const f=D.G.filter(r=>r[8]==='02468460');
      out.unaSolaFila=f.length===1;
      out.conSuBanco=f.length?f[0][6]:'';
      /* una fila vieja con el dato antiguo se corrige en su sitio, sin crear otra */
      if(f.length){f[0][6]='Entidad financiera';mergeMails([correo]);
        const g=D.G.filter(r=>r[8]==='02468460');
        out.corrigeLaExistente=g.length===1&&g[0][6]==='Interbank'}
      D.G=copia;try{saveD()}catch(e){}
      return out}""")
    chk('[correos] Releer el mismo correo corrige el movimiento en vez de duplicarlo',
        _dup=={'alMaximoUnaFilaNueva':True,'noSeDuplica':True,'unaSolaFila':True,'conSuBanco':'Interbank','corrigeLaExistente':True},_dup)
    # Un solo botón para actualizar: si quedan reglas por aplicar, él mismo avisa que releerá el año,
    # y la fila de Descripciones ya no ofrece su propia acción.
    _un=pg.evaluate("""async ()=>{const out={};const esperar=ms=>new Promise(r=>setTimeout(r,ms));
      const K=window.REC_KEY||'rec.v18';
      const abrir=async()=>{closeAll();await esperar(300);healthSheet();await esperar(600)};
      const aviso=async()=>{[...document.querySelectorAll('#pov.on #pop button')].find(b=>/Actualizar ahora/.test(b.textContent)).click();
        await esperar(700);const p=document.querySelector('#pov.on #pop.pask');const t=p?p.textContent:'';closePop();await esperar(500);return t};
      try{localStorage.removeItem(K)}catch(e){}
      await abrir();
      const f=document.querySelector('#pov.on #pop [data-k=\"Descripciones\"]');
      out.filaSoloInforma=!!f&&!f.classList.contains('tap')&&!f.querySelector('.ajs-ch');
      out.avisaRelectura=/vuelve a leer los del año/.test(await aviso());
      try{localStorage.setItem(K,'1')}catch(e){}
      await abrir();
      out.sinPendientesNoRelee=!/vuelve a leer los del año/.test(await aviso());
      closeAll();await esperar(400);
      return out}""")
    chk('[datos] Actualizar ahora aplica también las reglas pendientes y la fila solo informa',
        _un=={'filaSoloInforma':True,'avisaRelectura':True,'sinPendientesNoRelee':True},_un)
    # Al actualizar con reglas pendientes, primero trae los correos nuevos y recién después relee el año:
    # así lo de hoy se guarda aunque la relectura larga quede a medias.
    _ord=pg.evaluate("""async ()=>{const esperar=ms=>new Promise(r=>setTimeout(r,ms));
      try{localStorage.removeItem(window.REC_KEY||'rec.v18')}catch(e){}
      const orig=window.updateNow,llam=[];
      window.updateNow=(m,f)=>{llam.push((f?'año':'nuevos')+(window.__recKey?' con marca':''));return new Promise(r=>setTimeout(r,80))};
      closeAll();await esperar(300);healthSheet();await esperar(600);
      [...document.querySelectorAll('#pov.on #pop button')].find(b=>/Actualizar ahora/.test(b.textContent)).click();
      await esperar(600);
      const ok=[...document.querySelectorAll('#pov.on #pop button')].find(b=>/Sí, actualizar/.test(b.textContent));
      if(ok)ok.click();
      await esperar(900);
      window.updateNow=orig;window.__recKey=null;closeAll();
      return llam.join(' → ')}""")
    chk('[datos] Al actualizar, los correos nuevos van antes que la relectura del año',
        _ord=='nuevos → año con marca',_ord)
    # Ingreso a mano: el medio de envío se pregunta solo donde aplica (en efectivo no hay medio),
    # cambiar el tipo limpia lo elegido, y la fila no sale en el detalle cuando no corresponde.
    _md=pg.evaluate("""async ()=>{const esp=ms=>new Promise(r=>setTimeout(r,ms));
      closeAll();quickForm('i');await esp(500);
      const pick=t=>{const b=[...document.querySelectorAll('#pop .qk button')].find(x=>x.textContent.trim()===t);b&&b.click()};
      const est=()=>{const f=[...document.querySelectorAll('#pop .cc-f')].find(x=>/Cómo te llegó/.test(x.textContent));
        const g=f?f.nextElementSibling:null,n=[...document.querySelectorAll('#pop p.note')].find(p=>/Yape o Plin cae/.test(p.textContent));
        return {pregunta:!!f&&f.closest('.qx').classList.contains('on'),ops:g?[...g.querySelectorAll('button')].map(b=>b.textContent.trim()).join(','):'',
                elegido:g?[...g.querySelectorAll('button.on')].map(b=>b.textContent.trim()).join(','):'',aviso:!!n&&n.closest('.qx').classList.contains('on')}};
      pick('Yape y Plin recibidos');await esp(250);pick('BBVA');await esp(250);
      const a=est();pick('Yape');await esp(250);const conYape=est().elegido;
      pick('Efectivo');await esp(250);const b=est();
      pick('BBVA');await esp(200);pick('Yape');await esp(200);pick('Sueldo');await esp(250);const c=est();
      closeAll();await esp(300);
      /* y en el detalle: en efectivo no se muestra la fila */
      const gI=D.I;D.I=[['2026-12-18','19:31','Efectivo',500,'Quien sea','Yape y Plin recibidos','',null,'man:t1','',1]];
      popup(D.I[0],'i');await esp(500);
      const hayFila=[...document.querySelectorAll('#pop .dt, #pop .kv, #pop div')].some(e=>/^Medio de envío/.test(e.textContent||''));
      closeAll();await esp(300);D.I=gI;
      const fila=()=>!hayFila;
      return {preguntaEnBanco:a.pregunta&&a.ops==='Yape,Plin',guardaElegido:conYape==='Yape',
              nadaEnEfectivo:!b.pregunta&&b.aviso===true,cambiaConTipo:c.ops==='Transferencia,Depósito'&&c.elegido==='',
              filaOculta:fila()}}""")
    chk('[ingreso] El medio de envío se pregunta solo donde aplica y la fila no sale en efectivo',
        _md=={'preguntaEnBanco':True,'guardaElegido':True,'nadaEnEfectivo':True,'cambiaConTipo':True,'filaOculta':True},_md)

    # "Llegó a": a la vista los 2 bancos más usados y Efectivo; el resto en "Más (N)"; el elegido siempre se ve.
    _lb=pg.evaluate("""async ()=>{const esp=ms=>new Promise(r=>setTimeout(r,ms));
      const gI=D.I,gG=D.G,gP=D.P;
      const fi=(b,n)=>['2026-12-1'+n,'10:00',b,10,'X','Sueldo','',null,'t'+b+n,'',1];
      D.I=[fi('Interbank',1),fi('Interbank',2),fi('Interbank',3),fi('Scotiabank',4),fi('Scotiabank',5),fi('BBVA',6)];D.G=[];D.P=[];
      closeAll();quickForm('i');await esp(500);
      const lab=()=>[...document.querySelectorAll('#pop .cc-f')].find(x=>/^Llegó a/.test(x.textContent));
      const vis=()=>[...lab().nextElementSibling.querySelectorAll('button:not(.qm)')].map(b=>b.textContent.trim());
      const mas=()=>lab().nextElementSibling.querySelector('button.qm');
      const ocul=()=>lab().nextElementSibling.nextElementSibling;
      const a={vis:vis().join(','),mas:mas()&&mas().textContent.trim(),cerrado:!ocul().classList.contains('on')};
      mas().click();await esp(450);
      const b={abierto:ocul().classList.contains('on'),menos:mas().textContent.trim(),dentro:[...ocul().querySelectorAll('button')].map(x=>x.textContent.trim()).join(',')};
      [...ocul().querySelectorAll('button')].find(x=>x.textContent.trim()==='BBVA').click();await esp(450);
      const c={vis:vis().join(','),sel:[...lab().nextElementSibling.querySelectorAll('button.on')].map(x=>x.textContent.trim()).join(','),cerrado:!ocul().classList.contains('on')};
      closeAll();await esp(300);D.I=gI;D.G=gG;D.P=gP;
      return {a,b,c}}""")
    # "¿Cómo te llegó?" se despliega y se pliega con transición (como "Más"), no de golpe.
    _an=pg.evaluate("""async ()=>{const esp=ms=>new Promise(r=>setTimeout(r,ms));
      const gI=D.I;D.I=[['2026-12-11','10:00','Interbank',10,'X','Sueldo','',null,'tz1','',1]];
      closeAll();quickForm('i');await esp(500);
      const f=[...document.querySelectorAll('#pop .cc-f')].find(x=>/Cómo te llegó/.test(x.textContent));const bx=f.closest('.qx');
      const pick=t=>[...document.querySelectorAll('#pop .qk button')].find(x=>x.textContent.trim()===t).click();
      const abierto0=bx.classList.contains('on'),tr=getComputedStyle(bx).transitionProperty+' '+getComputedStyle(bx).transitionDuration;
      pick('Otros ingresos');await esp(60);
      const hMed=bx.getBoundingClientRect().height;const plegando=!bx.classList.contains('on')&&hMed>0&&bx.inert!==true;
      await esp(600);const cerrado=bx.getBoundingClientRect().height<2&&bx.firstElementChild.inert===true;
      pick('Sueldo');await esp(60);const h2=bx.getBoundingClientRect().height;await esp(600);const h3=bx.getBoundingClientRect().height;
      closeAll();await esp(300);D.I=gI;
      return {abierto0,trans:/grid-template-rows/.test(tr),plegando,cerrado,desplegando:h2>0&&h2<h3}}""")
    chk('[ingreso] "¿Cómo te llegó?" se despliega y se pliega con transición suave',
        _an['abierto0'] and _an['trans'] and _an['plegando'] and _an['cerrado'] and _an['desplegando'],_an)
    chk('[ingreso] "Llegó a" muestra 2 bancos y Efectivo, con "Más" para el resto',
        _lb['a']=={'vis':'Interbank,Scotiabank,Efectivo','mas':'Más (5)','cerrado':True}
        and _lb['b']['abierto'] and _lb['b']['menos']=='Menos' and _lb['b']['dentro']=='BBVA,BCP,Banco Falabella,Agora,BanBif'
        and _lb['c']=={'vis':'Interbank,BBVA,Efectivo','sel':'BBVA','cerrado':True},_lb)

    # Un correo de campaña nunca se puede registrar como movimiento (su cifra es un premio, no un gasto),
    # y una constancia de verdad sí, con el monto de la operación.
    _rg=pg.evaluate("""()=>{
      const promo='Canjea tu código en la zona Sorteos PLIN\\nViaja en y gana hasta S/1,000 diarios con Plin\\nAdemás, participas por premios de S/25 y S/100\\nCampaña válida del 07 al 31 de diciembre de 2026.';
      const cons='Hola Ruben, Esta es la constancia de tu transferencia: 10/12/2026 - 19:55 Transferencia a otro banco Número de operación 01592810 Cuenta de origen: Cuenta Simple Soles ***898 Monto enviado: S/ 160.00 Total cargado: S/ 160.00 YOISY SHUPINGAHUA ROMERO BANCO FALABELLA Muchas gracias.';
      const u={id:'x',banco:'Scotiabank',asunto:'x',recibido:'2026-12-16T23:57:00Z'};
      const mk=(t,s)=>({id:'x',subject:s,from:'bancadigital@scotiabank.com.pe',received:'2026-12-16T23:57:00Z',text:t});
      const I1=regInfo(u,mk(promo,'Canjea tu código en la zona Sorteos PLIN'),window.mailParse?mailParse(promo):null);
      const I2=regInfo(u,mk(cons,'Constancia de operación - Transferencia a otro banco'),window.mailParse?mailParse(cons):null);
      return {campanaNo:!I1, constanciaSi:!!I2&&I2.monto===160}}""")
    chk('[correo] Una campaña no se ofrece para registrar; una constancia sí, con su monto',
        _rg=={'campanaNo':True,'constanciaSi':True},_rg)

    # El correo del banco se muestra legible: junta los pedazos de una misma frase, quita enlaces sueltos
    # y saca el pie que no aporta, sin tocar los datos de la operación.
    _lm=pg.evaluate("""()=>{
      const t=['Canjea tu código en la zona Sorteos PLIN','Si no puedes ver este correo, haz clic aquí','Viaja en',
       ' y gana hasta','S/1,000 diarios','con Plin','Banco para recibir dinero','BBVA',
       'Si crees que este correo es sospechoso, por favor reenvíalo a bbvaseguridadl.pe@bbva.com<mailto:bbvaseguridadl.pe@bbva.com>',
       'Banca por Teléfono: (01) 595-0000<tel:015950000>','© 2019 BBVA. Derechos Reservados.'].join('\\n');
      const o=limpiaCorreo(t),L=o.split('\\n');
      return {juntaFrase:L.includes('Viaja en y gana hasta S/1,000 diarios con Plin'),
              mantieneDatos:L.includes('Banco para recibir dinero')&&L.includes('BBVA'),
              sinPie:!/sospechoso|Derechos Reservados|Banca por Teléfono|no puedes ver este correo/.test(o),
              sinEnlaces:!/mailto:|tel:|https?:/.test(o)}}""")
    chk('[correo] El texto del correo se muestra legible y sin el pie que no aporta',
        _lm=={'juntaFrase':True,'mantieneDatos':True,'sinPie':True,'sinEnlaces':True},_lm)

    # Dos operaciones del mismo banco, mismo minuto y mismo monto, una a tus cuentas y otra a un tercero,
    # son movimientos distintos: ninguna debe tragarse a la otra, y releerlas no las duplica.
    _col=pg.evaluate("""()=>{
      const gG=D.G,gP=D.P,gI=D.I;D.G=[];D.P=[];D.I=[];
      const propia='Hola, Ruben\\r\\n\\r\\nHas realizado con éxito la operación:\\r\\n\\r\\nTransferencia a cuentas propias\\r\\n\\r\\nImporte transferido\\r\\n\\r\\nS/ 200.00\\r\\nComision otra plaza S/ 0.00\\r\\nITF S/ 0.00\\r\\nImporte cargado S/ 200.00\\r\\nImporte abonado S/ 200.00\\r\\nCuenta de origen ****1234 Cuenta de destino ****5678\\r\\nNombre del beneficiario RUBEN GUILLERMO RAMOS BERNARDO\\r\\nNúmero de operación 123456\\r\\nFecha y hora de la operación 17 diciembre, 2026, 09:09\\r\\n';
      const plin='Hola\\r\\n\\r\\nPlineaste S/ 200.00 a Yoisy T Shupingahua R\\r\\n\\r\\nDetalles de tu plineo\\r\\n\\r\\nCelular: 2891\\r\\nDestino: Yape\\r\\nITF: S/ 0.00\\r\\nFecha y hora: 17 de diciembre, 2026 09:09\\r\\nNúmero de operación: 824ACEBE2551\\r\\n';
      const mk=(t,id,s)=>({id,subject:s,from:'procesos@bbva.com.pe',received:'2026-12-17T14:09:44Z',text:t});
      mergeMails([mk(propia,'id1','BBVA - Constancia Transf. a ctas. propias')]);
      mergeMails([mk(plin,'id2','Constancia de operación transferencia PLIN')]);
      const tras=D.G.length===1&&D.P.length===1&&D.G[0][4]===200&&D.P[0][3]===200;
      mergeMails([mk(propia,'id1','BBVA - Constancia Transf. a ctas. propias'),mk(plin,'id2','Constancia de operación transferencia PLIN')]);
      const sinDuplicar=D.G.length===1&&D.P.length===1;
      D.G=gG;D.P=gP;D.I=gI;return {ambos:tras,sinDuplicar}}""")
    chk('[correos] Un gasto y un traspaso del mismo banco, minuto y monto conviven sin tragarse',
        _col=={'ambos':True,'sinDuplicar':True},_col)

    # La relectura a pedido baja TODO el periodo aunque la app crea tenerlo, y lo que no pueda clasificar
    # queda a la vista en Avisos sin reconocer en vez de archivarse en silencio.
    _fz=pg.evaluate("""async ()=>{
      const of=window.fetch,ci=SYNC.clientId,gG=D.G,gP=D.P,gI=D.I,gD=D.desc,gU=D.unrec;
      localStorage.setItem('ms.tok',JSON.stringify({a:'t',r:'r',e:Date.now()+3600e3}));SYNC.clientId=()=>'x';
      const t='Hola\\r\\n\\r\\nPlineaste S/ 200.00 a Yoisy T Shupingahua R\\r\\n\\r\\nDetalles de tu plineo\\r\\n\\r\\nCelular: 2891\\r\\nDestino: Yape\\r\\nITF: S/ 0.00\\r\\nFecha y hora: 17 de diciembre, 2026 09:09\\r\\nNúmero de operación: 824ACEBE2551\\r\\n';
      D.G=[];D.P=[];D.I=[];D.unrec=[];
      D.desc=[{id:'idAtascado',banco:'BBVA',asunto:'PLIN',recibido:'2026-12-17T14:09:44Z',v:window.RULES_VER}];
      const ayer=new Date(Date.now()-864e5).toISOString().slice(0,19)+'Z';
      window.fetch=async(u,o)=>{u=String(u);
        if(u.includes('/$batch')){const q=JSON.parse(o.body).requests;
          return new Response(JSON.stringify({responses:q.map(x=>{const id=decodeURIComponent(x.url.split('/')[3].split('?')[0]),raro=id==='idRaro';
            return {id:x.id,status:200,body:{id,subject:raro?'Constancia de operación rara':'Constancia de operación transferencia PLIN',
              from:{emailAddress:{address:'procesos@bbva.com.pe'}},receivedDateTime:'2026-12-17T14:09:44Z',body:{content:raro?'texto que no se entiende':t}}}})}),{status:200})}
        if(u.includes('/me/messages?'))return new Response(JSON.stringify({value:[
          {id:'idAtascado',from:{emailAddress:{address:'procesos@bbva.com.pe'}},receivedDateTime:ayer},
          {id:'idRaro',from:{emailAddress:{address:'procesos@bbva.com.pe'}},receivedDateTime:ayer}]}),{status:200});
        return of(u,o)};
      let r;try{r=await releerPeriodo(ayer,null,'ayer')}finally{window.fetch=of;SYNC.clientId=ci}
      const out={recuperado:D.G.some(x=>x[4]===200&&x[1]==='09:09'),porRevisar:(D.unrec||[]).length===1};
      D.G=gG;D.P=gP;D.I=gI;D.desc=gD;D.unrec=gU;return out}""")
    chk('[correos] La relectura a pedido rescata lo atascado y deja a la vista lo que no pudo clasificar',
        _fz=={'recuperado':True,'porRevisar':True},_fz)

    # Un aviso guardado como descripción o por revisar se vuelve a leer una vez con las reglas nuevas,
    # y si ahora sí se entiende, pasa a ser movimiento y deja de figurar por revisar.
    _rel=pg.evaluate("""async ()=>{
      const ci=SYNC.clientId,si=SYNC.signedIn,fm=SYNC.fetchMissing,gG=D.G,gP=D.P,gI=D.I,gD=D.desc,gU=D.unrec;
      SYNC.clientId=()=>'x';SYNC.signedIn=()=>true;
      const t='Hola\\r\\n\\r\\nPlineaste S/ 200.00 a Yoisy T Shupingahua R\\r\\n\\r\\nDetalles de tu plineo\\r\\n\\r\\nCelular: 2891\\r\\nDestino: Yape\\r\\nITF: S/ 0.00\\r\\nFecha y hora: 17 de diciembre, 2026 09:09\\r\\nNúmero de operación: 824ACEBE2551\\r\\n';
      D.G=[];D.P=[];D.I=[];D.unrec=[];
      D.desc=[{id:'idFalta',banco:'BBVA',asunto:'PLIN',recibido:'2026-12-17T14:09:44Z',motivo:'x'}];
      let veces=0;SYNC.fetchMissing=(a,b,tiene,prog,max)=>{const falta=['idFalta'].filter(i=>!tiene(i));veces+=falta.length;
        prog(0,falta.length,false,1);
        return Promise.resolve(falta.map(id=>({id,subject:'Constancia de operación transferencia PLIN',from:'procesos@bbva.com.pe',received:'2026-12-17T14:09:44Z',text:t})))};
      await recoverMissing(30);
      const lo1=D.G.some(r=>r[4]===200&&r[1]==='09:09'),descVacio=(D.desc||[]).length===0,bajo1=veces;
      await recoverMissing(30);   /* la segunda vez ya no lo vuelve a bajar */
      SYNC.clientId=ci;SYNC.signedIn=si;SYNC.fetchMissing=fm;D.G=gG;D.P=gP;D.I=gI;D.desc=gD;D.unrec=gU;
      return {seVuelveMovimiento:lo1,saleDeRevisar:descVacio,bajoUnaVez:bajo1===1&&veces===1}}""")
    chk('[correos] Un aviso guardado por revisar se relee una vez y, si ahora se entiende, pasa a movimiento',
        _rel=={'seVuelveMovimiento':True,'saleDeRevisar':True,'bajoUnaVez':True},_rel)

    # Recuperar lo que falta baja solo los correos que la app no tiene, no los cientos que ya leyó,
    # y si faltan demasiados toma un tope y deja el resto en espera.
    _rec=pg.evaluate("""async ()=>{
      const ci=SYNC.clientId,si=SYNC.signedIn,fm=SYNC.fetchMissing,gG=D.G,gP=D.P,gI=D.I;
      SYNC.clientId=()=>'x';SYNC.signedIn=()=>true;localStorage.removeItem('mail.pend');
      const t='Hola\\r\\n\\r\\nPlineaste S/ 200.00 a Yoisy T Shupingahua R\\r\\n\\r\\nDetalles de tu plineo\\r\\n\\r\\nCelular: 2891\\r\\nDestino: Yape\\r\\nITF: S/ 0.00\\r\\nFecha y hora: 17 de diciembre, 2026 09:09\\r\\nNúmero de operación: 824ACEBE2551\\r\\n';
      const correo=id=>({id,subject:'Constancia de operación transferencia PLIN',from:'procesos@bbva.com.pe',received:'2026-12-17T14:09:44Z',text:t});
      D.G=[];D.P=[];D.I=[];for(let i=0;i<309;i++)D.G.push(['2026-12-10','10:00','BBVA',1,'Otros','x','','',null,'','','v'+i]);
      const todos=Array.from({length:309},(_,i)=>'v'+i).concat(['idFalta']);let bajados=0;
      SYNC.fetchMissing=(a,b,tiene,prog,max)=>{const falta=todos.filter(i=>!tiene(i)),tope=max||80,toma=falta.slice(-tope);
        bajados=toma.length;prog(0,toma.length,false,todos.length);return Promise.resolve(toma.map(correo))};
      const tot=await recoverMissing();
      const soloLoQueFalta=bajados===1&&tot===1&&D.G.some(r=>r[4]===200&&r[1]==='09:09');
      D.G=[];const muchos=Array.from({length:300},(_,i)=>'z'+i);
      SYNC.fetchMissing=(a,b,tiene,prog,max)=>{const tope=max||80,toma=muchos.slice(-tope);bajados=toma.length;
        prog(0,toma.length,false,muchos.length);const out=toma.map(correo);
        Object.defineProperty(out,'resto',{value:muchos.slice(0,muchos.length-tope),enumerable:false});return Promise.resolve(out)};
      await recoverMissing();
      const conTope=bajados===80&&JSON.parse(localStorage.getItem('mail.pend')||'[]').length>0;
      SYNC.clientId=ci;SYNC.signedIn=si;SYNC.fetchMissing=fm;D.G=gG;D.P=gP;D.I=gI;localStorage.removeItem('mail.pend');
      return {soloLoQueFalta,conTope}}""")
    chk('[correos] Recuperar lo que falta baja solo los correos que la app no tiene, con tope',
        _rec=={'soloLoQueFalta':True,'conTope':True},_rec)

    # Un correo que Outlook no alcanzó a entregar no se pierde: queda en espera y se reintenta en la siguiente lectura.
    _ret=pg.evaluate("""async ()=>{
      const ci=SYNC.clientId,si=SYNC.signedIn,rf=SYNC.fetchMails,rb=SYNC.fetchByIds,gG=D.G,gP=D.P,gI=D.I;
      SYNC.clientId=()=>'x';SYNC.signedIn=()=>true;localStorage.setItem('rr.y26b','1');localStorage.removeItem('mail.pend');
      D.G=[];D.P=[];D.I=[];
      SYNC.fetchMails=()=>{const a=[];Object.defineProperty(a,'pend',{value:['idA','idB'],enumerable:false});return Promise.resolve(a)};
      SYNC.fetchByIds=()=>Promise.resolve([]);
      try{await updateNow(true,false)}catch(e){}
      const guardado=JSON.parse(localStorage.getItem('mail.pend')||'[]');
      let ped=null;SYNC.fetchMails=()=>Promise.resolve([]);
      SYNC.fetchByIds=ids=>{ped=ids;return Promise.resolve([{id:'idA',subject:'Constancia de operación transferencia PLIN',
        from:'procesos@bbva.com.pe',received:'2026-12-17T14:09:44Z',
        text:'Hola\\r\\n\\r\\nPlineaste S/ 200.00 a Yoisy T Shupingahua R\\r\\n\\r\\nDetalles de tu plineo\\r\\n\\r\\nCelular: 2891\\r\\nDestino: Yape\\r\\nITF: S/ 0.00\\r\\nFecha y hora: 17 de diciembre, 2026 09:09\\r\\nNúmero de operación: 824ACEBE2551\\r\\n'}])};
      try{await updateNow(true,false)}catch(e){}
      const queda=JSON.parse(localStorage.getItem('mail.pend')||'[]');
      const vino=D.G.some(r=>r[4]===200&&r[1]==='09:09');
      SYNC.clientId=ci;SYNC.signedIn=si;SYNC.fetchMails=rf;SYNC.fetchByIds=rb;D.G=gG;D.P=gP;D.I=gI;
      localStorage.removeItem('mail.pend');
      return {queda:guardado.join(','),reintenta:(ped||[]).join(','),movimiento:vino,sigueEnEspera:queda.join(',')}}""")
    chk('[correos] Un correo que Outlook no entregó queda en espera y se lee en la siguiente actualización',
        _ret=={'queda':'idA,idB','reintenta':'idA,idB','movimiento':True,'sigueEnEspera':'idB'},_ret)

    # La ventana de lectura de correos sale de la marca del último correo leído, nunca del último movimiento:
    # así los correos más antiguos del mismo día no quedan en un hueco, y una fecha futura no la desplaza.
    _vent=pg.evaluate("""async ()=>{
      const ci=SYNC.clientId,si=SYNC.signedIn,real=SYNC.fetchMails;
      SYNC.clientId=()=>'x';SYNC.signedIn=()=>true;
      localStorage.setItem('mail.wk',String(Date.now()));localStorage.setItem('rr.y26b','1');
      localStorage.removeItem('mail.last');localStorage.removeItem('rec.d7');
      const gG=D.G,gP=D.P;const ped=[];SYNC.fetchMails=a=>{ped.push(a);return Promise.resolve([])};
      const hoy=new Date(Date.now()-5*3600e3).toISOString().slice(0,10);
      D.G=[[hoy,'20:46','Prueba',12,'Otros','Agora']];D.P=[];
      try{await updateNow(true,false)}catch(e){}
      try{await updateNow(true,false)}catch(e){}
      D.G=[['2026-12-31','23:00','Futuro',5,'Otros','Agora']];
      try{await updateNow(true,false)}catch(e){}
      SYNC.fetchMails=real;SYNC.clientId=ci;SYNC.signedIn=si;D.G=gG;D.P=gP;
      const h=n=>(Date.now()-new Date(ped[n]).getTime())/3600e3;
      return {recupera7dias:Math.abs(h(0)-168)<1,luegoUnDia:Math.abs(h(1)-24)<1,fechaFuturaNoDesplaza:Math.abs(h(2)-24)<1}}""")
    chk('[datos] La lectura de correos no deja huecos: ventana por último correo leído y tope de 24 h',
        _vent=={'recupera7dias':True,'luegoUnDia':True,'fechaFuturaNoDesplaza':True},_vent)

    # En el calendario de Movimientos el monto entra en una sola línea, con el "S/" como superíndice,
    # y los días sin gasto no muestran símbolo suelto.
    _cal=pg.evaluate("""async ()=>{const out={};const esperar=ms=>new Promise(r=>setTimeout(r,ms));
      closeAll();show('mov');await esperar(1200);
      const bs=[...document.querySelectorAll('#cal button')];
      out.hayCalendario=bs.length>20;
      const con=bs.filter(b=>{const m=b.querySelector('small');return m&&/\\d/.test(m.textContent)});
      out.todosConSimbolo=con.length>0&&con.every(b=>!!b.querySelector('small i.sol'));
      out.sinSimboloSuelto=bs.every(b=>{const m=b.querySelector('small');return !m||m.textContent.trim()!=='S/'});
      /* con cinco dígitos tiene que seguir siendo una sola línea */
      const b=con[0],m=b.querySelector('small');
      m.innerHTML='<i class="sol">S/</i>36,252';await esperar(120);
      out.cincoDigitosEnUnaLinea=m.getBoundingClientRect().height<=16;
      show('res');
      return out}""")
    chk('[movimientos] El monto del calendario entra en una línea con el "S/" en superíndice',
        _cal=={'hayCalendario':True,'todosConSimbolo':True,'sinSimboloSuelto':True,'cincoDigitosEnUnaLinea':True},_cal)
    # Controles propios: el navegador no debe dibujar los suyos. Un <datalist> (o un list= en un campo) le hace
    # pintar a Chrome su flechita dentro de la caja de texto, y un <select> nativo trae su propio desplegable;
    # ninguno de los dos combina con los controles de la app, así que no deben existir en ninguna pantalla.
    _nat=pg.evaluate("""()=>({datalist:document.querySelectorAll('datalist').length,
        conLista:[...document.querySelectorAll('input[list]')].map(e=>e.className||e.type),
        select:document.querySelectorAll('select').length})""")
    chk('[controles] Ninguna pantalla usa controles nativos del navegador (datalist/select)',
        _nat=={'datalist':0,'conLista':[],'select':0},_nat)
    # Elegir categoría: orden por uso, chips y las 3 categorías extra
    pg.evaluate("""(()=>{window.__bk5=JSON.stringify(D.G);localStorage.removeItem('cat.orden');localStorage.removeItem('cat.vista');
      for(let i=0;i<40;i++)D.G.push(['2026-09-06','09:00','BBVA','Mascotas',5,'Veterinaria Test','Yape',null,'ord'+i,0,'','ord'+i])})()""")
    def _abre():
        pg.evaluate("(()=>{closeAll();popup(D.G.find(r=>r[8]==='ord0'),'g')})()");pg.wait_for_timeout(600)
        pg.evaluate("[...document.querySelectorAll('#pov.on #pop button')].find(b=>/Cambiar categoría/.test(b.textContent)).click()");pg.wait_for_timeout(600)
    _nm="[...document.querySelectorAll('#pov.on #pop .cc-r .cc-n')].map(e=>e.textContent)"
    _abre();_uso=pg.evaluate(_nm)
    pg.evaluate("localStorage.setItem('cat.orden','fijo')");_abre();_fijo=pg.evaluate(_nm)
    pg.evaluate("localStorage.setItem('cat.vista','chips')");_abre()
    _chips=pg.evaluate("[document.querySelectorAll('#pov.on #pop .qk button').length,document.querySelectorAll('#pov.on #pop .cc-r').length]")
    pg.evaluate("localStorage.setItem('cat.vista','lista')")
    _cat={'uso':_uso,'fijo':_fijo,'chips':_chips[0],'sinFilas':_chips[1]}
    chk('[categorías] Elegir categoría ordena por uso (la más usada primero, "Otros gastos" al final)',_cat['uso'].index('Mascotas')<_cat['fijo'].index('Mascotas') and _cat['uso'][-1]=='Otros gastos',(_cat['uso'],_cat['fijo']))
    # Volver (‹) desde "Aplicar a..." y cerrar (✕) no debe reabrir la ventana anterior
    _abre()
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop .cc-r')].find(b=>/Hogar/.test(b.textContent)).click()");pg.wait_for_timeout(700)
    pg.evaluate("document.querySelector('#pov.on #pop .cc-hb').click()");pg.wait_for_timeout(800)
    pg.evaluate("document.querySelector('#pov.on #pop .px[aria-label=Cerrar]').click()");pg.wait_for_timeout(900)
    _vv=pg.evaluate("(()=>{const p=document.querySelector('#pov.on #pop');return [window.__ps.length,p?p.innerText.slice(0,30):'cerrado']})()")
    chk('[categorías] Tras volver (‹) desde "Aplicar a..." y cerrar (✕), no reaparece "Aplicar a..." sino el detalle',_vv[0]==0 and 'Aplicar' not in _vv[1] and 'Hogar' not in _vv[1],_vv)
    pg.evaluate("closeAll()");pg.wait_for_timeout(300)
    # Ajustes: opciones para elegir categoría (lista/chips) y orden
    pg.evaluate("openCfg(false,'ajustes')");pg.wait_for_timeout(900)
    _aj=pg.evaluate("document.querySelector('#pov.on #pop').innerText")
    chk('[ajustes] Aparecen "Categorías" (Lista/Chips) y "Orden" (Más usadas/Fijo) en Apariencia',all(x in _aj for x in ['Chips','Más usadas','Fijo']) and _aj.index('Chips')<_aj.index('TUS DATOS'),_aj[:400])
    pg.evaluate("closeAll();localStorage.removeItem('cat.orden');localStorage.removeItem('cat.vista');D.G=JSON.parse(window.__bk5);save()");pg.wait_for_timeout(300)
    # ---- Nombre del titular: palabra por palabra, para cualquier usuario ----
    _nm=pg.evaluate("""()=>{const K=['perfil.cta','perfil.tit','perfil.nombre'],old=K.map(k=>localStorage.getItem(k));const malos=[];
      const U=[[{full:'RUBEN GUILLERMO RAMOS BERNARDO',nom:2},{'Rubn Guillermo Ramos Bernardo':'mia','RubnGuillermoRamosBernardo':'mia','RUBEN GUILLERMO RAMOS BERNARDO':'mia','Ruben Ram***':'mia','Ru*** Gu*** Ra*** Be***':'mia','PLIN-RUBEN G RAMOS B':'mia','Ramos Bernardo Ruben':'mia','Ruben Guillermo Ramos Bernardo Interbank':'mia','RUBEN GUILLERMO RAMO S BERNARDO':'mia','Ramos-bernardo-ruben Guiller':'mia','Ruben Guillermo Ramos Bernardo (Sip / Ag':'mia','Ruben Quispe Torres':'otro','Ruben Ramos Quispe':'otro','Carlos Ramos Bernardo':'otro','Ruben':'duda','Ru***':'duda','ALEXANDER ALFONSO DAMIAN CAMAC':'otro'}],
       [{full:'MARIA JOSE NUÑEZ PEÑA'},{'Mara Jose Nuez Pea':'mia','Maria Jose Nunez Pena':'mia','Maria Nun***':'mia','Maria Lopez Diaz':'otro','Mar***':'duda'}],
       [{full:'JOSE LUIS DE LA CRUZ GARCIA'},{'Jos Luis De La Cruz Garca':'mia','Jose Cruz G':'mia','JOSE LUIS CR':'mia','Jose Perez':'otro','Jose De La Torre':'otro'}]];
      localStorage.removeItem('perfil.cta');localStorage.removeItem('perfil.nombre');
      U.forEach(([t,C])=>{localStorage.setItem('perfil.tit',JSON.stringify(t));Object.keys(C).forEach(n=>{const g=SYNC.ownCls(n);if(g!==C[n])malos.push(n+': '+g)})});
      /* solo con el nombre corto de Microsoft: lo que no alcanza queda en duda, no se adivina */
      localStorage.removeItem('perfil.tit');localStorage.setItem('perfil.cta',JSON.stringify({nombre:'Rubén Ramos',correo:'a@b.c'}));
      const corto=['Ruben Ram***','Rubn Guillermo Ramos Bernardo','Ruben Quispe Torres'].map(n=>SYNC.ownCls(n)).join();
      const fb=(n,quien)=>({id:'nmf',from:'notificaciones@pe.notificaciones.bancofalabella.com',subject:'Comprobante de transferencia',received:'2026-12-22T13:06:49Z',text:(quien||'RUBEN GUILLERMO RAMOS BERNARDO')+', tu transferencia está lista La transferencia al número celular de '+n+' de S/60.00 se ha realizado exitosamente. Detalle Cuenta Cargo Cuenta Ahorro Soles Nro. de cuenta 50000000000001 Destinatario '+n+' CCI 999 Monto de transferencia S/60.00 Comisión S/0.00 Fecha 2026-12-22T08:06:00 Hora 08:06 Nro. de operación 122208063910'});
      SYNC.aprender([fb('X','PEDRO PABLO SOTO DIAZ')]);const ajeno=!!(JSON.parse(localStorage.getItem('perfil.tit')||'{}').full);
      SYNC.aprender([fb('Rubn Guillermo Ramos Bernardo')]);const ap=JSON.parse(localStorage.getItem('perfil.tit')).full;
      const t=n=>{const x=SYNC.parseMail(fb(n)).row;return x.tipo+(x.porConfirmar?'?':'')};
      const r={malos,corto,ajeno,ap,f:[t('Rubn Guillermo Ramos Bernardo'),t('ALEXANDER ALFONSO DAMIAN CAMAC'),t('Ruben Quispe Torres'),t('Ruben')].join()};
      /* otra cuenta de Microsoft en el mismo teléfono: no hereda el nombre aprendido */
      localStorage.setItem('perfil.cta',JSON.stringify({nombre:'Ana Soto Diaz',correo:'ana@b.c'}));r.otraCta=SYNC.ownCls('Rubn Guillermo Ramos Bernardo')+SYNC.ownCls('Ana Soto D***');
      localStorage.removeItem('perfil.cta');localStorage.removeItem('perfil.tit');r.sinNombre=SYNC.ownCls('Ruben Ramos');
      K.forEach((k,i)=>old[i]===null?localStorage.removeItem(k):localStorage.setItem(k,old[i]));return r}""")
    chk('[nombre] Reconoce al titular con tildes, letras perdidas, pegado o cortado, y no confunde a otra persona (3 usuarios)',_nm['malos']==[],_nm['malos'])
    chk('[nombre] Con solo el nombre corto, lo que no alcanza queda en duda',_nm['corto']=='mia,duda,otro',_nm['corto'])
    chk('[nombre] Aprende el nombre completo del saludo del banco y no el de otra persona',_nm['ap']=='RUBEN GUILLERMO RAMOS BERNARDO' and not _nm['ajeno'],_nm)
    chk('[falabella] "Rubn Guillermo Ramos Bernardo" es tuyo, otra persona es gasto y "Ruben" queda por confirmar',_nm['f']=='propia,gasto,gasto,propia?',_nm['f'])
    chk('[nombre] El nombre aprendido no pasa a otra cuenta, y sin nombre no se adivina',_nm['otraCta']=='otromia' and _nm['sinNombre']=='otro',_nm)
    # Movimientos por corregir: nada se mueve solo; se ve la lista, se descarta uno y se corrige el resto
    pg.evaluate("""()=>{closeAll();window.__s=['perfil.cta','perfil.tit','nm.pg'].map(k=>[k,localStorage.getItem(k)]);window.__d=JSON.stringify(D);
      localStorage.setItem('perfil.cta',JSON.stringify({nombre:'Rubén Ramos',correo:'a@b.c'}));localStorage.setItem('perfil.tit',JSON.stringify({full:'RUBEN GUILLERMO RAMOS BERNARDO',correo:'a@b.c'}));localStorage.removeItem('nm.pg');
      D.conf={};D.G=[['2026-12-22','08:06','Banco Falabella','Transferencias a terceros',60,'Rubn Guillermo Ramos Bernardo','Celular','Cuenta','122',0,'','q1'],['2026-12-22','08:59','Banco Falabella','Transferencias a terceros',4,'ALEXANDER ALFONSO DAMIAN CAMAC','Celular','Cuenta','123',0,'','q2'],['2026-12-21','08:06','Banco Falabella','Transferencias a terceros',7,'RubnGuillermoRamosBernardo','Celular','Cuenta','124',0,'','q4']];
      D.P=[['2026-12-19','11:06','Scotiabank',35,'Interbank',0,'Cuenta Sueldo','784.1','q3']];
      mergeMails([{from:'bancadigital@scotiabank.com.pe',subject:'Constancia de operación - Transferencia Plin',text:'Hola Ruben, Esta es la constancia de tu transferencia Plin: Pagaste con Plin Ruben Quispe T*** S/ 35.00 Fecha y hora 19 dic. 2026 - 11:06 a. m. Origen Cuenta Sueldo *** ***7341 Destino *** *** 159 Plin Comisión Gratis N° de operación 784.1 Muchas gracias.',id:'q3',received:'2026-12-19T16:06:00Z'}]);applyConf()}""")
    _n0=pg.evaluate("[D.G.length,D.P.length,nmList().map(o=>o.id+o.to).join(),healthInfo().bad.includes('corregir')]")
    pg.evaluate("healthSheet()");pg.wait_for_timeout(700)
    pg.evaluate("document.querySelector('#pop [data-k=\"Movimientos por corregir\"]').click()");pg.wait_for_timeout(700);pg.screenshot(path='/tmp/nm.png')
    _n1=pg.evaluate("document.querySelector('#pov.on #pop').innerText")
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop .cc-r')].find(r=>/RubnGuillermo/.test(r.textContent)).querySelector('.px').click()");pg.wait_for_timeout(700)
    pg.evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent==='Sí, dejar como está').click()");pg.wait_for_timeout(1000)
    _n2=pg.evaluate("[nmList().length,D.G.length,(document.querySelector('#pov.on #pop')||{}).innerText||'']")
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop .pc1')].find(b=>/^Corregir/.test(b.textContent)).click()");pg.wait_for_timeout(700);pg.screenshot(path='/tmp/nm2.png')
    pg.evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent==='Sí, corregir').click()");pg.wait_for_timeout(1000)
    _n3=pg.evaluate("[D.G.map(r=>r[11]).sort().join(),D.P.map(r=>r[8]).sort().join(),nmList().length]")
    pg.evaluate("()=>{closeAll();D=JSON.parse(window.__d);window.__s.forEach(([k,v])=>v===null?localStorage.removeItem(k):localStorage.setItem(k,v));save();refresh()}");pg.wait_for_timeout(500)
    chk('[corregir] La regla nueva no mueve nada sola: lo muestra en Estado de tus datos',_n0==[3,1,'q1P,q4P,q3G',True],_n0)
    chk('[corregir] La lista separa los que pasan a Cuentas propias y a Gastos, con su monto',all(x in _n1 for x in ['S/ 67.00','S/ 35.00','Corregir 3 movimientos']),_n1)
    chk('[corregir] La ✕ deja uno como está, sin moverlo',_n2[0]==2 and _n2[1]==3 and 'Corregir 2 movimientos' in _n2[2],_n2)
    chk('[corregir] Al confirmar, cada movimiento pasa a su lado una sola vez',_n3==['q2,q3,q4','q1',0],_n3)
    # Relectura única: encuentra los traspasos guardados que fueron a otra persona, sin mover nada
    _sc=pg.evaluate("""async()=>{const d=JSON.stringify(D),L=['nm.pg','nm.v','perfil.cta'].map(k=>[k,localStorage.getItem(k)]),f=SYNC.fetchByIds,g=SYNC.signedIn;localStorage.setItem('perfil.cta',JSON.stringify({nombre:'Rubén Ramos',correo:'a@b.c'}));localStorage.removeItem('nm.pg');localStorage.removeItem('nm.v');
      const ml=(id,n)=>({from:'bancadigital@scotiabank.com.pe',subject:'Constancia de operación - Transferencia Plin',text:'Hola Ruben, Esta es la constancia de tu transferencia Plin: Pagaste con Plin '+n+' S/ 35.00 Fecha y hora 19 dic. 2026 - 11:06 a. m. Origen Cuenta Sueldo *** ***7341 Destino *** *** 159 Plin Comisión Gratis N° de operación 1. Muchas gracias.',id,received:'2026-12-19T16:06:00Z'});
      const T={z1:'Ruben Ram***',z2:'Ruben Quispe T***',z3:'Ruben Soto P***'};D.nmx=[];D.nmv={};D.G=[];D.P=Object.keys(T).map((id,i)=>['2026-12-19','11:0'+i,'Scotiabank',35,'Interbank',0,'Cuenta','n'+i,id]);D.conf={};D.conf[key('2026-12-19','11:02','Scotiabank',35)]='y';
      SYNC.signedIn=()=>true;SYNC.fetchByIds=async ids=>ids.map(i=>ml(i,T[i]));await nmScan();const r=[nmList().map(o=>o.id+o.to).join(),D.P.length,localStorage.getItem('nm.v')];
      SYNC.signedIn=()=>true;SYNC.fetchByIds=async()=>null;localStorage.removeItem('nm.v');await nmScan();r.push(localStorage.getItem('nm.v'));
      SYNC.fetchByIds=f;SYNC.signedIn=g;D=JSON.parse(d);L.forEach(([k,v])=>v===null?localStorage.removeItem(k):localStorage.setItem(k,v));return r}""")
    chk('[corregir] La relectura encuentra los envíos a otra persona, respeta lo confirmado y se reintenta si no hubo sesión',_sc==['z2G',3,'1',None],_sc)
    # Scotiabank en feriado escribe el siguiente día hábil: vale el día en que llegó el correo
    _fe=pg.evaluate("""async()=>{const d=JSON.stringify(D),L=localStorage.getItem('fch.v'),f=SYNC.fetchByIds,g=SYNC.signedIn;
      const M=(id,dia,r)=>({id,from:'bancadigital@scotiabank.com.pe',subject:'Constancia de operación',received:r,text:'Hola Ruben, Esta es la constancia de tu pago de servicio: '+dia+' Pago de servicio Número de operación 784.465.100.'+id.replace('f','139')+' Fecha de efectividad: 26 dic. Pagado con: Cuenta Sueldo *** ***7341 Monto pagado: S/ 29.90 Empresa o institución: Bitel-BiPay Servicio: Bitel Postpago + Fijos Numero celular: 943232029 N° Recibo: 2026 Vencimiento: 25 dic. Descripción de la operación: Bitel Madre Muchas gracias.'});
      const P=(dia,r)=>{const x=SYNC.parseMail(M('1',dia,r)).row;return x.fecha+' '+x.hora};
      const o={fechas:[P('26 dic., 08:45 am','2026-12-25T13:45:40Z'),P('02 ene., 08:45 am','2026-12-31T13:45:40Z'),P('31 dic., 11:58 pm','2027-01-01T05:01:00Z'),P('21 oct., 06:53 pm','2026-10-21T23:53:27Z'),P('19 dic., 11:59 pm','2026-12-20T05:01:00Z')]};
      const R=(id,f)=>[f,'08:45','Scotiabank','Telefonía e internet',29.9,'Bitel-BiPay','','Cuenta Sueldo','784.465.100.'+id.replace('f','139'),0,'Bitel Madre',id];const m1=M('f1','26 dic., 08:45 am','2026-12-25T13:45:40Z'),m2=M('f2','04 abr., 08:45 am','2026-04-02T13:45:40Z');
      const ver=()=>D.G.map(r=>r[11]+':'+r[0]).join();
      D.G=[R('f2','2026-04-04'),R('f1','2026-12-26')];D.P=[];D.I=[];D.unrec=[];D.conf={};D.fch={};
      const nn=mergeMails([m1]).nG.length;o.relee=nn+'|'+ver();
      SYNC.signedIn=()=>true;SYNC.fetchByIds=async ids=>[m1,m2].filter(m=>ids.includes(m.id));localStorage.removeItem('fch.v');await fchScan();o.scan=ver()+'|'+localStorage.getItem('fch.v');
      applyCloud({G:[R('f1','2026-12-26'),R('f2','2026-04-04')],P:[]},true);o.nube=ver();
      const F=D.fch;D.G=[R('f2','2026-04-04'),R('f1','2026-12-26')];D.fch={};applyCloud({G:[R('f1','2026-12-25'),R('f2','2026-04-02')],P:[],fch:F},true);o.otro=ver();
      D.G=[];D.fch={};mergeMails([m1]);mergeMails([m1]);o.nuevo=ver();
      SYNC.fetchByIds=f;SYNC.signedIn=g;D=JSON.parse(d);L===null?localStorage.removeItem('fch.v'):localStorage.setItem('fch.v',L);save();refresh();return o}""")
    chk('[scotiabank] En feriado usa el día en que llegó el correo, y el cambio de año no manda el pago a otro año',_fe['fechas']==['2026-12-25 08:45','2026-12-31 08:45','2026-12-31 23:58','2026-10-21 18:53','2026-12-19 23:59'],_fe['fechas'])
    _fal=pg.evaluate("""async()=>{const d=JSON.stringify(D),L=localStorage.getItem('fal.v4'),f=SYNC.fetchMails,g=SYNC.signedIn;
      const M={id:'falA',from:'notificaciones@pe.notificaciones.bancofalabella.com',subject:'Comprobante de transferencia',received:'2027-01-01T05:25:40Z',text:'Comprobante de transferencia Monto de transferencia S/ 11.00 Cuenta Cargo Cuenta Ahorro Soles Nro. de cuenta 5000000000000001 Comisión S/ 0.00 Destinatario PERSONA DE PRUEBA CCI 02300000000000000001 Tipo de moneda Soles Fecha 2027-01-01T00:25:34-03:00 Hora 22:25:31 Tipo de transferencia Inmediata Nro. de operación 999000111'};
      const row=['2027-01-01','22:25','Banco Falabella','Transferencias a terceros',11,'PERSONA DE PRUEBA','Celular','Cuenta Ahorro Soles','999000111',0,'','falA'];
      const row2=[...row];row2[0]='2026-12-31';D.G=[row,row2];D.P=[];D.I=[];D.unrec=[];D.conf={};D.fch={};
      const o={parse:(SYNC.parseMail(M)||{}).row?.fecha};
      SYNC.signedIn=()=>true;SYNC.fetchMails=async()=>[M];localStorage.removeItem('fal.v4');await falScan();o.flag=localStorage.getItem('fal.v4');o.fecha=D.G[0][0];o.filas=D.G.length;
      SYNC.fetchMails=f;SYNC.signedIn=g;D=JSON.parse(d);L===null?localStorage.removeItem('fal.v4'):localStorage.setItem('fal.v4',L);save();refresh();return o}""")
    chk('[falabella] La transferencia del 31/12 guardada con el 01/01 vuelve al 31/12 en una sola pasada',_fal['fecha']=='2026-12-31' and _fal['parse']=='2026-12-31' and _fal['filas']==1,_fal)
    chk('[scotiabank] Lo ya guardado cambia solo de fecha, sin duplicarse (al releer, en la relectura única y con otro dispositivo)',[_fe[k] for k in ['relee','scan','nube','otro','nuevo']]==['0|f2:2026-04-04,f1:2026-12-25','f2:2026-04-02,f1:2026-12-25|1']+['f2:2026-04-02,f1:2026-12-25']*2+['f1:2026-12-25'],_fe)
    # Viajes: hoteles, aerolíneas y agencias; no se lleva lo de otras categorías
    _vj=pg.evaluate("""()=>['Hotel Costa del Sol','HOSTAL EL SOL','LATAM AIRLINES PERU','JetSmart','Booking.com','Falabella Viajes','Inka Tours','UBER *TRIP','Piscina Municipal','Cineplanet','Tottus','Restaurante Tourist','Google Latam'].map(n=>SYNC.cat(n))""")
    chk('[categorías] Viajes reconoce hoteles, aerolíneas y agencias sin llevarse lo de otras categorías',_vj==['Viajes']*7+['Transporte','Deporte y actividades','Entretenimiento','Mercado y supermercado','Restaurantes y delivery','Suscripciones'],_vj)
    _pl=pg.evaluate("""()=>Object.fromEntries(['Taxi','Mototaxi','Pasaje','Pasajes a casa','Bus','Combi','Pasaje piscina','Pasaje al mercado','Helado','Heladería','Helados piscina','Cine','Parque de diversiones','Museo','Centro recreacional','Entrada piscina','Taxi al hotel','Pasaje Latam','Autobusqueda','Medicina','Medicinel','BUSTAMANTE'].map(n=>[n,SYNC.cat(n)]))""")
    _pe={'Transporte':['Taxi','Mototaxi','Pasaje','Pasajes a casa','Bus','Combi','Pasaje piscina','Pasaje al mercado'],'Restaurantes y delivery':['Helado','Heladería','Helados piscina'],'Entretenimiento':['Cine','Parque de diversiones','Museo'],'Deporte y actividades':['Centro recreacional','Entrada piscina'],'Viajes':['Taxi al hotel'],'Otros':['Autobusqueda','Medicina','Medicinel','BUSTAMANTE']}
    _pm=[(n,_pl[n]) for c,L in _pe.items() for n in L if _pl[n]!=c]
    chk('[categorías] Reconoce taxi, pasaje, bus, helado, cine, museo y centro recreacional, con pasaje y helado antes que piscina',_pm==[],_pm)
    pg.evaluate("()=>{closeAll();quickForm('g')}");pg.wait_for_timeout(800);_qp=[]
    for _t in ['Pasaje piscina','Entrada piscina','Helado piscina']:
        pg.fill('#pov.on #pop input[placeholder*="Pollería"]',_t);pg.wait_for_timeout(300);_qp.append(pg.evaluate("document.querySelector('#pov.on #pop .qk button.on')?.textContent.trim()"))
    pg.evaluate("closeAll()");pg.wait_for_timeout(300)
    chk('[registrar gasto] La rutina de piscina marca sola Transporte, Deporte y Restaurantes',_qp==['Transporte','Deporte y actividades','Restaurantes y delivery'],_qp)
    chk('[categorías] Viajes tiene su nombre y su ícono propio',pg.evaluate("CL['Viajes']==='Viajes'&&ddIcon('fc','Viajes')===ICO.maleta&&!!ICO.maleta"))
    # Último día del mes: sigue abierto hasta las 23:59:59 (hora de Perú) y recién a las 00:00 empieza el mes nuevo, en cero
    _um=pg.evaluate("""()=>{const RD=Date,d=JSON.stringify(D),L=['hoy.graf','meta'].map(k=>[k,localStorage.getItem(k)]),m0=st.mes,b0=st.banco,c0=st.cat,mt=st.meta,q=document.body.dataset.t,o={};
      st.mes='';st.banco='';st.cat='';
      const en=(iso,act,g)=>{const T=RD.parse(iso);window.Date=class extends RD{constructor(...a){a.length?super(...a):super(T)}static now(){return T}};
       localStorage.setItem('hoy.graf',g);D.G=[];for(let i=1;i<=+act.slice(8);i++)D.G.push([act.slice(0,8)+String(i).padStart(2,'0'),'09:00','BBVA','Compras',10,'X','Plin',null,'n'+i,0,'','u'+i]);D.actualizado=act;
       try{show('res')}finally{window.Date=RD}const t=document.querySelector('#hoy').textContent;return [document.querySelector('#hoy .gv')?'medidor':document.querySelector('#hoy .hb1n')?'actual':'cerrado',/Último día del mes/.test(t)?'ultimo':(/Quedan \\d+ días?/.exec(t)||[''])[0]].join(':')};
      o.r=[en('2026-12-30T14:00:00Z','2026-12-30','medidor'),en('2026-12-31T05:00:00Z','2026-12-31','medidor'),en('2027-01-01T04:59:59Z','2026-12-31','medidor'),en('2026-12-31T14:00:00Z','2026-12-31','actual'),en('2026-12-31T14:00:00Z','2026-12-30','medidor'),en('2027-01-01T05:00:00Z','2026-12-31','medidor'),en('2027-01-01T05:00:00Z','2026-12-30','medidor'),en('2027-01-01T05:00:00Z','2027-01-01','actual'),en('2026-02-28T14:00:00Z','2026-02-28','medidor')];
      D=JSON.parse(d);L.forEach(([k,v])=>v===null?localStorage.removeItem(k):localStorage.setItem(k,v));st.mes=m0;st.banco=b0;st.cat=c0;st.meta=mt;show(q);return o.r}""")
    chk('[Hoy] El último día del mes mantiene el gráfico elegido hasta las 23:59:59; a las 00:00 (hora de Perú) empieza el mes nuevo, en cero',_um==['medidor:Quedan 1 día','medidor:ultimo','medidor:ultimo','actual:ultimo','medidor:ultimo','medidor:Quedan 30 días','medidor:Quedan 30 días','actual:Quedan 30 días','medidor:ultimo'],_um)
    # Registrar gasto: sin categoría marcada; se marca sola solo si se reconoce lo escrito
    pg.evaluate("()=>{closeAll();quickForm('g')}");pg.wait_for_timeout(800)
    _q=lambda:pg.evaluate("(()=>{const p=document.querySelector('#pov.on #pop');const on=[...p.querySelector('.qk').querySelectorAll('button.on')].map(b=>b.textContent);const ok=p.querySelector('.pcf .pc1');return {on,dis:ok.disabled,er:p.querySelector('.cc-er').textContent,lb:[...p.querySelectorAll('.cc-f')].map(e=>e.textContent)[1]}})()")
    _q0=_q()
    pg.fill('#pov.on #pop input[placeholder*="Pollería"]','Pollería Don Beto');pg.wait_for_timeout(300);_q1=_q()
    pg.fill('#pov.on #pop input[placeholder*="Pollería"]','xqzw');pg.wait_for_timeout(300);_q2=_q()
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop .qk button')].find(b=>/Teléfono/.test(b.textContent)).click()");pg.wait_for_timeout(200)
    pg.fill('#pov.on #pop input[placeholder*="Pollería"]','Pollería Don Beto');pg.wait_for_timeout(300);_q3=_q()
    chk('[registrar gasto] Al abrir no hay categoría marcada y "Guardar gasto" está desactivado con aviso',_q0['on']==[] and _q0['dis'] and 'Elige una categoría' in _q0['er'],_q0)
    chk('[registrar gasto] Al escribir "Pollería" se marca sola Restaurantes y delivery, se activa Guardar y dice "según lo que escribiste"',any('Restaurantes' in x for x in _q1['on']) and not _q1['dis'] and 'según lo que escribiste' in _q1['lb'],_q1)
    chk('[registrar gasto] Si lo escrito no se reconoce, la marcada sola se quita',_q2['on']==[] and _q2['dis'],_q2)
    chk('[registrar gasto] Si eliges tú la categoría, escribir después no la cambia',len(_q3['on'])==1 and 'Teléfono' in _q3['on'][0],_q3)
    pg.screenshot(path='/tmp/rg.png');pg.evaluate("closeAll()");pg.wait_for_timeout(300)
    # tarjeta fija con el movimiento en "Elegir categoría" y en "Aplicar a..."
    pg.evaluate("D.G.push(['2026-09-06','09:00','BBVA','Mascotas',5,'Veterinaria Test','Yape',null,'ord0',0,'','ord0'])")
    _abre()
    _mk1=pg.evaluate("(()=>{const w=document.querySelector('#pov.on #pop .mvk');return w?[getComputedStyle(w).position,w.innerText.includes('Veterinaria Test'),w.innerText.includes('S/ 5.00')]:null})()")
    pg.evaluate("[...document.querySelectorAll('#pov.on #pop .cc-r')].find(b=>/Hogar/.test(b.textContent)).click()");pg.wait_for_timeout(700)
    _mk2=pg.evaluate("(()=>{const w=document.querySelector('#pov.on #pop .mvk');return !!w&&w.innerText.includes('Veterinaria Test')})()")
    pg.evaluate("closeAll();D.G=D.G.filter(r=>r[8]!=='ord0');save()");pg.wait_for_timeout(200)
    chk('[categorías] Elegir categoría y "Aplicar a..." muestran fija la tarjeta del movimiento (nombre y monto)',_mk1==['sticky',True,True] and _mk2,(_mk1,_mk2))
    pg.evaluate("closeAll()");pg.wait_for_timeout(300)
    chk('[categorías] Con orden fijo se mantiene el orden de siempre',_cat['fijo'][0]=='Transferencias a terceros' and _cat['fijo']!=_cat['uso'],_cat['fijo'][:3])
    chk('[categorías] Incluye Hogar, Mascotas y Seguros y trámites',all(x in _cat['fijo'] for x in ['Hogar','Mascotas','Seguros y trámites','Deporte y actividades','Familia y regalos']),_cat['fijo'])
    chk('[categorías] En modo chips se muestran como chips, sin filas',_cat['chips']==len(_cat['fijo']) and _cat['sinFilas']==0,(_cat['chips'],_cat['sinFilas']))
    chk('[correos/filtros] Sin errores de JavaScript',not errs,errs[:2])
    ctx.close()
    b.close()
print('\n'.join('✔ '+x for x in OK))
if FALLOS:
    print('\n'.join('✘ '+x for x in FALLOS));print(f'\nBLOQUEADO: {len(FALLOS)} falla(s). No se publica.');sys.exit(1)
print(f'\nTodo correcto ({len(OK)} comprobaciones).')
