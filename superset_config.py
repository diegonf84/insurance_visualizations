"""
Superset configuration for Insurance Visualizations
Connects to Parquet files in S3 using DuckDB
"""

import os

# Security
SECRET_KEY = os.getenv('SUPERSET_SECRET_KEY', 'your-secret-key-change-this-in-production')

# CSRF Protection
WTF_CSRF_ENABLED = True
WTF_CSRF_TIME_LIMIT = None  # No time limit on CSRF tokens

# Session configuration
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
SESSION_COOKIE_SECURE = False  # Set to True if using HTTPS

# Superset metadata database (use SQLite, NOT DuckDB)
SQLALCHEMY_DATABASE_URI = 'sqlite:////app/superset_home/superset.db'

# S3 Bucket configuration
S3_BUCKET = os.getenv('S3_BUCKET', 'insurance-visualization-proyect')
S3_PREFIX = 'parquet/'

# Parquet file URLs in S3
PARQUET_URLS = {
    'ramos': f's3://{S3_BUCKET}/{S3_PREFIX}ramos_historico.parquet',
    'subramos': f's3://{S3_BUCKET}/{S3_PREFIX}subramos_historico.parquet',
    'otros_conceptos': f's3://{S3_BUCKET}/{S3_PREFIX}otros_conceptos_historico.parquet',
}

# Superset specific config
ROW_LIMIT = 50000
SUPERSET_WEBSERVER_PORT = 8088

# Feature flags
FEATURE_FLAGS = {
    'ENABLE_TEMPLATE_PROCESSING': True,
    'DASHBOARD_NATIVE_FILTERS': True,
    'DASHBOARD_CROSS_FILTERS': True,
    'DASHBOARD_NATIVE_FILTERS_SET': True,
}

# Cache configuration (optional, but recommended)
CACHE_CONFIG = {
    'CACHE_TYPE': 'SimpleCache',
    'CACHE_DEFAULT_TIMEOUT': 300,
}

# CSV export encoding
CSV_EXPORT = {
    'encoding': 'utf-8',
}

# Additional DuckDB settings for better performance
SQLLAB_TIMEOUT = 300  # 5 minutes
SUPERSET_WEBSERVER_TIMEOUT = 300
