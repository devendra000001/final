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
    
    df = df.sort_values(timestamp_col)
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
# CONSUMPTION SUMMARY FUNCTIONS
# ============================================================================

def calculate_summary_statistics(periods_df):
    """
    Calculate network-wide summary statistics
    
    Input: DataFrame with columns [timestamp, sanctioned_gb, consumed_gb]
    Output: dict with summary metrics
    """
    total_periods = len(periods_df)
    violations = int((periods_df['consumed_gb'] > periods_df['sanctioned_gb']).sum())
    violation_rate = (violations / total_periods * 100) if total_periods > 0 else 0.0
    
    consumption_statistics = [
        {"x": "Average Sanctioned (GB)", "y": float(periods_df['sanctioned_gb'].mean())},
        {"x": "Average Consumed (GB)", "y": float(periods_df['consumed_gb'].mean())},
        {"x": "Maximum Consumed (GB)", "y": float(periods_df['consumed_gb'].max())},
        {"x": "Minimum Consumed (GB)", "y": float(periods_df['consumed_gb'].min())}
    ]
    
    # Overage statistics (only during violations)
    periods_df['overage'] = periods_df['consumed_gb'] - periods_df['sanctioned_gb']
    violation_df = periods_df[periods_df['overage'] > 0]
    
    overage_statistics = [
        {"x": "Average Overage (GB)", "y": float(violation_df['overage'].mean()) if len(violation_df) > 0 else 0.0},
        {"x": "Maximum Overage (GB)", "y": float(violation_df['overage'].max()) if len(violation_df) > 0 else 0.0}
    ]
    
    # Hourly violation patterns
    periods_df['hour'] = periods_df['timestamp'].dt.hour
    hourly_violations = periods_df.groupby('hour').apply(
        lambda x: int((x['consumed_gb'] > x['sanctioned_gb']).sum())
    ).to_dict()
    
    worst_hour = int(max(hourly_violations, key=hourly_violations.get)) if hourly_violations else 0
    
    return {
        "total_periods": total_periods,
        "violations": violations,
        "violation_rate_percent": float(violation_rate),
        "consumption_statistics": consumption_statistics,
        "overage_statistics": overage_statistics,
        "worst_hour": worst_hour,
        "hourly_violations": [
            {"hour": hour, "count": count}
            for hour, count in sorted(hourly_violations.items())
        ]
    }


def calculate_node_summary(secondary_nodes_df, periods_df, threshold_poor=10.0):
    """
    Calculate node summary (total nodes, poor responders)
    
    Input:
      - secondary_nodes_df: DataFrame with [timestamp, node_id, consumption_gb]
      - periods_df: DataFrame with [timestamp, sanctioned_gb, consumed_gb]
      - threshold_poor: Response rate threshold for "poor" classification
    """
    total_nodes = secondary_nodes_df['node_id'].nunique()
    
    # Count poor responders
    poor_responders = 0
    for node_id in secondary_nodes_df['node_id'].unique():
        response_rate = calculate_response_to_control(
            secondary_nodes_df[secondary_nodes_df['node_id'] == node_id],
            periods_df
        )
        if response_rate['response_rate_percent'] < threshold_poor:
            poor_responders += 1
    
    return {
        "total_nodes": total_nodes,
        "nodes_responding_poorly": poor_responders
    }


# ============================================================================
# NODE ANALYSIS FUNCTIONS
# ============================================================================

def calculate_node_statistics(node_df, periods_df):
    """
    Calculate statistics for a single node
    
    Input:
      - node_df: DataFrame with [timestamp, consumption_gb]
      - periods_df: DataFrame with [timestamp, consumed_gb]
    Output: dict with 6 statistics
    """
    if node_df.empty:
        return None
    
    consumption = node_df['consumption_gb']
    
    # Share of primary calculation
    total_consumed = periods_df['consumed_gb'].sum()
    node_total = consumption.sum()
    share_percent = (node_total / total_consumed * 100) if total_consumed > 0 else 0.0
    
    return [
        {"x": "Minimum Consumption (GB)", "y": float(consumption.min())},
        {"x": "Maximum Consumption (GB)", "y": float(consumption.max())},
        {"x": "Average Consumption (GB)", "y": float(consumption.mean())},
        {"x": "Standard Deviation (GB)", "y": float(consumption.std())},
        {"x": "Share of Primary (%)", "y": float(share_percent)},
        {"x": "Total Consumption (GB)", "y": float(node_total)}
    ]


def calculate_response_to_control(node_df, periods_df):
    """
    Calculate how node responds when sanctioned limits are reduced
    
    Input:
      - node_df: DataFrame with [timestamp, consumption_gb]
      - periods_df: DataFrame with [timestamp, sanctioned_gb]
    Output: dict with response metrics
    """
    periods_df = periods_df.sort_values('timestamp')
    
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


