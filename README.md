# Litron

Asistente personal propio, escrito en Python. Combina un modelo de lenguaje intercambiable (en la nube o en local), una memoria en markdown compatible con Obsidian, skills que se cargan solo cuando hacen falta y herramientas externas mediante MCP. Sin base de datos.

## Cómo funciona

1. Escribes un mensaje en la consola.
2. Litron lo envía al modelo junto con la lista de herramientas, el catálogo de skills y el índice de la memoria.
3. Si el modelo pide una herramienta (leer una nota, buscar, escribir, cargar una skill o usar un servidor MCP), Litron la ejecuta y le devuelve el resultado.
4. El ciclo se repite hasta que el modelo responde con texto o se alcanza `max_steps`.

Si el modelo principal falla por saturación, límite de cuota o falta de conexión, Litron pasa automáticamente al siguiente de la lista.

## Estructura

```
Litron/
├── config.yaml
├── .env
├── litron/
│   ├── __main__.py
│   ├── agent.py
│   ├── mcp_client.py
│   ├── memory.py
│   ├── projects.py
│   ├── resources.py
│   ├── sessions.py
│   ├── skills.py
│   ├── server/
│   │   ├── app.py
│   │   ├── hub.py
│   │   └── __main__.py
│   ├── voice/
│   │   ├── stt.py
│   │   ├── tts.py
│   │   └── text.py
│   ├── tools/
│   │   ├── base.py
│   │   ├── notes.py
│   │   ├── projects.py
│   │   └── skills.py
│   └── servers/
│       └── files.py
├── skills/
│   └── <nombre>/SKILL.md
├── sessions/
├── voices/
├── web/
├── shared/
└── vault/
    ├── index.md
    └── ...
```

- `config.yaml`: modelos, servidores MCP, número máximo de pasos y rutas.
- `.env`: claves de API. No se sube a Git.
- `litron/agent.py`: bucle del agente, conversación y respaldo entre modelos.
- `litron/server/`: la API HTTP (FastAPI). `app.py` define las rutas, `hub.py` gestiona las conversaciones abiertas, los turnos y las confirmaciones.
- `litron/voice/`: voz local. `stt.py` graba el micrófono y transcribe con faster-whisper; `tts.py` habla con Piper; `text.py` limpia el markdown antes de leer.
- `web/`: la interfaz web (React Router v8 en modo SPA, estilos con Tailwind CSS v4, instalable como PWA). Tiene modo claro y oscuro: el botón de la barra superior (sol/luna) alterna entre ambos, la elección se guarda en el navegador y, mientras no elijas, se sigue el tema del sistema. Los colores están como variables en `web/app/app.css`. Se compila y la sirve el propio servidor.
- `voices/`: modelos de voz de Piper. No se suben a Git.
- `litron/tools/`: las herramientas del modelo. Cada módulo define sus `SPECS` (esquemas) y `HANDLERS` (funciones); `__init__.py` los reúne. Para añadir una herramienta se crea o amplía un módulo ahí.
- `litron/mcp_client.py`: conexión con servidores MCP y filtrado de herramientas.
- `litron/memory.py`: lectura, escritura, búsqueda y enlaces de la bóveda.
- `litron/projects.py`: seguimiento de proyectos personales (crear, registrar avances, pasos, resumen).
- `litron/resources.py`: lo que comparten todas las conversaciones (bóveda, skills, proyectos, MCP, sesiones) y el cerrojo que hace que el modelo atienda un turno cada vez.
- `litron/sessions.py`: guardado, listado, búsqueda y borrado de conversaciones.
- `litron/skills.py`: catálogo y carga de skills.
- `litron/servers/files.py`: servidor MCP propio, de solo lectura, para una carpeta.
- `sessions/`: una conversación por archivo `.jsonl`. No se sube a Git ni está dentro de la bóveda.
- `shared/`: la carpeta que el servidor de archivos deja leer al modelo.
- `vault/`: la memoria. Se puede abrir como bóveda en Obsidian.
- `skills/`: una carpeta por skill, cada una con su `SKILL.md`.

## Instalación (Windows, PowerShell)

