# Plan de Arquitectura - Visualizaciones de Mercado Asegurador

## Resumen Ejecutivo

Proyecto de visualización interactiva usando **Apache Superset** para analizar 5 años de datos históricos del mercado asegurador, con arquitectura desacoplada que mantiene la lógica de cálculo privada y publica solo datos agregados.

---

## 🎯 Objetivos del Proyecto

1. **Privacidad**: Mantener lógica de cálculo y datos crudos en entorno privado
2. **Publicación**: Compartir visualizaciones interactivas con datos agregados
3. **Costo Cero**: Utilizar herramientas y servicios gratuitos
4. **Simplicidad**: Actualización trimestral mediante carga simple de archivos
5. **Interactividad**: Dashboards dinámicos para análisis temporal (5 años)

---

## 🏗️ Arquitectura Seleccionada: Parquet + S3 + DuckDB + Superset

### Componentes del Sistema

```
┌─────────────────────────────────────────────────────────────┐
│  ENTORNO PRIVADO (Tu Máquina)                              │
│  ════════════════════════════════════════════════════════  │
│                                                             │
│  reportes_revista/                                         │
│  ├── modules/              (lógica propietaria)           │
│  ├── revista_tr_database.db (datos crudos)                │
│  └── etl/                  (NUEVO - agregación)           │
│      ├── export_to_parquet.py                             │
│      ├── publish_to_s3.py                                 │
│      └── table_schemas.py                                 │
│                                                             │
│                    ↓  Procesamiento Trimestral             │
│                                                             │
│  output/                                                   │
│  ├── fact_primas_ramo.parquet                            │
│  ├── fact_primas_subramo.parquet                         │
│  ├── fact_financial.parquet                              │
│  ├── dim_periodos.parquet                                │
│  └── dim_companies.parquet                               │
│                                                             │
└─────────────────────────────────────────────────────────────┘
                           ↓  Upload (AWS CLI)
┌─────────────────────────────────────────────────────────────┐
│  AWS S3 (Almacenamiento Cloud - FREE TIER)                │
│  ════════════════════════════════════════════════════════  │
│                                                             │
│  s3://insurance-viz-data/                                  │
│  ├── fact_primas_ramo.parquet         (público, read-only)│
│  ├── fact_primas_subramo.parquet                          │
│  ├── fact_financial.parquet                               │
│  ├── dim_periodos.parquet                                 │
│  ├── dim_companies.parquet                                │
│  └── metadata.json                    (última actualización)│
│                                                             │
└─────────────────────────────────────────────────────────────┘
                           ↓  Query directo (DuckDB)
┌─────────────────────────────────────────────────────────────┐
│  RENDER (Hosting - FREE TIER)                              │
│  ════════════════════════════════════════════════════════  │
│                                                             │
│  Apache Superset                                           │
│  ├── DuckDB connector → queries a S3                      │
│  ├── Dashboards interactivos                              │
│  └── Autenticación de usuarios                            │
│                                                             │
│  insurance_visualizations/ (este repo)                     │
│  ├── superset_config.py                                   │
│  ├── dashboards/                                           │
│  └── README.md                                             │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### Ventajas de Esta Arquitectura

| Aspecto | Beneficio |
|---------|-----------|
| **Privacidad** | Lógica de cálculo nunca sale de tu máquina |
| **Costo** | 100% gratuito (S3 free tier: 5GB storage) |
| **Simplicidad** | Sin base de datos que mantener |
| **Actualizaciones** | Upload de archivos cada trimestre |
| **Performance** | Parquet optimizado para queries analíticos |
| **Sin Triggers** | Superset lee datos frescos en cada query |
| **Desacoplamiento** | Repos independientes, sin dependencias |

---

## 📊 Diseño de Tablas Agregadas

### Principios de Diseño

1. **Solo datos agregados**: Nunca datos transaccionales crudos
2. **Desnormalizado**: Tablas anchas optimizadas para lectura
3. **5 años de historia**: ~20 trimestres por tabla
4. **Granularidad variable**: Diferentes niveles según necesidad
5. **Formato YYYYPP**: Consistente con sistema existente

---

### Tabla 1: `fact_primas_ramo` (Hechos por Ramo)

**Propósito**: Datos operacionales agregados a nivel compañía-período-ramo

**Granularidad**: Una fila por combinación única de `(cod_cia, periodo, ramo)`

**Estructura**:
```
Columnas:
├── cod_cia              (TEXT)    - Código de compañía (ej: "0123")
├── periodo              (INTEGER) - Formato YYYYPP (ej: 202501)
├── ramo                 (TEXT)    - Nombre del ramo (ej: "Automotores", "Vida")
├── tipo_cia             (TEXT)    - Tipo (Generales, Vida, ART, Retiro, M.T.P.P.)
├── nombre_cia           (TEXT)    - Nombre de la compañía
│
├── primas_emitidas      (BIGINT)  - Primas emitidas del período
├── primas_devengadas    (BIGINT)  - Primas devengadas
├── variacion_reservas   (BIGINT)  - Variación de reservas técnicas
├── siniestros           (BIGINT)  - Siniestros del período
├── gastos_produccion    (BIGINT)  - Gastos de producción
├── gastos_explotacion   (BIGINT)  - Gastos de explotación
├── resultado_tecnico    (BIGINT)  - Resultado técnico del ramo
├── primas_cedidas       (BIGINT)  - Primas cedidas al reaseguro
└── primas_retenidas     (BIGINT)  - Primas netas de reaseguro

