# Fase 6 — Despliegue y acceso remoto

**Estado (2026-11-30): en curso.** Hechos: la seguridad previa al túnel (revocación de sesiones, límites de intentos, documentación de la API apagada, auditorías) y Docker. Hecho también (2026-11-28), probado con un **túnel real de Cloudflare** (`cf tunnels quick-start`, temporal y sin cuenta): **el servidor sirve la interfaz compilada** en el mismo puerto que la API (sin Node ni nginx) y el prefijo `/api`; por eso **el CORS de producción no hace falta** (mismo origen) y el límite de intentos ya entiende `CF-Connecting-IP` (probado con cabeceras simuladas y con el túnel real). Hecho (2026-11-30): el **empaquetado portable** de Windows (`ClaseAIdia.spec`, `lanzador.py`, `scripts/construir_exe.py`) y la configuración del PC sin suspensión (`instalar.ps1`: `powercfg` y `SetThreadExecutionState`; quedan a mano la BIOS y el inicio de sesión automático, ver README), probados en un Windows 11 de desarrollo. Probado también el release 0.1.1 descargado de GitHub en un equipo limpiado (no uno nuevo), y (2026-12-01) la **0.1.3** en un Windows 11 de Docker sin el runtime de Visual C++: clase real de 92 min en 27,8 min (pico 8,4 GB de 12) y recuperación tras dos cortes de luz simulados. Los releases `v0.1.0` y `v0.1.1` (sin los archivos de la GPL) se retiraron el 2026-12-01; quedan la `0.1.2` y la `0.1.3`. Faltan: probarlo en un equipo limpio de verdad (antivirus y cortafuegos del colegio); la réplica Turso/libSQL se descartó. **El túnel permanente con dominio propio queda en pausa (2026-11-28): no hay dominio ni se quiere comprar por ahora.** Sin dominio, el acceso remoto es la red del colegio (lo más privado y ya funciona), un túnel temporal de Cloudflare (la dirección cambia en cada arranque) o, sin probar, Tailscale Funnel (nombre fijo gratis, en beta y con límites de ancho de banda sin publicar). Para el piloto se sugiere solo la red local.

Última fase antes del piloto. Requiere que las Fases 1-5 estén funcionando en dev/local — esta fase es sobre empaquetar y exponer lo ya construido, no sobre nueva funcionalidad de producto.

## Qué debe tener

- **Empaquetado portable (PyInstaller)** — hecho (2026-11-30): carpeta sin instalador y sin administrador, la vía principal de instalación (README, «Programa portable»). El servidor entrega la interfaz (`interfaz/api/sitio_web.py`; `nucleo/empaquetado.py` encuentra la carpeta dentro del paquete) y el mismo `.exe` hace de trabajador (`ClaseAIdia.exe trabajador clase <id>`). Docker (ya armado desde antes) queda como alternativa documentada para colegios con soporte técnico, no como reemplazo.
- **Túnel de acceso remoto (tipo Cloudflare Tunnel)**: expone el propio servidor del colegio directo a internet, sin servidor intermediario de terceros. Solo debe quedar expuesto lo que corresponde: vistas de alumno/UTP y revisión de clases pasadas del profesor (todo lo que es solo texto ya procesado) — **nunca** la pantalla de control de clase en vivo (Fase 4), que debe seguir restringida a la red local.
- ~~**Turso/libSQL**: réplica en la nube de la SQLite local~~ **Descartada (2026-11-28)**: el túnel ya da acceso remoto directo, sin intermediarios, y una réplica en un servicio de terceros llevaría RUT y nombres de menores fuera del colegio (Ley 21.719). Ver `CLAUDE.md`, «Decisiones ya evaluadas».
- **CORS de producción**: ~~reemplazar los orígenes de desarrollo por el dominio real del túnel~~ **no hace falta (2026-11-28)**: la interfaz y la API las sirve el mismo servidor, así que comparten origen y el navegador no hace pedidos entre orígenes. Los orígenes permitidos siguen siendo solo los de desarrollo, nunca `*`.
- **Configuración del PC del colegio**: debe permanecer encendido de forma permanente (sin suspensión) para que el túnel funcione — esto es una instrucción operativa para el piloto, no código, pero debe quedar documentada en las notas de instalación.

## Licencias al empaquetar (2026-11-28; ver `THIRD_PARTY_LICENSES.md`)

