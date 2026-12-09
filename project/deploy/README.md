# Informe de despliegue

## 0. Resumen

El destinatario es el equipo Tier 1 del SOC. El analista recibe una puntuación y una propuesta de
revisión de cada flujo cerrado. Se ensayan un lote diario para auditoría y una API para consultar
un flujo individual. En el escenario de referencia, el cálculo de infraestructura asciende
aproximadamente a 1,46 USD mensuales en AWS Lambda con las hipótesis de la sección 6. El principal
límite es la antigüedad de CICIDS2017 y la falta de una prueba cronológica con tráfico de la organización.

## 1. Quién lo usa, cuándo y por qué medio

El analista del SOC toma la decisión cuando los agregados de un flujo están listos. La API encaja
con una consulta que parte del monitor de flujos y devuelve la puntuación que alimenta la cola
existente. El lote sirve para revisar tendencias, reproducir decisiones y ensayar el volumen de
alertas antes de cambiar el flujo operativo. La demostración se ejecuta en modo sombra y conserva
la decisión humana. La pantalla del monitor existente sigue siendo el lugar donde el analista
consulta el contexto de la alerta. La demostración ofrece una API, un proceso por lotes y una pantalla de ensayo que consulta la API.

## 2. Contrato de predicción

Los cuatro valores proceden del exportador de flujos al cerrar cada conversación. El cliente
envía las métricas crudas sin transformar. El modelo aplica el logaritmo dentro del pipeline.
Todas deben ser finitas y no negativas. La cifra de paquetes es entera. Se exige el mismo
exportador y la misma definición de ventana usada durante la captura, o se valida el cambio
antes de comparar puntuaciones. Si una tasa es indefinida, el registro se deriva al proceso
manual de entrada de datos.

| Campo | Unidad | Cómo se conoce |
|---|---|---|
| `Flow Duration` | microsegundos | El exportador resta las marcas de inicio y cierre |
| `Total Fwd Packets` | paquetes | El contador de sentido iniciador queda cerrado |
| `Flow Bytes/s` | bytes/s | El exportador normaliza el volumen por duración |
| `Bwd Packet Length Std` | bytes | El exportador calcula la dispersión de tamaños de retorno |

La entrada JSON tiene la forma siguiente:

```json
{"Flow Duration": 2492, "Total Fwd Packets": 2, "Flow Bytes/s": 14847.51, "Bwd Packet Length Std": 0}
```

La respuesta contiene `score` entre 0 y 1 y `alerta` como 0 o 1. Una alerta igual a 1
propone revisión. La puntuación depende del modelo y su calibración se evalúa en el notebook.
El ejemplo de respuesta obtenido en la prueba se guarda en `verification.json`.

## 3. Archivos y ejecución

`serving.py` carga el artefacto con su tarjeta, valida el contrato y ejecuta la transformación
y predicción en una única ruta compartida. `api.py` expone `POST /predict` y autentica la solicitud.
`model_card.json` conserva la familia, el umbral, las versiones de dependencias y las métricas.
`sample_requests.csv` y `notebook_predictions.csv` forman la referencia de la verificación.

Desde `project/`:

```bash
python -m deploy.serving deploy/sample_requests.csv batch_predictions.csv
python -m deploy.verify
export SOC_API_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
python -m uvicorn deploy.api:app --host 127.0.0.1 --port 8011
```

En otra terminal, con la misma clave en el entorno, inicia la pantalla con

```bash
python -m streamlit run deploy/app.py --server.address 127.0.0.1 --global.developmentMode false
```

La API también admite una consulta directa desde esa terminal:

```bash
curl -sS -X POST http://127.0.0.1:8011/predict \
  -H "x-api-key: ${SOC_API_KEY}" -H "Content-Type: application/json" \
  -d '{"Flow Duration":2492,"Total Fwd Packets":2,"Flow Bytes/s":14847.51,"Bwd Packet Length Std":0}'
```

## 4. Prueba de funcionamiento

El comprobador ejecuta el lote como proceso independiente y la API a través de su interfaz ASGI.
Compara sus puntuaciones y banderas con las 15 salidas del notebook, con tolerancia numérica de
10⁻¹⁴. Comprueba cinco solicitudes rechazadas. Las credenciales ausentes e incorrectas devuelven
401. Un campo obligatorio ausente, un contador negativo o un campo extra devuelven 422. Los
resultados de la prueba se registran en `verification.json`. La captura `app.png` muestra el resultado del caso de demostración en la pantalla.

## 5. Seguridad y protección de datos

| Riesgo | Medida de la demostración y seguimiento previsto |
|---|---|
| Acceso no autorizado | Clave de entorno y comparación de secreto. Para producción, identidad de servicio individual, rotación y TLS en el punto de entrada |
| Datos fuera de contrato | Validación de tipo, rango y campos. Supervisar errores 422 y llevar el caso a revisión manual |
| Errores repetidos o saturación | Mantener el servicio interno. Añadir límites de solicitud y capacidad antes de exponer la ruta a más consumidores |
| Exposición de datos | Enviar solo agregados. Configurar logs sin cuerpos, secretos ni identificadores. Retener métricas operativas según el acuerdo interno |
| Modelo alterado | Cargar únicamente artefactos de origen verificado. Controlar la imagen de ejecución y versionar tarjeta, dependencias y modelo juntos |
| Deriva y decisiones erróneas | Modo sombra, revisión humana y seguimiento de falsas alertas por segmento |