Filas estimadas: ~100 compañías × 20 períodos × 15 ramos = ~30,000 filas
Tamaño estimado: 5-10 MB en Parquet
```

**Lógica de Agregación** (desde `reportes_revista`):
- Reutilizar lógica de `modules/crea_tabla_ramos_corregida.py`
- Aplicar para todos los períodos disponibles (últimos 5 años)
- Incluir solo ramos principales (sin "Otros" desagregados)

---

### Tabla 2: `fact_primas_subramo` (Hechos por Subramo)

**Propósito**: Desglose detallado de ramos principales en sus subramos

**Granularidad**: Una fila por `(cod_cia, periodo, ramo, subramo)`

**Estructura**:
```
Columnas:
├── cod_cia              (TEXT)    - Código de compañía
├── periodo              (INTEGER) - Formato YYYYPP
├── ramo                 (TEXT)    - Ramo principal (ej: "Automotores")
├── subramo              (TEXT)    - Subramo (ej: "Cascos y Otras Coberturas")
├── tipo_cia             (TEXT)    - Tipo de compañía
├── nombre_cia           (TEXT)    - Nombre de la compañía
│
├── primas_emitidas      (BIGINT)  - Primas emitidas del subramo
├── primas_devengadas    (BIGINT)  - Primas devengadas
└── siniestros           (BIGINT)  - Siniestros del subramo

Filas estimadas: ~100 compañías × 20 períodos × 40 subramos = ~80,000 filas
Tamaño estimado: 8-15 MB en Parquet
```

**Lógica de Agregación**:
- Reutilizar lógica de `modules/crea_tabla_subramos_corregida.py`
- Aplicar correcciones por trimestre (marzo/junio/septiembre/diciembre)
- Incluir solo subramos relevantes para dashboards de apertura

**Ramos y Subramos Incluidos**:
```
Automotores:
  - Cascos y Otras Coberturas
  - RC Exclusivo

Motovehículos:
  - Cascos y Otras Coberturas
  - RC Exclusivo

Combinado Familiar e Integral:
  - Combinado Familiar
  - Integral de Comercio
  - Otros

RC (Responsabilidad Civil):
  - Mala Praxis Médica
  - Otras Profesiones
  - Accidentes de Trabajo
  - Otros

Vida:
  - Individual
  - Colectivo
  - Obligatorios
  - Saldo Deudor

Salud:
  - Individual
  - Colectivo

Accidentes Personales:
  - Individual
  - Colectivo

Sepelio:
  - Individual
  - Colectivo

Retiro:
  - Individual
  - Colectivo
