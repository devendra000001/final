# Network Consumption Analytics API - Integration Package

## Overview
This is a **REST API** for network consumption analytics. It provides 10 endpoints for calculating consumption statistics, trends, peaks, consistency, efficiency and more.

**Architecture**: Function-block design - your system queries your database, formats the data as JSON, sends it in the POST request payload, and receives analytics results back.

## Files
```
network_consumption_api_integration/
├── api.py                      # Flask REST API (10 endpoints)
├── analytics_functions.py      # Pure calculation functions
├── requirements.txt            # Dependencies
└── README.md                   # This file
```

## Integration Flow
```
Your System                    This API                   Response
┌──────────┐                  ┌──────────┐              ┌──────────┐
│          │  POST /api/xyz   │          │              │          │
│ Query DB │ ───────────────> │ Receives │ ──────────>  │ Analytics│
│          │  {data: [...]}   │   Data   │              │  Result  │
│          │                  │          │              │          │
│          │ <────────────────│ Calls    │              │          │
│          │  JSON response   │ Function │              │          │
└──────────┘                  │  Blocks  │              └──────────┘
                              └──────────┘
```

**Your responsibility**: Query your database (MySQL, PostgreSQL, Oracle, etc.), format the consumption records as JSON arrays, and POST to the API endpoints.

**API responsibility**: Receive the data, perform calculations using function blocks, return structured analytics results.

## Installation
```bash
pip install -r requirements.txt
```

## Run the API
```bash
python api.py
```
API starts on `http://localhost:5001`

## Endpoints

### 1. Consumption Summary
**POST** `/api/consumption-summary`

**Request Payload**:
```json
{
  "data": [
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 45.2},
    {"timestamp": "2026-11-12 00:30:00", "consumption_gb": 47.8},
    ...
  ],
  "start_date": "2026-11-12",
  "end_date": "2026-11-22"
}
```

**Response Format**:
```json
{
  "content": {
    "total_consumption_gb": 12458.32,
    "average_consumption_gb": 46.78,
    "max_consumption_gb": 89.45,
    "min_consumption_gb": 12.34,
    "node_count": 5,
    "time_range": {
      "start": 1731369600000,
      "end": 1732233600000
    }
  },
  "message": "Consumption summary calculated successfully",
  "status": "success"
}
```

### 2. Detailed Analysis
**POST** `/api/detailed-analysis`

**Request Payload**:
```json
{
  "data": [
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 45.2, "node": "Primary"},
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 12.3, "node": "Secondary-1"},
    ...
  ],
  "start_date": "2026-11-12",
  "end_date": "2026-11-22"
}
```

**Response**: Detailed per-node statistics with trend, consistency, peak analysis.

### 3. Fixed Share Analysis
**POST** `/api/fixed-share-analysis`

**Request Payload**:
```json
{
  "data": [
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 45.2, "sanctioned_gb": 50.0},
    ...
  ],
  "start_date": "2026-11-12",
  "end_date": "2026-11-22"
}
```

**Response**: Consumption vs sanctioned limit comparison with breach analysis.

### 4. Ratio Analysis
**POST** `/api/ratio-analysis`

**Request Payload**:
```json
{
  "primary_data": [
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 45.2},
    ...
  ],
  "secondary_data": [
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 12.3},
    ...
  ],
  "start_date": "2026-11-12",
  "end_date": "2026-11-22"
}
```

**Response**: Primary to secondary consumption ratio analysis.

### 5. Trend Analysis
**POST** `/api/trend-analysis`

**Request Payload**:
```json
{
  "data": [
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 45.2},
    ...
  ],
  "start_date": "2026-11-12",
  "end_date": "2026-11-22"
}
```

**Response**: Trend direction (increasing/decreasing/stable), daily rate of change, R² value.

### 6. Peak Analysis
**POST** `/api/peak-analysis`

**Request Payload**: Same as trend analysis.

**Response**: Top 10 peak consumption events with timestamps.

### 7. Consistency Analysis
**POST** `/api/consistency-analysis`

**Request Payload**: Same as trend analysis.

**Response**: Coefficient of variation, consistency rating, stability assessment.

### 8. Ranking Analysis
**POST** `/api/ranking-analysis`

**Request Payload**:
```json
{
  "data": [
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 45.2, "node": "Primary"},
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 12.3, "node": "Secondary-1"},
    ...
  ],
  "start_date": "2026-11-12",
  "end_date": "2026-11-22"
}
```

**Response**: Nodes ranked by total consumption.

### 9. Temporal Pattern Analysis
**POST** `/api/temporal-pattern-analysis`

**Request Payload**: Same as trend analysis.

**Response**: Hourly averages, peak hours, lowest hours.

### 10. Efficiency Analysis
**POST** `/api/efficiency-analysis`

**Request Payload**: Same as fixed share analysis.

**Response**: Utilization rate, efficiency rating, recommendations.

## Response Structure (All Endpoints)
```json
{
  "content": { ... },        // Analytics result object
  "message": "...",          // Success/error message
  "status": "success|error"  // Status indicator
}
```

## Data Format Requirements
- **timestamp**: String in format `YYYY-MM-DD HH:MM:SS`
- **consumption_gb**: Float (consumption value in GB)
- **sanctioned_gb**: Float (sanctioned limit in GB) - for fixed-share and efficiency
- **node**: String (node identifier) - for detailed and ranking analysis
- **start_date**: String in format `YYYY-MM-DD`
- **end_date**: String in format `YYYY-MM-DD`

## Error Handling
All endpoints return consistent error format:
```json
{
  "content": null,
  "message": "ERROR: description of what went wrong",
  "status": "error"
}
```

## Authentication
Include header: `Authorization: Bearer <your-token>`

Default token (change in production): `network-analysis-secret-key-2024`

## Example Integration Code (Python)
```python
import requests

# Your system queries the database
query = "SELECT timestamp, consumption_gb FROM consumption WHERE timestamp BETWEEN %s AND %s"
cursor.execute(query, ("2026-11-12 00:00:00", "2026-11-22 23:59:59"))
rows = cursor.fetchall()

# Format as JSON
data = [{"timestamp": str(row[0]), "consumption_gb": float(row[1])} for row in rows]

# POST to API
response = requests.post(
    "http://localhost:5001/api/consumption-summary",
    json={
        "data": data,
        "start_date": "2026-11-12",
        "end_date": "2026-11-22"
    },
    headers={"Authorization": "Bearer network-analysis-secret-key-2024"}
)

result = response.json()
print(result["content"])  # Analytics result
```

## Technical Details
- **Framework**: Flask 2.3+
- **Data Processing**: pandas, numpy
- **Statistical Analysis**: scipy
- **Timestamp Format**: Epoch milliseconds in responses
- **Gap Handling**: Gaps >60 minutes marked at previous_timestamp + 15 minutes

## Notes
- No database connection in this API - data comes in request payload
- Pure function-block architecture - stateless, scalable
- Response format matches reference documentation exactly
- Caching enabled (5 seconds) for identical requests

## Support
For questions or issues, refer to the analysis-system-api-documentation.docx reference document.
