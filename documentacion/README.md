# Gideon

Motor de búsqueda académico que combina relevancia textual BM25 con autoridad de enlaces PageRank. El ranking también favorece coincidencias de consulta en los títulos y categorías de los documentos. La aplicación web usa FastAPI y presenta los documentos del corpus local.

## Estructura del proyecto

- `index.html`, `estilos.css`, `app.js` e imágenes: interfaz web, conservada en la raíz.
- `aplicacion/`: servidor, motor de búsqueda, preprocesamiento, construcción del índice y PageRank.
- `datos/corpus/`: documentos JSON del corpus fijo.
- `datos/indice.json`: índice BM25 y puntuaciones PageRank que carga el servidor.
- `scripts/`: comandos para iniciar el servidor y reconstruir el índice.
- `documentacion/`: documentación del proyecto.

## Requisitos

- Python instalado.
- PowerShell abierto en la carpeta raíz del proyecto.
- Dependencias instaladas desde `requirements.txt`.

Instala las dependencias con:

```powershell
python -m pip install -r requirements.txt
```

## Reconstruir el índice

El servidor necesita `datos/indice.json`. Si el archivo no existe o editaste títulos, contenido o enlaces de los documentos, reconstruye el índice desde la raíz:

```powershell
python -m scripts.reconstruir_indice
```

Este comando calcula PageRank y BM25 a partir de `datos/corpus/`, guarda el resultado en `datos/indice.json` y ejecuta una búsqueda de validación. No genera, elimina ni modifica los documentos del corpus.

## Iniciar la aplicación

Desde la raíz del proyecto, ejecuta:

```powershell
python -m scripts.iniciar_servidor
```

Deja abierta esa terminal mientras uses la aplicación. En el navegador, abre:

- Buscador: <http://localhost:8000>
- Estado del servicio: <http://localhost:8000/api/status>
- Documentación interactiva de la API: <http://localhost:8000/docs>

Detén el servidor con `Ctrl+C`. Si reconstruyes el índice mientras el servidor está activo, reinícialo para que cargue el índice actualizado.

## Endpoints principales

- `GET /api/search?q=redes%20neuronales`: busca documentos. Acepta `top_k` y `alpha`; por defecto usa BM25 al 80% y PageRank al 20% (`alpha=0.8`).
- `GET /api/doc/{doc_id}`: devuelve los datos de un documento.
- `GET /api/status`: informa el estado y las métricas básicas del índice cargado.
- `GET /docs`: interfaz interactiva de FastAPI.

## Pruebas

Desde la raíz del proyecto, ejecuta las pruebas del ranking con:

```powershell
python -m unittest discover -s pruebas
```

## Compartir temporalmente con Ngrok

Con el servidor ejecutándose, abre una segunda terminal y ejecuta:

```powershell
ngrok http 8000
```

Abre la dirección HTTPS que Ngrok muestre. El túnel hace que el servidor sea accesible desde internet; úsalo solo para una demostración temporal y no expongas información privada.

## Solución de problemas

- **No se encuentra el índice:** desde la raíz, ejecuta `python -m scripts.reconstruir_indice`.
- **No se encuentra un módulo o paquete:** confirma que la terminal está en la raíz del proyecto y vuelve a ejecutar el comando con `python -m`.
- **El puerto 8000 está ocupado:** detén la otra instancia del servidor antes de iniciar una nueva.
