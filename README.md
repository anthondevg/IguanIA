# IguanIA

Aplicación local de cotizaciones para una ferretería. Usa React y TypeScript en el navegador, FastAPI en el servidor y PostgreSQL de Neon para productos, alias, presupuestos y embeddings.

[Recorrido de una cotización por el código](ARQUITECTURA.md)

[Plan de producto y progreso](IguanIA.md)

## Interpretar un pedido con IA

El servidor lee `OPENAI_API_KEY` del entorno. Nunca la pongas en el frontend. Usa **Interpretar con IA** para enviar el mensaje actual a OpenAI. Se factura según la cuenta del proveedor. Enter mantiene el flujo local. Omite datos de clientes.

Prueba con «De cemento gris necesito cinco sacos y unos tubos de PVC para aguas negras». Compara las frases, completa la cantidad desconocida y selecciona referencias. El botón **Añadir al borrador** permite seguir editando antes de aprobar.

El modelo por defecto es `gpt-4.1-mini` y se puede cambiar con `IGUANIA_MODEL`. El límite local es de 30 intentos por hora por proceso, configurable con `IGUANIA_AI_PER_HOUR`. La prueba manual `python -m tests.eval_iggy` usa tres llamadas reales independientes del límite HTTP. Las pruebas habituales no necesitan clave.

## Consultar catálogo con IA

Escribe «Necesito dos tubos de PVC y tres cabillas de media» y pulsa **Consultar catálogo con IA**. En la revisión verás los términos buscados, los SKU encontrados y el número de llamadas al modelo. Los precios proceden del catálogo de la tienda y debes elegir cada referencia.

Este modo envía a OpenAI el mensaje y los nombres y códigos de los productos candidatos. La herramienta no devuelve precios ni el historial de clientes. Cada turno consume una llamada del límite horario. Hay un máximo de tres turnos y seis búsquedas de materiales por solicitud. La evaluación opcional `python -m tests.eval_agente` utiliza datos ficticios y hasta tres turnos de modelo y, con el índice activo, hasta seis llamadas de embeddings facturables fuera del límite HTTP.

