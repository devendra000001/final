# API Example Outputs - All 10 Analysis Types

This document shows example requests and responses for each analysis type.

---

## 1. Consumption Summary

**When to use:** Get overall network consumption statistics

**Request:**
```json
POST /api/analyze

{
  "analysis_type": "consumption-summary",
  "data": [
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 45.2},
    {"timestamp": "2026-11-12 00:30:00", "consumption_gb": 47.8},
    {"timestamp": "2026-11-12 00:45:00", "consumption_gb": 43.5},
    {"timestamp": "2026-11-12 01:00:00", "consumption_gb": 48.1},
    {"timestamp": "2026-11-12 01:15:00", "consumption_gb": 52.3}
  ],
  "start_date": "2026-11-12",
  "end_date": "2026-11-22"
}
```

**Response:**
```json
{
  "content": {
    "total_consumption_gb": 236.9,
    "average_consumption_gb": 47.38,
    "max_consumption_gb": 52.3,
    "min_consumption_gb": 43.5,
    "node_count": 1,
    "time_range": {
      "start": 1794442500000,
      "end": 1794446100000
    }
  },
  "message": "Consumption summary calculated successfully",
  "status": "success"
}
```

**What it calculates:**
- Total consumption across all data points
- Average consumption per period
- Maximum and minimum consumption values
- Number of unique nodes (if node field present)
- Time range in epoch milliseconds

---

## 2. Detailed Analysis

**When to use:** Get per-node breakdown with trends and consistency

**Request:**
```json
POST /api/analyze

{
  "analysis_type": "detailed-analysis",
  "data": [
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 45.2, "node": "Primary"},
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 12.3, "node": "Secondary-1"},
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 8.7, "node": "Secondary-2"},
    {"timestamp": "2026-11-12 00:30:00", "consumption_gb": 47.8, "node": "Primary"},
    {"timestamp": "2026-11-12 00:30:00", "consumption_gb": 11.9, "node": "Secondary-1"},
    {"timestamp": "2026-11-12 00:30:00", "consumption_gb": 9.1, "node": "Secondary-2"}
  ],
  "start_date": "2026-11-12",
  "end_date": "2026-11-22"
}
```

**Response:**
```json
{
  "content": {
    "nodes": [
      {
        "node": "Primary",
        "total_consumption_gb": 93.0,
        "average_consumption_gb": 46.5,
        "max_consumption_gb": 47.8,
        "min_consumption_gb": 45.2,
        "trend": "increasing",
        "consistency_rating": "very_stable",
        "peak_count": 0
      },
      {
        "node": "Secondary-1",
        "total_consumption_gb": 24.2,
        "average_consumption_gb": 12.1,
        "max_consumption_gb": 12.3,
        "min_consumption_gb": 11.9,
        "trend": "decreasing",
        "consistency_rating": "very_stable",
        "peak_count": 0
      },
      {
        "node": "Secondary-2",
        "total_consumption_gb": 17.8,
        "average_consumption_gb": 8.9,
        "max_consumption_gb": 9.1,
        "min_consumption_gb": 8.7,
        "trend": "increasing",
        "consistency_rating": "very_stable",
        "peak_count": 0
      }
    ],
    "total_nodes": 3
  },
  "message": "Detailed analysis completed successfully",
  "status": "success"
}
```

**What it calculates:**
- Per-node statistics (total, average, max, min)
- Trend direction (increasing/decreasing/stable) using linear regression
- Consistency rating (very_stable/stable/moderate/unstable)
- Peak count (values > mean + 1.5*std)
- Nodes sorted by total consumption

---

## 3. Fixed Share Analysis

**When to use:** Compare actual consumption vs sanctioned limits

**Request:**
```json
POST /api/analyze

{
  "analysis_type": "fixed-share",
  "data": [
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 45.2, "sanctioned_gb": 50.0},
    {"timestamp": "2026-11-12 00:30:00", "consumption_gb": 52.3, "sanctioned_gb": 50.0},
    {"timestamp": "2026-11-12 00:45:00", "consumption_gb": 48.1, "sanctioned_gb": 50.0}
  ],
  "start_date": "2026-11-12",
  "end_date": "2026-11-22"
}
```

