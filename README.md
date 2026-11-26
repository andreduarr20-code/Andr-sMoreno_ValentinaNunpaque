# Sistema de Analítica de Datos para la Gestión y Mantenimiento Predictivo de Activos TI en Boyacá

**Proyecto Integrador — Cuarto Semestre de Ingeniería de Datos e Inteligencia Artificial**  
**Asignaturas integradas:** Redes e Infraestructura, Computación Paralela y Distribuida, y Analítica y Visualización de Datos.

---

## 1. Descripción del Proyecto y Alineación con ODS
Este proyecto desarrolla una solución integral de analítica de datos orientada a optimizar la **gestión del ciclo de vida, disponibilidad y mantenimiento preventivo de activos tecnológicos (TI)** en sedes regionales del departamento de Boyacá, con nodos principales en **Tunja, Duitama y Sogamoso**.

* **Problemática abordada:** Necesidad de centralizar la trazabilidad del inventario tecnológico, identificar equipos críticos por deterioro o antigüedad (247 activos equivalentes al 27 % requieren atención inmediata) y equilibrar la carga operativa de mantenimiento entre técnicos y sedes regionales.
* **Objetivos de Desarrollo Sostenible (ODS):**
  * **ODS 9 (Industria, Innovación e Infraestructura):** Fortalecimiento de la infraestructura tecnológica regional y soporte a decisiones de mantenimiento basadas en evidencia.
  * **ODS 12 (Producción y Consumo Responsables):** Extensión de la vida útil del hardware mediante gestión oportuna de garantías y repuestos, reduciendo residuos electrónicos (RAEE).

---

## 2. Estructura del Dataset (`data/Dataset inventario.xlsx`)
El sistema utiliza un conjunto de datos relacional sintético (libre de información personal real) estructurado en cuatro hojas:

| Hoja | Filas × Columnas | Descripción y Variables Principales |
| :--- | :---: | :--- |
| **`Elementos`** | `900 × 18` | Inventario de hardware (`Computador`: 417, `Teléfono IP`: 184, `Impresora`: 182, `Multifuncional`: 117), estado (`Bueno`: 549, `Malo`: 201, `Regular`: 150), ubicación (`En servicio` / `En bodega`), fecha de remesa (2018–2026), sede y municipio (liderados por Duitama con 139, Tunja con 125 y Sogamoso con 119 equipos). |
| **`Responsables`** | `150 × 6` | Registro de funcionarios asignados por cédula ficticia, cargo, regional, municipio y dependencia. |
| **`Actas_Mantenimiento`** | `798 × 8` | Historial de intervenciones técnicas (2025–2026) clasificadas por cobertura (`Garantía` vs. `Bolsa de repuestos`), número de caso, técnico asignado (8 técnicos) y descripción del servicio. |
| **`LEEME`** | `16 × 2` | Diccionario metodológico y reglas estadísticas bajo las cuales se generaron los datos sintéticos. |

---

## 3. Infraestructura de Red (`01_red_packet_tracer/`)
Para interconectar las tres sedes regionales con mayor volumen de equipos (**Duitama, Tunja y Sogamoso**) hacia el servidor central de almacenamiento y analítica, se diseñó y simuló en **Cisco Packet Tracer** una topología **WAN triangular redundante** con enrutamiento dinámico **OSPF (Área 0)** y segmentación **VLSM**:

* **Dispositivos:** 3 routers Cisco `2911` (`R-Tunja`, `R-Duitama`, `R-sogamoso`), 3 switches `2960-24TT`, equipos finales por sede (`PC-Tunja`, `PC-Duitama`, `PC-Sogamoso`) y un servidor central (`Server Datos`).
* **Redundancia:** Los enlaces punto a punto (`/30`) forman un triángulo cerrado entre las tres sedes; ante la caída de un enlace serial, OSPF recalcula automáticamente la ruta alterna.

### Tabla de Direccionamiento IPv4 (VLSM)

| Segmento de Red | Dirección de Red / Máscara | Gateway Predeterminado | Rango / Host Asignado |
| :--- | :--- | :--- | :--- |
| **LAN Tunja** | `192.168.10.0/26` | `192.168.10.1` | `PC-Tunja` (`.2` – `.62`) |
| **LAN Duitama** | `192.168.10.64/27` | `192.168.10.65` | `PC-Duitama` (`.66` – `.94`) |
| **LAN Sogamoso** | `192.168.10.96/27` | `192.168.10.97` | `PC-Sogamoso` (`.98` – `.126`) |
| **LAN Servidores (Datos y Analítica)** | `192.168.10.128/28` | `192.168.10.129` | `Server Datos: 192.168.10.130` |
| **WAN Tunja – Duitama** | `192.168.10.144/30` | Enlace Serial P2P | `.145` – `.146` |
| **WAN Duitama – Sogamoso** | `192.168.10.148/30` | Enlace Serial P2P | `.149` – `.150` |
| **WAN Tunja – Sogamoso** | `192.168.10.152/30` | Enlace Serial P2P | `.153` – `.154` |

---

## 4. Analítica y Dashboard Interactivo en Tableau (`03_analitica_visualizacion/`)
Se construyó una historia interactiva en **Tableau Public (`Activos TI`)** estructurada en **6 vistas navegables** (`Panorama`, `Estado`, `Mantenimiento`, `Territorio`, `Conclusiones` y `Detalle`):

* **KPIs principales:** Total de equipos (`900`), porcentaje de activos en mal estado (`22.3 %`), equipos que requieren atención prioritaria (`247 equipos / 27 %`, en estado `Malo` o `Regular` con 2 o más actas) y promedio de actas por equipo.
* **Hallazgos clave integrados en el tablero:**
  * En todas las categorías de hardware, entre el **20 % y 24 %** de los equipos se encuentran en mal estado, liderados en volumen por los computadores (**93 unidades en mal estado**).
  * El deterioro crece progresivamente con la antigüedad: pasa del **5 %** en equipos de `0–2 años` al **23 %** en `2–5 años` y alcanza el **40 %** en equipos de `5+ años`.
  * Tabla de detalle con filtro dinámico, ordenamiento por actas acumuladas y *tooltips* descriptivos por código único (`PRB-XXXX`).

---

## 5. Estructura del Repositorio
```text
Andr-sMoreno_ValentinaNunpaque/
├── README.md
├── data/
│   └── Dataset inventario.xlsx
├── 01_red_packet_tracer/
│   ├── topologia_triangular.pkt
│   └── 5.png
├── 02_procesamiento_paralelo_distribuido/
│   └── (scripts de Python multiprocessing y Apache Spark)
├── 03_analitica_visualizacion/
│   ├── Activos_TI.twbx
│   └── 6_analitica.jpg
└── docs/
    └── (reporte IEEE y póster académico)