```

---

### Tabla 3: `fact_financial` (Datos Financieros/Patrimoniales)

**Propósito**: Balance patrimonial y resultados financieros agregados

**Granularidad**: Una fila por `(cod_cia, periodo)` - todos los ramos consolidados

**Estructura**:
```
Columnas:
├── cod_cia                      (TEXT)    - Código de compañía
├── periodo                      (INTEGER) - Formato YYYYPP
├── tipo_cia                     (TEXT)    - Tipo de compañía
├── nombre_cia                   (TEXT)    - Nombre de la compañía
│
├── --- RESULTADOS ---
├── resultado_tecnico            (BIGINT)  - Resultado técnico consolidado
├── resultado_financiero         (BIGINT)  - Resultado financiero
├── resultado_operaciones        (BIGINT)  - Resultado operaciones extraordinarias
├── impuesto_ganancias           (BIGINT)  - Impuesto a las ganancias
├── resultado_ejercicio          (BIGINT)  - Resultado del ejercicio
│
├── --- ACTIVOS ---
├── disponibilidades             (BIGINT)  - Efectivo y equivalentes
├── inversiones                  (BIGINT)  - Inversiones financieras
├── inmuebles_inversion          (BIGINT)  - Inmuebles para inversión
├── inmuebles_uso_propio         (BIGINT)  - Inmuebles de uso propio
├── total_inmuebles              (BIGINT)  - Total inmuebles
│
├── --- PASIVOS ---
├── deudas_con_asegurados        (BIGINT)  - Deudas totales con asegurados
├── deudas_ac_reaseguros         (BIGINT)  - Siniestros a cuenta reaseguros
├── deudas_neto                  (BIGINT)  - Deudas neto de reaseguros
│
├── --- PATRIMONIO ---
├── patrimonio_neto              (BIGINT)  - Patrimonio neto
│
├── --- PRODUCCIÓN CONSOLIDADA ---
├── produccion_total             (BIGINT)  - Primas emitidas totales
├── primas_cedidas_total         (BIGINT)  - Cesión total al reaseguro
└── primas_retenidas_total       (BIGINT)  - Retención neta

Filas estimadas: ~100 compañías × 20 períodos = ~2,000 filas
Tamaño estimado: 1-2 MB en Parquet
```

**Lógica de Agregación**:
- Reutilizar lógica de `modules/crea_tabla_otros_conceptos.py`
- Expandir conceptos desde `base_balance_ultimos_periodos`
- Aplicar para todos los períodos (batch processing)
- Usar mapeos de `conceptos_reportes` y `parametros_reportes`

**Métricas Derivadas** (calculadas en Superset):
```sql
-- Ratio de Solvencia 1
(disponibilidades + inversiones) / deudas_con_asegurados * 100

-- Ratio de Solvencia 2
(disponibilidades + inversiones + inmuebles_inversion) / deudas_con_asegurados * 100

-- % Cesión al Reaseguro
primas_cedidas_total / produccion_total * 100

-- % Inmuebles en Inversiones
inmuebles_inversion / (inmuebles_inversion + inversiones) * 100

-- ROE (Return on Equity)
resultado_ejercicio / patrimonio_neto * 100
```

---

### Tabla 4: `dim_periodos` (Dimensión de Períodos)

**Propósito**: Catálogo de períodos con metadata para filtrado y presentación

**Granularidad**: Una fila por período

**Estructura**:
```
Columnas:
├── periodo              (INTEGER) - YYYYPP (PK)
├── año                  (INTEGER) - Año (ej: 2025)
├── trimestre            (INTEGER) - Trimestre (1, 2, 3, 4)
├── trimestre_nombre     (TEXT)    - "Q1", "Q2", "Q3", "Q4"
├── mes_cierre           (INTEGER) - Mes de cierre (3, 6, 9, 12)
├── mes_nombre           (TEXT)    - "Marzo", "Junio", "Septiembre", "Diciembre"
├── label_corto          (TEXT)    - "Mar 2025", "Jun 2025"
├── label_largo          (TEXT)    - "1er Trimestre 2025", "2do Trimestre 2025"
├── año_trimestre        (TEXT)    - "2025-Q1" (útil para gráficos)
└── orden                (INTEGER) - Ordenamiento secuencial

Filas: 20 períodos (5 años × 4 trimestres)
Tamaño: < 1 KB en Parquet

