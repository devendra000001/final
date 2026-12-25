# Network Consumption Analysis API

Complete REST API for network consumption monitoring and analysis.

## 🚀 Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Update data path in config.py
# Edit DATA_FOLDER to point to your data files location

# 3. Run the API
python consumption_api_complete.py
```

API will be available at: **http://localhost:5000**

## 📊 Endpoints (10 Total)

### Core Endpoints
- `POST /api/consumption-summary` - Network-wide statistics
- `POST /api/consumption-analysis` - Detailed per-node analysis

### Analysis Endpoints
- `POST /api/analysis/fixed-share` - Share classification
- `POST /api/analysis/ratio` - Efficiency ratios
- `POST /api/analysis/trend` - Trend detection
- `POST /api/analysis/peaks` - Peak identification
- `POST /api/analysis/consistency` - Stability analysis
- `POST /api/analysis/ranking` - Node rankings
- `POST /api/analysis/temporal` - Time patterns
- `POST /api/analysis/efficiency` - Limit adherence

## 📖 Documentation

See `API_DOCUMENTATION.md` for complete API specification with request/response formats and calculations.

## 🔧 Configuration

Edit `config.py`:
```python
DATA_FOLDER = Path('E:/hello/')  # Update to your data location
```

## 📦 Dependencies

- Flask >= 2.3.0
- pandas >= 1.5.0
- numpy >= 1.23.0
- scipy >= 1.9.0
- openpyxl >= 3.0.0

## 🎯 Integration

Your system can call these APIs to fetch consumption analytics. All endpoints require `Authorization: Bearer <token>` header.

Example:
```bash
curl -X POST http://localhost:5000/api/consumption-summary \
  -H "Authorization: Bearer token" \
  -H "Content-Type: application/json" \
  -d '{
    "start_date": {"year": 2026, "month": 11, "day": 12},
    "end_date": {"year": 2026, "month": 11, "day": 22}
  }'
```

## 📄 Files

- `consumption_api_complete.py` - Main API server
- `config.py` - Configuration
- `requirements.txt` - Dependencies
- `API_DOCUMENTATION.md` - Complete documentation
- `README_COMPLETE.md` - Detailed setup guide

## ✅ Ready for Integration

All endpoints tested and working with real data (Nov 12-22, 2026).