Requiere Python 3.12 o 3.13. Con versiones más recientes algunas dependencias pueden no tener paquetes precompilados en Windows.

```powershell
cd ruta\a\Litron
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Edita `.env` y añade las claves que vayas a usar. Después, desde la raíz del proyecto:

```powershell
python -m litron
```

Comandos dentro de Litron: `/notas`, `/skills`, `/mcp`, `/copias`, `/deshacer`, `/reset` y `/salir`.

## Configurar modelos

`config.yaml` contiene una lista ordenada. Litron usa el primero y, si falla con un error recuperable (servicio saturado, límite de cuota, tiempo agotado o conexión caída), prueba el siguiente.

```yaml
models:
  - name: gemini/<modelo>
  - name: groq/<modelo>
  - name: openai/<identificador-en-lm-studio>
    api_base: http://localhost:1234/v1
max_steps: 8
vault_path: vault
skills_path: skills
index_note: index
confirm_writes: true
```

Cada entrada admite opcionalmente `api_base`, `temperature` y `timeout` (60 segundos por defecto).

Una respuesta vacía del modelo (sin texto ni herramientas) también se trata como fallo y se pasa al siguiente. Los errores que no se resuelven cambiando de modelo, como una clave inválida o un nombre de modelo inexistente, no activan el respaldo y se muestran tal cual.

### Gemini

1. Crea una clave en Google AI Studio.
2. Guárdala en `.env` como `GEMINI_API_KEY`. Las claves de Gemini suelen empezar por `AIza`.
3. Usa `name: gemini/<modelo>`. Comprueba en AI Studio qué modelos tienes disponibles, porque los nombres cambian y los más antiguos dejan de estar disponibles para cuentas nuevas.

### Groq

1. Crea una clave en la consola de Groq. Empiezan por `gsk_`.
2. Guárdala en `.env` como `GROQ_API_KEY`.
3. Usa `name: groq/<identificador>`. El identificador es el que muestra la consola de Groq, que puede incluir una barra (por ejemplo `groq/openai/<modelo>`). Elige un modelo que soporte uso de herramientas.

### Modelo local con LM Studio

1. En LM Studio, abre la pestaña Developer, carga el modelo y activa el servidor local (puerto 1234 por defecto).
2. Ajusta el contexto a unos 8192 y deja el offload a GPU al máximo.
3. Copia el identificador del modelo, que puedes ver con `curl http://localhost:1234/v1/models`.
4. En `config.yaml`, usa `name: openai/<identificador>` y `api_base: http://localhost:1234/v1`. Sin `api_base`, el prefijo `openai/` envía la petición a los servidores reales de OpenAI.
5. En `.env`, añade `OPENAI_API_KEY=local`. El servidor local no la valida, pero LiteLLM la exige.

Con 8 GB de VRAM, usa modelos de entre 7B y 8B cuantizados. Los modelos pequeños fallan más al encadenar herramientas.

### Otros proveedores

Con LiteLLM basta con cambiar `name` y la clave correspondiente en `.env`:

- OpenRouter: `openrouter/<modelo>` y `OPENROUTER_API_KEY`.
- Ollama: `ollama/<modelo>` con `api_base: http://localhost:11434`.

## Memoria

La memoria son notas `.md` dentro de `vault/`. Litron puede listarlas, leerlas, buscarlas, escribirlas, añadirles contenido y consultar sus enlaces `[[...]]`.

- `vault/index.md` se incluye en cada conversación. Mantenlo corto y enlaza desde él lo importante.
- Las notas se pueden organizar en subcarpetas (`proyectos/`, `diario/`).
- Litron no puede leer ni escribir fuera de `vault/`.
- La búsqueda separa la consulta en palabras y devuelve las notas que las contienen todas, ya sea en el nombre o en el contenido.
- La conversación no se guarda entre sesiones: solo persiste lo que se escriba en las notas.

### Protección al escribir