Los agregados de un flujo pueden ser datos personales si se pueden asociar a un abonado. La prueba
usa las columnas agregadas de un conjunto de investigación y excluye las IP de las solicitudes.
En producción, la organización debe determinar la base jurídica, aplicar minimización y fijar
retención conforme al RGPD. En el escenario propuesto, la entrada y el procesamiento permanecen
en una región de la UE y solo los servicios del SOC pueden invocar la API. El informe no presupone
que se haya autorizado el uso de datos operativos.

## 6. Nube y coste

Estimación orientativa en USD por mes para 30 días y 10.000 llamadas al día, cada una de
0,25 segundos facturables, más un lote diario de 300 segundos. La duración es una hipótesis
de capacidad. El cálculo usa tarifas públicas por unidad y excluye cuota gratuita, impuestos,
registros, almacenamiento, transferencia y eventuales arranques prolongados.

| Proveedor y región | Ruta | Cálculo aproximado |
|---|---|---|
| Google Cloud Run, Bélgica | Servicio API, 1 vCPU y 0,5 GiB, bajo demanda | 75.000 vCPU-s × 0,000024 + 37.500 GiB-s × 0,0000025 + 300.000 / 1.000.000 × 0,40 = 2,01 USD |
| Google Cloud Run, Bélgica | Cloud Run Job, 1 vCPU y 0,5 GiB | 9.000 vCPU-s × 0,000018 + 4.500 GiB-s × 0,000002 = 0,17 USD |
| AWS Lambda, Irlanda | API mediante Function URL, 1 GB | 75.000 GB-s × 0,0000166667 + 300.000 / 1.000.000 × 0,20 = 1,31 USD |
| AWS Lambda, Irlanda | Función programada, 1 GB | 9.000 GB-s × 0,0000166667 + 30 / 1.000.000 × 0,20 = 0,15 USD |

Para el piloto se propone AWS Lambda para el lote y la API por su coste proyectado con esta carga.
La calculadora de AWS devuelve **1,31 USD** para la API y **0,15 USD** para el lote con las
hipótesis anteriores, sin capa gratuita. Los valores se guardan en `cloud_estimate.json`. En
la nube quedaría por conectar el adaptador ASGI para la API y programar la ejecución diaria del
lote. Cloud Run es la alternativa si se prioriza reutilizar directamente ambos procesos del
contenedor. La app queda como cliente local durante el piloto; una pantalla alojada en Cloud Run
con 10 sesiones de 10 minutos al día, 1 vCPU y 0,5 GiB, sumaría unos 4,55 USD al mes bajo el
supuesto de sesiones sin solapamiento. El ahorro de infraestructura debe ponderarse junto al
tiempo que dedica el SOC a las alertas. [Calculadora de AWS Lambda](https://calculator.aws/#/createCalculator/Lambda)

## 7. Arquitectura actualizada

```mermaid
flowchart LR
    A["CSV de ejemplo"] --> C["Lote local"]
    B["Cliente de prueba"] --> D["API local con clave"]
    C --> E["Validación y pipeline compartidos"]
    D --> E
    F["Notebook de evaluación"] --> G["Artefacto y tarjeta"]
    G --> E
    E --> H["Puntuación y bandera"]
    K["Pantalla local Streamlit"] --> D
    H -. integración prevista .-> I["Cola SOC y revisión humana"]
    J["Exportador operativo previsto"] -.-> D
```

## 8. Límites y operación

En la prueba interna, **Bosque aleatorio** detectó **1815** flujos de ataque y omitió **547**. Hubo **26** falsas alertas. Esto equivale a un recall de **76.84%** y una tasa de falsos positivos de **0.27%** con umbral **0.866903**. Estos recuentos se usarían para estimar la carga del equipo solo tras medir un periodo local comparable.

En la comprobación adicional por día, reajustando con flujos de lunes a jueves, el recall del
viernes fue **26,45 %** y la tasa de falsos positivos **0,55 %**. BOT, DDoS y PortScan estaban
presentes el viernes y ausentes del ajuste. La configuración procede de la evaluación principal.
El diagnóstico refuerza el uso de triaje en sombra y la necesidad de una captura posterior
independiente para decidir si el piloto puede avanzar.

La muestra elimina combinaciones duplicadas y ambiguas, y la prueba procede de las mismas
capturas históricas en una partición aleatoria. Los resultados no fijan la capacidad de detectar
ataques nuevos ni de operar con otro exportador de flujos. Si cae el servicio, se conserva la
cola existente y el analista realiza el triaje manual. La fase de monitorización tendría que
medir la fracción de alertas, el porcentaje de entradas inválidas, la latencia p95 y, con el
etiquetado del SOC, la sensibilidad y falsos positivos por periodo y tipo de flujo. Las alertas
se mantienen en modo sombra hasta verificar el coste real y el rendimiento en un periodo posterior.

## 9. Referencias

Amazon Web Services. (s. f.). *AWS Lambda pricing*. https://aws.amazon.com/lambda/pricing/

Amazon Web Services. (s. f.). *AWS Pricing Calculator: Configure AWS Lambda*. https://calculator.aws/#/createCalculator/Lambda

Canadian Institute for Cybersecurity. (s. f.). *Intrusion detection evaluation dataset (CIC-IDS2017)*.
https://www.unb.ca/cic/datasets/ids-2017.html

Google Cloud. (s. f.). *Cloud Run pricing*. https://cloud.google.com/run/pricing

Unión Europea. (2016). *Reglamento (UE) 2016/679*. https://eur-lex.europa.eu/eli/reg/2016/679/oj