Ejemplo de filas:
202001 | 2020 | 1 | Q1 | 3  | Marzo      | Mar 2020 | 1er Trimestre 2020 | 2020-Q1 | 1
202002 | 2020 | 2 | Q2 | 6  | Junio      | Jun 2020 | 2do Trimestre 2020 | 2020-Q2 | 2
202003 | 2020 | 3 | Q3 | 9  | Septiembre | Sep 2020 | 3er Trimestre 2020 | 2020-Q3 | 3
202004 | 2020 | 4 | Q4 | 12 | Diciembre  | Dic 2020 | 4to Trimestre 2020 | 2020-Q4 | 4
```

**Uso en Superset**:
- Filtros por año, trimestre
- Etiquetas legibles en gráficos
- Ordenamiento temporal correcto
- Agrupaciones por año o trimestre

---

### Tabla 5: `dim_companies` (Dimensión de Compañías)

**Propósito**: Catálogo de compañías con snapshot histórico (manejo de cambios de nombre)

**Granularidad**: Una fila por `(cod_cia, periodo_snapshot)`

**Estructura**:
```
Columnas:
├── cod_cia              (TEXT)    - Código de compañía
├── periodo_snapshot     (INTEGER) - Período en que este nombre era válido
├── nombre_corto         (TEXT)    - Nombre corto de la compañía
├── tipo                 (TEXT)    - Generales, Vida, ART, Retiro, M.T.P.P.
├── activa               (BOOLEAN) - Si operaba en ese período
├── fecha_alta           (DATE)    - Fecha de alta en sistema (desde datos_companias)
└── periodo_desde        (INTEGER) - Primer período donde aparece este nombre

Filas estimadas: ~100 compañías × cambios de nombre (~120 filas)
Tamaño: < 100 KB en Parquet

Ejemplo (compañía que cambió de nombre):
0123 | 202001 | "Seguros ABC SA"     | Generales | TRUE  | 2015-01-15 | 202001
0123 | 202301 | "ABC Seguros SA"     | Generales | TRUE  | 2015-01-15 | 202301
0123 | 202501 | "ABC Insurance SA"   | Generales | TRUE  | 2015-01-15 | 202501
```

**Lógica de Generación**:
- Detectar cambios de nombre comparando `nombre_corto` entre períodos
- Crear snapshot cuando nombre cambia
- Mantener referencia a `datos_companias` para fecha_alta y tipo

**Uso en Superset**:
```sql
-- JOIN para obtener nombre correcto en cada período
SELECT
  f.cod_cia,
  f.periodo,
  c.nombre_corto,  -- Nombre que tenía en ese período
  f.primas_emitidas
FROM fact_primas_ramo f
LEFT JOIN dim_companies c
  ON f.cod_cia = c.cod_cia
  AND f.periodo >= c.periodo_desde
  AND f.periodo < COALESCE(
    LEAD(c.periodo_desde) OVER (PARTITION BY c.cod_cia ORDER BY c.periodo_desde),
    999999
  )
```

---

## 🔄 Workflow de Actualización Trimestral

### Flujo Completo

```
PASO 1: Procesamiento en reportes_revista (Workflow Existente)
════════════════════════════════════════════════════════════
python modules/check_ultimos_periodos.py
python modules/check_cantidad_cias.py 202504 202501
python modules/carga_base_principal.py 202504
python modules/crea_tabla_ultimos_periodos.py --periodo_inicial 202001
python modules/crea_tabla_otros_conceptos.py
python modules/crea_tabla_subramos_corregida.py 202504

        ↓

PASO 2: Generación de Archivos Parquet (NUEVO)
════════════════════════════════════════════════════════════
python etl/export_to_parquet.py --period 202504

Genera:
  output/fact_primas_ramo.parquet
  output/fact_primas_subramo.parquet
  output/fact_financial.parquet
  output/dim_periodos.parquet
  output/dim_companies.parquet

        ↓

PASO 3: Publicación a S3 (NUEVO)
════════════════════════════════════════════════════════════
python etl/publish_to_s3.py 202504

Sube archivos a: s3://insurance-viz-data/
Actualiza: metadata.json con timestamp y período

        ↓

PASO 4: Superset Detecta Cambios Automáticamente
════════════════════════════════════════════════════════════
[Usuarios ven datos actualizados en próximo acceso a dashboards]
[No requiere acción manual]
```

### Comandos de Línea

```bash
# Después de procesar período 202504 en reportes_revista:

# Generar Parquet files
cd reportes_revista/etl
python export_to_parquet.py --period 202504

# Publicar a S3
python publish_to_s3.py 202504

# Verificar publicación
aws s3 ls s3://insurance-viz-data/
```

---

## 🗂️ Estructura de Repositorios

### Repositorio 1: `reportes_revista` (PRIVADO)

```
reportes_revista/
├── modules/                    (existente - lógica propietaria)
├── utils/                      (existente)
├── initial_scripts/            (existente)
├── ending_files/               (existente)
├── excel_generators/           (existente)
│
├── etl/                        (NUEVO - para visualizaciones)
│   ├── __init__.py
│   ├── export_to_parquet.py   - Genera archivos Parquet agregados
│   ├── publish_to_s3.py       - Sube a S3
│   ├── table_schemas.py       - Definiciones de esquemas
│   └── config.py              - Configuración (bucket S3, etc.)
│
├── output/                     (NUEVO - archivos generados)
│   ├── fact_primas_ramo.parquet
│   ├── fact_primas_subramo.parquet
│   ├── fact_financial.parquet
│   ├── dim_periodos.parquet
│   └── dim_companies.parquet
│
├── .env                        (AWS credentials - NUNCA en git)
├── .gitignore                  (incluye etl/output/, .env)
└── README.md                   (actualizado con workflow nuevo)
```

### Repositorio 2: `insurance_visualizations` (PÚBLICO)

```
insurance_visualizations/
├── README.md                   - Documentación para usuarios
├── VISUALIZATION_ARCHITECTURE_PLAN.md  (este archivo)
│
├── superset/
│   ├── superset_config.py     - Configuración de Superset
│   ├── database_connections/  - Configs de DuckDB → S3
│   └── init_script.sh         - Script de inicialización
│
├── dashboards/
│   ├── market_share.json      - Dashboard de participación de mercado
│   ├── solvency.json          - Dashboard de solvencia
│   ├── rankings.json          - Dashboard de rankings
│   └── README.md              - Descripción de dashboards
│
├── docs/
│   ├── USER_GUIDE.md          - Guía para usuarios de dashboards
│   ├── DEPLOYMENT.md          - Instrucciones de deploy en Render
│   └── DATA_DICTIONARY.md     - Diccionario de datos
│
├── .env.example               - Template de variables de entorno
├── requirements.txt           - Dependencias de Superset
└── Dockerfile                 - Para deploy en Render
```

---

## 💻 Stack Tecnológico

| Componente | Tecnología | Propósito | Costo |
|------------|------------|-----------|-------|
| **Almacenamiento** | AWS S3 | Hosting de archivos Parquet | FREE (5GB) |
| **Formato de Datos** | Apache Parquet | Archivos columnares comprimidos | N/A |
| **Query Engine** | DuckDB | SQL sobre Parquet desde S3 | FREE |
| **Visualización** | Apache Superset | Dashboards interactivos | FREE |
| **Hosting** | Render | Despliegue de Superset | FREE tier |
| **CI/CD** | GitHub Actions | (Opcional) Automatización | FREE |

---

## 📈 Dashboards Propuestos

### Dashboard 1: Evolución de Participación de Mercado

**Fuente de datos**: `fact_primas_ramo` + `dim_periodos` + `dim_companies`

**Visualizaciones**:
- Gráfico de líneas: Top 10 compañías por producción total (5 años)
- Gráfico de área apilada: Distribución de mercado por tipo de compañía
- Tabla dinámica: Ranking con variación período a período
- Filtros: Tipo de compañía, ramo, rango de períodos

**Métricas clave**:
```sql
-- Market share por compañía
SUM(primas_emitidas) / (SELECT SUM(primas_emitidas) FROM fact_primas_ramo WHERE periodo = p.periodo) * 100