- **Copia antes de sobrescribir.** Cada vez que una nota existente cambia de contenido, la versión anterior se guarda en `vault/.litron-backups/`, con un máximo de 20 copias por nota. Aplica a cualquier escritura, incluidas las de las herramientas de proyecto. Añadir contenido al final de una nota no genera copia, porque no pierde nada.
- **Confirmación al reemplazar.** Si el modelo intenta reemplazar una nota entera con `write_note`, Litron te lo pregunta en la terminal y muestra cuántas líneas se eliminan y se añaden, un fragmento de cada una y un aviso si el texto nuevo es mucho más corto. Crear una nota nueva o añadir contenido no pide confirmación. Si no respondes `s`, no se escribe nada y el modelo recibe el aviso de que no está autorizado. Se desactiva con `confirm_writes: false`.
- **Deshacer.** `/copias <nota>` lista las copias, de la más reciente a la más antigua, y `/deshacer <nota> [número]` restaura la elegida (la última por defecto). Antes de restaurar, la versión actual también se guarda, así que se puede volver atrás. Las copias no aparecen en la búsqueda ni en `/notas`, y el modelo no puede leerlas ni escribirlas.
- La carpeta `vault/.litron-backups/` está en `.gitignore`.

## Arquitectura: núcleo y clientes

El agente no imprime nada: informa de lo que pasa con eventos, y quien lo use (el CLI hoy, una API después) decide cómo mostrarlos. `agent.run(texto, on_event=función)` emite:

| Evento | Campos | Cuándo |
|---|---|---|
| `tool.start` | `name`, `args` | Antes de ejecutar una herramienta |
| `tool.end` | `name`, `ok` | Al terminar la herramienta |
| `fallback` | `model`, `reason` | Un modelo falló y se pasa al siguiente |
| `notice` | `text` | Avisos (por ejemplo, que se resumió el historial) |
| `message` | `text` | Respuesta final |
| `done` | `model`, `tools`, `failures` | Fin del turno |

- `agent.fork()` crea otra conversación que comparte los recursos (bóveda, MCP, sesiones) pero tiene su propio historial. Así podrá haber varios clientes a la vez.
- El modelo atiende un turno cada vez. Si otra conversación está en curso, `run` espera hasta `queue_timeout` segundos (por defecto 120) y lanza `Busy`.
- Si quien escucha los eventos falla (por ejemplo, un cliente que se desconecta), el turno continúa y se guarda igualmente.

## API

Litron también se puede usar por HTTP, que es lo que consumirán el HUD web y el móvil. Es gratis: FastAPI y uvicorn.

```powershell
pip install -r requirements-server.txt
python -m litron.server
```

Escucha en `127.0.0.1:8765` (solo tu PC). Todas las rutas, salvo `/health`, exigen la cabecera `Authorization: Bearer <token>`. El token es `LITRON_TOKEN` de tu `.env`; si no existe, el servidor genera uno temporal y lo imprime. Ponlo en `.env` (una cadena larga y aleatoria) para que no cambie.

| Ruta | Qué hace |
|---|---|
| `POST /chat` | Envía `{"message", "session"?, "voice"?}` y devuelve un flujo SSE con los eventos del turno |
| `POST /confirm/{id}` | Responde `{"allow": true/false}` a una confirmación pendiente |
| `GET /sessions`, `GET /sessions/{id}`, `GET /sessions/search?q=` | Historial |
| `PATCH /sessions/{id}`, `DELETE /sessions/{id}` | Cambiar título, borrar |
| `GET /notes`, `GET /notes/{ruta}`, `GET /projects`, `GET /tools` | Consulta de la memoria, los proyectos y las herramientas |
| `GET /status` | Modelos, estado del MCP y si el modelo está ocupado |
| `GET /health` | Sin autenticación; comprueba que el servidor responde |

Eventos de `/chat`: los del agente (`tool.start`, `tool.end`, `fallback`, `notice`, `message`, `done`) más `session` (primer evento, con el identificador), `queued` (hay otro turno en curso), `confirm.request` y `confirm.resolved` (confirmaciones), y `error`. Si `session` va vacío se crea una conversación nueva; con un identificador se continúa esa.

Ejemplo (sustituye `TU_TOKEN` por el valor de `LITRON_TOKEN` de tu `.env`; el servidor lee ese archivo, pero tu terminal no):

