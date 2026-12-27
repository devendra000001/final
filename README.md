# Network Consumption Analytics API - Integration Package

## Overview
This is a **REST API** with **ONE unified endpoint** for all network consumption analytics. Send your data with an `analysis_type` field, and get the corresponding analytics result back.

**Architecture**: Function-block design - your system queries your database, formats the data as JSON, includes the analysis type, and receives analytics results.

## Files
```
network_consumption_api_integration/
├── api.py                      # Flask REST API (single /api/analyze endpoint)
├── analytics_functions.py      # Pure calculation functions
├── requirements.txt            # Dependencies
└── README.md                   # This file
```

## Integration Flow
```
Your System                    This API                   Response
┌──────────┐                  ┌──────────┐              ┌──────────┐
│          │  POST /api/analyze│          │             │          │
│ Query DB │ ───────────────> │  Routes  │ ──────────> │ Analytics│
│          │  {               │   Based  │             │  Result  │
│          │   analysis_type, │    On    │             │          │
│          │   data: [...]    │   Type   │             │          │
│          │  }               │          │             │          │
│          │ <────────────────│  Calls   │             │          │
│          │  JSON response   │ Function │             │          │
└──────────┘                  │  Block   │             └──────────┘
                              └──────────┘
```

## Installation
```bash
pip install -r requirements.txt
```

## Run the API
```bash
python api.py
```
API starts on `http://localhost:5001`

**Single endpoint**: `POST http://localhost:5001/api/analyze`

## Usage

### Single Endpoint - Multiple Analysis Types

**Endpoint**: `POST /api/analyze`

**Authentication**: Include header `Authorization: Bearer network-analysis-secret-key-2024`

**Request Structure**:
```json
{
  "analysis_type": "<type>",
  "data": [...],
  "start_date": "YYYY-MM-DD",
  "end_date": "YYYY-MM-DD"
}
```

**Response Structure** (all analysis types):
```json
{
  "content": { ... },        // Analytics result
  "message": "...",          // Success/error message
  "status": "success|error"  // Status indicator
}
```

---

## Available Analysis Types

### 1. consumption-summary
Get network-wide consumption summary.

**Request**:
```json
{
  "analysis_type": "consumption-summary",
  "data": [
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 45.2},
    {"timestamp": "2026-11-12 00:30:00", "consumption_gb": 47.8}
  ],
  "start_date": "2026-11-12",
  "end_date": "2026-11-22"
}
```

**Response content**:
```json
{
  "total_consumption_gb": 12458.32,
  "average_consumption_gb": 46.78,
  "max_consumption_gb": 89.45,
  "min_consumption_gb": 12.34,
  "node_count": 5,
  "time_range": {
    "start": 1731369600000,
    "end": 1732233600000
  }
}
```

---

### 2. detailed-analysis
Get per-node detailed statistics.

**Request**:
```json
{
  "analysis_type": "detailed-analysis",
  "data": [
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 45.2, "node": "Primary"},
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 12.3, "node": "Secondary-1"}
  ],
  "start_date": "2026-11-12",
  "end_date": "2026-11-22"
}
```

**Response content**:
```json
{
  "nodes": [
    {
      "node": "Primary",
      "total_consumption_gb": 5234.56,
      "average_consumption_gb": 48.23,
      "trend": "increasing",
      "consistency_rating": "stable"
    }
  ],
  "total_nodes": 5
}
```

---

### 3. fixed-share
Compare consumption vs sanctioned limit.

**Request**:
```json
{
  "analysis_type": "fixed-share",
  "data": [
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 45.2, "sanctioned_gb": 50.0},
    {"timestamp": "2026-11-12 00:30:00", "consumption_gb": 52.3, "sanctioned_gb": 50.0}
  ],
  "start_date": "2026-11-12",
  "end_date": "2026-11-22"
}
```

**Response content**:
```json
{
  "total_sanctioned_gb": 12000.0,
  "total_consumed_gb": 12458.32,
  "difference_gb": 458.32,
  "utilization_percentage": 103.82,
  "breach_count": 23,
  "status": "over_limit"
}
```

---

### 4. ratio
Analyze primary to secondary consumption ratio.

**Request** (note: uses `primary_data` and `secondary_data`):
```json
{
  "analysis_type": "ratio",
  "primary_data": [
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 45.2}
  ],
  "secondary_data": [
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 12.3}
  ],
  "start_date": "2026-11-12",
  "end_date": "2026-11-22"
}
```

**Response content**:
```json
{
  "primary_consumption_gb": 5234.56,
  "secondary_consumption_gb": 7223.76,
  "ratio": 0.72,
  "primary_percentage": 42.0,
  "secondary_percentage": 58.0
}
```

---

### 5. trend
Analyze consumption trend over time.

**Request**:
```json
{
  "analysis_type": "trend",
  "data": [
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 45.2}
  ],
  "start_date": "2026-11-12",
  "end_date": "2026-11-22"
}
```

**Response content**:
```json
{
  "trend_direction": "increasing",
  "daily_change_gb": 2.34,
  "r_squared": 0.8234,
  "confidence": "high",
  "timeseries": [{"x": 1731369600000, "y": 45.2}]
}
```

---

### 6. peaks
Identify top consumption peaks.

**Request**: Same as trend
```json
{
  "analysis_type": "peaks",
  "data": [...]
}
```