**Response:**
```json
{
  "content": {
    "total_sanctioned_gb": 150.0,
    "total_consumed_gb": 145.6,
    "difference_gb": -4.4,
    "utilization_percentage": 97.07,
    "breach_count": 1,
    "status": "within_limit"
  },
  "message": "Fixed share analysis completed successfully",
  "status": "success"
}
```

**What it calculates:**
- Total sanctioned limit
- Total actual consumption
- Difference (negative = under limit, positive = over limit)
- Utilization percentage
- Number of breach periods (consumption > sanctioned)
- Status: "over_limit" or "within_limit"

---

## 4. Ratio Analysis

**When to use:** Compare primary vs secondary consumption

**Request:**
```json
POST /api/analyze

{
  "analysis_type": "ratio",
  "primary_data": [
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 45.2},
    {"timestamp": "2026-11-12 00:30:00", "consumption_gb": 47.8},
    {"timestamp": "2026-11-12 00:45:00", "consumption_gb": 43.5}
  ],
  "secondary_data": [
    {"timestamp": "2026-11-12 00:45:00", "consumption_gb": 48.1},
    {"timestamp": "2026-11-12 01:00:00", "consumption_gb": 52.3},
    {"timestamp": "2026-11-12 01:15:00", "consumption_gb": 43.5}
  ],
  "start_date": "2026-11-12",
  "end_date": "2026-11-22"
}
```

**Response:**
```json
{
  "content": {
    "primary_consumption_gb": 136.5,
    "secondary_consumption_gb": 143.9,
    "ratio": 0.95,
    "primary_percentage": 48.68,
    "secondary_percentage": 51.32
  },
  "message": "Ratio analysis completed successfully",
  "status": "success"
}
```

**What it calculates:**
- Total primary consumption
- Total secondary consumption
- Ratio (primary / secondary)
- Percentage breakdown of primary vs secondary

---

## 5. Trend Analysis

**When to use:** Understand consumption trend over time

**Request:**
```json
POST /api/analyze

{
  "analysis_type": "trend",
  "data": [
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 45.2},
    {"timestamp": "2026-11-12 00:30:00", "consumption_gb": 47.8},
    {"timestamp": "2026-11-12 00:45:00", "consumption_gb": 43.5},
    {"timestamp": "2026-11-12 01:00:00", "consumption_gb": 48.1},
    {"timestamp": "2026-11-12 01:15:00", "consumption_gb": 52.3}
  ],
  "start_date": "2026-11-12",
  "end_date": "2026-11-22"
}
```

**Response:**
```json
{
  "content": {
    "trend_direction": "increasing",
    "daily_change_gb": 139.2,
    "r_squared": 0.4703,
    "confidence": "medium",
    "timeseries": [
      {"x": 1794442500000, "y": 45.2},
      {"x": 1794443400000, "y": 47.8},
      {"x": 1794444300000, "y": 43.5},
      {"x": 1794445200000, "y": 48.1},
      {"x": 1794446100000, "y": 52.3}
    ]
  },
  "message": "Trend analysis completed successfully",
  "status": "success"
}
```

**What it calculates:**
- Trend direction: "increasing", "decreasing", or "stable"
- Daily change rate (GB per day) using linear regression
- R-squared value (goodness of fit)
- Confidence level: "high" (R²>0.7), "medium" (R²>0.4), "low"
- Timeseries with gap markers (null at prev+15min if gap>60min)

**Thresholds:**
- Increasing: slope > 5.0 GB/day
- Decreasing: slope < -5.0 GB/day
- Stable: between -5.0 and 5.0 GB/day

---

## 6. Peak Analysis

**When to use:** Identify top consumption spikes

**Request:**
```json
POST /api/analyze

{
  "analysis_type": "peaks",
  "data": [
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 45.2},
    {"timestamp": "2026-11-12 00:30:00", "consumption_gb": 47.8},
    {"timestamp": "2026-11-12 00:45:00", "consumption_gb": 43.5},
    {"timestamp": "2026-11-12 01:00:00", "consumption_gb": 48.1},
    {"timestamp": "2026-11-12 01:15:00", "consumption_gb": 52.3}
  ],
  "start_date": "2026-11-12",
  "end_date": "2026-11-22"
}
```

