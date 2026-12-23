# Cómo se aprueba una cotización en IguanIA

Para leer el código, abre la carpeta que contiene este archivo. El lanzador sirve la interfaz compilada en `dist`. Los archivos que se editan están en `frontend` y `backend`. [api.py](api.py) conecta FastAPI con las rutas y registra el manejo de errores.

## Frontend organizado por funcionalidad

La entrada [main.tsx](frontend/main.tsx) configura TanStack Query y React Router. Las rutas `#/`, `#/catalogo` y `#/historial` funcionan con el servidor de archivos estáticos de FastAPI. [App.tsx](frontend/app/App.tsx) compone las pantallas. Los editores se montan por encima de las rutas para mantener tanto el borrador como la vista previa de importación al cambiar de pantalla.

| Responsabilidad | Dónde cambiarla |
|---|---|
| Navegación y composición | [app](frontend/app) |
| Importación, búsqueda y edición de productos | [features/catalog](frontend/features/catalog/index.ts) |
| Borrador, asistente, aprobación e historial | [features/quotes](frontend/features/quotes/index.ts) |
| Transporte HTTP y formato de moneda | [shared](frontend/shared) |

Cada funcionalidad expone su contrato en `index.ts`. Cotizaciones consume el contrato de catálogo. El catálogo avisa de la elección de producto mediante `onChoose` y desconoce el editor de cotizaciones. La aplicación conecta ambos.

### Cómo viajan los datos

- **Servidor.** TanStack Query conserva el catálogo y el historial. [useCatalogEditor.ts](frontend/features/catalog/useCatalogEditor.ts) actualiza la caché con la respuesta completa al guardar productos. Aprobar devuelve solo un ID, así que se vuelve a consultar el historial. El ID se conserva aunque la consulta tarde. Si el servidor rechaza una aprobación con 422, se actualiza el catálogo para revisar precios.
- **Navegador.** [storage.ts](frontend/features/quotes/storage.ts) lee y guarda el borrador local. La vista previa de importación se conserva en memoria durante la navegación y se pierde al recargar.
- **Validación.** Los esquemas Zod verifican datos externos al recibirlos. TypeScript infiere los tipos de esos esquemas. El servidor vuelve a comprobar los precios al aprobar.
- **Cálculos.** [draft.test.ts](frontend/features/quotes/draft.test.ts) permite estudiar las reglas sin navegador. Ejecuta `npm run test:unit`. Para probar la interfaz compilada usa `npm run build` y luego `npm run test:browser` con el entorno indicado en el README.

## Sigue el clic en «Aprobar y generar PDF»

1. [QuotePanel.tsx](frontend/features/quotes/QuotePanel.tsx) deshabilita el botón si hay referencias pendientes. [QuoteLine.tsx](frontend/features/quotes/QuoteLine.tsx) dibuja cada fila y comunica cambios mediante callbacks. Ninguno necesita conocer las consultas SQL.
2. [useQuote.ts](frontend/features/quotes/useQuote.ts) delega la creación del pedido a `buildApproval()`. Envía SKU, cantidad y precio visto por el vendedor. [http.ts](frontend/shared/http.ts) centraliza el transporte HTTP y la lectura de errores.
3. [routes.py](backend/quotes/routes.py) recibe `POST /api/quotes`. FastAPI comprueba la estructura con [Quote y Line](backend/quotes/models.py). El router abre una transacción e inyecta el repositorio en el servicio.
4. [service.py](backend/quotes/service.py) compara los precios enviados con los vigentes. Calcula el total en centavos y guarda una copia de cada línea. [repository.py](backend/quotes/repository.py) consulta todos los códigos en un solo SELECT. Aunque dos líneas compartan SKU, el cálculo recorre el pedido original y conserva ambas cantidades.
5. El navegador recibe el identificador. Al abrir el enlace se hace otra petición a `GET /api/quotes/{number}/pdf`. [pdf.py](backend/quotes/pdf.py) utiliza la copia histórica. El PDF se genera al solicitarlo.

## Tres decisiones que vale la pena discutir

**Quién controla la transacción.** [repository.py](backend/quotes/repository.py) ejecuta `SELECT … FOR SHARE` al leer los precios. Si otro escritor intenta actualizar esos mismos productos durante la aprobación, tiene que esperar o recibe un error de bloqueo. La conexión confirma al terminar y revierte ante una excepción. Abrir otra conexión dentro de cada método rompería esta garantía. Por eso el PDF se genera fuera de esa operación de escritura.

**Qué depende de qué.** El contrato `ApprovalRepository` vive junto al caso de uso. El servicio conoce dos operaciones y desconoce PostgreSQL. Compara la clase real con `MemoryRepository` en [test_rules.py](tests/test_rules.py). Ambas satisfacen el mismo contrato sin herencia. La lectura sencilla del catálogo llama directamente al repositorio porque no necesita orquestar reglas adicionales.

