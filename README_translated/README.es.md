<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../documentation_images/maptasker_logo_dark.png">
    <img src="../documentation_images/maptasker_logo_light.png" alt="MapTasker">
  </picture>
</p>

<div align="center">

![PyPI](https://img.shields.io/pypi/v/maptasker)
![PyPI - Descargas](https://img.shields.io/pypi/dm/maptasker?color=green&label=downloads)
![Descargas](https://static.pepy.tech/personalized-badge/maptasker?period=total&units=international_system&left_color=grey&right_color=green&left_text=downloads)
![Python](https://img.shields.io/python/required-version-toml?tomlFilePath=https%3A%2F%2Fraw.githubusercontent.com%2Fmctinker%2FMap-Tasker%2Frefs%2Fheads%2FMaster%2Fpyproject.toml)
![PyPI - Licencia](https://img.shields.io/pypi/l/maptasker)
![](https://tokei.rs/b1/github/mctinker/Map-Tasker)
[![Sourcery](https://img.shields.io/badge/Sourcery-enabled-brightgreen)](https://sourcery.ai)
[![Estilo de código: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)
[![pytest](https://img.shields.io/badge/tested%20with-pytest-blue?logo=pytest)](https://docs.pytest.org/)
[!["Comprar una taza de café"](../documentation_images/coffee.png)](https://www.buymeacoffee.com/mctinker)

</div>

<p align="center">
  <b>Read this in:</b>
  <a href="../README.md">English</a> •
  <a href="README.zh-CN.md">简体中文</a> •
  <a href="README.es.md">Español</a> •
  <a href="README.hi.md">हिन्दी</a> •
  <a href="README.fr.md">Français</a> •
  <a href="README.ar.md">العربية</a> •
  <a href="README.de.md">Deutsch</a> •
  <a href="README.da.md">Dansk</a> •
  <a href="README.fi.md">Suomi</a> •
  <a href="README.ru.md">Русский</a> •
  <a href="README.ko.md">한국어</a> •
  <a href="README.ja.md">日本語</a>
</p>

---

# MapTasker

> Esta traducción se generó automáticamente. Si hay alguna discrepancia, el [README original en inglés](../README.md) prevalece.

Visualice, edite y analice sus proyectos, perfiles, tareas y escenas de Tasker en su navegador de escritorio (macOS, Windows 11 o Linux), a partir de la copia de seguridad o del archivo XML exportado de Tasker.

Mapa de configuración...
![Mapa de configuración de MapTasker: un proyecto, sus perfiles y sus tareas como un esquema sangrado y codificado por colores, con las acciones numeradas de cada tarea y su configuración debajo](../documentation_images/intro.png)

Mapa de diagrama...
![Mapa de diagrama de MapTasker: un proyecto y sus perfiles dibujados como cuadros con sus tareas debajo, y líneas que trazan qué tarea llama a cuál, con una ruta de llamada resaltada](../documentation_images/Introd.png)

[[Más ejemplos]](<https://github.com/mctinker/Map-Tasker/wiki#sample-output>)

Esta es una aplicación complementaria de [Tasker](https://tasker.joaoapps.com/) diseñada para ejecutarse en un navegador web (vea la [Nota 1](#1)).

Descubrí que mis Proyectos, Perfiles, Tareas y Escenas de Tasker se estaban volviendo inmanejables, y que la pantalla de mi teléfono era demasiado pequeña para navegar por ellos. Así que escribí un programa en Python para generar un mapa completo de toda mi configuración en el navegador web, a partir del archivo XML de copia de seguridad de Tasker que guardé en el disco de mi escritorio local.

Con el tiempo, perfeccioné el mapa añadiendo muchas opciones adicionales, incluida la posibilidad de editar objetos de Tasker y de obtener un análisis en profundidad de la configuración.

El archivo XML de copia de seguridad de Tasker, u otro XML exportado por Tasker, se puede subir manualmente a su PC/Mac/Linux o a una unidad en la nube, o este programa puede obtenerlo directamente desde su dispositivo Android (vea la [Nota 2](#2)).

## Características

### Ver su configuración

- Puede elegir el nivel de detalle de la salida, desde una descripción general hasta un nivel de detalle muy completo de su configuración.
- Mostrar solo un Proyecto, Perfil, Tarea o Escena... o toda la configuración XML.
- Incluir/excluir las condiciones de Perfil y Tarea: Estados, Eventos, etc.
- Simplemente transmita todo o mejore la presentación de la salida alineando todos los campos.
- Mostrar un diagrama de toda su configuración de Tasker, así como un flujo de tareas.
- Cambie la apariencia: seleccione los modos «claro» o «oscuro», su fuente favorita y los colores de las distintas partes de la salida.
- Resalte los nombres de los proyectos, perfiles y tareas poniéndolos en cursiva, en negrita, resaltándolos y/o subrayándolos.
- Incluir descripciones de TaskerNet y/o preferencias de Tasker.
- Para configuraciones complejas, puede incluir opcionalmente un diccionario de enlaces directos a sus Proyectos, Perfiles, Tareas y Escenas.
- Búsqueda avanzada y función de 'Buscar/Reemplazar' estructurada.
- Añada notas y etiquetas a sus Proyectos, Perfiles, Tareas y Escenas.
- Determine qué condición (estado o evento) activa la acción.

### Editar y modificar

- Añada y edite proyectos, perfiles, tareas y escenas.
- Importar un objeto de Tasker desde otro archivo XML, junto con todas sus dependencias.
- Convertir una escena antigua en un borrador de Escenas V2.
- Administrar las variables globales: ver dónde se define y se utiliza cada una, cambiar su nombre en todas partes, modificar su valor y enviarla a su teléfono.
- Extrae todo el texto que el usuario ve (Flash, Notificaciones, Mensajes de voz, cuadros de diálogo, etiquetas de escena) y lo organiza en una tabla para su traducción o edición, y luego reincorpora el texto editado.
- Aplicar las reglas de nomenclatura y estructura, y dividir un proyecto grande en proyectos más pequeños.
- Dependencias del proyecto: vea qué proyectos utilizan tareas, escenas y variables globales que están en otros proyectos, y cuáles solo se pueden separar juntos.

### Analizar y verificar

- Analice el estado del archivo XML de Tasker, así como las numerosas variables que contiene la configuración.
- Identificar las tareas que tienen demasiadas "acciones" y que podrían dividirse en varias tareas, y encontrar las tareas que son prácticamente duplicados entre sí.
- Comprobación de compatibilidad: vea cuáles de las acciones, eventos y estados que utiliza su configuración son de una versión más reciente de Tasker que la versión a la que se dirige, y en qué lugares se utiliza cada uno.
- Recursos faltantes: busque los archivos, carpetas, imágenes, sonidos, escenas y aplicaciones a los que hacen referencia sus tareas y que no están en su teléfono.
- Realice un inventario de todos los elementos que una tarea utiliza fuera del dispositivo Android, así como de los que provienen del exterior.
- Asesor de desinstalación de complementos: encuentre los complementos que utiliza y que ahora Tasker puede realizar por sí mismo, qué funciones integradas los reemplazan y dónde se utiliza cada complemento.
- Lista de verificación para el nuevo teléfono: todo lo que hay que instalar, autorizar, introducir y activar en el nuevo teléfono, comparado con la configuración del teléfono que ya tienes, y con el progreso guardado.
- Opción de análisis de IA para analizar un proyecto, perfil, tarea o escena específicos utilizando los modelos ChatGPT/Claude/Gemini basados en el servidor o los modelos Llama basados localmente (a través de Ollama).
- Compare un archivo XML con el XML cargado, muestre los cambios desde una fecha específica y realice un análisis de tendencias para comprobar si su código está mejorando (o no).
- Analice paso a paso la lógica de una tarea y compare una ejecución con otra.
- Identifique qué está consumiendo más batería.

### Trabaje con su dispositivo Android.

- Utilice el archivo XML exportado o acceda directamente al archivo XML de su dispositivo Android para realizar el mapeo de la configuración.
- Enviar proyectos, perfiles, tareas y escenas de vuelta a Tasker en su dispositivo Android.
- Ejecutar un monitor en tiempo real en el dispositivo Android para ver qué Perfiles y Tareas se activan.
- Buscar actualizaciones para Proyectos, Perfiles y Tareas en TaskerNet y aplicarlas si están disponibles.
- Con Tasker 6.8.1 beta o una versión posterior, vincule este ordenador con su teléfono para utilizar el control de Tasker a través de LAN (MCP) y ejecute sus herramientas desde una consola que le pida confirmación antes de realizar cualquier acción que pueda modificar la configuración de su teléfono.

### Ejecútalo a tu manera.

- Interfaz de línea de comandos o interfaz gráfica. Las funciones de verificación de estado, comparación, cambios desde la última ejecución, tendencias y exportación también se pueden ejecutar sin ventana, para realizar una comprobación nocturna (véase [Informes desde la línea de comandos](#reports-from-the-command-line)).
- Guardar y restaurar la configuración en tiempo de ejecución.
- Detección automática de actualizaciones e instalación opcional de nuevas versiones.
- Copiar datos de diagnóstico, dentro de la opción "Informar de un problema", copia en el portapapeles la versión, el sistema y los problemas recientes, eliminando las rutas, los nombres y las claves, para que el informe de errores contenga la información necesaria para identificar la causa.

## Dependencias del programa

### - Python versión 3.11 o superior

### - Archivo XML completo o parcial de Tasker: backup.xml u otro archivo XML exportado por Tasker

&nbsp;&nbsp;&nbsp;Se le pedirá que localice e identifique su archivo XML exportado por Tasker (por ejemplo, backup.xml) en su escritorio, creado por Tasker versión 5 o versión 6. Opcionalmente, puede obtenerlo directamente desde su dispositivo Android (vea la [Nota 2](#2)).

### - Análisis con IA

&nbsp;&nbsp;&nbsp;Esto requiere una clave API válida si se usa el análisis basado en servidor, y/o tener Ollama instalado para el análisis local (vea la [Nota 3](#3)).

## Instalación

Este programa y todos sus requisitos previos ocuparán alrededor de 230 MB de espacio. Se recomienda instalarlo en un entorno virtual (opción 2).

| | pip| uv |
|---|---|---|
| Instalar| `python -m pip install maptasker -U` | `uv add maptasker` |
| Instalar con análisis de IA| `python -m pip install "maptasker[ai]" -U` | `uv add "maptasker[ai]"` |
| Ejecutar| `maptasker` | `uv run maptasker` |

Las funciones de análisis con IA requieren bibliotecas adicionales (OpenAI, Anthropic, Google y Ollama). MapTasker no las instala automáticamente; si las desea, instale MapTasker con el paquete adicional `ai`, como se muestra en la segunda fila.

### Instalando en un entorno virtual.

`xxx` es el directorio en el que desea configurar el entorno virtual.

2- Para instalarlo en un entorno virtual, introduzca el siguiente comando en la terminal/línea de comandos:

```
cd xxx
python -m venv venv
source venv/bin/activate          # macOS/Linux
venv\Scripts\activate             # Windows
pip install maptasker
```

  ...o bien...

```
cd xxx
uv venv
source .venv/bin/activate         # macOS/Linux
.venv\Scripts\activate            # Windows
uv pip install maptasker
```

## Uso

### Comenzar rápidamente

1. Ejecutar `maptasker` (o `uv run maptasker`). Se abrirá una pestaña del navegador en la ventana de MapTasker, en `http://127.0.0.1:8080`, o en el siguiente puerto disponible si el 8080 está en uso.
2. Cargar una configuración, en la sección **Ejecución** del panel de la derecha:
   - **Obtener archivo XML local**: seleccione un archivo XML de copia de seguridad o exportado de Tasker en este equipo.
   - **Cargar configuración de demostración**: una copia de seguridad ficticia para que pueda explorarla, en caso de que no tenga ninguna a mano.
   - **Obtener el archivo XML del dispositivo Android**: descárgalo desde tu teléfono (consulta la [Nota 2](#2)).
3. Haga clic en **Mapa**, **Diagrama** o **Árbol** debajo de **Vistas de visualización**. Las opciones de la izquierda (nivel de detalle, condiciones, nombres, fuente) determinan lo que se muestra.
4. Escriba **Buscar un comando...** en la parte superior del panel derecho para encontrar cualquiera de las otras herramientas, como Verificación de estado, Verificación de compatibilidad o Recursos faltantes.

### Informes desde la línea de comandos<a id="reports-from-the-command-line"></a>

Health Check (chequeo de salud), Compare (comparar), Changes Since (cambios desde), Export (exportar) y la vigilancia de carpetas se ejecutan sin ventana, de modo que una copia de seguridad nocturna de Tasker puede comprobarse automáticamente (desde `cron`, el Programador de tareas, `launchd` o un trabajo de CI):

```
maptasker -healthcheck -file backup.xml                 # problems in a backup
maptasker -compare older.xml newer.xml                  # what differs between two backups
maptasker -changes_since week -file backup.xml          # what changed: today, week, month, all, a date, or 3d
maptasker -trend -file backup.xml                       # is the configuration getting healthier or messier
maptasker -export map -format md -file backup.xml       # the Map (or diagram) as md, json or pdf
maptasker -text export -file backup.xml                 # every piece of text a person reads, as a table to translate or edit
maptasker -text apply -table edited.csv -file backup.xml  # put the edited table back
maptasker -watch ~/TaskerBackups                        # record each new backup in the history
```

- **`-file`** crea una copia de seguridad o utiliza una carpeta (se usa el archivo `.xml` más reciente que contenga). **`-outdir`** permite elegir la ubicación donde se guardan los archivos, y **`-save`** también guarda el informe como un archivo, tal como lo hace la ventana.
- **El informe, y solo el informe, se envía a la salida estándar**; todo lo demás se envía a la salida de error, por lo que `maptasker -healthcheck -file backup.xml > report.txt` genera un informe limpio.

- **El historial.** Cada copia de seguridad que se carga se registra en el historial de la configuración, que es lo que lee `-changes_since`.
  - `-watch FOLDER` registra cada nueva copia de seguridad completa que aparece en `FOLDER`, indicando la fecha del archivo, de modo que el historial se completa incluso en los días en que no abres MapTasker.
  - `-watch FOLDER -once` se ejecuta una sola vez, para una tarea programada.
  - El historial se guarda en una carpeta llamada `MapTasker_Timeline` dentro del directorio desde el que se ejecuta MapTasker, por lo que una tarea programada debería utilizar `-history_dir` para que apunte a la misma carpeta que utiliza la ventana.

- **Nada más se modifica.** Estas ejecuciones nunca abren un navegador ni reescriben la configuración que guarda la ventana.

- Los **códigos de salida** permiten que un script actúe según el resultado:

  | Código | Significado |
  |---|---|
  | 0 | Finalizado, y no había nada que informar |
  | 10 | El informe encontró algo: errores de Health Check (use `-fail_on warning` para incluir advertencias, `-fail_on never` para ignorarlas), o diferencias |
  | 11 | `-changes_since` no tenía ninguna configuración anterior con la que comparar (la primera ejecución inicia el historial) |
  | 1 | Error del programa |
  | 2 | No se pudo escribir un archivo (incluida una carpeta `-outdir` que no se puede usar), o no se pudo generar la salida |
  | 3 | El archivo no es una copia de seguridad válida de Tasker |
  | 5 | No se encontró el Proyecto, Perfil o Tarea individual solicitado (`-project`, `-profile` o `-task`) |
  | 6 | No se proporcionó ningún archivo, o el archivo o carpeta no existe |
  | 7 | Opción no válida, como un color incorrecto, un valor de `-fail_on` desconocido, o comparar un archivo consigo mismo |
  | 8 | Falló la solicitud al dispositivo Android que ejecuta el servidor de Tasker |

## Salida del programa

MapTasker genera varios archivos de salida, tanto en el escritorio como en el dispositivo Android.

Consulte la [wiki](https://github.com/mctinker/Map-Tasker/wiki/Generated-Output) para ver una lista completa de la salida generada por MapTasker.

## Más: [[Opciones de ejecución]](https://github.com/mctinker/Map-Tasker/wiki/Runtime-Options)&nbsp;&nbsp;&nbsp;[[Ejemplo de salida]](https://github.com/mctinker/Map-Tasker/wiki#sample-output)

## Estructura del proyecto

Una breve descripción de los principales archivos y su propósito:

- `maptasker/`: Contiene el código de la aplicación principal.
  - `maptasker/src/`: Los principales archivos fuente de Python para la lógica de MapTasker, organizados en subpaquetes por capa.
    (una capa puede importar solo las que están debajo; `lint-imports` lo hace posible):
    - `gui/`: las ventanas, los cuadros de diálogo y sus manejadores de eventos de NiceGUI.
    - `device/`: lo que hace la aplicación MapTasker en el dispositivo Android, a través del servidor HTTP de Tasker.
    - `mapops/`: reemplazo masivo, refactorización, reparación, restauración y elaboración de borradores; así como las herramientas de TaskerNet y de preparación.
    - `analysis/`: Preguntas de solo lectura que se hacen a una configuración.
    - `mapgen/` y `edit/`: carga de una copia de seguridad y creación del mapa a partir de ella, así como de los editores de Tarea, Perfil, Proyecto y Escena.
    - `core/`: estado de ejecución, las tablas de acciones de Tasker y las utilidades compartidas.
    - `mapit.py`, `progargs.py`, `runcli.py`, `rungui.py`, `clireports.py`: los puntos de entrada.
  - `maptasker/assets/`: Activos estáticos como iconos, imágenes y datos JSON utilizados por la aplicación.
  - `maptasker/locale`: archivos de idioma para traducciones.
- `documentation_images/`: Imágenes utilizadas en este archivo README y en otra documentación.
- `tools/`: herramientas utilizadas durante el desarrollo.
- `tests/`: Contiene scripts de prueba y archivos relacionados para garantizar la calidad del código.
- `maptasker/main.py`: El punto de entrada que sigue al comando `maptasker`. Desde un repositorio clonado, ejecute `python -m maptasker.main`.
- `LICENSE`: Archivo de la licencia MIT para el proyecto.
- `README.md`: Este archivo.
- `Changelog.md`: Un registro de los cambios realizados en cada versión.
- `pyproject.toml`: Metadatos del proyecto y configuración del sistema de construcción.

## Licencia

Este proyecto está licenciado bajo la [Licencia MIT](../LICENSE).

La Licencia MIT es una licencia de software libre permisiva originada en el Instituto Tecnológico de Massachusetts (MIT). Al ser una licencia permisiva, impone restricciones muy limitadas a la reutilización y, por lo tanto, tiene una alta compatibilidad con otras licencias.

En resumen, esto significa que usted es libre de:

- **Usar**: Usar el software para cualquier propósito (comercial o privado).
- **Modificar**: Modificar el software.
- **Distribuir**: Distribuir el software original o modificado.
- **Sublicenciar**: Sublicenciar el software.

Usted debe:

- **Incluir el copyright**: Incluir el aviso de copyright original y la propia licencia en cualquier parte sustancial del software.

El software se proporciona "TAL CUAL", sin garantía de ningún tipo. Para el texto completo de la licencia, consulte el archivo [LICENSE](../LICENSE).

## Solución de problemas y preguntas frecuentes

**P: El diagrama `MapTasker_Map.txt` se ve desalineado en el Bloc de notas de Windows.**

R: El Bloc de notas puede no manejar correctamente el espaciado de este archivo.

Se recomienda usar un editor de texto diferente, como Notepad++, VS Code o Typepad (y establecerlo como predeterminado para archivos `.txt`). Asegúrese de que el "ajuste de texto" esté desactivado y de usar una fuente monoespaciada.

**P: ¿Cómo obtengo el archivo XML de Tasker directamente desde mi dispositivo Android?**

R: Requisitos previos:

1- El navegador y el dispositivo Android deben estar en la misma red local.

2- Los siguientes dos proyectos de ejemplo de Tasker en su dispositivo Android de destino deben estar instalados y con todos los perfiles habilitados:

  [Proyecto de Tasker 'Http Server Example'](https://taskernet.com/shares/?user=AS35m8ne7oO4s%2BaDx%2FwlzjdFTfVMWstg1ay5AkpiNdrLoSXEZdFfw1IpXiyJCVLNW0yn&id=Project%3AHttp+Server+Example)  
  [Proyecto de Tasker 'Tasker HTTP API'](https://taskernet.com/shares/?user=AS35m8l2%2FwhEId3sxz1jQWC8bgdrFTfNum%2BukXm6kwMk%2F4aLMYkmj8YbXhSTAjxapw%3D%3D&id=Project%3ATasker+HTTP+API)

Se pueden encontrar más detalles en la sección [Nota 2](#2) de este archivo README.

**P: Los conectores del diagrama quedan desalineados con nombres en chino, coreano o japonés.**

R: Este es un problema conocido relacionado con las métricas de las fuentes para estos idiomas en la biblioteca de diagramación.

**P: ¿Por qué algunas acciones de Tareas y estados/eventos de Perfiles no están disponibles para editar/añadir?

R: En algunos casos, estas acciones, eventos o estados requieren información que solo está disponible en Android y/o dentro de Tasker. Permitir una edición para estos daría como resultado una Tarea o Perfil incompleto, lo que provocaría un fallo en Tasker.

## Notas

Los detalles de algunos de los puntos mencionados en la sección "Solución de problemas y preguntas frecuentes" se conservan aquí para contexto adicional.

### 1
**Particularidades de Windows 11:**

- Solo se admite Windows 11. No se admite ninguna versión anterior de Windows.
- Para problemas de visualización de `MapTasker_Map.txt` en el Bloc de notas, use un editor de texto alternativo como Typepad y establézcalo como predeterminado para archivos `.txt`.

### 2
**Obtención directa del XML desde Android:**

Para obtener el archivo XML de Tasker directamente:

- Asegúrese de que tanto el equipo de escritorio como el dispositivo Android estén conectados a la misma red local y de que Tasker esté en ejecución.
- Los proyectos de Tasker ['Ejemplo de servidor HTTP'](https://taskernet.com/shares/?user=AS35m8ne7oO4s%2BaDx%2FwlzjdFTfVMWstg1ay5AkpiNdrLoSXEZdFfw1IpXiyJCVLNW0yn&id=Project%3AHttp+Server+Example) y ['API HTTP de Tasker'](https://taskernet.com/shares/?user=AS35m8l2%2FwhEId3sxz1jQWC8bgdrFTfNum%2BukXm6kwMk%2F4aLMYkmj8YbXhSTAjxapw%3D%3D&id=Project%3ATasker+HTTP+API) deben estar instalados y activos en el dispositivo Android, con el servidor en funcionamiento. Recuerde ejecutar la tarea "Actualizar información de GD HTTP" y (solo la primera vez) introducir su ID de Google Drive cuando se le solicite.
  - NOTA: MapTasker tiene la opción de instalar el ejemplo de "Servidor HTTP" por usted. Puede encontrar esta opción en el panel "OBTENER XML DEL DISPOSITIVO ANDROID". Pero *debe* tener la "API HTTP de Tasker" preinstalada para que esto funcione.
- Una vez recuperado, el archivo XML se guarda en el escritorio y no es necesario volver a descargarlo a menos que se modifique.
- Otras funciones de MapTasker le solicitarán primero en su dispositivo Android que autorice la ejecución de la función específica.

### 3
**Compatibilidad con IA**

El análisis con IA solo está disponible a través de la interfaz gráfica. Solo puede ejecutar un análisis usando un único Proyecto, Perfil, Tarea o Escena. Es compatible con OpenAi (ChatGPT), Gemini y Anthropic basados en servidor, así como con modelos Llama basados localmente.

Los modelos basados en Llama son compatibles a través de [Ollama](https://ollama.com/), que debe descargar, instalar y ejecutar manualmente una vez para configurar el servidor en su escritorio. MapTasker cargará dinámicamente los modelos Llama por usted si aún no están cargados.

Las bibliotecas de IA necesarias (OpenAI, Anthropic, Google y Ollama) no se instalan con MapTasker, y MapTasker nunca las instala por usted. Si desea utilizar el análisis de IA, instale MapTasker con el paquete adicional `ai` (`pip install "maptasker[ai]"` o `uv add "maptasker[ai]"`). Si ejecuta un análisis sin la biblioteca necesaria, MapTasker mostrará una alerta indicando el paquete que falta y el comando para instalarlo. De esta manera, si no tiene previsto utilizar la IA, evitará incurrir en los recursos adicionales que requiere.

## Advertencias de edición y análisis de la aplicación
**Advertencias de edición y análisis de MapTasker**

Consulte el documento “[Caveats](https://github.com/mctinker/Map-Tasker/blob/Master/caveats.md)” para obtener más información.

## Lista de tareas pendientes (sin un orden particular)

- [x] Herramienta para encontrar tareas que han sido copiadas y pegadas con ligeras diferencias, y que ofrece la posibilidad de fusionarlas.

- [x] Importación con dependencias (Import with Dependencies)

- [x] Pruebas de tareas: Almacenar y comparar sesiones de "paso" de tareas antes y después de realizar cambios en la tarea.

- [ ] Mapear las preferencias restantes de Tasker

- [x] Live Run Monitor: transmitir en vivo qué Perfiles y Tareas se activan en el teléfono y resaltarlos en la vista de Diagrama

- [ ] Fusión de tres fuentes para combinar dos copias de seguridad divergentes.

## Declaración de privacidad

No se captura ni se envía por la red ninguna información a mí ni a ningún otro tercero, salvo lo indicado a continuación (Tráfico de red).

Sus claves de la API de IA se guardan en el llavero de su sistema operativo (Keychain en macOS, Administrador de credenciales en Windows, el Servicio de secretos en Linux). Solo una máquina que no tenga llavero utilizará un archivo en su propia carpeta de configuración, y este archivo solo será legible para usted.

Al reportar un error, es muy probable que se le pida que proporcione el archivo de registro de salida del error y su archivo XML, ambos usados únicamente para depurar el programa y luego eliminados de inmediato.

El tráfico de red es el siguiente:

- Tráfico local en la red LAN al obtener el archivo XML directamente desde su dispositivo Android.
- Al iniciar el programa, una vez al día, se comprueba en pypi.org si hay una nueva versión disponible.
- Actualizar el programa desde pypi.org (a través de `pip`) si se selecciona «Actualizar» en la interfaz gráfica.
- Leer el archivo 'Changelog.md' desde '<https://github.com/mctinker/Map-Tasker>' si se selecciona "Novedades" en la interfaz gráfica.
- Cuando compruebe si hay actualizaciones en TaskerNet, pregunte a 'taskernet.com' sobre un Proyecto, Perfil o Tarea compartida. La solicitud incluye la dirección del recurso compartido, el nombre y la versión de MapTasker, pero no incluye ningún dato de su configuración.
- Solicite a 'ipinfo.io' su zona horaria cuando se guarde un análisis de IA, para poder asignar una fecha al archivo. 'ipinfo.io' detecta su dirección IP pública, como lo hace cualquier sitio web que visite.
- 'Reportar problema' abre la página de problemas de GitHub en su navegador. 'Copiar datos de diagnóstico' simplemente copia un informe en su portapapeles, eliminando las rutas, los nombres y las claves; no se envía nada, y usted mismo lo lee y lo pega.
- El control a través de LAN (MCP) se comunica únicamente con su teléfono, dentro de su red local.
- Utilice api.openai.com al usar el análisis de IA con cualquiera de los modelos de OpenAI. La salida de MapTasker se envía al servidor a través de la llamada API estándar para el análisis. Lo mismo ocurre con Claude (Anthropic) y Gemini (Google).
- Los nuevos modelos de IA locales y las actualizaciones se cargarán desde '<https://ollama.com/library>' al ejecutar la función de análisis de IA.
- Los enlaces directos a imágenes y vídeos, definidos mediante la etiqueta HTML '<img src=https://...>' en las etiquetas de las acciones de Tasker y en las descripciones de TaskerNet, se abrirán al hacer clic. Ejemplos: imgur.com, Youtube, Dropbox, Google Drive, etc.

## Cómo contribuir

¡Las contribuciones son bienvenidas! Estas son algunas formas en las que puede contribuir a MapTasker:

**Reportar errores:**

- Si encuentra un error, por favor abra un issue en la [página de GitHub Issues](https://github.com/mctinker/Map-Tasker/issues).
- Incluya tantos detalles como sea posible:
  - Pasos para reproducir el error.
  - Comportamiento esperado y comportamiento real.
  - Su sistema operativo y versión de Python.
  - Versión de MapTasker.
  - Partes relevantes de su archivo XML de Tasker (si corresponde, y asegurándose de no incluir información sensible).
  - El archivo `maptasker.log`, si se generó con la opción `-debug`.

**Sugerir mejoras:**

- Abra un issue en GitHub describiendo su sugerencia.
- Explique el caso de uso y por qué esta mejora sería beneficiosa.

**Pull Requests:**

- Si desea contribuir con código:
    1. Haga un fork del repositorio.
    2. Cree una nueva rama para su función o corrección de error (por ejemplo, `feature/new-output-format` o `fix/xml-parsing-error`).
    3. Realice sus cambios.
    4. Asegúrese de que su código cumpla con el estilo de código Black (como indica la insignia).
    5. Añada pruebas para sus cambios en el directorio `tests/` si corresponde.
    6. Asegúrese de que todas las pruebas pasen.
    7. Envíe una pull request a la rama `Master`.

**Estilo de código:**

- Este proyecto utiliza [Ruff](https://docs.astral.sh/ruff/formatter/) para el formateo de código. Asegúrese de que sus contribuciones estén formateadas con Ruff.

¡Agradecemos su ayuda para mejorar MapTasker!

## Contribuciones

[Taskometer](https://github.com/Taskomater/Tasker-XML-Info)

[©Connor Talbot 2021, para Clippy](https://github.com/con-dog/clippy)

[Ollama](https://ollama.com/), [OpenAi](https://openai.com/), [Claude AI](https://claude.ai), [Gemini AI](https://gemini.google.com/)

[NiceGui](https://nicegui.io/)

[!["Buy Me A Coffee"](../documentation_images/coffee.png)](https://www.buymeacoffee.com/mctinker)
