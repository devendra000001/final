# Network Consumption Analysis System API

## API Endpoint Specification & Integration Notes

---

## Endpoint 1: Consumption Analysis

### `/api/consumption-analysis`

Returns detailed node-level consumption analysis with comprehensive statistics, time series data, response patterns, correlations, and violation contributions.

#### Authentication

The view is wrapped in `@is_request_authenticated`. Send the same credentials you use for other endpoints via the `Authorization` header.

```
Authorization: Bearer <your-token>
```

#### HTTP Method

**POST only**. A GET request returns HTTP 400.

#### Query Parameters

None. Everything is sent as a JSON request body.

---

### Request Payload

Send a JSON body with the following structure:

```json
{
  "analysis_id": 1,
  "nodes": ["Secondary-1", "Secondary-3"],
  "start_date": { "year": 2026, "month": 11, "day": 13 },
  "end_date":   { "year": 2026, "month": 11, "day": 22 }
}
```

| Field | Type | Notes |
|-------|------|-------|
| `analysis_id` | integer | ID of the analysis request (required) |
| `nodes` | array of strings | Optional. Specific nodes to analyze. If omitted, all nodes are returned. |
| `start_date` | object | year, month, day. Start time is set to 00:00:00. |
| `end_date` | object | year, month, day. End time is set to 23:59:59.999999. |

**Note**: Dates are objects, not strings.

---

### Response (HTTP 200)

```json
{
  "content": [
    {
      "node": "Secondary-1",
      "consumption_statistics": [
        { "x": "Minimum Consumption (GB)", "y": 0.0012 },
        { "x": "Maximum Consumption (GB)", "y": 0.0089 },
        { "x": "Average Consumption (GB)", "y": 0.0045 },
        { "x": "Standard Deviation (GB)", "y": 0.0015 },
        { "x": "Share of Primary (%)", "y": 13.45 },
        { "x": "Total Consumption (GB)", "y": 4.567 }
      ],
      "consumption_timeseries": [
        { "x": 1700000000000, "y": 0.0045 },
        { "x": 1700000060000, "y": 0.0047 },
        { "x": 1700000120000, "y": null }
      ],
      "response_to_control": {
        "response_rate_percent": 8.7,
        "times_responded": 2,
        "total_opportunities": 23,
        "status": "POOR"
      },
      "node_correlations": {
        "Secondary-2": 0.57,
        "Secondary-3": 0.45,
        "Secondary-6": 0.07
      },
      "violation_contribution_gb": 0.0052
    }
  ],
  "message": "DATA_FETCH_SUCCESSFUL",
  "status": 200
}
```

#### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| `content` | array | List of node analysis objects. One object per requested node. |
| `node` | string | Node identifier (e.g., "Secondary-1") |
| `consumption_statistics` | array | Statistics in x/y format. Includes min, max, avg, std dev, share%, total. |
| `consumption_timeseries` | array | Time series data. `x` is epoch milliseconds, `y` is consumption in GB or null for gap marker. |
| `response_to_control` | object | How the node responds when sanctioned limits are reduced. |
| `response_rate_percent` | float | Percentage of times node reduced consumption when limits were lowered (0-100). |
| `times_responded` | integer | Count of times node cooperated with control signals. |
| `total_opportunities` | integer | Total times sanctioned limit was reduced in the period. |
| `status` | string | POOR (<10%), FAIR (10-30%), GOOD (>30%), or other status codes. |
| `node_correlations` | object | Correlation coefficients with other nodes. Key=node name, Value=correlation (-1 to 1). |
| `violation_contribution_gb` | float | Average consumption of this node during violation periods. |
| `message` | string | Status message constant. "DATA_FETCH_SUCCESSFUL" on success. |
| `status` | integer | HTTP status code. 200 on success. |

#### Time Series Gap Markers

- **Gap marker (> 60 min)**: A gap of more than 60 minutes between points gets a null marker at the previous point plus 15 minutes.
- **Single data point**: A single data point gets one null marker 10 minutes after it.
- **Purpose**: Indicates data gaps for visualization systems.

#### Response Status Values

**response_to_control.status**:
- `POOR`: Response rate < 10% (node ignores control signals)
- `FAIR`: Response rate 10-30% (partial cooperation)
- `GOOD`: Response rate > 30% (responds well to control)
- `INSUFFICIENT_DATA`: Less than 2 periods in range
- `NO_REDUCTIONS`: No sanctioned limit reductions occurred
- `NODE_DATA_MISSING`: Node data not available