```powershell
curl.exe -N -H "Authorization: Bearer TU_TOKEN" -H "Content-Type: application/json" -d '{\"message\":\"hola\"}' http://127.0.0.1:8765/chat
```

Para generar un token: `python -c "import secrets; print(secrets.token_urlsafe(32))"`. Si PowerShell estropea las comillas del JSON, guarda el cuerpo en `body.json` y usa `-d "@body.json"`.

Cuando el agente va a sobrescribir una nota, emite `confirm.request` con el resumen del cambio y espera a que respondas en `/confirm/{id}`; si no contestas en `confirm_timeout` segundos (120), se deniega.

Seguridad: por defecto solo escucha en localhost, y cualquier acceso desde fuera (móvil, otro equipo) debe pasar por Tailscale. No lo expongas a internet.

## Web (PWA)

La interfaz web es un cliente más de la API: chat con el estado en vivo (qué herramienta usa, si espera tu confirmación, si un modelo falló y entró el siguiente), historial con búsqueda, renombrar y borrar, y una página de memoria con tus notas, proyectos y herramientas (solo lectura). Es gratis y no necesita Vercel: la sirve el mismo servidor.

Necesita Node 22.22 o superior (`node -v`).

```powershell
cd web
npm install
npm run build
cd ..
python -m litron.server
```

Abre `http://127.0.0.1:8765`, pega el `LITRON_TOKEN` de tu `.env` y listo. El token se guarda en ese navegador hasta que pulses "Cerrar sesión".

Para desarrollar la web con recarga en caliente, arranca el servidor y en otra terminal `npm run dev` dentro de `web/` (abre `http://localhost:5173`; ya está permitido en `cors_origins`).

La web está pensada para instalarse como app: en Chrome o Edge, "Instalar Litron"; en el móvil, "Añadir a la pantalla de inicio". Para el móvil hace falta HTTPS, que se consigue con Tailscale (siguiente paso).

Rutas de la web: `/`, `/c/<id>`, `/memoria` y `/login`. No choca con la API porque la API no responde a esas rutas con HTML.

## Conversaciones persistentes

Cada vez que arrancas, Litron empieza una conversación nueva. Las anteriores quedan guardadas y puedes consultarlas y retomarlas:

| Comando | Qué hace |
|---|---|
| `/nueva` (o `/reset`) | Empieza otra conversación; la actual queda guardada |
| `/sesiones` | Lista las conversaciones, la más reciente primero |
| `/continuar <n o id>` | Retoma una conversación con un breve recordatorio |
| `/buscar <texto>` | Busca en todas las conversaciones |
| `/titulo <texto>` | Cambia el título de la conversación actual |
| `/borrar <n o id>` | Borra una conversación (pide confirmación) |

- Se guarda texto plano, un turno por línea, en `sessions/<id>.jsonl`. No se tokeniza: los tokens dependen del modelo y no ocupan menos.
- El archivo se crea al terminar el primer turno. Del uso de herramientas solo se guarda el nombre.
- El modelo recibe un resumen de lo antiguo más los turnos recientes. Cuando el historial supera `history_budget_tokens` (por defecto 3000, pensado para el modelo local de 8K), el propio modelo que responde resume lo antiguo y se conservan hasta 6 turnos tal cual (menos si no caben).
- Si el resumen falla, se conserva el anterior y los mensajes más viejos dejan de enviarse; Litron te avisa.
- Las conversaciones pueden contener datos personales: `sessions/` está en `.gitignore`.

## Voz local

Todo funciona en tu PC, sin enviar audio a ningún servidor: faster-whisper transcribe lo que dices y Piper lee las respuestas.

Instalación (una vez, con el entorno virtual activo):

```powershell
pip install -r requirements-voice.txt
python -m piper_tts.download_voices es_ES-davefx-medium --download-dir voices
```

La primera vez que uses `/voz`, faster-whisper descarga su modelo (`small`, unos 250 MB) en la caché de tu usuario.

| Comando | Qué hace |
|---|---|
| `/voz` | Activa el modo voz |
| `/texto` | Vuelve al modo texto |