-- Crecimiento YoY
(primas_actual - primas_año_anterior) / primas_año_anterior * 100
```

---

### Dashboard 2: Solvencia y Salud Financiera

**Fuente de datos**: `fact_financial` + `dim_periodos` + `dim_companies`

**Visualizaciones**:
- Gráfico de líneas con bandas: Ratios de solvencia con umbrales de alerta
- Gauge charts: Indicadores de solvencia por compañía
- Heatmap: Salud financiera de todas las compañías
- Tabla: Alertas de compañías por debajo de umbrales

**Métricas clave**:
```sql
-- Ratio de Solvencia 1
(disponibilidades + inversiones) / deudas_con_asegurados * 100

-- Ratio de Solvencia 2
(disponibilidades + inversiones + inmuebles_inversion) / deudas_con_asegurados * 100

-- ROE
resultado_ejercicio / patrimonio_neto * 100
```

---

### Dashboard 3: Rankings y Movimientos

**Fuente de datos**: `fact_primas_ramo` + `fact_financial` + `dim_companies`

**Visualizaciones**:
- Tabla de rankings: Posición actual vs anterior por ramo
- Bump chart: Evolución de posiciones en el tiempo
- Sankey diagram: Flujo de participación de mercado
- Indicadores: Movers (quién subió/bajó más posiciones)

**Métricas clave**:
```sql
-- Ranking por producción
RANK() OVER (PARTITION BY periodo ORDER BY primas_emitidas DESC)

-- Cambio de posición
ranking_actual - ranking_periodo_anterior
```

---

### Dashboard 4: Performance por Ramo

**Fuente de datos**: `fact_primas_ramo` + `fact_primas_subramo`

**Visualizaciones**:
- Gráfico de barras: Crecimiento por ramo (YoY)
- Treemap: Composición del mercado por ramo y subramo
- Gráfico de líneas: Evolución de ramos principales
- Tabla: Apertura detallada por subramo

**Métricas clave**:
```sql
-- Variación YoY por ramo
SUM(CASE WHEN periodo = 202504 THEN primas_emitidas END) /
SUM(CASE WHEN periodo = 202404 THEN primas_emitidas END) - 1

-- Participación de subramo en ramo
primas_subramo / SUM(primas_ramo) * 100
```

---

### Dashboard 5: Análisis Comparativo

**Fuente de datos**: Todas las fact tables

**Visualizaciones**:
- Spider chart: Compañía vs promedio del mercado (múltiples métricas)
- Gráfico de dispersión: Producción vs Resultado Técnico
- Tabla comparativa: Benchmarking con grupo de pares
- Box plot: Distribución de métricas por tipo de compañía

**Métricas clave**:
```sql
-- Desviación del mercado
(metrica_compañia - AVG(metrica_mercado)) / STDDEV(metrica_mercado)

