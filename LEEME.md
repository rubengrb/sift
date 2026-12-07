# Mis gastos diarios — app instalable (PWA)

Funciona sola, sin Claude. Lee tus avisos bancarios de Outlook con tu permiso (solo lectura) y guarda el historial en tu propio dispositivo.

## Paso 1. Subir la app a GitHub Pages
1. Entra a github.com e inicia sesión. Crea un repositorio nuevo, por ejemplo `mis-gastos` (público; no contiene tus datos).
2. En el repositorio: "Add file" > "Upload files" y arrastra TODOS los archivos de esta carpeta (index.html, sync.js, config.js, sw.js, manifest.webmanifest y los iconos .png). "Commit changes".
3. "Settings" > "Pages" > Source: "Deploy from a branch" > Branch: `main` / `(root)` > Save.
4. En 1 o 2 minutos tu app estará en `https://TU-USUARIO.github.io/mis-gastos/`. Anota esa dirección (con la barra final).

## Paso 2. Crear tu conexión con Outlook (gratis, una sola vez)
1. Entra a https://entra.microsoft.com con tu cuenta rubengrb@outlook.com.
2. "Applications" > "App registrations" > "New registration".
3. Nombre: `Mis gastos`. Tipo de cuenta: "Personal Microsoft accounts only".
4. Redirect URI: plataforma "Single-page application (SPA)" y la dirección del paso 1 (exactamente igual, con la barra final). "Register".
5. En "API permissions" > "Add a permission" > "Microsoft Graph" > "Delegated" > marca `Mail.Read` > "Add".
6. Copia el "Application (client) ID" de la página principal de la app.
(Si Microsoft te pide crear un "directorio" o cuenta gratuita de Azure, acéptalo: es gratis.)

## Paso 3. Abrir y conectar
1. Abre la dirección de tu app. La primera vez te pide cargar tus datos: toca "Importar copia" y elige el archivo `gastos-datos.json`.
2. Toca el engranaje (Ajustes), pega el Client ID, "Guardar" y "Conectar con Outlook". Acepta el permiso de solo lectura.
3. Desde ahí, "Actualizar ahora" trae tus movimientos nuevos. También se actualiza sola al abrir y cada 10 minutos mientras está abierta.

## Instalarla como app
- Android/Chrome o PC: menú del navegador > "Instalar app".
- iPhone: Safari > Compartir > "Añadir a pantalla de inicio".

## Cosas a tener en cuenta
- Cada cierto tiempo (aprox. cada 24 horas sin usarla) Microsoft pide volver a entrar; basta tocar "Actualizar ahora".
- Tu historial vive solo en el dispositivo. En Ajustes puedes "Exportar copia" y llevarla a otro con "Importar copia".
- Los avisos con un formato que la app aún no sabe leer no se pierden en silencio: aparecen en Ajustes como "Correos que no reconocí".
