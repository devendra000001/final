"""
Network Consumption Analytics - Function Blocks
Pure calculation functions - no data loading, just analytics logic
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from scipy import stats


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def build_timeseries_with_gaps(df, timestamp_col='timestamp', value_col='consumption_gb'):
    """
    Build time series with gap markers
    - Gap > 60 min: null marker at previous point + 15 minutes
    - Single data point: null marker 10 minutes after
    """
    if df.empty:
        return []
    
    df = df.sort_values(timestamp_col).copy()
    timeseries = []
    prev_timestamp = None
    
    for _, row in df.iterrows():
        timestamp = row[timestamp_col]
        value = row[value_col]
        epoch_ms = int(timestamp.timestamp() * 1000)
        
        # Add gap marker if gap > 60 minutes
        if prev_timestamp and not pd.isna(value):
            gap_minutes = (timestamp - prev_timestamp).total_seconds() / 60
            if gap_minutes > 60:
                gap_marker_ts = int((prev_timestamp + timedelta(minutes=15)).timestamp() * 1000)
                timeseries.append({"x": gap_marker_ts, "y": None})
        
        timeseries.append({
            "x": epoch_ms,
            "y": float(value) if not pd.isna(value) else None
        })
        
        if not pd.isna(value):
            prev_timestamp = timestamp
    
    # Single data point handling
    valid_points = [t for t in timeseries if t['y'] is not None]
    if len(valid_points) == 1:
        null_marker_ts = valid_points[0]['x'] + (10 * 60 * 1000)
        timeseries.append({"x": null_marker_ts, "y": None})
    
    return timeseries


# ============================================================================
# CONSUMPTION SUMMARY
# ============================================================================

def calculate_summary_statistics(df):
    """
    Calculate summary statistics from consumption data
    
    Input: DataFrame with columns [timestamp, consumption_gb]
    Output: dict with total, mean, max, min
    """
    if df.empty or 'consumption_gb' not in df.columns:
        return {
            'total': 0.0,
            'mean': 0.0,
            'max': 0.0,
            'min': 0.0
        }
    
    return {
        'total': float(df['consumption_gb'].sum()),
        'mean': float(df['consumption_gb'].mean()),
        'max': float(df['consumption_gb'].max()),
        'min': float(df['consumption_gb'].min())
    }


# ============================================================================
# NODE STATISTICS
# ============================================================================

def calculate_node_statistics(node_df):
    """
    Calculate statistics for a single node
    
    Input: DataFrame with [timestamp, consumption_gb]
    Output: dict with statistics and analysis
    """
    if node_df.empty:
        return {
            'total': 0.0,
            'mean': 0.0,
            'max': 0.0,
            'min': 0.0,
            'trend': 'INSUFFICIENT_DATA',
            'consistency': 'UNKNOWN',
            'peak_count': 0
        }
    
    # Basic stats
    total = float(node_df['consumption_gb'].sum())
    mean = float(node_df['consumption_gb'].mean())
    max_val = float(node_df['consumption_gb'].max())
    min_val = float(node_df['consumption_gb'].min())
    
    # Trend
    trend_data = calculate_trend(node_df)
    trend = trend_data['direction']
    
    # Consistency
    consistency_data = calculate_consistency(node_df)
    consistency = consistency_data['rating']
    
    # Peak count (values > mean + 1.5*std)
    std = node_df['consumption_gb'].std()
    threshold = mean + 1.5 * std
    peak_count = int((node_df['consumption_gb'] > threshold).sum())
    
    return {
        'total': total,
        'mean': mean,
        'max': max_val,
        'min': min_val,
        'trend': trend,
        'consistency': consistency,
        'peak_count': peak_count
    }


# ============================================================================
# TREND ANALYSIS
# ============================================================================

def calculate_trend(df, threshold_positive=5.0, threshold_negative=-5.0):
    """
    Linear regression trend analysis
    
    Input: DataFrame with [timestamp, consumption_gb]
    Output: dict with direction, slope, r_squared, confidence
    """
    if len(df) < 2:
        return {
            'direction': 'INSUFFICIENT_DATA',
            'slope': 0.0,
            'r_squared': 0.0,
            'confidence': 'none'
        }
    
    df_sorted = df.sort_values('timestamp').copy()
    
    # Convert timestamps to days since start
    df_sorted['days'] = (df_sorted['timestamp'] - df_sorted['timestamp'].min()).dt.total_seconds() / 86400
    
    # Linear regression
    slope, intercept, r_value, p_value, std_err = stats.linregress(
        df_sorted['days'], 
        df_sorted['consumption_gb']
    )
    
    r_squared = r_value ** 2
    
    # Determine direction
    if slope > threshold_positive:
        direction = 'increasing'
    elif slope < threshold_negative:
        direction = 'decreasing'
    else:
        direction = 'stable'
    
    # Confidence based on R²
    if r_squared > 0.7:
        confidence = 'high'
    elif r_squared > 0.4:
        confidence = 'medium'
    else:
        confidence = 'low'
    
    return {
        'direction': direction,
        'slope': float(slope),
        'r_squared': float(r_squared),
        'confidence': confidence
    }


# ============================================================================
# PEAK ANALYSIS
# ============================================================================

def calculate_peaks(df, top_n=10):
    """
    Identify top N peak consumption events
    
    Input: DataFrame with [timestamp, consumption_gb]
    Output: list of dicts with timestamp, consumption_gb, rank
    """
    if df.empty:
        return []
    
    # Sort by consumption descending
    df_sorted = df.sort_values('consumption_gb', ascending=False).head(top_n)
    
    peaks = []
    for rank, (_, row) in enumerate(df_sorted.iterrows(), start=1):
        peaks.append({
            'timestamp': int(row['timestamp'].timestamp() * 1000),
            'consumption_gb': float(row['consumption_gb']),
            'rank': rank
        })
    
    return peaks


# ============================================================================
# CONSISTENCY ANALYSIS
# ============================================================================

def calculate_consistency(df, stability_threshold=25.0):
    """
    Calculate consumption consistency/stability
    
    Input: DataFrame with [consumption_gb]
    Output: dict with cv, rating, stability, mean, std
    """
    if df.empty or len(df) < 2:
        return {
            'cv': 0.0,
            'rating': 'UNKNOWN',
            'stability': 'UNKNOWN',
            'mean': 0.0,
            'std': 0.0
        }
    
    mean = float(df['consumption_gb'].mean())
    std = float(df['consumption_gb'].std())
    
    # Coefficient of variation (CV)
    cv = (std / mean * 100) if mean > 0 else 0.0
    
    # Rating based on CV
    if cv < 15:
        rating = 'very_stable'
        stability = 'high'
    elif cv < 25:
        rating = 'stable'
        stability = 'moderate'
    elif cv < 40:
        rating = 'moderate'
        stability = 'low'
    else:
        rating = 'unstable'
        stability = 'very_low'
    
    return {
        'cv': float(cv),
        'rating': rating,
        'stability': stability,
        'mean': mean,
        'std': std
    }


# ============================================================================
# RANKING ANALYSIS
# ============================================================================

def calculate_rankings(df):
    """
    Rank nodes by total consumption
    
    Input: DataFrame with [node, consumption_gb]
    Output: list of dicts with rank, node, total_consumption_gb, percentage_of_total
    """
    if df.empty or 'node' not in df.columns:
        return []
    
    # Group by node and sum
    node_totals = df.groupby('node')['consumption_gb'].sum().reset_index()
    node_totals.columns = ['node', 'total_consumption_gb']
    
    # Calculate percentages
    total_all = node_totals['total_consumption_gb'].sum()
    node_totals['percentage_of_total'] = (node_totals['total_consumption_gb'] / total_all * 100) if total_all > 0 else 0
    
    # Sort by total descending
    node_totals = node_totals.sort_values('total_consumption_gb', ascending=False)
    
    # Add ranks
    rankings = []
    for rank, (_, row) in enumerate(node_totals.iterrows(), start=1):
        rankings.append({
            'rank': rank,
            'node': row['node'],
            'total_consumption_gb': float(row['total_consumption_gb']),
            'percentage_of_total': float(row['percentage_of_total'])
        })
    
    return rankings


# ============================================================================
# TEMPORAL PATTERN ANALYSIS
# ============================================================================

def calculate_temporal_patterns(df):
    """
    Calculate hourly consumption patterns
    
    Input: DataFrame with [timestamp, consumption_gb]
    Output: dict with hourly_averages, peak_hours, low_hours
    """
    if df.empty:
        return {
            'hourly_averages': [],
            'peak_hours': [],
            'low_hours': []
        }
    
    df_copy = df.copy()
    df_copy['hour'] = df_copy['timestamp'].dt.hour
    
    # Calculate hourly averages
    hourly_avg = df_copy.groupby('hour')['consumption_gb'].mean()
    
    hourly_averages = []
    for hour in range(24):
        if hour in hourly_avg.index:
            hourly_averages.append({
                'hour': hour,
                'average_gb': float(hourly_avg[hour])
            })
        else:
            hourly_averages.append({
                'hour': hour,
                'average_gb': 0.0
            })
    
    # Identify peak hours (top 3)
    if not hourly_avg.empty:
        top_3_hours = hourly_avg.nlargest(3).index.tolist()
        bottom_3_hours = hourly_avg.nsmallest(3).index.tolist()
    else:
        top_3_hours = []
        bottom_3_hours = []
    
    return {
        'hourly_averages': hourly_averages,
        'peak_hours': [int(h) for h in top_3_hours],
        'low_hours': [int(h) for h in bottom_3_hours]
    }


# ============================================================================
# EFFICIENCY ANALYSIS
# ============================================================================

def calculate_efficiency(df):
    """
    Calculate efficiency metrics based on sanctioned vs consumed
    
    Input: DataFrame with [consumption_gb, sanctioned_gb]
    Output: dict with utilization_rate, rating, waste, recommendations
    """
    if df.empty or 'sanctioned_gb' not in df.columns:
        return {
            'utilization_rate': 0.0,
            'rating': 'unknown',
            'waste': 0.0,
            'recommendations': ['Insufficient data']
        }
    
    total_consumed = df['consumption_gb'].sum()
    total_sanctioned = df['sanctioned_gb'].sum()
    
    # Utilization rate
    utilization_rate = (total_consumed / total_sanctioned * 100) if total_sanctioned > 0 else 0.0
    
    # Waste (unused sanctioned capacity)
    waste = max(0, total_sanctioned - total_consumed)
    
    # Rating
    if utilization_rate > 100:
        rating = 'over_utilized'
        recommendations = [
            'Consumption exceeds sanctioned limit',
            'Consider requesting limit increase',
            'Review peak consumption periods'
        ]
    elif utilization_rate > 90:
        rating = 'excellent'
        recommendations = [
            'High utilization efficiency',
            'Monitor for potential breaches'
        ]
    elif utilization_rate > 75:
        rating = 'good'
        recommendations = [
            'Good utilization efficiency',
            'Some room for optimization'
        ]
    elif utilization_rate > 50:
        rating = 'moderate'
        recommendations = [
            'Moderate utilization',
            'Consider reducing sanctioned limit',
            'Analyze low-usage periods'
        ]
    else:
        rating = 'poor'
        recommendations = [
            'Low utilization efficiency',
            'Significant waste detected',
            'Review allocation strategy'
        ]
    
    return {
        'utilization_rate': float(utilization_rate),
        'rating': rating,
        'waste': float(waste),
        'recommendations': recommendations
    }


# ============================================================================
# RESPONSE TO CONTROL (for detailed analysis if needed)
# ============================================================================

def calculate_response_to_control(node_df, periods_df):
    """
    Calculate how node responds when sanctioned limits are reduced
    
    Input:
      - node_df: DataFrame with [timestamp, consumption_gb]
      - periods_df: DataFrame with [timestamp, sanctioned_gb]
    Output: dict with response metrics
    """
    periods_df = periods_df.sort_values('timestamp').copy()
    
    if len(periods_df) < 2:
        return {
            'response_rate_percent': 0.0,
            'times_responded': 0,
            'total_opportunities': 0,
            'status': 'INSUFFICIENT_DATA'
        }
    
    # Find sanctioned reductions
    periods_df['sanctioned_change'] = periods_df['sanctioned_gb'].diff()
    reductions = periods_df[periods_df['sanctioned_change'] < -0.001]
    
    if len(reductions) == 0:
        return {
            'response_rate_percent': 0.0,
            'times_responded': 0,
            'total_opportunities': 0,
            'status': 'NO_REDUCTIONS'
        }
    
    times_responded = 0
    total_opportunities = 0
    
    for idx, reduction_row in reductions.iterrows():
        # Get previous period
        prev_periods = periods_df[periods_df['timestamp'] < reduction_row['timestamp']]
        if len(prev_periods) == 0:
            continue
        
        prev_time = prev_periods.iloc[-1]['timestamp']
        curr_time = reduction_row['timestamp']
        
        # Get node consumption at both times
        node_prev = node_df[node_df['timestamp'] == prev_time]
        node_curr = node_df[node_df['timestamp'] == curr_time]
        
        if len(node_prev) > 0 and len(node_curr) > 0:
            prev_val = node_prev.iloc[0]['consumption_gb']
            curr_val = node_curr.iloc[0]['consumption_gb']
            
            if not pd.isna(prev_val) and not pd.isna(curr_val):
                total_opportunities += 1
                if curr_val < prev_val:
                    times_responded += 1
    
    response_rate = (times_responded / total_opportunities * 100) if total_opportunities > 0 else 0.0
    
    # Classify
    if response_rate >= 30:
        status = 'GOOD'
    elif response_rate >= 10:
        status = 'FAIR'
    else:
        status = 'POOR'
    
    return {
        'response_rate_percent': float(response_rate),
        'times_responded': int(times_responded),
        'total_opportunities': int(total_opportunities),
        'status': status
    }