-- Percentil en el mercado
PERCENT_RANK() OVER (PARTITION BY periodo ORDER BY metrica)
```

---

## 🚀 Fases de Implementación

### Fase 0: Setup Inicial (Preparación)
- [ ] Crear bucket S3 y configurar permisos públicos de lectura
- [ ] Configurar AWS CLI en máquina local
- [ ] Revisar datos disponibles en `revista_tr_database.db`
- [ ] Definir rango de períodos (últimos 5 años)

### Fase 1: ETL - Generación de Parquet (Repositorio Privado)
- [ ] Crear estructura `etl/` en `reportes_revista`
- [ ] Implementar `table_schemas.py` con definiciones
- [ ] Implementar `export_to_parquet.py`:
  - [ ] Función para `fact_primas_ramo`
  - [ ] Función para `fact_primas_subramo`
  - [ ] Función para `fact_financial`
  - [ ] Función para `dim_periodos`
  - [ ] Función para `dim_companies`
- [ ] Implementar `publish_to_s3.py`
- [ ] Probar generación con 2-3 períodos de prueba
- [ ] Validar tamaño y estructura de archivos Parquet

### Fase 2: Publicación Cloud (S3)
- [ ] Ejecutar ETL completo (5 años de datos)
- [ ] Upload inicial a S3
- [ ] Verificar acceso público de lectura
- [ ] Crear `metadata.json` con info de última actualización
- [ ] Probar queries DuckDB locales contra S3

### Fase 3: Superset Setup (Render)
- [ ] Crear cuenta en Render
- [ ] Configurar `superset_config.py`
- [ ] Deploy inicial de Superset
- [ ] Configurar conexión DuckDB → S3
- [ ] Verificar que Superset puede leer los Parquet

### Fase 4: Dashboards (Desarrollo)
- [ ] Dashboard 1: Market Share Evolution
- [ ] Dashboard 2: Solvency & Financial Health
- [ ] Dashboard 3: Rankings & Movements
- [ ] Dashboard 4: Performance por Ramo
- [ ] Dashboard 5: Comparative Analysis

### Fase 5: Documentación y Compartir
- [ ] Crear `USER_GUIDE.md` con instrucciones
- [ ] Documentar diccionario de datos
- [ ] Configurar autenticación de usuarios en Superset
- [ ] Compartir URL con usuarios seleccionados
- [ ] Recolectar feedback inicial

### Fase 6: Producción y Mantenimiento
- [ ] Establecer workflow trimestral documentado
- [ ] Monitorear uso de S3 (free tier limits)
- [ ] Ajustar dashboards según feedback
- [ ] Optimizar queries lentas
- [ ] Considerar migración a PostgreSQL si es necesario

---

## 📊 Estimaciones de Datos

### Volumetría por Tabla

| Tabla | Filas (5 años) | Tamaño Parquet | Tamaño S3 |
|-------|----------------|----------------|-----------|
| `fact_primas_ramo` | ~30,000 | 5-10 MB | ~3 MB comprimido |
| `fact_primas_subramo` | ~80,000 | 8-15 MB | ~5 MB comprimido |
| `fact_financial` | ~2,000 | 1-2 MB | ~500 KB comprimido |
| `dim_periodos` | 20 | < 1 KB | < 1 KB |
| `dim_companies` | ~120 | < 100 KB | < 50 KB |
| **TOTAL** | ~112,000 | **15-30 MB** | **~10 MB** |

**Conclusión**: Muy por debajo del límite de S3 free tier (5 GB)

### Queries Esperados en Superset

**Complejidad típica**:
```sql
-- Query promedio en dashboard
SELECT
  p.año_trimestre,
  c.nombre_corto,
  SUM(f.primas_emitidas) as produccion,
  SUM(f.primas_emitidas) / SUM(SUM(f.primas_emitidas)) OVER (PARTITION BY f.periodo) * 100 as market_share
FROM read_parquet('s3://insurance-viz-data/fact_primas_ramo.parquet') f
JOIN read_parquet('s3://insurance-viz-data/dim_periodos.parquet') p ON f.periodo = p.periodo
JOIN read_parquet('s3://insurance-viz-data/dim_companies.parquet') c ON f.cod_cia = c.cod_cia
WHERE f.periodo >= 202001
  AND f.tipo_cia = 'Generales'