**Qué estado guardar.** [draft.ts](frontend/features/quotes/draft.ts) calcula el total y la primera línea pendiente a partir de las líneas. El hook selecciona los precios históricos mientras exista una aprobación. Editar o duplicar vuelve a usar el catálogo actual. Un cambio de puerto cambia el almacenamiento local del navegador.

## Experimento de lectura

En Swagger abre `POST /api/parse` y envía `{"text":"dos tubos de PVC y 4 tubos de media"}`. Con el catálogo inicial, la primera línea tiene dos opciones y la segunda queda resuelta. En [parser.py](backend/catalog/parser.py) sigue `parse_request`, `read_quantity` y `find_options`. En [Assistant.tsx](frontend/features/quotes/Assistant.tsx) observa qué ocurre al elegir un SKU.

Compara luego `{"text":""}` con `{"text":"0 tubos"}`. Ambos devuelven 422. El primero falla en Pydantic antes del endpoint. El segundo llega al intérprete y produce un `BusinessError` que FastAPI transforma en respuesta HTTP.

## Persistencia en Neon

[tablas.py](backend/tablas.py) describe las filas que SQLAlchemy convierte en objetos de Python. Los modelos Pydantic siguen validando las peticiones HTTP. [database.py](backend/database.py) comparte el motor de conexiones y crea una sesión por transacción. Para guardar un presupuesto, `flush()` obtiene el ID sin confirmar todavía los cambios. Al salir del bloque se confirma la transacción o se revierte si falla.

[Alembic](migrations/env.py) controla las versiones del esquema. La migración inicial crea las tablas y los índices. [migrar.py](backend/migrar.py) se ocupa por separado de copiar y verificar los datos anteriores. El backend utiliza Neon tanto para el catálogo como para buscar documentos con `Documento.embedding.cosine_distance(vector)`.

## Verificación local

