# Insurance Market Visualizations

Interactive dashboards for analyzing 5 years of insurance market data using Apache Superset.

## Overview

This project provides visualization layer for aggregated insurance market data:
- **Data Source**: Parquet files stored in AWS S3 (generated from private ETL)
- **Query Engine**: DuckDB (reads Parquet directly from S3)
- **Visualization**: Apache Superset (interactive dashboards)
- **Deployment**: Render (free tier)

## Architecture

```
S3 Bucket (insurance-viz-data)
  ├── fact_primas_ramo.parquet
  ├── fact_primas_subramo.parquet
  ├── fact_financial.parquet
  ├── dim_periodos.parquet
  └── dim_companies.parquet
        ↓
  DuckDB queries S3 URLs
        ↓
  Superset dashboards
```

## Data Tables

- **fact_primas_ramo**: Operational data by company-period-ramo (~30K rows)
- **fact_primas_subramo**: Detailed breakdown by subramo (~80K rows)
- **fact_financial**: Financial/patrimonial data (~2K rows)
- **dim_periodos**: Period catalog (20 quarters)
- **dim_companies**: Company names with historical snapshots

## Setup

See `VISUALIZATION_ARCHITECTURE_PLAN.md` for complete architecture details.

### Prerequisites

- Python 3.12+
- Docker (for local Superset development)
- AWS S3 bucket with Parquet files

### Installation

```bash
# Install dependencies
uv pip install -r requirements.txt

# Or using pip
pip install -r requirements.txt
```

## Superset Deployment

### Local (Docker)
```bash
docker-compose up
```

### Cloud (Render)
See deployment instructions in `VISUALIZATION_ARCHITECTURE_PLAN.md`

## Project Status

- ✅ Architecture designed
- ⏳ Parquet ETL (in private repo)
- ⏳ Superset deployment
- ⏳ Dashboard development

## Documentation

- `VISUALIZATION_ARCHITECTURE_PLAN.md` - Complete architecture and table schemas
- `docs/` - Additional documentation (coming soon)