# Licencias de terceros

Este programa (ClaseAIdia) se publica con la licencia Apache 2.0 sujeta a la Commons Clause v1.0 (ver `LICENSE` y `NOTICE`). Esa licencia es **solo de nuestro
código**: cada biblioteca, modelo y programa que usamos conserva la suya, y esta lista las reúne. **No es asesoría legal**; para un uso comercial o una
distribución, que un abogado la revise.

Las tablas de bibliotecas las genera `python -m scripts.licencias_de_terceros` (Python: lo instalado en el entorno; interfaz: solo lo que llega al navegador).
Las secciones de modelos y programas son a mano y se verificaron el 2026-11-28.

## Modelos de IA (los baja el colegio con Ollama; no viajan con el programa)

| Modelo | Uso | Licencia | Lo que exige o limita |
|---|---|---|---|
| `gemma4:e2b` (Google) | resúmenes por defecto sin GPU | Apache 2.0 | Nada especial (conservar el aviso de licencia) |
| `llama3.2:3b` y `llama3.2:1b` (Meta) | resúmenes con GPU o con poca memoria | Llama 3.2 Community License | Mostrar «Built with Llama» y respetar su política de uso aceptable; el umbral de 700 millones de usuarios mensuales no aplica a un colegio. La aplicación muestra el aviso en «Ajustes» |
| `qwen3-vl:4b-instruct` (Alibaba Cloud) | **opcional**: leer fotos de la pizarra (el modelo por defecto desde el 2026-11-28) | Apache 2.0 | Nada especial. Se eligió por medirlo con fotos reales (ver `QA.md`). Usar siempre la etiqueta `-instruct` (la de `qwen3-vl:4b` a secas razona y devuelve respuestas vacías) |
| `qwen2.5vl:3b` (Alibaba Cloud) | el anterior; solo si quien administra el servidor lo fija con `MODELO_VISION` | **Qwen Research License** (declarada por los autores en Hugging Face; el archivo que Ollama empaqueta dice Apache y no coincide) | **Solo investigación o evaluación; para un uso comercial hay que pedir licencia a Alibaba Cloud.** «Ajustes» lo avisa si se usa |
| Whisper `small` vía `faster-whisper-small` (Systran) | transcripción | MIT (tarjeta del modelo; el original de OpenAI figura como Apache 2.0 o MIT según el repositorio) | Permisiva |

## Programas externos (no viajan con el programa)

| Programa | Licencia | Nota |
|---|---|---|
| Ollama | MIT | Lo instala el colegio. No se volvió a verificar el 2026-11-28 |
| `ffmpeg` | LGPL v3 en la compilación que lleva el paquete portable (FFmpeg-Builds; las de Gyan.dev son GPL) | Se ejecuta como programa aparte, así que no afecta la licencia de nuestro código. El paquete lleva su texto y la dirección del código fuente en `licencias/` (`ffmpeg-LICENSE.txt`, `LEEME.txt`) |

## Cosas que hay que tener presentes al repartir el programa

- **PyAV (`av`) trae dentro `libx264` (core 165) y `libx265` (4.2+1-e444744)**, bibliotecas con licencia GPL v2 o posterior (comprobado el 2026-11-30 en la rueda `av-18.1.0` de PyPI). **El paquete portable las incluye** (`_internal\av.libs`), sin modificar. Para cumplir la GPL, el paquete lleva el texto de la licencia (`licencias/GPL-2.0.txt` y `GPL-3.0.txt`) y la oferta por escrito del código fuente con las direcciones de los proyectos (`licencias/CODIGO_FUENTE_GPL.txt`). Si cada colegio instalara con `pip` no las repartiríamos nosotros. Si el paquete se publica sin esos archivos, la GPL no se cumple: solo los releases hechos desde esta versión los llevan. Si basta con eso para que la GPL no alcance al código propio es una pregunta para el abogado.
- **`mathml2omml` (LGPL-3.0 o posterior)** va dentro de la interfaz, en el trozo que arma el Word. Se puede usar; al repartir hay que incluir su licencia y su aviso y permitir que se reemplace
  (la interfaz se puede reconstruir desde este repositorio).