GROUP BY p.año_trimestre, c.nombre_corto
ORDER BY p.orden, produccion DESC
```

**Performance esperado**: < 1 segundo por query (Parquet + DuckDB es muy rápido)

---

## 🔐 Seguridad y Privacidad

### Datos que NO se Publican (Permanecen Privados)

- ❌ Tabla `datos_balance` completa (transaccional)
- ❌ Archivos MDB originales
- ❌ Código de `modules/` (lógica de cálculo)
- ❌ Consultas SQL de `parametros_reportes`
- ❌ Mapeos de `conceptos_reportes`
- ❌ Base de datos SQLite completa
- ❌ Archivos CSV/Excel generados

### Datos Publicados (Agregados en S3)

- ✅ Totales por compañía-período-ramo
- ✅ Nombres de compañías (público)
- ✅ Nombres de ramos y subramos (público)
- ✅ Indicadores financieros agregados
- ✅ No hay forma de inferir lógica de cálculo

### Configuración S3

```json
{
  "Bucket": "insurance-viz-data",
  "PublicAccessBlock": {
    "BlockPublicAcls": false,
    "IgnorePublicAcls": false,
    "BlockPublicPolicy": false,
    "RestrictPublicBuckets": false
  },
  "BucketPolicy": {
    "Effect": "Allow",
    "Principal": "*",
    "Action": "s3:GetObject",
    "Resource": "arn:aws:s3:::insurance-viz-data/*"
  }
}
```

**Solo lectura pública, escritura requiere credenciales**

---

## ❓ Preguntas Pendientes a Resolver

### Datos y Alcance
- [ ] ¿Exactamente cuántos períodos hacia atrás? (¿desde 202001 o antes?)
- [ ] ¿Incluir compañías inactivas en las dimensiones?
- [ ] ¿Qué conceptos adicionales expandir en `fact_financial`?
- [ ] ¿Necesidad de tabla separada para inversiones detalladas?

### Operación
- [ ] ¿Automatizar upload a S3 con GitHub Actions?
- [ ] ¿Notificación cuando hay nuevos datos disponibles?
- [ ] ¿Versioning de archivos Parquet en S3?
- [ ] ¿Retención de versiones anteriores?

### Usuarios y Acceso
- [ ] ¿Dashboards públicos o con autenticación?
- [ ] ¿Cuántos usuarios concurrentes esperados?
- [ ] ¿Necesidad de roles (admin vs viewer)?
- [ ] ¿Exportación de datos desde Superset permitida?

### Futuras Expansiones
- [ ] ¿Agregar datos de inversiones desagregadas?
- [ ] ¿Incluir ratios regulatorios (RBC, Capital Mínimo)?
- [ ] ¿Dashboard de análisis de reaseguro?
- [ ] ¿Comparativas internacionales (si hay datos)?

---

## 📚 Referencias Técnicas

### Documentación

- **Apache Parquet**: https://parquet.apache.org/docs/
- **DuckDB**: https://duckdb.org/docs/
- **DuckDB S3 Extension**: https://duckdb.org/docs/extensions/httpfs
- **Apache Superset**: https://superset.apache.org/docs/intro
- **AWS S3 Free Tier**: https://aws.amazon.com/s3/pricing/
- **Render Free Tier**: https://render.com/docs/free

### Comandos Útiles

```bash
# Instalar AWS CLI
pip install awscli

# Configurar credenciales AWS
aws configure

# Listar bucket
aws s3 ls s3://insurance-viz-data/

# Sync local a S3
aws s3 sync output/ s3://insurance-viz-data/ --acl public-read

# Descargar metadata
aws s3 cp s3://insurance-viz-data/metadata.json ./

# Query DuckDB local contra S3
duckdb -c "SELECT COUNT(*) FROM 's3://insurance-viz-data/fact_primas_ramo.parquet'"
```

---

## 🎯 Próximos Pasos Inmediatos

### Para Iniciar el Proyecto:

1. **Revisar y validar este plan**
   - ¿Los esquemas de tablas capturan todos los datos necesarios?
   - ¿Faltan métricas importantes?
   - ¿La arquitectura resuelve los objetivos?

2. **Definir períodos exactos**
   - Listar períodos disponibles en `revista_tr_database.db`
   - Decidir rango (¿últimos 5 años = 20 trimestres?)

3. **Prototipo rápido** (sugerido)
   - Generar Parquet para 2-3 períodos manualmente
   - Probar upload a S3
   - Validar query con DuckDB local
   - Confirma viabilidad técnica

4. **Comenzar Fase 1**
   - Implementar `export_to_parquet.py`
   - Empezar con tabla más simple (`dim_periodos`)
   - Iterar hacia tablas más complejas

---

## 📝 Notas Finales

### Flexibilidad del Diseño

Este plan es **evolutivo**:
- Puedes empezar con menos tablas (solo `fact_primas_ramo` y `fact_financial`)
- Agregar `fact_primas_subramo` después si se necesita
- Los dashboards pueden crearse incrementalmente
- S3 permite agregar/reemplazar archivos fácilmente

### Migración Futura

Si el proyecto crece más allá de lo esperado:
- Fácil migración de Parquet → PostgreSQL (copiar datos)
- Render ofrece PostgreSQL managed (upgrade si free tier no alcanza)
- Los queries de Superset se ajustan mínimamente

### Documentación Viva

Este archivo debe actualizarse conforme avanza el proyecto:
- Agregar decisiones tomadas
- Documentar problemas encontrados y soluciones
- Actualizar esquemas si cambian
- Registrar queries optimizados de Superset

---

**Última actualización**: 2025-11-29
**Versión**: 1.0
**Estado**: Diseño inicial - Pendiente de implementación