**Correlation Interpretation**:
- `> 0.8`: High correlation (nodes move together)
- `0.3 - 0.8`: Medium correlation
- `< 0.3`: Low correlation (independent behavior)
- Negative values indicate inverse relationship

---

### Error Responses

| Case | Status | Body |
|------|--------|------|
| Method is not POST | 400 | `content: {}, message: INVALID_REQUEST` |
| Missing Authorization | 401 | `content: {}, message: AUTHENTICATION_REQUIRED` |
| Missing analysis_id | 400 | `content: {}, message: ANALYSIS_ID_REQUIRED` |
| Missing/invalid dates | 400 | `content: {}, message: INVALID_DATE_RANGE` |
| Invalid date format | 400 | `content: {}, message: INVALID_DATE_FORMAT` |
| Data load failed | 500 | `content: {}, message: DATA_LOAD_FAILED` |
| No data in range | 404 | `content: {}, message: NO_DATA_IN_RANGE` |
| Analysis failed | 500 | `content: {}, message: ANALYSIS_FAILED` |

---

## Endpoint 2: Consumption Summary

### `/api/consumption-summary`

Returns high-level summary statistics including violations, averages, hourly patterns, and node summary.

#### Authentication

Same as above. Requires `Authorization` header.

#### HTTP Method

**POST only**. A GET request returns HTTP 400.

#### Query Parameters

None.

---

### Request Payload

```json
{
  "start_date": { "year": 2026, "month": 11, "day": 13 },
  "end_date":   { "year": 2026, "month": 11, "day": 22 }
}
```

| Field | Type | Notes |
|-------|------|-------|
| `start_date` | object | year, month, day. Start time 00:00:00. |
| `end_date` | object | year, month, day. End time 23:59:59.999999. |

---

### Response (HTTP 200)

```json
{
  "content": {
    "total_periods": 960,
    "violations": 312,
    "violation_rate_percent": 32.5,
    "consumption_statistics": [
      { "x": "Average Sanctioned (GB)", "y": 0.0298 },
      { "x": "Average Consumed (GB)", "y": 0.0334 },
      { "x": "Maximum Consumed (GB)", "y": 0.0556 },
      { "x": "Minimum Consumed (GB)", "y": 0.0123 }
    ],
    "overage_statistics": [
      { "x": "Average Overage (GB)", "y": 0.0036 },
      { "x": "Maximum Overage (GB)", "y": 0.0089 }
    ],
    "worst_hour": 4,
    "hourly_violations": [
      { "hour": 0, "count": 15 },
      { "hour": 1, "count": 12 },
      { "hour": 2, "count": 10 }
    ],
    "node_summary": {
      "total_nodes": 11,
      "nodes_responding_poorly": 8
    }
  },
  "message": "DATA_FETCH_SUCCESSFUL",
  "status": 200
}
```

#### Response Fields

| Field | Description |
|-------|-------------|
| `total_periods` | Total 15-minute periods analyzed in the date range |
| `violations` | Number of periods where consumed > sanctioned |
| `violation_rate_percent` | Percentage of periods in violation (0-100) |
| `consumption_statistics` | Array of x/y pairs showing avg, max, min values |
| `overage_statistics` | Average and maximum overage during violation periods |
| `worst_hour` | Hour (0-23) with the highest number of violations |
| `hourly_violations` | Array of objects showing violation count per hour |
| `node_summary` | Summary counts: total nodes and poorly responding nodes |

---

### Error Responses

Same error format as Endpoint 1.

---

## Things to Know Before Integrating

### Caching
- Responses are cached for 5 seconds (`@cache_page(5)`).
- Identical requests within 5 seconds return cached response.
- Improves performance for dashboards making repeated queries.

### Record Limits
- Time series limited to 20,000 records per request.
- Matches existing system behavior.
- For larger datasets, split into multiple requests.

### Data Sources
The API reads from:
- `sanctioned v consumed (1).xlsx` - 15-minute period data with sanctioned limits
- `Consumption-primary (1).csv` - PRIMARY node per-minute consumption
- `Consumption-Secondary-{1-11}.csv` - Secondary node per-minute consumption

Ensure these files exist in the configured data folder.

### Timestamps
- All epoch timestamps are in **milliseconds** (not seconds).
- Timestamps are built from naive datetimes as if UTC.
- No IST offset applied (matches existing system behavior).
- Frontend should handle timezone conversion if needed.