En modo voz, pulsa Enter en el prompt para empezar a grabar y Enter otra vez para terminar. También puedes seguir escribiendo; las respuestas se leen en voz alta mientras el modo esté activo. Ctrl+C mientras habla corta la voz.

Ajustes en `config.yaml`, sección `voice`:

- `stt_model`: `base` (rápido, menos preciso), `small` (equilibrio) o `medium` (más preciso y más lento).
- `beam_size`: precisión del reconocimiento. 5 es preciso; 1 es lo más rápido.
- `vocabulary`: palabras que Whisper debe esperar (tecnologías, nombres propios). Los nombres de las notas de `proyectos/` se añaden solos.
- `tts_voice`: la voz de Piper. Prueba varias con `python -m piper_tts.download_voices <voz> --download-dir voices`; por ejemplo `es_ES-sharvard-medium` o `es_MX-claude-high`.
- `tts_length_scale`: velocidad al hablar. Más de 1.0 habla más despacio, menos de 1.0 más deprisa.
- `tts_speaker_id`: número de hablante en las voces que tienen varios.
- `max_spoken_chars`: a partir de ahí lee solo el principio y avisa de que el resto está en pantalla.

En modo voz, Litron recibe una instrucción para contestar con una o dos frases cortas y sin formato, porque se leen en voz alta.

Los modelos corren en CPU: con Gemma en la GPU no compiten por ella, pero sí por la RAM.

## Seguimiento de proyectos personales

Litron lleva un registro de proyectos con herramientas propias, en lugar de pedirle al modelo que escriba las notas a mano: así el formato es siempre el mismo y funciona incluso con modelos pequeños. La skill `seguimiento-proyecto` le indica cuándo usar cada una. Cada proyecto es una nota `proyectos/<nombre>` con este formato:

```
---
estado: en-curso
prioridad: media
stack: Vue 3, Pinia
repo:
actualizado: AAAA-MM-DD
---
# Nombre

## Objetivo
## Estado actual
## Próximos pasos
- [ ] ...
## Registro
- AAAA-MM-DD: ...
```

Estados: `idea`, `en-curso`, `pausado`, `terminado`. Prioridades: `alta`, `media`, `baja`.

| Herramienta | Qué hace |
| --- | --- |
| `project_list` | Resume todos los proyectos: estado, prioridad, días desde la última actualización, próximo paso y último avance. |
| `project_create` | Crea un proyecto y lo añade al índice. |
| `project_log` | Añade un avance con la fecha de hoy al registro. |
| `project_update` | Cambia estado, prioridad, stack, repositorio, objetivo o estado actual. |
| `project_step` | Añade un próximo paso o marca uno como hecho. |
| `project_adopt` | Adapta una nota antigua al formato sin perder su contenido. |

El nombre del proyecto se localiza sin distinguir mayúsculas, espacios ni guiones (`LitroVegas`, `litro vegas` y `litrovegas` son el mismo). Las fechas y los cálculos de días los hace el código, no el modelo.

Ejemplos de uso:

- `crea el proyecto LitroVegas, es un casino simulado en Vue`
- `apunta que hoy terminé el blackjack de LitroVegas`
- `pasa Litron a pausado`
- `¿cómo va LitroVegas?`

La skill `resumen-semanal` repasa todos los proyectos y resume qué está en curso, qué lleva más de 14 días sin tocarse y cuál conviene retomar. No modifica ninguna nota.

Las notas de proyecto con otro formato aparecen como `SIN FORMATO` en el resumen, y `project_adopt` las adapta conservando todo su contenido (estado `en-curso` y prioridad `media` por defecto, que puedes corregir después).

## Skills

Una skill es una carpeta dentro de `skills/` con un `SKILL.md`:

```
---
name: mi-skill
description: Cuándo debe usarse, en una frase concreta.
---

Instrucciones paso a paso.
```

Al arrancar solo se muestran al modelo el nombre y la descripción. Cuando una descripción encaja con la tarea, el modelo carga el contenido completo con `load_skill`. Por eso la descripción es la parte más importante: es lo único que el modelo ve para decidir.

Reinicia Litron o usa `/reset` después de crear o modificar una skill.

## Servidores MCP