[Cómo funciona el bucle de herramientas](ARQUITECTURA.md#consultas-con-herramientas)

## Búsqueda híbrida de Iggy

1. Configura PostgreSQL como se explica abajo y define OPENAI_API_KEY en el servidor.
2. En **Catálogo → Búsqueda híbrida → Actualizar índice con OpenAI** crea el índice y repite al añadir, renombrar o retirar productos. También puedes ejecutar `python -m backend.busqueda.indice`. Cada lote de hasta 100 nombres nuevos o modificados, con su vocabulario de búsqueda, se envía a OpenAI. Cambiar precios no genera embeddings.
3. Prueba «Necesito algo para pegar tubos de plástico» con **Consultar catálogo con IA**. Abre **Ver rankings** en la revisión. Cada consulta semántica envía el texto de búsqueda y su uso a OpenAI. Los embeddings son facturables y cada llamada desde la aplicación cuenta para el límite horario. Los comandos de consola no tienen ese límite.

Enter sigue siendo local. Para desactivar la búsqueda híbrida inicia el servidor con IGUANIA_HIBRIDA=0. Las reglas locales evitan llamadas a OpenAI, pero aún necesitan la base de datos.

Prueba de integración sin OpenAI con `python -m tests.pgvector_local`. Para comparar los cuatro métodos usa `python -m tests.eval_hibrida` con los 10 productos iniciales y los 90 del [catálogo de demostración](demo/catalogo.csv) indexados y la clave configurada. Esta evaluación consume una llamada de embeddings.

### Pedidos de prueba

Los precios de la demo son ficticios en USD. En una instalación con los 10 productos iniciales puedes importar los 90 adicionales del CSV desde Catálogo y actualizar el índice. Evita reimportar si has cambiado precios, porque la importación actualiza referencias por SKU.

En la pantalla de Iggy elige **Cargar pedido de prueba**. Puedes modificar el texto antes de pulsar **Consultar catálogo con IA**. Usa **Volver al mensaje** para repetir sin añadir líneas al borrador. Comprueba que el ejemplo de herramientas ofrezca BM08 y BD06 en ese orden de líneas, que el de electricidad distinga FO13 de FO12 y que la cortadora láser quede sin opciones. La prueba de recuperación mide candidatos antes de la selección del modelo.

## Configurar Neon antes de arrancar

1. En un proyecto dedicado de Neon, guarda la URI de PostgreSQL en IGUANIA_PG_DSN o en el archivo privado `work/neon.dsn` en una sola línea. Usa una conexión directa para migraciones nuevas cuando esté disponible. Nunca incluyas la URI en Git o variables VITE. [Neon con SQLAlchemy](https://neon.com/docs/guides/sqlalchemy).
2. Instala requirements.txt en el entorno virtual y ejecuta `python -m alembic upgrade head` desde la raíz. Verifica con `python -m alembic current`. Alembic registra la versión en el esquema privado iguania. FastAPI usa SQLAlchemy y psycopg. El navegador solo habla con FastAPI. En esta demo de una tienda el servidor usa el rol propietario. Faltan la autenticación de vendedores y el aislamiento entre tiendas.
3. Para migrar la instalación anterior, detén las escrituras en la versión antigua. Instala requirements-dev.txt en el entorno virtual y ejecuta `python -m backend.migrar` desde la raíz. Si el archivo original tenía otra ruta usa `--origen RUTA`. Lee SQLite en modo de solo lectura y recupera los vectores vigentes del PostgreSQL local si existe. Comprueba filas y contenido antes de confirmar la copia y rechaza un destino con datos. Conserva los originales. Si faltan vectores, actualiza el índice desde Catálogo.
4. En una instalación nueva sin datos anteriores, omite la copia e importa el catálogo desde la interfaz.

### Conexiones desde redes que no admiten PostgreSQL por el puerto 5432

El modo normal usa PostgreSQL sobre TLS. Para un host de Neon puedes activar el transporte opcional con `$env:IGUANIA_NEON_WSS="1"` o creando el archivo local `work/neon.wss`. El adaptador [neon.py](backend/neon.py) abre un puerto efímero en 127.0.0.1 para una conexión de psycopg y transporta sus mensajes por WebSocket con TLS y verificación del certificado hasta Neon en el puerto 443. El tramo de loopback no usa TLS adicional. Es una adaptación para desarrollo en una máquina de confianza. Para volver al modo normal desactiva la variable y quita el archivo indicador antes de reiniciar la aplicación.

## Inicio rápido en Windows

Instala Python 3.12 y Node.js 22. Abre `Iniciar-IguanIA.cmd` y mantén la consola abierta. La primera ejecución crea el entorno virtual e instala y compila el cliente si hace falta. El servidor intenta usar `http://127.0.0.1:8033` y abre otro puerto si está ocupado. Consulta Swagger en `/docs` del mismo servidor.

Las pantallas usan las rutas `#/`, `#/catalogo` y `#/historial`. Consulta la [guía del frontend](ARQUITECTURA.md#frontend-organizado-por-funcionalidad) para ver cómo se reparten los datos entre React, el navegador y TanStack Query.

## Desarrollo con PowerShell

Desde la raíz del repositorio, prepara las dependencias y arranca la API.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm ci
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8031 --reload
```

En una segunda terminal ejecuta `npm run dev`. Abre la dirección que muestra Vite. Las solicitudes a `/api` se reenvían al puerto 8031.

## Pruebas

Instala Chrome y requirements-dev.txt en Windows con Python 3.12. Las pruebas de integración y navegador usan esquemas temporales en PostgreSQL local, sin tocar Neon. Para detener ese servidor ejecuta `python -m backend.busqueda.postgres stop`.

```powershell
$env:PYTHON = (Resolve-Path .\.venv\Scripts\python.exe).Path
& $env:PYTHON -m unittest discover -s tests -v
& $env:PYTHON -m tests.api_integration
& $env:PYTHON -m tests.migracion
npm run build
npm test
```

## Prueba del vocabulario de la ferretería

Con el catálogo de ejemplo, escribe `2 tubos de PVC y 3 pega fuerte`. Responde `de media` para elegir PV12 sin cambiar la cantidad. También puedes escribir el SKU de una de las opciones.

1. En la línea sin identificar, pulsa **Revisar manualmente** y elige **Adhesivo PVC 118 ml**.
2. Despliega **Proponer nombre local** debajo del producto. Comprueba que solo diga `pega fuerte` y envíalo a revisión.
3. En **Catálogo → Vocabulario local**, comprueba el SKU y aprueba el término.
4. Crea otra cotización con `4 pega fuerte`. Debe aparecer AD01 y el precio vigente. Con el catálogo inicial suma 18 USD.

Puedes quitar una equivalencia desde la misma lista. La búsqueda usa el término completo normalizado, sin la cantidad. El precio se lee del catálogo. Un cambio de nombre del producto desactiva el alias mientras los nombres sean distintos. Las cotizaciones ya aprobadas mantienen su copia histórica.

La revisión es manual y local. Cualquier persona con acceso a la aplicación puede aprobar términos. Evita incluir datos de clientes en el vocabulario.

## Datos y límites

Usa datos ficticios y archivos CSV o XLSX de confianza. La importación actualiza productos por SKU. El catálogo y el historial se guardan en el esquema privado `iguania`. Cada origen del navegador conserva su propio borrador. Al duplicar un presupuesto se aplican precios actuales. El PDF original conserva los aprobados.

La demo trabaja en USD para una sola tienda, sin autenticación. Mantenla en la interfaz local. El asistente busca coincidencias mediante reglas y requiere revisar las referencias antes de aprobar.