### Node Naming
- Nodes named: `Secondary-1`, `Secondary-2`, ..., `Secondary-11`
- Case-sensitive
- Use exact names in `nodes` filter array

### Response Consistency
- All successful responses: `status: 200`, `message: DATA_FETCH_SUCCESSFUL`
- All error responses: `content: {}`, appropriate error message
- Structure matches existing system format exactly

---

## Integration Examples

### Python (requests)

```python
import requests

url = "http://localhost:5000/api/consumption-analysis"

headers = {
    "Authorization": "Bearer your-token",
    "Content-Type": "application/json"
}

payload = {
    "analysis_id": 1,
    "nodes": ["Secondary-1", "Secondary-3"],
    "start_date": {"year": 2026, "month": 11, "day": 13},
    "end_date": {"year": 2026, "month": 11, "day": 22}
}

response = requests.post(url, headers=headers, json=payload)

if response.status_code == 200:
    data = response.json()
    for node in data['content']:
        print(f"{node['node']}: {node['response_to_control']['status']}")
else:
    print(f"Error: {response.json()['message']}")
```

### JavaScript (fetch)

```javascript
const url = 'http://localhost:5000/api/consumption-analysis';

const payload = {
  analysis_id: 1,
  nodes: ['Secondary-1', 'Secondary-3'],
  start_date: { year: 2026, month: 11, day: 13 },
  end_date: { year: 2026, month: 11, day: 22 }
};

fetch(url, {
  method: 'POST',
  headers: {
    'Authorization': 'Bearer your-token',
    'Content-Type': 'application/json'
  },
  body: JSON.stringify(payload)
})
.then(res => res.json())
.then(data => {
  if (data.status === 200) {
    data.content.forEach(node => {
      console.log(`${node.node}: ${node.response_to_control.status}`);
    });
  }
});
```

### cURL

```bash
curl -X POST http://localhost:5000/api/consumption-analysis \
  -H "Authorization: Bearer your-token" \
  -H "Content-Type: "application/json" \
  -d '{
    "analysis_id": 1,
    "start_date": {"year": 2026, "month": 11, "day": 13},
    "end_date": {"year": 2026, "month": 11, "day": 22}
  }'
```

---

## Common Use Cases

### 1. Weekly Operations Report
```json
POST /api/consumption-summary
{
  "start_date": {"year": 2026, "month": 11, "day": 17},
  "end_date": {"year": 2026, "month": 11, "day": 23}
}
```

### 2. Troubleshoot Specific Nodes
```json
POST /api/consumption-analysis
{
  "analysis_id": 1,
  "nodes": ["Secondary-3", "Secondary-4"],
  "start_date": {"year": 2026, "month": 11, "day": 20},
  "end_date": {"year": 2026, "month": 11, "day": 20}
}
```

### 3. Dashboard Overview
```json
POST /api/consumption-summary
{
  "start_date": {"year": 2026, "month": 11, "day": 13},
  "end_date": {"year": 2026, "month": 11, "day": 22}
}
```

---

## Deployment Notes

### Running the API

```bash
cd network_consumption_api_integration
python consumption_api.py
```

Server starts at: `http://localhost:5000`

### Production Deployment

Use a WSGI server for production:

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 consumption_api:app
```

### Environment Configuration

Edit `config.py` to set:
- Data folder path
- API host and port
- Secret key
- Cache duration
- Max records limit
- Authentication method

### Dependencies

```bash
pip install -r requirements.txt
```

Required:
- Flask >= 2.3.0
- pandas >= 1.5.0
- numpy >= 1.23.0
- openpyxl >= 3.0.0
- requests >= 2.28.0

---

## Testing

Run the test suite:

```bash
python test_api.py
```

This validates:
- Both endpoints
- Response format
- Error handling
- Authentication
- Data structure

---

## Support & Troubleshooting

### API Returns 500 Error
- Check data files exist in correct location
- Verify file formats match expected structure
- Review server logs for detailed error trace

### Empty Content Array
- Verify date range has data
- Check node names match exactly (case-sensitive)
- Ensure sanctioned data covers the date range

### Slow Response Times
- Results cached for 5 seconds
- Large date ranges take longer
- Split into smaller requests if needed
- Check if 20,000 record limit is being hit

### Authentication Failures
- Ensure `Authorization` header present
- Format: `Bearer <token>`
- Contact admin for valid credentials

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2024-12-25 | Initial release with 2 endpoints |

---

## Contact

For API access, integration support, or bug reports, contact your system administrator.