MCP es un estándar para que programas externos ofrezcan herramientas al modelo. Litron arranca los servidores indicados en `config.yaml`, lista sus herramientas y expone al modelo únicamente las que aparezcan en `allow`:

```yaml
mcp_servers:
  - name: files
    command: python
    args: ["-m", "litron.servers.files", "--root", "shared"]
    allow: [list_directory, read_text_file]
```

- `command: python` usa el Python del entorno virtual activo.
- Sin lista `allow`, el servidor no se conecta. Así, una herramienta nueva de un servidor nunca llega al modelo sin que la autorices.
- Las herramientas se muestran al modelo con el prefijo del servidor, por ejemplo `files__read_text_file`.
- Si un servidor falla al arrancar, Litron sigue funcionando sin él. El error del servidor aparece en las líneas anteriores al mensaje de arranque. `/mcp` muestra el estado de cada uno.
- Hay que ejecutar Litron desde la raíz del proyecto, porque el servidor se lanza con rutas relativas.

### Servidor de archivos

`litron/servers/files.py` da acceso de solo lectura a una carpeta (`shared/` por defecto) con dos herramientas: listar el contenido y leer archivos de texto. No puede salir de la carpeta raíz, bloquea `.env*`, `.git`, `.venv`, `node_modules` y `__pycache__`, rechaza archivos binarios y limita cuánto lee.

### Privacidad

Lo que el modelo lee de un servidor MCP forma parte de la conversación. Cuando responde un modelo en la nube (Gemini, Groq), ese contenido se envía a su proveedor. No pongas en `shared/` nada que no enviarías a un tercero, ni apuntes `--root` a carpetas con código o datos de otras personas o empresas.

Un archivo puede contener texto que parezca una instrucción. El prompt del agente le indica al modelo que trate lo que devuelva un servidor como información, pero un modelo pequeño puede dejarse engañar. Por eso los servidores se mantienen en solo lectura.

## Mover a otra máquina

1. Copia o clona el proyecto.
2. Crea un entorno virtual nuevo e instala `requirements.txt`.
3. Crea el `.env` a mano con tus claves.
4. Ajusta `api_base` si el servidor local está en otra dirección.

El proyecto no usa rutas absolutas.

## Seguridad

- Nunca subas `.env` a Git. Está incluido en `.gitignore`.
- Reemplazar una nota existente exige tu confirmación y cada sobrescritura guarda antes una copia (ver Protección al escribir).
- No guardes contraseñas ni datos sensibles en la bóveda si el repositorio es público.
- El contenido de `shared/` no se sube a Git, salvo `.gitkeep`.

## Limitaciones actuales

- Los resúmenes con modelos pequeños pueden perder detalles; la estimación de tokens es aproximada (3,5 caracteres por token).
- Los modelos pequeños pueden equivocarse al elegir herramientas o al reescribir notas.
- La confirmación solo se pide al reemplazar notas enteras con `write_note`. Añadir contenido y las herramientas de proyecto no la piden, aunque dejan copia.
- Los servidores MCP solo se lanzan como procesos locales; no hay conexión remota ni autenticación OAuth.
- La voz es por turnos (Enter para grabar); no hay palabra de activación ni interrupción mientras habla.

## Próximos pasos

- HUD.

## Acceso desde el móvil con Tailscale

Litron sigue escuchando solo en `127.0.0.1`. Tailscale publica ese puerto con HTTPS únicamente dentro de tu red privada (tailnet).

1. Instala Tailscale en el PC y en el móvil e inicia sesión con la misma cuenta.
2. En el panel de administración (login.tailscale.com), en DNS, activa MagicDNS y HTTPS Certificates.
3. Con Litron arrancado (`python -m litron.server`), en PowerShell:

```
tailscale serve --bg 8765
tailscale serve status
```

4. Abre en el móvil la URL `https://<equipo>.<tailnet>.ts.net` que muestra `status`, introduce el token e instala la web desde el menú del navegador.

Para dejar de publicarlo: `tailscale serve reset`. No uses `tailscale funnel`: expondría Litron a internet.

## Voz en el navegador