- **`ffmpeg`**: el paquete portable (2026-11-30) lo lleva, en una compilación **LGPL v3** (FFmpeg-Builds, no GPL), con el texto de la licencia y la dirección del código fuente en `licencias/` (`scripts/construir_exe.py` los copia). Va como programa aparte, no enlazado al nuestro. Si se prefiere no repartirlo, que lo instale el colegio, como antes (`--sin-ffmpeg`).
- **PyAV (`av`) trae `libx264` y `libx265` (GPL)**: si se arma un paquete (PyInstaller o un zip con el entorno) que los incluya, hay que cumplir la GPL para esas partes; instalar con `pip` en cada colegio evita repartirlos. **Comprobado el 2026-11-30: el paquete portable SÍ los incluye** (`_internal\av.libs\libx264-*.dll` y `libx265-*.dll`; `avcodec` está enlazada a x264). **Resuelto desde el código (2026-11-30)**: el paquete lleva el texto de la GPL (`licencias/GPL-2.0.txt`, `GPL-3.0.txt`) y la oferta por escrito del código fuente con las direcciones exactas (`licencias/CODIGO_FUENTE_GPL.txt`), y se copian solos al armar el paquete. **Hecho**: la `0.1.2` (armada en una máquina virtual con Windows 11, 2026-11-30) los trae y arranca también en un Windows sin runtime de Visual C++ (la `0.1.1` no: ver `QA.md`). **Hecho (2026-12-01)**: la `0.1.2` y la `0.1.3` están publicadas y los releases `v0.1.0` y `v0.1.1`, que no llevaban esos archivos ni el runtime, se borraron (las etiquetas quedan). La `0.1.3` usa `av` 18.1.1 (la 18.1.0 la retiró PyPI) con `libx265` 4.3: la oferta ya lo dice. **Al armar el release, comprimir la carpeta antes de ejecutar nada desde ella**: el propio `.exe` crea un `.env` con la clave de sesión y viajaría en el zip.
- **`mathml2omml` (LGPL-3.0), `soxr` (LGPL-2.1) y `elkjs` (EPL-2.0)**: **su licencia y su aviso van en el paquete desde 2026-12-01** (`licencias/`, con el `LEEME.txt` que dice dónde está su código fuente), y también `THIRD_PARTY_LICENSES.md` en la raíz de la carpeta (`copiar_documentos`). Antes de eso el zip de la 0.1.3 no los traía: **entran con el próximo release**.
- **El modelo de fotos es `qwen3-vl:4b-instruct` (Apache 2.0)**: sin restricción especial. El anterior, `qwen2.5vl:3b`, es solo para investigación o evaluación (Qwen Research License): no ofrecerlo como función comercial sin pedir licencia a Alibaba. Además, `elkjs` (EPL-2.0, copyleft de archivo) llega al navegador por Mermaid: incluir su licencia al repartir.
- **Commons Clause**: un tercero (el colegio, un compañero, una empresa) no puede cobrar por instalar, hospedar ni dar soporte del programa sin permiso del titular.

## Bloqueantes no técnicos a resolver antes o durante esta fase

- Consentimiento informado de apoderados.
- Respaldo simple y periódico de la base de datos (estructura/texto, no audio).

## Pendientes detectados antes (ver `QA.md`, 2026-09-29)

- [x] La API no arrancaba con la salida redirigida en Windows (`UnicodeEncodeError` por el emoji del aviso de `JWT_SECRET_KEY`) — corregido el 2026-10-01: el aviso es solo ASCII. Si se agregan otros `print` de arranque, mantenerlos ASCII hasta empaquetar el `.exe`.
- [x] Límites de seguridad conocidos (hecho 2026-10-08; ver Fase 2, «Límites conocidos», y `README.md`, «Seguridad del acceso»):
  - [x] **Revocación de sesiones**: `usuarios.version_sesion` dentro del token; se sube al cambiar o resetear la clave o el PIN, desactivar la cuenta o `POST /auth/cerrar-sesiones`.
  - [x] Límite de intentos por dirección (30 en 10 min) y bloqueo de RUT inexistentes igual al de los reales. Sin límite global, a propósito. Detrás de un proxy hace falta `CABECERA_IP_CLIENTE`; el nginx de Docker ya la fija.
  - [x] `/docs`, `/redoc` y `/openapi.json` apagados salvo `API_DOCS=1`.
  - [x] `pip-audit` (solo marcaba `pip`, el instalador del entorno, ya actualizado) y `npm audit` (producción en 0; quedan 7 «high» en `shadcn`, herramienta de desarrollo que no llega al navegador).
  - [x] Que `cloudflared` entregue la dirección real al límite de intentos: con `CABECERA_IP_CLIENTE=cf-connecting-ip` (y `CONEXION_DIRECTA_ES_LOCAL=1`) el límite usa la de cada visitante y una conexión por el túnel nunca cuenta como red del colegio (`tests/test_sitio_web.py`, con cabeceras simuladas). **Confirmado con un túnel real de Cloudflare (2026-11-28)**, que además encontró y permitió corregir un error: con la cabecera configurada, los PC del colegio que se conectan directo dejaban de contar como red local (se agregó `CONEXION_DIRECTA_ES_LOCAL=1`, que Docker no usa).
- [x] Agregar `.env` a `.dockerignore` (hecho 2026-09-29, junto con el `.env.example` de la Fase 2).

## Checklist antes de la demo

- `pip-audit` y `npm audit` sin vulnerabilidades pendientes: **hecho el 2026-12-01** (había 42 CVE en Pillow 12.3.0 → 13.0.0, y `dompurify` 3.4.16 → 3.5.0 y `vite` 8.3 → 8.4.0 en el frontend; ahora 0 en ambos). Repetir justo antes de la entrega: aparecen nuevos cada semana.
- Revisar enlaces rotos y velocidad de carga en celular.
- Flujo completo de punta a punta: grabar → procesar → aprobar → ver como alumno.
- Probar en el hardware modesto de referencia (VM con pocos núcleos y poca RAM).
- Repo sin datos reales de alumnos ni audios de prueba commiteados, y privado mientras contenga cualquier dato del piloto.

## Fuera de esta fase

- Modo universidad con servidor centralizado multi-sala — fuera de alcance explícito.

## Verificación esperada

- Ejecutar el `.exe` generado por PyInstaller en una máquina limpia (sin Python instalado) y confirmar que arranca.
- Acceder a una vista de alumno/UTP desde fuera de la red del colegio a través del túnel, y confirmar que la pantalla de control de clase en vivo **no** es alcanzable desde ahí.
- ~~Confirmar la réplica de Turso~~ (descartada).
