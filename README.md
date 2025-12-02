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
S3 Bucket (insurance-visualization-proyect/parquet/)
  ├── ramos_historico.parquet
  ├── subramos_historico.parquet
  └── otros_conceptos_historico.parquet
        ↓
  DuckDB queries S3 URLs
        ↓
  Superset dashboards
```

## Data Tables

- **ramos_historico**: Operational data by company-period-ramo (5 years of history)
- **subramos_historico**: Detailed breakdown by subramo (5 years of history)
- **otros_conceptos_historico**: Financial/patrimonial data by company-period (5 years of history)

## Quick Start

### 1. Configure AWS credentials

Edit `.env` file with your AWS credentials (see `SETUP.md` for details)

### 2. Start Superset with Docker

```bash
docker-compose up -d
```

### 3. Access Superset

Open http://localhost:8088 in your browser

**Default login:**
- Username: `admin`
- Password: `admin`

### 4. Create datasets and dashboards

See complete setup instructions in **`SETUP.md`**

## Documentation

- **`SETUP.md`** - Step-by-step Superset setup and configuration
- **`VISUALIZATION_ARCHITECTURE_PLAN.md`** - Complete architecture and design details

## Project Status

- ✅ Architecture designed
- ✅ Parquet files generated and uploaded to S3
- ✅ Docker setup for local Superset development
- ⏳ Dataset configuration in Superset
- ⏳ Dashboard development
- ⏳ Production deployment to Render

## Documentation

- `VISUALIZATION_ARCHITECTURE_PLAN.md` - Complete architecture and table schemas
- `docs/` - Additional documentation (coming soon)