def calculate_node_correlations(node_df, all_nodes_df):
    """
    Calculate Pearson correlation with all other nodes
    
    Input:
      - node_df: DataFrame with [timestamp, consumption_gb] for target node
      - all_nodes_df: DataFrame with [timestamp, node_id, consumption_gb] for all nodes
    Output: dict with {node_id: correlation_coefficient}
    """
    correlations = {}
    target_node_id = node_df['node_id'].iloc[0] if 'node_id' in node_df.columns else 'current'
    
    for other_node_id in all_nodes_df['node_id'].unique():
        if other_node_id == target_node_id:
            continue
        
        other_df = all_nodes_df[all_nodes_df['node_id'] == other_node_id]
        
        # Merge on timestamp
        merged = pd.merge(
            node_df[['timestamp', 'consumption_gb']],
            other_df[['timestamp', 'consumption_gb']],
            on='timestamp',
            suffixes=('_node', '_other')
        )
        
        if len(merged) > 1:
            corr = merged['consumption_gb_node'].corr(merged['consumption_gb_other'])
            if not pd.isna(corr):
                correlations[other_node_id] = float(corr)
    
    return correlations


def calculate_violation_contribution(node_df, periods_df):
    """
    Calculate node's average consumption during violation periods
    
    Input:
      - node_df: DataFrame with [timestamp, consumption_gb]
      - periods_df: DataFrame with [timestamp, sanctioned_gb, consumed_gb]
    Output: float (average consumption during violations)
    """
    # Get violation periods
    violation_df = periods_df[periods_df['consumed_gb'] > periods_df['sanctioned_gb']]
    
    if len(violation_df) == 0:
        return 0.0
    
    # Get node consumption during those times
    violation_times = violation_df['timestamp'].tolist()
    node_violations = node_df[node_df['timestamp'].isin(violation_times)]
    
    if len(node_violations) == 0:
        return 0.0
    
    return float(node_violations['consumption_gb'].mean())


# ============================================================================
# FIXED SHARE ANALYSIS
# ============================================================================

def calculate_fixed_share(secondary_nodes_df):
    """
    Classify nodes by consumption share
    HIGH > 15%, MEDIUM 5-15%, LOW < 5%
    
    Input: DataFrame with [node_id, consumption_gb]
    Output: list of dicts with share classification
    """
    # Calculate total consumption per node
    node_totals = secondary_nodes_df.groupby('node_id')['consumption_gb'].sum()
    total_all_nodes = node_totals.sum()
    
    results = []
    for node_id, node_total in node_totals.items():
        share_percent = (node_total / total_all_nodes * 100) if total_all_nodes > 0 else 0.0
        
        if share_percent > 15:
            classification = "HIGH"
        elif share_percent >= 5:
            classification = "MEDIUM"
        else:
            classification = "LOW"
        
        results.append({
            "node": node_id,
            "share_percent": float(share_percent),
            "class": classification
        })
    
    return results


# ============================================================================
# RATIO ANALYSIS
# ============================================================================

def calculate_ratio_metrics(node_df, network_sanctioned_total):
    """
    Calculate consumption ratios and variation metrics
    
    Input:
      - node_df: DataFrame with [consumption_gb]
      - network_sanctioned_total: float (sum of sanctioned limits)
    Output: dict with 3 ratio metrics
    """
    node_total = node_df['consumption_gb'].sum()
    node_max = node_df['consumption_gb'].max()
    node_avg = node_df['consumption_gb'].mean()
    node_std = node_df['consumption_gb'].std()
    
    consumption_per_sanctioned = (node_total / network_sanctioned_total) if network_sanctioned_total > 0 else 0.0
    peak_to_average = (node_max / node_avg) if node_avg > 0 else 0.0
    variation_coefficient = (node_std / node_avg) if node_avg > 0 else 0.0
    
    return {
        "consumption_per_sanctioned_unit": float(consumption_per_sanctioned),
        "peak_to_average": float(peak_to_average),
        "variation_coefficient": float(variation_coefficient)
    }


# ============================================================================
# TREND ANALYSIS
# ============================================================================

def calculate_trend(node_df, threshold_positive=5.0, threshold_negative=-5.0):
    """
    Linear regression trend analysis
    INCREASING if rate > threshold_positive GB/day
    DECREASING if rate < threshold_negative GB/day
    STABLE otherwise
    
    Input: DataFrame with [timestamp, consumption_gb]
    Output: dict with trend classification and growth rate
    """
    if len(node_df) < 2:
        return {
            "trend": "INSUFFICIENT_DATA",
            "rate_gb_per_day": 0.0,
            "growth_rank": 0
        }
    
    df = node_df.sort_values('timestamp').copy()
    df['days'] = (df['timestamp'] - df['timestamp'].min()).dt.total_seconds() / 86400
    
    # Linear regression
    slope, intercept, r_value, p_value, std_err = stats.linregress(df['days'], df['consumption_gb'])
    rate_gb_per_day = float(slope)
    
    # Classify
    if rate_gb_per_day > threshold_positive:
        trend = "INCREASING"
    elif rate_gb_per_day < threshold_negative:
        trend = "DECREASING"
    else:
        trend = "STABLE"
    
    return {
        "trend": trend,
        "rate_gb_per_day": rate_gb_per_day
    }


