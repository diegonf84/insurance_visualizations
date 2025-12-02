# Superset Setup Guide

## Prerequisites

- Docker and Docker Compose installed
- AWS credentials with read access to S3 bucket

## Setup Steps

### 1. Configure Environment Variables

Edit the `.env` file with your AWS credentials:

```bash
# AWS Configuration
AWS_ACCESS_KEY_ID=your_actual_access_key
AWS_SECRET_ACCESS_KEY=your_actual_secret_key
AWS_REGION=us-east-2

# S3 Bucket
S3_BUCKET=insurance-visualization-proyect

# Superset Configuration
SUPERSET_SECRET_KEY=change-this-to-something-secure
```

### 2. Start Superset

```bash
docker-compose up -d
```

This will:
- Pull the Apache Superset image
- Install DuckDB and DuckDB-engine
- Initialize the Superset database
- Create an admin user
- Start Superset on port 8088

**First startup takes 2-3 minutes** as it installs dependencies and initializes the database.

### 3. Access Superset

Open your browser and go to: http://localhost:8088

**Default credentials:**
- Username: `admin`
- Password: `admin`

**⚠️ Change the admin password after first login!**

### 4. Configure Database Connection

Once logged in:

1. Go to **Settings** → **Database Connections**
2. Click **+ Database**
3. Select **Other** (for DuckDB)
4. Use this connection string:
   ```
   duckdb:///superset.duckdb
   ```
5. Click **Test Connection**
6. Click **Connect**

### 5. Create Datasets from Parquet Files

Now you can create datasets that query the parquet files in S3:

#### Dataset 1: Ramos (Branch Level Data)
```sql
SELECT * FROM read_parquet('s3://insurance-visualization-proyect/parquet/ramos_historico.parquet')
```

#### Dataset 2: Subramos (Sub-branch Level Data)
```sql
SELECT * FROM read_parquet('s3://insurance-visualization-proyect/parquet/subramos_historico.parquet')
```

#### Dataset 3: Otros Conceptos (Company Financial Data)
```sql
SELECT * FROM read_parquet('s3://insurance-visualization-proyect/parquet/otros_conceptos_historico.parquet')
```

### 6. Stop Superset

```bash
docker-compose down
```

To also remove volumes (reset everything):
```bash
docker-compose down -v
```

## Troubleshooting

### Container logs
```bash
docker-compose logs -f superset
```

### Restart Superset
```bash
docker-compose restart
```

### Check if S3 access works

Connect to the container:
```bash
docker exec -it insurance-superset bash
```

Test DuckDB S3 access:
```bash
duckdb -c "SELECT COUNT(*) FROM read_parquet('s3://insurance-visualization-proyect/parquet/ramos_historico.parquet')"
```

## Data Files in S3

Current parquet files in bucket `insurance-visualization-proyect/parquet/`:
- `ramos_historico.parquet` - Ramo level data (company-period-ramo)
- `subramos_historico.parquet` - Subramo level data (company-period-subramo)
- `otros_conceptos_historico.parquet` - Financial/patrimonial data (company-period)

## Next Steps

After Superset is running:
1. Create datasets from the parquet files
2. Explore the data in SQL Lab
3. Create charts and visualizations
4. Build dashboards