El botón del micrófono junto al cuadro de texto graba con el micrófono del dispositivo, el servidor transcribe con Whisper (el mismo modelo `stt_model` de `voice` en `config.yaml`) y Litron responde con texto y en voz alta con Piper. Cada respuesta tiene además un botón "Escuchar".

- Necesita HTTPS (por eso Tailscale) y los paquetes de voz instalados en el servidor: `pip install -r requirements-voice.txt`. Si no están, el botón no aparece.
- La voz de Piper debe estar descargada en `voices/`, igual que para la voz del terminal.
- Toca el micrófono para empezar y otra vez para enviar. "Cancelar" descarta la grabación. El máximo son 60 segundos.
- Lo dicho por voz se envía en modo voz: respuestas cortas y sin markdown. Lo escrito sigue funcionando como siempre.
- La primera transcripción tarda más porque se carga el modelo.
- Si la transcripción falla con `open() got an unexpected keyword argument 'metadata_errors'`, tienes PyAV 19 o superior, que ya no es compatible con faster-whisper. Ejecuta `pip install "av<19"` y reinicia el servidor.
- API: `GET /voice/status`, `POST /voice/transcribe` (audio en el cuerpo, devuelve `{"text": ...}`) y `POST /voice/speak` (`{"text": ...}`, devuelve audio WAV). Todas requieren el token.

## Recordatorios y notificaciones

Litron puede programar recordatorios y avisarte con una notificación en el móvil, sin servicios de pago (notificaciones web estándar con claves VAPID propias).

- Pídeselo por texto o voz: "recuérdame mañana a las 9 llamar a Marco" o "avísame en 20 minutos". Tiene tres herramientas: `set_reminder`, `list_reminders` y `cancel_reminder`, y siempre te confirma la hora exacta que ha programado.
- Los recordatorios se guardan en la nota `recordatorios` del vault, una línea por recordatorio (`- [ ] 2026-12-20 09:00 — texto`). Puedes editarla a mano; al avisarte se marca con `[x]`.
- El servidor revisa cada 30 segundos (`server.reminder_check_seconds`) y envía la notificación. Solo avisa mientras el servidor esté arrancado: si estaba apagado, los vencidos se avisan al volver a arrancarlo.
- Instala las dependencias del servidor (`pip install -r requirements-server.txt`, incluye `pywebpush`), reconstruye la web y arranca el servidor.
- En la web, "Memoria y herramientas" → Recordatorios → "Activar notificaciones" en cada dispositivo. Hay un botón de prueba. En iPhone solo funcionan con la web instalada en la pantalla de inicio (iOS 16.4 o superior).
- Las claves y las suscripciones se guardan en `push/` (ignorada por git). Si la borras, vuelve a pulsar "Activar notificaciones".
- Opcional en `config.yaml`, dentro de `server`: `push_contact` (por defecto `mailto:litron@example.com`; pon un correo tuyo) y `reminder_check_seconds`.
- API: `GET /reminders`, `GET /push/key`, `POST /push/subscribe`, `POST /push/unsubscribe`, `POST /push/test`.

## Resumen del día

Litron junta en un parte lo que tienes hoy, sin usar el modelo (es instantáneo): recordatorios de hoy y vencidos, próximos recordatorios (7 días), los pendientes del diario de hoy y de ayer (sección `## Pendiente` de `diario/AAAA-MM-DD`) y los proyectos en curso con su siguiente paso.

- En la web aparece como tarjeta "Tu día" en la pantalla de nueva conversación, con un botón para escucharlo. Si no hay nada que mostrar, no aparece.
- Por chat o voz: "¿qué tengo hoy?" o "dame mi resumen del día" hace que Litron use la herramienta `daily_briefing` y te lo cuente.
- Opcional, aviso cada mañana: en `config.yaml`, dentro de `server`, añade `briefing_time: "08:30"`. A esa hora (y hasta 4 horas después, una sola vez al día) llega una notificación con el recuento, por ejemplo "2 recordatorios · 3 pendientes · 2 proyectos en curso". Al tocarla se abre Litron con la tarjeta. Requiere las notificaciones activadas y el servidor arrancado.
- API: `GET /briefing`.
