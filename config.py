"""
Configuration file for Network Consumption Analysis API
Modify these settings according to your deployment environment
"""

import os
from pathlib import Path

# Data folder path (relative or absolute)
# Adjust this to point to your data files location
DATA_FOLDER = Path('E:/hello/')  # Absolute path to data files

# Alternatively, use absolute path:
# DATA_FOLDER = Path('E:/hello/')

# API Configuration
API_HOST = '0.0.0.0'  # Listen on all interfaces
API_PORT = 5000       # Port number
API_DEBUG = True      # Set to False in production

# Security
SECRET_KEY = os.environ.get('SECRET_KEY', 'network-consumption-analysis-2024')
# In production, set SECRET_KEY environment variable

# Cache settings
CACHE_DURATION = 5  # seconds (matching existing system)

# Data limits
MAX_RECORDS_PER_REQUEST = 20000  # Maximum records returned (matching existing system)
MAX_RECORDS = MAX_RECORDS_PER_REQUEST  # Alias for compatibility

# Authentication
# TODO: Configure your authentication method
# Options:
#   - JWT tokens
#   - API keys
#   - OAuth2
#   - Integration with your existing auth system

AUTH_ENABLED = True  # Set to False to disable auth (not recommended for production)

# Data file names (adjust if your files have different names)
SANCTIONED_FILE = 'sanctioned v consumed (1).xlsx'
PRIMARY_FILE = 'Consumption-primary (1).csv'
SECONDARY_FILE_PATTERN = 'Consumption-Secondary-{}.csv'  # {} will be replaced with node number

# Logging
LOG_LEVEL = 'INFO'  # DEBUG, INFO, WARNING, ERROR
LOG_FILE = 'api.log'

# CORS (Cross-Origin Resource Sharing)
# Enable if your frontend is on a different domain
CORS_ENABLED = False
CORS_ORIGINS = ['http://localhost:3000', 'http://localhost:8080']

# Rate limiting (requests per minute)
RATE_LIMIT_ENABLED = False
RATE_LIMIT_PER_MINUTE = 60

# Database (if you want to cache results in database instead of memory)
DB_ENABLED = False
DB_CONNECTION_STRING = 'postgresql://user:password@localhost/consumption_db'
