
# Project Brief: Motor Analítico para la Detección de Intrusiones en Red

## 2. Dataset Selection

El proyecto se basará en un conjunto de datos de capturas de tráfico de red, enfocado en el análisis de flujos (Network Flows) para identificar patrones anómalos.

| Field | Your answer |
| :--- | :--- |
| Name | CICIDS2017 (Intrusion Detection Evaluation Dataset) |
| Publisher and URL | Canadian Institute for Cybersecurity / Kaggle e ISCX |
| Licence (exact name and link) | Open Data Commons Open Database License (ODbL) v1.0 |
| Download date and version or last update | 2026-10-19, Versión 1.0 (Original) |
| Grain: what is one row? | Un flujo de red (Network Flow) bidireccional, caracterizado por IPs, puertos y protocolo. |
| Period covered | 5 días continuos de captura de tráfico (Lunes a Viernes), abarcando horarios laborales y no laborales. |
| Size: rows x columns, MB | Aproximadamente 2.8 millones de filas x 78 columnas, con un peso total cercano a los 500 MB en formato CSV. |
| Key columns: dates, dimensions, measures, candidate target | **Fechas:** Timestamp del inicio del flujo. <br>**Dimensiones:** Source IP, Destination IP, Protocol. <br>**Medidas:** Flow Duration, Total Fwd Packets, Flow Bytes/s, Packet Length Variance. <br>**Target:** Label (Clasificación binaria: Benign / Attack). |
| Known quality issues you already spotted | Presencia de valores infinitos (Infinity) o nulos (NaN) en características calculadas como Flow Bytes/s debido a divisiones por cero. Cabeceras de columnas con espacios. |
| Other sources you plan to join, if any | Integración mediante API con repositorios de Threat Intelligence (ej. AlienVault OTX o AbuseIPDB). |

### Límites de los datos y su impacto en la decisión
El dataset presenta limitaciones inherentes que afectarán el alcance de las decisiones operativas. En primer lugar, existe un **sesgo temporal y de cobertura**: al ser datos capturados en 2017, las firmas de red no incluyen ataques de día cero (zero-days) modernos o técnicas de evasión recientes, lo que obliga a plantear el modelo analítico como una herramienta de detección de anomalías volumétricas y de comportamiento, más que de firmas precisas. En segundo lugar, por motivos de privacidad, la **granularidad carece de carga útil (payload)**; al analizar únicamente metadatos de Capa 3 y 4 (IP/TCP), el sistema no podrá tomar decisiones sobre ataques específicos de Capa 7 (como inyecciones SQL), limitando la respuesta automatizada a bloqueos perimetrales a nivel de red, sin visibilidad del contenido de la aplicación.

## 3. Describe the business problem

### 3.1 Organisation, department and stakeholder
- **Organisation**: Un Proveedor de Servicios de Seguridad Gestionada (MSSP) que monitoriza y protege la infraestructura de red de múltiples clientes corporativos de tamaño medio.
- **Department**: El Security Operations Center (SOC), específicamente el equipo de Nivel 1 (Tier 1) compuesto por 8 analistas que realizan el triaje inicial de las alertas de seguridad generadas por el SIEM.
- **Stakeholder**: El SOC Manager (Responsable de Operaciones). Su rol es garantizar que los acuerdos de nivel de servicio (SLAs) de tiempo de respuesta se cumplan. Revisa el rendimiento del equipo semanalmente y tiene la autoridad para modificar las políticas de bloqueo activo en los firewalls y balanceadores de carga de los clientes.

### 3.2 The decision to support
Con esta solución, el *stakeholder* decidirá qué perfiles de tráfico de red se filtran y descartan automáticamente como tráfico benigno (reduciendo el ruido), y qué direcciones IP anómalas se envían de forma automática a una lista negra temporal en el Firewall de Aplicaciones Web (WAF) sin intervención humana. 

**Alternativas consideradas y descartadas:** Inicialmente, la organización planteó escalar el equipo contratando más analistas Tier 1 para revisar el 100% de las alertas. Esta solución no basada en datos fue descartada por ser financieramente insostenible y porque el análisis manual de flujos volumétricos provoca un alto nivel de fatiga y desgaste (*burnout*) en los empleados, aumentando el riesgo de errores críticos.

**Limitaciones operativas:** El sistema debe operar con un presupuesto computacional restrictivo. Además, existen límites éticos y legales (cumplimiento del RGPD/GDPR), por lo que las IPs internas de los empleados de los clientes no pueden ser almacenadas en texto plano en los dashboards de métricas públicas de la empresa, exigiendo ofuscación.

### 3.3 Hypotheses

