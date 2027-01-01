#!/bin/bash
# Publicación de Sift con control obligatorio. Uso: tests/publicar.sh N "mensaje"
# Si la sintaxis o la prueba de comportamiento fallan, NO se copia ni se sube nada.
set -e
N=$1; MSG=$2; [ -z "$N" ] || [ -z "$MSG" ] && { echo "uso: publicar.sh N mensaje"; exit 2; }
cd /home/claude/pwa
sed -i "s/gastos-v[0-9]*/gastos-v$N/" sw.js
V=$(TZ=America/Lima date "+%d/%m %H:%M"); sed -i "s#APP_VER=\"[^\"]*\"#APP_VER=\"$V\"#" index.html
python3 -c "import re;s=open('index.html').read();open('/tmp/x.js','w').write('\n'.join(re.findall(r'<script>(.*?)</script>',s,re.S)))"
node --check /tmp/x.js; node --check sync.js; node --check sw.js
cd /home/claude && python3 mkprev.py gastos-datos.json 13 >/dev/null && cp pwa/config.js pwa/sync.js pwa/manifest.webmanifest preview/
/tmp/srv.sh 8921 /home/claude/preview
python3 pwa/tests/comportamiento.py http://localhost:8921/index.html || { echo "PUBLICACIÓN CANCELADA"; exit 1; }
cd /home/claude/pwa && mkdir -p ../sift/tests && cp index.html sync.js sw.js config.js manifest.webmanifest icon-192.png icon-512.png icon-maskable-512.png apple-touch-icon.png ../sift/ && cp tests/comportamiento.py tests/publicar.sh ../sift/tests/
cd ../sift && git add -A && git commit -q -m "$MSG

Co-Authored-By: Claude Haiku 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01XXwL6ysmenueGpujCfvHQJ" && git push -q origin main && echo "Publicado v$N"