**Response content**:
```json
{
  "peak_count": 10,
  "peaks": [
    {
      "timestamp": 1731456000000,
      "consumption_gb": 89.45,
      "rank": 1
    }
  ]
}
```

---

### 7. consistency
Measure consumption stability.

**Request**: Same as trend
```json
{
  "analysis_type": "consistency",
  "data": [...]
}
```

**Response content**:
```json
{
  "coefficient_of_variation": 15.23,
  "consistency_rating": "stable",
  "stability": "high",
  "mean_consumption_gb": 46.78,
  "std_deviation_gb": 7.12
}
```

---

### 8. ranking
Rank nodes by consumption.

**Request**: Same as detailed-analysis (requires `node` field)
```json
{
  "analysis_type": "ranking",
  "data": [
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 45.2, "node": "Primary"}
  ]
}
```

**Response content**:
```json
{
  "rankings": [
    {
      "rank": 1,
      "node": "Primary",
      "total_consumption_gb": 5234.56,
      "percentage_of_total": 42.0
    }
  ]
}
```

---

### 9. temporal
Analyze hourly consumption patterns.

**Request**: Same as trend
```json
{
  "analysis_type": "temporal",
  "data": [...]
}
```

**Response content**:
```json
{
  "hourly_averages": [
    {"hour": 0, "average_gb": 42.3},
    {"hour": 1, "average_gb": 38.9}
  ],
  "peak_hours": [14, 15, 16],
  "low_hours": [2, 3, 4]
}
```

---

### 10. efficiency
Measure utilization efficiency.

**Request**: Same as fixed-share (requires `sanctioned_gb`)
```json
{
  "analysis_type": "efficiency",
  "data": [
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 45.2, "sanctioned_gb": 50.0}
  ]
}
```

**Response content**:
```json
{
  "utilization_rate": 90.4,
  "efficiency_rating": "good",
  "waste_gb": 480.0,
  "recommendations": ["Optimize allocation in low-usage periods"]
}
```

---

## Quick Reference

| analysis_type | Required Fields in data | Notes |
|---------------|------------------------|-------|
| consumption-summary | timestamp, consumption_gb | - |
| detailed-analysis | timestamp, consumption_gb, node | - |
| fixed-share | timestamp, consumption_gb, sanctioned_gb | - |
| ratio | - | Uses `primary_data` and `secondary_data` instead of `data` |
| trend | timestamp, consumption_gb | - |
| peaks | timestamp, consumption_gb | - |
| consistency | timestamp, consumption_gb | - |
| ranking | timestamp, consumption_gb, node | - |
| temporal | timestamp, consumption_gb | - |
| efficiency | timestamp, consumption_gb, sanctioned_gb | - |

---

## Example: Python Integration

```python
import requests

# Your system queries the database
query = "SELECT timestamp, consumption_gb FROM consumption WHERE timestamp BETWEEN %s AND %s"
cursor.execute(query, ("2026-11-12 00:00:00", "2026-11-22 23:59:59"))
rows = cursor.fetchall()

# Format as JSON
data = [{"timestamp": str(row[0]), "consumption_gb": float(row[1])} for row in rows]

# Send to API - ONE endpoint, different analysis_type
response = requests.post(
    "http://localhost:5001/api/analyze",
    json={
        "analysis_type": "consumption-summary",  # Change this for different analytics
        "data": data,
        "start_date": "2026-11-12",
        "end_date": "2026-11-22"
    },
    headers={"Authorization": "Bearer network-analysis-secret-key-2024"}
)

result = response.json()
if result["status"] == "success":
    print(result["content"])  # Analytics result
else:
    print(result["message"])  # Error message
```

---

## Example: cURL Test

```bash
curl -X POST http://localhost:5001/api/analyze \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer network-analysis-secret-key-2024" \
  -d '{
    "analysis_type": "consumption-summary",
    "data": [
      {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 45.2},
      {"timestamp": "2026-11-12 00:30:00", "consumption_gb": 47.8}
    ],
    "start_date": "2026-11-12",
    "end_date": "2026-11-22"
  }'
```

---

## Error Handling

All errors return:
```json
{
  "content": null,
  "message": "ERROR: description of what went wrong",
  "status": "error"
}
```

Common errors:
- `ERROR: analysis_type is required` - Missing analysis_type field
- `ERROR: data array is required` - Missing data array
- `ERROR: node field is required for detailed analysis` - Missing required field
- `ERROR: Unknown analysis_type "xyz"` - Invalid analysis type

---

## Technical Details
- **Framework**: Flask 2.3+
- **Single Endpoint**: `/api/analyze` routes to 10 different handlers
- **Data Processing**: pandas, numpy
- **Statistical Analysis**: scipy
- **Timestamp Format**: Input as `"YYYY-MM-DD HH:MM:SS"`, output as epoch milliseconds
- **Gap Handling**: Gaps >60 minutes marked at previous_timestamp + 15 minutes
- **Caching**: 5 seconds for identical requests

---

## Notes
- **ONE API endpoint** - change `analysis_type` to get different analytics
- No database connection in this API - data comes in request payload
- Pure function-block architecture - stateless, scalable
- Response format matches reference documentation exactly

## Support
For questions or issues, refer to the analysis-system-api-documentation.docx reference document.