Consulta los [comandos de instalación y pruebas](README.md#pruebas). La prueba de [integración](tests/api_integration.py) verifica la importación, los precios históricos y el PDF. La de [navegador](tests/browser.mjs) recorre el flujo desde la interfaz.

Para actualizar la versión del lanzador tras editar React, ejecuta `npm run build` y recarga la página. Los cambios de Python requieren reiniciar el servidor o usar el modo de desarrollo con recarga automática.

## Vocabulario y aclaraciones

[clarification.ts](frontend/features/quotes/clarification.ts) distingue tres situaciones. Una respuesta con un único candidato modifica la línea pendiente y conserva su cantidad. Una medida sin candidato único mantiene la pregunta. Un pedido nuevo se envía al intérprete normal.

[aliases.py](backend/catalog/aliases.py) guarda el término normalizado, la referencia y el nombre revisado en PostgreSQL. La propuesta y la aprobación son acciones separadas. [parser.py](backend/catalog/parser.py) intenta resolver el pedido con el catálogo antes de recurrir al vocabulario aprobado. No se entrena un modelo con las conversaciones.

[tests/api_integration.py](tests/api_integration.py) recorre el ciclo de vida de la propuesta en una base temporal. [tests/browser.mjs](tests/browser.mjs) verifica la interacción móvil, la aprobación del término y su uso en otro pedido.

## Interpretación asistida

Los tres [modelos de datos de Iggy](backend/ai/modelos.py) siguen el recorrido del pedido. Para «dos tubos de media», `MaterialExtraido` contiene el fragmento literal, el producto, la cantidad 2 y el diámetro 1/2. `PedidoExtraido` agrupa todos los materiales del mensaje. Después, Python agrega los SKU candidatos y el alias local en `SugerenciaCatalogo`.

El esquema que recibe OpenAI está en español. En el límite HTTP se conservan las claves existentes en inglés y [el adaptador de React](frontend/features/quotes/api.ts) las convierte al español antes de mostrarlas en la revisión.

1. **Extracción.** [extraction.py](backend/ai/extraction.py) usa Responses API y un esquema Pydantic. El modelo recibe instrucciones y el mensaje actual. El esquema representa una cantidad desconocida con `null`. No contiene campos para precios ni para autorizar ventas.
2. **Validación.** [service.py](backend/ai/service.py) exige fragmentos literales en orden. Una estructura válida todavía puede omitir productos o interpretar mal cantidades. La búsqueda por palabras y alias solo propone referencias del comercio. Se contrastan fracciones explícitas con el nombre de catálogo. El uso técnico requiere comprobación humana.
3. **Revisión.** [AiReview.tsx](frontend/features/quotes/AiReview.tsx) compara el mensaje con las líneas, exige cantidades enteras y permite aplazar la elección de SKU. La aprobación vuelve a consultar los precios de PostgreSQL.
4. **Evaluación.** [eval_iggy.py](tests/eval_iggy.py) compara IA y reglas contra cantidades y conjuntos de candidatos esperados por pedido completo. No evalúa la compatibilidad técnica, la exactitud de todos los atributos ni la calidad en producción. El SDK usa `store=False`, sin reintentos automáticos. Una respuesta inválida conserva el mensaje para corregirlo o usar el flujo local.


### Primera comparación con pedidos ficticios

| Pedido | Reglas | Extracción con gpt-4.1-mini |
| --- | --- | --- |
| Cemento con cantidad al final y tubos sin cantidad | Falló | Correcto |
| Cabillas de media y codos de tres cuartos en una pregunta | Falló | Correcto |
| Ejemplo de cuatro productos de la aplicación | Correcto | Correcto |

Resultado de una ejecución local, 1/3 frente a 3/3. Las reglas usan la primera palabra para estimar cantidad y pueden tomar una unidad por defecto. El modelo identificó cinco sacos al final de la frase y devolvió `null` para «unos tubos». Los resultados del modelo pueden cambiar. Estos casos sirvieron para ajustar la extracción y no constituyen una muestra independiente.


## Consultas con herramientas

Compara los dos endpoints de [routes.py](backend/ai/routes.py). En `/api/ai/interpret`, el modelo extrae un pedido y termina su trabajo antes de la búsqueda. En `/api/ai/consultar`, recibe los resultados de la herramienta y puede reformular una búsqueda que no encontró productos.

Sigue [agente.py](backend/ai/agente.py) en este orden.

1. `HERRAMIENTA` publica el contrato de `buscar_productos` mediante el esquema de `PedidoExtraido`. El modelo solo conoce esta operación de lectura.
2. `ejecutar_bucle` distingue solicitudes de función y respuestas finales. Conserva los eventos del turno y relaciona cada resultado con su solicitud mediante `call_id`. Como se usa `store=False`, el backend reenvía el contexto explícitamente.
3. `ejecutar_herramienta` valida el nombre y los argumentos, busca en una copia del catálogo y devuelve únicamente los candidatos por fragmento. El modelo puede ensayar un sinónimo ante un resultado vacío, conservando atributos y cantidad.
4. `finalizar` comprueba que cada SKU pertenece a los candidatos de esa línea. El modelo puede ordenar alternativas o abstenerse. El vendedor elige y Python vuelve a verificar el precio al aprobar.

La validación detecta omisiones entre las búsquedas y la respuesta final. Si el modelo omitió un producto desde la primera lectura, el vendedor debe detectarlo al comparar con el original. Con el índice habilitado, buscar_productos usa búsqueda híbrida. Los fragmentos literales idénticos no se distinguen como líneas separadas en este modo.

Para ver una ejecución sin coste, corre `python -m unittest tests.test_agente -v`. La prueba de reformulación simula dos búsquedas y tres turnos. La prueba de referencia inventada verifica que Python rechaza el resultado.


## Cómo recupera productos Iggy

1. **Indexación**. En `backend/busqueda/indice.py`, cada nombre se amplía con vocabulario de búsqueda cuando corresponde. Por ejemplo, «adhesivo» incorpora «pegamento» y «cola». PostgreSQL guarda el SKU, nombre original, versión, texto normalizado como tsvector en español y un embedding de 1536 dimensiones de text-embedding-3-small. Si cambia el vocabulario, incrementa VERSION y sincroniza de nuevo.
2. **Consulta**. En `backend/busqueda/hibrida.py`, los códigos exactos y alias aprobados evitan la llamada de embeddings. Para el resto se vectorizan la consulta y el uso con el mismo modelo. PostgreSQL recupera hasta 30 candidatos por palabras (índice GIN) y otros 30 por distancia coseno con pgvector. Hasta 1000 productos se comparan todos los vectores. Para catálogos mayores se permite al planificador usar HNSW, que acelera la búsqueda a cambio de poder omitir vecinos.
3. **Selección**. Se descartan referencias obsoletas, medidas incompatibles y algunas categorías incorrectas. El umbral semántico de 0,42 es experimental. RRF suma `1 / (60 + posición)` por cada lista donde aparece el SKU. Así se combinan posiciones sin asumir que las puntuaciones de texto y coseno usan la misma escala. Se devuelven hasta cinco candidatos al agente y el operador decide.
4. **Límites**. PostgreSQL sigue siendo la fuente de precios y productos. Se carga el catálogo al comenzar cada solicitud para validar nombres, medidas y disponer de búsqueda local si falla el índice o la API de embeddings tras cargar el catálogo. Un producto nuevo puede faltar hasta sincronizar. Para crecer conviene consultar por SKU y medir la latencia con un catálogo representativo.

### Primera comparación

Con diez productos ficticios y nueve consultas positivas, se midió cuántas de las once referencias esperadas aparecen entre los cinco primeros resultados. Dos consultas adicionales sin producto dieron listas vacías.

| Método | Referencias recuperadas |
| --- | --- |
| Reglas anteriores | 5/11 |
| Texto PostgreSQL enriquecido | 8/11 |
| Vectores del texto enriquecido | 8/11 |
| Fusión RRF | 9/11 |

La búsqueda híbrida omitió la cabilla para «barra de acero para refuerzo» y la brocha para «herramienta para pintar paredes». Se ajustó el vocabulario con esta muestra. Los resultados sirven para depurar, no para estimar el rendimiento en producción. La métrica tampoco penaliza candidatos irrelevantes dentro de los cinco primeros.