def rank_nodes_by_growth(all_nodes_df, threshold_positive=5.0, threshold_negative=-5.0):
    """
    Calculate growth ranks for all nodes
    
    Input: DataFrame with [node_id, timestamp, consumption_gb]
    Output: dict mapping node_id to growth_rank
    """
    growth_rates = []
    
    for node_id in all_nodes_df['node_id'].unique():
        node_df = all_nodes_df[all_nodes_df['node_id'] == node_id]
        trend_data = calculate_trend(node_df, threshold_positive, threshold_negative)
        growth_rates.append((node_id, trend_data['rate_gb_per_day']))
    
    # Sort by growth rate descending
    growth_rates_sorted = sorted(growth_rates, key=lambda x: x[1], reverse=True)
    
    # Create rank mapping
    rank_map = {node_id: rank + 1 for rank, (node_id, _) in enumerate(growth_rates_sorted)}
    
    return rank_map


# ============================================================================
# PEAKS ANALYSIS
# ============================================================================

def calculate_peaks(node_df, top_n=5):
    """
    Identify top N peak and off-peak periods
    
    Input: DataFrame with [timestamp, consumption_gb]
    Output: dict with peak_periods, off_peak_periods, ratio
    """
    if len(node_df) < top_n:
        top_n = len(node_df)
    
    # Sort by consumption
    peaks_df = node_df.sort_values('consumption_gb', ascending=False).head(top_n)
    offpeaks_df = node_df.sort_values('consumption_gb', ascending=True).head(top_n)
    
    peak_periods = [
        {"x": int(row['timestamp'].timestamp() * 1000), "y": float(row['consumption_gb'])}
        for _, row in peaks_df.iterrows()
    ]
    
    off_peak_periods = [
        {"x": int(row['timestamp'].timestamp() * 1000), "y": float(row['consumption_gb'])}
        for _, row in offpeaks_df.iterrows()
    ]
    
    # Calculate ratio
    avg_peak = peaks_df['consumption_gb'].mean()
    avg_offpeak = offpeaks_df['consumption_gb'].mean()
    ratio = (avg_peak / avg_offpeak) if avg_offpeak > 0 else 0.0
    
    return {
        "peak_periods": peak_periods,
        "off_peak_periods": off_peak_periods,
        "peak_to_off_peak_ratio": float(ratio)
    }


# ============================================================================
# CONSISTENCY ANALYSIS
# ============================================================================

def calculate_consistency(node_df, stability_threshold=25.0):
    """
    Calculate consumption consistency/stability
    STABLE if std/mean% < threshold
    ERRATIC otherwise
    
    Input: DataFrame with [consumption_gb]
    Output: dict with consistency metrics
    """
    std_gb = float(node_df['consumption_gb'].std())
    mean_gb = float(node_df['consumption_gb'].mean())
    
    std_percent_of_mean = (std_gb / mean_gb * 100) if mean_gb > 0 else 0.0
    pattern = "STABLE" if std_percent_of_mean < stability_threshold else "ERRATIC"
    
    return {
        "std_gb": std_gb,
        "std_percent_of_mean": float(std_percent_of_mean),
        "pattern": pattern
    }


# ============================================================================
# RANKING ANALYSIS
# ============================================================================

def calculate_rankings(all_nodes_df, periods_df):
    """
    Rank nodes by total, average, and violation contribution
    
    Input:
      - all_nodes_df: DataFrame with [node_id, consumption_gb]
      - periods_df: DataFrame with [timestamp, sanctioned_gb, consumed_gb]
    Output: list of dicts with rankings and percentiles
    """
    node_metrics = []
    
    for node_id in all_nodes_df['node_id'].unique():
        node_df = all_nodes_df[all_nodes_df['node_id'] == node_id]
        total = node_df['consumption_gb'].sum()
        average = node_df['consumption_gb'].mean()
        violation_contrib = calculate_violation_contribution(node_df, periods_df)
        
        node_metrics.append({
            'node_id': node_id,
            'total': total,
            'average': average,
            'violation': violation_contrib
        })
    
    # Create rankings
    sorted_by_total = sorted(node_metrics, key=lambda x: x['total'], reverse=True)
    sorted_by_average = sorted(node_metrics, key=lambda x: x['average'], reverse=True)
    sorted_by_violation = sorted(node_metrics, key=lambda x: x['violation'], reverse=True)
    
    rank_total = {m['node_id']: i + 1 for i, m in enumerate(sorted_by_total)}
    rank_average = {m['node_id']: i + 1 for i, m in enumerate(sorted_by_average)}
    rank_violation = {m['node_id']: i + 1 for i, m in enumerate(sorted_by_violation)}
    
    N = len(node_metrics)
    results = []
    
    for metric in node_metrics:
        node_id = metric['node_id']
        r_total = rank_total[node_id]
        percentile = ((N - r_total) / (N - 1) * 100) if N > 1 else 100.0
        
        results.append({
            "node": node_id,
            "rank_total": r_total,
            "rank_average": rank_average[node_id],
            "rank_violation": rank_violation[node_id],
            "percentile": float(percentile)
        })
    
    return results