| Hypothesis | Details |
| :--- | :--- |
| **H1 (Alta Prioridad)** | **Statement**: Los ataques de denegación de servicio (DDoS) se diferencian del tráfico legítimo intenso al generar una concentración anómala de flujos con el flag SYN activado y duraciones de conexión cercanas a cero. |
| **Metric** | Porcentaje de paquetes con flag SYN sin respuesta (ACK) y flujos con duración < 1 segundo hacia una misma IP de destino, medido en ventanas consecutivas de 5 minutos. |
| **Expected direction** | Se espera observar picos repentinos y sostenidos de esta métrica exclusivamente durante ventanas de ataque, aislados de los patrones de tráfico web estándar. |
| **How you test it** | Gráfico de dispersión cruzando la *Duración del Flujo* vs. *Número de Paquetes Forward*, coloreado por el flag de protocolo (TCP SYN). |
| **If true →** | El SOC Manager autoriza la implementación de reglas de *rate limiting* agresivas y el desvío del tráfico origen hacia un *sinkhole*, mitigando el ataque automáticamente. |
| **If false →** | Se detiene el bloqueo automático, asumiendo que el volumen es un pico de tráfico orgánico (ej. campaña de marketing del cliente), derivando la alerta a revisión manual prioritaria. |

| Hypothesis | Details |
| :--- | :--- |
| **H2 (Prioridad Media)** | **Statement**: La exfiltración de datos maliciosa presenta conexiones excepcionalmente prolongadas con una asimetría extrema (volumen de bytes enviados muy superior a recibidos) originadas fuera del horario laboral estándar. |
| **Metric** | Ratio de (Bytes Salientes / Bytes Entrantes) agrupado por IP Origen y segmentado por franja horaria (Laboral vs. No Laboral). |
| **Expected direction** | Asimetría direccional extrema (valores atípicamente altos) concentrada en el rango horario de 22:00 a 06:00. |
| **How you test it** | *Heatmap* de actividad de red, donde el eje X es la hora del día, el eje Y es la IP origen, y el color representa la magnitud del ratio de asimetría. |
| **If true →** | Configurar el sistema de Prevención de Pérdida de Datos (DLP) para que baje su umbral de tolerancia a un 10% durante los turnos nocturnos. |
| **If false →** | Descartar la variable temporal del modelo y mantener una sensibilidad de monitorización plana durante las 24 horas del día. |

### 3.4 KPIs y Trade-offs
- **Tasa de Falsos Positivos (FPR):** Número de conexiones benignas erróneamente etiquetadas y bloqueadas como maliciosas / Total de conexiones evaluadas. (Target: < 1%).
- **Mean Time to Detect (MTTD) del Motor:** Tiempo de latencia desde el cierre de la conexión de red hasta que el motor asigna el Risk Score. (Target: < 2 segundos).
- **Tasa de Reducción de Ruido:** Porcentaje del total de flujos de red diarios descartados automáticamente. (Target: > 85%).

**Trade-offs operativos:** Existe una relación inversamente proporcional entre el *FPR* y el *MTTD*. Para reducir los Falsos Positivos al mínimo absoluto, el modelo requiere observar el flujo durante más tiempo para extraer características estadísticas precisas, lo que incrementa el Tiempo Medio de Detección (MTTD). El SOC Manager deberá calibrar este equilibrio técnico.

## 4. Design the solution

### 4.1 Solution type
Se desarrollará un **Analytical engine** (Motor Analítico) con una capa secundaria de visualización (*Management Dashboard*). 
**Justificación:** Un simple panel de control es reactivo e insuficiente para operaciones de seguridad modernas; los ataques volumétricos requieren respuestas en segundos.
- **Inputs:** Archivos procesados de captura de tráfico de red, parámetros de capacidad del servidor y feeds de inteligencia de amenazas.
- **Logic:** Un modelo de clasificación (ej. Random Forest) que ingerirá las variables numéricas (duración, tamaños de paquetes) para clasificar el flujo y emitir un *Risk Score* (0 a 100).
- **Outputs:** Una lista estructurada de IPs maliciosas con su nivel de confianza, inyectada en el firewall para su bloqueo, y expuesta en un panel de control para la auditoría diaria del SOC Manager.

### 4.2 General architecture

```mermaid
flowchart LR
    A[Source<br/>CICIDS Open Data & Threat API] --> B[Ingestion<br/>Python, Pandas Batch Script]
    B --> C[Cleaning & quality<br/>Ofuscación IPs Hash, drop Inf/NaN]
    C --> D[Data model<br/>Network Fact Table, formato Parquet]
    D --> E[Analytical Engine<br/>Feature Eng., Random Forest Model]
    E --> F[Dashboard<br/>Streamlit interactivo]
    F --> G((Stakeholder<br/>Auditoría & Reglas WAF))
