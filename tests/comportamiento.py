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
        try: pg.clock.set_fixed_time(datetime.datetime(2026,12,8,19,0,0))
        except Exception: pass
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
            an=pg.evaluate("document.querySelector('#pop').getAnimations().filter(x=>x.playState==='running').length")
            pos=[pg.evaluate("[Math.round(document.querySelector('#pop').getBoundingClientRect().top),getComputedStyle(document.querySelector('#pop')).opacity]") for _ in range(4) if not pg.wait_for_timeout(70)]
            chk(f'[{modo}] Cambiar color no hace parpadear ni repetir la ventana',an==0 and len(set(map(tuple,pos)))==1 and pos[0][1]=='1',f'anim {an}, posiciones {pos}')
            pg.wait_for_timeout(600)
            pg.evaluate("(()=>{const s=[...document.querySelectorAll('#pop button[aria-label^=Color]')];s[0]&&s[0].click()})()")
        pg.evaluate("closeAll()");pg.wait_for_timeout(500)
        chk(f'[{modo}] Sin errores de JavaScript',not errs,errs[:2])
        ctx.close()
    b.close()
print('\n'.join('✔ '+x for x in OK))
if FALLOS:
    print('\n'.join('✘ '+x for x in FALLOS));print(f'\nBLOQUEADO: {len(FALLOS)} falla(s). No se publica.');sys.exit(1)
print(f'\nTodo correcto ({len(OK)} comprobaciones).')
