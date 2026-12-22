# IguanIA

Aplicación local de cotizaciones para una ferretería. Usa React y TypeScript en el navegador, FastAPI en el servidor y SQLite para guardar productos y presupuestos aprobados.

[Recorrido de una cotización por el código](ARQUITECTURA.md)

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

Instala Chrome para la prueba de navegador. Estos comandos usan bases de datos temporales.

```powershell
$env:PYTHON = (Resolve-Path .\.venv\Scripts\python.exe).Path
& $env:PYTHON -m unittest discover -s tests -v
& $env:PYTHON -m tests.api_integration
npm run build
npm test
```

## Datos y límites

Usa datos ficticios y archivos CSV o XLSX de confianza. La importación actualiza productos por SKU. El catálogo y el historial se guardan en `iguania.sqlite` o en la ruta indicada por `IGUANIA_DB`. Cada origen del navegador conserva su propio borrador. Al duplicar un presupuesto se aplican precios actuales. El PDF original conserva los aprobados.

La demo trabaja en USD para una sola tienda, sin autenticación. Mantenla en la interfaz local. El asistente busca coincidencias mediante reglas y requiere revisar las referencias antes de aprobar.