- **`soxr` (LGPL-2.1 o posterior)** lo usa `librosa` para cambiar la frecuencia del audio: misma lógica que el punto anterior si se reparte empaquetado.
- **Copyleft de archivo (MPL-2.0)**: `certifi`, `tqdm`, DOMPurify (se usa bajo Apache 2.0, que elige su doble licencia) y `lightningcss` (herramienta de compilación, no llega al navegador). Basta con no modificarlos y citarlos.
- **Copyleft de archivo (EPL-2.0)**: `elkjs`, que la interfaz trae por Mermaid (calcula la posición de los diagramas). Se puede usar; al repartir hay que incluir su licencia y, si alguien modifica sus archivos, esos cambios siguen bajo EPL-2.0. No afecta la licencia de nuestro código (no se reverificó en su repositorio). Lo detectó la clasificación estricta del generador.
- **Doble licencia**: `jszip` (MIT o GPL-3.0) se usa bajo MIT.
- **Tipografía**: Geist (OFL-1.1) se reparte con su licencia, que permite usarla y empaquetarla.

## Bibliotecas de Python (las que pide `requirements.txt`)

| Paquete | Versión | Licencia |
|---|---|---|
| alembic | 1.20.0 | MIT |
| argon2-cffi | 25.1.0 | MIT |
| av | 18.1.0 | BSD-3-Clause |
| cryptography | 50.0.2 | Apache-2.0 OR BSD-3-Clause |
| ctranslate2 | 4.8.2 | MIT |
| deepfilternet | — | no instalada en este entorno (opcional) |
| fastapi | 0.142.4 | MIT |
| faster-whisper | 1.2.1 | MIT |
| httpx | 0.28.1 | BSD-3-Clause |
| librosa | 1.0.0 | ISC |
| noisereduce | 3.0.3 | MIT |
| numpy | 2.5.3 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 |
| pillow | 12.3.0 | MIT-CMU |
| PyJWT | 2.15.1 | MIT |
| pytest | 9.1.1 | MIT |
| requests | 2.34.2 | Apache-2.0 |
| safetensors | 0.8.0 | Apache Software License |
| scipy | 1.18.1 | BSD License |
| soundfile | 0.14.0 | BSD 3-Clause License |
| SQLAlchemy | 2.1.1 | MIT |
| torch | 2.14.1+cpu | BSD-3-Clause (declarada por PyTorch; la metadata local viene vacía) |
| torchaudio | 2.11.0+cpu | BSD License |
| transformers | 5.18.0 | Apache 2.0 License |
| uvicorn | 0.54.0 | BSD-3-Clause |

De todo lo instalado en el entorno (incluidas las dependencias de estas), lo que **no** es permisivo:

| Paquete | Versión | Licencia |
|---|---|---|
| certifi | 2026.10.23 | MPL-2.0 |
| soxr | 1.1.0 | LGPL-2.1-or-later |
| tqdm | 4.70.1 | MPL-2.0 AND MIT |

## Bibliotecas de la interfaz (producción, directas)

| Paquete | Versión | Licencia |
|---|---|---|
| @base-ui/react | 1.8.0 | MIT |
| @fontsource-variable/geist | 5.3.0 | OFL-1.1 |
| @tailwindcss/vite | 4.3.3 | MIT |
| class-variance-authority | 0.7.1 | Apache-2.0 |
| cn | 0.4.0 | MIT |
| docx | 9.8.1 | MIT |
| dompurify | 3.4.16 | (MPL-2.0 OR Apache-2.0) |
| jspdf | 4.2.1 | MIT |
| jszip | 3.10.2 | (MIT OR GPL-3.0-or-later) |
| katex | 0.19.0 | MIT |
| lucide-react | 1.49.0 | ISC |
| mathjax-full | 3.2.1 | Apache-2.0 |
| mathlive | 0.111.0 | MIT |
| mathml2omml | 0.5.0 | LGPL-3.0-or-later |
| mermaid | 12.1.0 | MIT |
| qrcode.react | 4.2.0 | ISC |
| react | 19.3.0 | MIT |
| react-dom | 19.3.0 | MIT |
| tailwindcss | 4.3.3 | MIT |
| tw-animate-css | 1.4.0 | MIT |

De todo lo que llega al navegador (con subdependencias), lo que **no** es permisivo:

| Paquete | Versión | Licencia |
|---|---|---|
| @fontsource-variable/geist | 5.3.0 | OFL-1.1 |
| dompurify | 3.4.16 | (MPL-2.0 OR Apache-2.0) |
| elkjs | 0.9.3 | EPL-2.0 |
| lightningcss | 1.33.0 | MPL-2.0 |
| lightningcss-linux-x64-gnu | 1.33.0 | MPL-2.0 |
| mathml2omml | 0.5.0 | LGPL-3.0-or-later |