**Response:**
```json
{
  "content": {
    "peak_count": 5,
    "peaks": [
      {
        "timestamp": 1794446100000,
        "consumption_gb": 52.3,
        "rank": 1
      },
      {
        "timestamp": 1794445200000,
        "consumption_gb": 48.1,
        "rank": 2
      },
      {
        "timestamp": 1794443400000,
        "consumption_gb": 47.8,
        "rank": 3
      },
      {
        "timestamp": 1794442500000,
        "consumption_gb": 45.2,
        "rank": 4
      },
      {
        "timestamp": 1794444300000,
        "consumption_gb": 43.5,
        "rank": 5
      }
    ]
  },
  "message": "Peak analysis completed successfully",
  "status": "success"
}
```

**What it calculates:**
- Top 10 highest consumption periods
- Timestamp in epoch milliseconds
- Consumption value
- Rank (1 = highest)

---

## 7. Consistency Analysis

**When to use:** Measure how stable/predictable consumption is

**Request:**
```json
POST /api/analyze

{
  "analysis_type": "consistency",
  "data": [
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 45.2},
    {"timestamp": "2026-11-12 00:30:00", "consumption_gb": 47.8},
    {"timestamp": "2026-11-12 00:45:00", "consumption_gb": 43.5},
    {"timestamp": "2026-11-12 01:00:00", "consumption_gb": 48.1},
    {"timestamp": "2026-11-12 01:15:00", "consumption_gb": 52.3}
  ],
  "start_date": "2026-11-12",
  "end_date": "2026-11-22"
}
```

**Response:**
```json
{
  "content": {
    "coefficient_of_variation": 7.06,
    "consistency_rating": "very_stable",
    "stability": "high",
    "mean_consumption_gb": 47.38,
    "std_deviation_gb": 3.34
  },
  "message": "Consistency analysis completed successfully",
  "status": "success"
}
```

**What it calculates:**
- Coefficient of Variation (CV = std/mean * 100)
- Consistency rating based on CV:
  - CV < 15%: "very_stable"
  - CV < 25%: "stable"
  - CV < 40%: "moderate"
  - CV >= 40%: "unstable"
- Stability level: "high", "moderate", "low", "very_low"
- Mean and standard deviation

---

## 8. Ranking Analysis

**When to use:** Rank nodes by total consumption

**Request:**
```json
POST /api/analyze

{
  "analysis_type": "ranking",
  "data": [
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 45.2, "node": "Primary"},
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 12.3, "node": "Secondary-1"},
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 8.7, "node": "Secondary-2"},
    {"timestamp": "2026-11-12 00:30:00", "consumption_gb": 47.8, "node": "Primary"},
    {"timestamp": "2026-11-12 00:30:00", "consumption_gb": 11.9, "node": "Secondary-1"},
    {"timestamp": "2026-11-12 00:30:00", "consumption_gb": 9.1, "node": "Secondary-2"}
  ],
  "start_date": "2026-11-12",
  "end_date": "2026-11-22"
}
```

**Response:**
```json
{
  "content": {
    "rankings": [
      {
        "rank": 1,
        "node": "Primary",
        "total_consumption_gb": 93.0,
        "percentage_of_total": 68.89
      },
      {
        "rank": 2,
        "node": "Secondary-1",
        "total_consumption_gb": 24.2,
        "percentage_of_total": 17.93
      },
      {
        "rank": 3,
        "node": "Secondary-2",
        "total_consumption_gb": 17.8,
        "percentage_of_total": 13.19
      }
    ]
  },
  "message": "Ranking analysis completed successfully",
  "status": "success"
}
```

**What it calculates:**
- Rank (1 = highest consumer)
- Total consumption per node
- Percentage of total network consumption
- Sorted from highest to lowest

---

## 9. Temporal Pattern Analysis

**When to use:** Understand hourly consumption patterns

**Request:**
```json
POST /api/analyze

{
  "analysis_type": "temporal",
  "data": [
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 45.2},
    {"timestamp": "2026-11-12 00:30:00", "consumption_gb": 47.8},
    {"timestamp": "2026-11-12 00:45:00", "consumption_gb": 43.5},
    {"timestamp": "2026-11-12 01:00:00", "consumption_gb": 48.1},
    {"timestamp": "2026-11-12 01:15:00", "consumption_gb": 52.3}
  ],
  "start_date": "2026-11-12",
  "end_date": "2026-11-22"
}
```

