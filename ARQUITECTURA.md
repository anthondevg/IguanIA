# Cómo se aprueba una cotización en IguanIA

Para leer el código, abre la carpeta que contiene este archivo. El lanzador sirve la interfaz compilada en `dist`. Los archivos que se editan están en `frontend` y `backend`. [api.py](api.py) conecta FastAPI con las rutas y registra el manejo de errores.

## Sigue el clic en «Aprobar y generar PDF»

1. [QuotePanel.tsx](frontend/quotes/QuotePanel.tsx) deshabilita el botón si hay referencias pendientes. [QuoteLine.tsx](frontend/quotes/QuoteLine.tsx) dibuja cada fila y comunica cambios mediante callbacks. Ninguno necesita conocer las consultas SQL.
2. [useQuote.ts](frontend/quotes/useQuote.ts) arma el pedido en `approve()`. Envía SKU, cantidad y precio visto por el vendedor. [api.ts](frontend/api.ts) centraliza el transporte HTTP y la lectura de errores.
3. [routes.py](backend/quotes/routes.py) recibe `POST /api/quotes`. FastAPI comprueba la estructura con [Quote y Line](backend/quotes/models.py). El router abre una transacción e inyecta el repositorio en el servicio.
4. [service.py](backend/quotes/service.py) compara los precios enviados con los vigentes. Calcula el total en centavos y guarda una copia de cada línea. [repository.py](backend/quotes/repository.py) consulta todos los códigos en un solo SELECT. Aunque dos líneas compartan SKU, el cálculo recorre el pedido original y conserva ambas cantidades.
5. El navegador recibe el identificador. Al abrir el enlace se hace otra petición a `GET /api/quotes/{number}/pdf`. [pdf.py](backend/quotes/pdf.py) utiliza la copia histórica. El PDF se genera al solicitarlo.

## Tres decisiones que vale la pena discutir

**Quién controla la transacción.** [database.py](backend/database.py) ejecuta `BEGIN IMMEDIATE` antes de leer precios. Si otro escritor intenta actualizar el catálogo durante la aprobación, tiene que esperar o recibe un error de bloqueo. La conexión confirma al terminar y revierte ante una excepción. Abrir otra conexión dentro de cada método rompería esta garantía. Por eso el PDF se genera fuera de esa operación de escritura.

**Qué depende de qué.** El contrato `ApprovalRepository` vive junto al caso de uso. El servicio conoce dos operaciones y desconoce SQLite. Compara la clase real con `MemoryRepository` en [test_rules.py](tests/test_rules.py). Ambas satisfacen el mismo contrato sin herencia. La lectura sencilla del catálogo llama directamente al repositorio porque no necesita orquestar reglas adicionales.

**Qué estado guardar.** [draft.ts](frontend/quotes/draft.ts) persiste el borrador y calcula el total y la primera línea pendiente a partir de las líneas. El hook selecciona los precios históricos mientras exista una aprobación. Editar o duplicar vuelve a usar el catálogo actual. Un cambio de puerto cambia el almacenamiento local del navegador.

## Experimento de lectura

En Swagger abre `POST /api/parse` y envía `{"text":"dos tubos de PVC y 4 tubos de media"}`. Con el catálogo inicial, la primera línea tiene dos opciones y la segunda queda resuelta. En [parser.py](backend/catalog/parser.py) sigue `parse_request`, `read_quantity` y `find_options`. En [Assistant.tsx](frontend/quotes/Assistant.tsx) observa qué ocurre al elegir un SKU.

Compara luego `{"text":""}` con `{"text":"0 tubos"}`. Ambos devuelven 422. El primero falla en Pydantic antes del endpoint. El segundo llega al intérprete y produce un `BusinessError` que FastAPI transforma en respuesta HTTP.

## Verificación local

Consulta los [comandos de instalación y pruebas](README.md#pruebas). La prueba de [integración](tests/api_integration.py) verifica la importación, los precios históricos y el PDF. La de [navegador](tests/browser.mjs) recorre el flujo desde la interfaz.

Para actualizar la versión del lanzador tras editar React, ejecuta `npm run build` y recarga la página. Los cambios de Python requieren reiniciar el servidor o usar el modo de desarrollo con recarga automática.
