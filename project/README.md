# UNIT17 · Detección de intrusiones en flujos de red

La entrega usa los agregados de CICIDS2017 y una simulación de triaje para un SOC.
Abre los notebooks desde esta carpeta y selecciona el kernel del entorno del curso.

| Archivo | Contenido |
|---|---|
| `project-brief.md` | Brief inicial |
| `project-model.ipynb` | L02 corregido, EDA y referencias |
| `project-evaluation.ipynb` | L03 Parte A, selección, evaluación e interpretación |
| `deploy/` | L03 Parte B, lote, API, contrato y pruebas |
| `data/CICIDS2017_sample.csv.gz` | Muestra reproducible del espejo de CICIDS2017 usado en la evaluación |
| `data/quality.csv` | Auditoría de la limpieza aplicada antes del muestreo |

## Reproducción

Los notebooks leen la muestra distribuida. Para reconstruirla desde los flujos originales, descarga
el ZIP de ocho CSV del [espejo de Hugging Face](https://huggingface.co/datasets/hugobecerra/DATASET_CICIDS2017)
y usa `python prepare_data.py ruta/al/archivo.zip` desde esta carpeta. Esto genera
`data/CICIDS2017.csv.gz`; el notebook aplica las mismas decisiones de limpieza y semilla. Si dispones
del CSV exacto de L02, colócalo como `data/CICIDS2017.csv`, que tiene preferencia, y vuelve a
ejecutar ambas partes para reemplazar las cifras y verificar el servicio.

```bash
python -m pip install -r requirements.txt
python -m deploy.verify
```

La carpeta de despliegue contiene los comandos del lote y de la API. El proyecto compara
modelos en una muestra histórica y no establece el rendimiento en producción.

## Procedencia de la muestra

Se usó el espejo de ocho CSV de Hugging Face, con SHA-256 del ZIP
`51c868a526d3ad493ca0cdd6630d9cb608b6818c19a5bb883c017bf3ad48b666`. La auditoría
conserva los recuentos de limpieza de los 2.830.743 flujos originales. Con semilla 42 se
seleccionaron 60.000 flujos estratificados por etiqueta original. Los archivos entregados
incluyen agregados numéricos, categoría y fichero de origen. Se conserva la clase objetivo y
los grupos con entradas idénticas se mantienen juntos en la partición de evaluación.