**Response:**
```json
{
  "content": {
    "hourly_averages": [
      {"hour": 0, "average_gb": 45.5},
      {"hour": 1, "average_gb": 50.2},
      {"hour": 2, "average_gb": 0.0},
      {"hour": 3, "average_gb": 0.0},
      ...
      {"hour": 23, "average_gb": 0.0}
    ],
    "peak_hours": [1, 0],
    "low_hours": [2, 3, 4]
  },
  "message": "Temporal pattern analysis completed successfully",
  "status": "success"
}
```

**What it calculates:**
- Average consumption for each hour (0-23)
- Top 3 peak hours (highest average consumption)
- Bottom 3 low hours (lowest average consumption)

---

## 10. Efficiency Analysis

**When to use:** Measure how efficiently sanctioned capacity is used

**Request:**
```json
POST /api/analyze

{
  "analysis_type": "efficiency",
  "data": [
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 45.2, "sanctioned_gb": 50.0},
    {"timestamp": "2026-11-12 00:30:00", "consumption_gb": 52.3, "sanctioned_gb": 50.0},
    {"timestamp": "2026-11-12 00:45:00", "consumption_gb": 48.1, "sanctioned_gb": 50.0}
  ],
  "start_date": "2026-11-12",
  "end_date": "2026-11-22"
}
```

**Response:**
```json
{
  "content": {
    "utilization_rate": 97.07,
    "efficiency_rating": "excellent",
    "waste_gb": 4.4,
    "recommendations": [
      "High utilization efficiency",
      "Monitor for potential breaches"
    ]
  },
  "message": "Efficiency analysis completed successfully",
  "status": "success"
}
```

**What it calculates:**
- Utilization rate (consumed/sanctioned * 100)
- Efficiency rating:
  - > 100%: "over_utilized"
  - 90-100%: "excellent"
  - 75-90%: "good"
  - 50-75%: "moderate"
  - < 50%: "poor"
- Waste (unused capacity in GB)
- Recommendations based on utilization level

---

## Error Response Example

If something goes wrong:

**Request:**
```json
{
  "analysis_type": "detailed-analysis",
  "data": [
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 45.2}
  ]
}
```

**Response:**
```json
{
  "content": null,
  "message": "ERROR: node field is required for detailed analysis",
  "status": "error"
}
```

---

## Common Error Messages

1. `ERROR: No JSON payload provided` - Missing request body
2. `ERROR: analysis_type is required` - Missing analysis_type field
3. `ERROR: data array is required` - Missing data field
4. `ERROR: node field is required for detailed analysis` - Missing required field
5. `ERROR: sanctioned_gb field is required` - Missing sanctioned_gb for fixed-share/efficiency
6. `ERROR: primary_data and secondary_data are required` - Ratio analysis needs both
7. `ERROR: Unknown analysis_type "xyz"` - Invalid analysis type
8. `ERROR: Authentication required` - Missing Authorization header

---

## Quick Reference Table

| Analysis Type | Required Fields | Returns |
|--------------|----------------|---------|
| consumption-summary | timestamp, consumption_gb | Total, avg, max, min, node count, time range |
| detailed-analysis | timestamp, consumption_gb, node | Per-node stats with trend & consistency |
| fixed-share | timestamp, consumption_gb, sanctioned_gb | Sanctioned vs consumed comparison |
| ratio | primary_data, secondary_data | Primary to secondary ratio & percentages |
| trend | timestamp, consumption_gb | Trend direction, slope, R², timeseries |
| peaks | timestamp, consumption_gb | Top 10 peak consumption events |
| consistency | timestamp, consumption_gb | CV, stability rating, mean, std |
| ranking | timestamp, consumption_gb, node | Nodes ranked by consumption |
| temporal | timestamp, consumption_gb | Hourly averages, peak/low hours |
| efficiency | timestamp, consumption_gb, sanctioned_gb | Utilization rate, rating, waste |

---

## Notes

- All timestamps in requests: `"YYYY-MM-DD HH:MM:SS"` format
- All timestamps in responses: epoch milliseconds
- All consumption values: float in GB
- All responses follow: `{content, message, status}` structure
- Authorization header required: `Authorization: Bearer network-analysis-secret-key-2024`