# ============================================================================
# TEMPORAL ANALYSIS
# ============================================================================

def calculate_temporal_patterns(all_nodes_df):
    """
    Calculate day-of-week and hourly consumption patterns
    
    Input: DataFrame with [timestamp, consumption_gb]
    Output: dict with day_of_week, heatmap, weekday/weekend averages
    """
    df = all_nodes_df.copy()
    df['day_of_week'] = df['timestamp'].dt.day_name()
    df['hour'] = df['timestamp'].dt.hour
    
    # Day of week pattern
    day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    day_averages = df.groupby('day_of_week')['consumption_gb'].mean()
    
    day_of_week = []
    for day in day_order:
        if day in day_averages.index:
            day_of_week.append({
                "day": day[:3].upper(),
                "average_gb": float(day_averages[day])
            })
    
    # Heatmap (day x hour)
    heatmap_data = df.groupby(['day_of_week', 'hour'])['consumption_gb'].mean().reset_index()
    heatmap = []
    for _, row in heatmap_data.iterrows():
        heatmap.append({
            "day": row['day_of_week'][:3].upper(),
            "hour": int(row['hour']),
            "average_gb": float(row['consumption_gb'])
        })
    
    # Weekday vs weekend
    df['is_weekday'] = df['day_of_week'].isin(['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'])
    weekday_avg = float(df[df['is_weekday']]['consumption_gb'].mean())
    weekend_avg = float(df[~df['is_weekday']]['consumption_gb'].mean())
    difference_percent = ((weekend_avg - weekday_avg) / weekday_avg * 100) if weekday_avg > 0 else 0.0
    
    return {
        "day_of_week": day_of_week,
        "heatmap": heatmap,
        "weekday_average_gb": weekday_avg,
        "weekend_average_gb": weekend_avg,
        "difference_percent": float(difference_percent)
    }


# ============================================================================
# EFFICIENCY ANALYSIS
# ============================================================================

def calculate_efficiency(node_df, periods_df, all_nodes_df):
    """
    Calculate efficiency metrics using proportional limit allocation
    
    Input:
      - node_df: DataFrame with [timestamp, consumption_gb]
      - periods_df: DataFrame with [timestamp, sanctioned_gb]
      - all_nodes_df: DataFrame with all nodes to calculate proportions
    Output: dict with efficiency metrics
    """
    # Calculate proportional limit
    all_node_averages = all_nodes_df.groupby('node_id')['consumption_gb'].mean()
    sum_all_averages = all_node_averages.sum()
    
    node_id = node_df['node_id'].iloc[0] if 'node_id' in node_df.columns else 'current'
    node_avg = all_node_averages.get(node_id, node_df['consumption_gb'].mean())
    node_proportion = node_avg / sum_all_averages if sum_all_averages > 0 else 0.0
    
    # Merge with periods to get sanctioned limits
    merged = pd.merge(node_df, periods_df[['timestamp', 'sanctioned_gb']], on='timestamp', how='inner')
    
    if len(merged) == 0:
        return {
            "within_limit_percent": 0.0,
            "violation_frequency": 0,
            "average_overage_gb": 0.0
        }
    
    merged['node_limit'] = merged['sanctioned_gb'] * node_proportion
    
    # Calculate metrics
    within_limit = (merged['consumption_gb'] <= merged['node_limit']).sum()
    within_limit_percent = (within_limit / len(merged) * 100) if len(merged) > 0 else 0.0
    
    violation_count = (merged['consumption_gb'] > merged['node_limit']).sum()
    
    merged['overage'] = merged['consumption_gb'] - merged['node_limit']
    overage_data = merged[merged['overage'] > 0]
    avg_overage = float(overage_data['overage'].mean()) if len(overage_data) > 0 else 0.0
    
    return {
        "within_limit_percent": float(within_limit_percent),
        "violation_frequency": int(violation_count),
        "average_overage_gb": avg_overage
    }
