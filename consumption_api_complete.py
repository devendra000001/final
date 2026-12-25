"""
Network Consumption Analysis API - COMPLETE VERSION
All endpoints including 8 proposed analysis endpoints
Implements the full API documentation specification
"""

from flask import Flask, request, jsonify
from functools import wraps
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
from scipy import stats
import time
import traceback

app = Flask(__name__)
app.config['SECRET_KEY'] = 'network-consumption-analysis-2024'

# Configuration
from config import DATA_FOLDER, CACHE_DURATION, MAX_RECORDS

# Cache
response_cache = {}

# Thresholds (TBD - using reasonable defaults)
TREND_THRESHOLD_POSITIVE = 5.0  # GB per day
TREND_THRESHOLD_NEGATIVE = -5.0  # GB per day
STABILITY_THRESHOLD = 25.0  # Percent - std/mean threshold for STABLE vs ERRATIC


def cache_page(timeout=5):
    """Cache responses for specified timeout"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            cache_key = request.url + str(request.get_json())
            cached = response_cache.get(cache_key)
            
            if cached and (time.time() - cached['time']) < timeout:
                return cached['response']
            
            response = f(*args, **kwargs)
            response_cache[cache_key] = {
                'response': response,
                'time': time.time()
            }
            return response
        return decorated_function
    return decorator


def is_request_authenticated(f):
    """Authentication decorator"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get('Authorization')
        if not auth_header:
            return jsonify({
                'content': {},
                'message': 'AUTHENTICATION_REQUIRED',
                'status': 401
            }), 401
        return f(*args, **kwargs)
    return decorated_function


def load_consumption_data():
    """Load all consumption data files"""
    try:
        # Load period data with sanctioned limits
        periods_df = pd.read_excel(DATA_FOLDER / "sanctioned v consumed (1).xlsx")
        periods_df['timestamp'] = pd.to_datetime(
            periods_df['Date'].astype(str) + ' ' + periods_df['Time'].astype(str),
            format='%d/%m/%Y %I:%M %p',
            errors='coerce'
        )
        periods_df = periods_df.rename(columns={
            'Sanctioned ': 'sanctioned_gb',
            'consumed': 'consumed_gb'
        })
        
        # Load PRIMARY consumption
        primary_df = pd.read_csv(DATA_FOLDER / "Consumption-primary (1).csv")
        primary_df['timestamp'] = pd.to_datetime(
            primary_df['Device Timestamp'],
            format='%d-%m-%Y %H:%M',
            errors='coerce'
        )
        primary_df['consumption_gb'] = primary_df['Value'] / 67216
        
        # Load SECONDARY nodes
        secondary_data = {}
        for i in range(1, 12):
            possible_names = [
                f"Consumption-Secondary-{i}.csv",
                f"consumption- Secondary-{i}.csv",
                f"consumption - Secondary-{i} (1).csv",
            ]
            
            for file_name in possible_names:
                file_path = DATA_FOLDER / file_name
                if file_path.exists():
                    df = pd.read_csv(file_path)
                    df['timestamp'] = pd.to_datetime(
                        df['Device Timestamp'],
                        errors='coerce'
                    )
                    df['consumption_gb'] = df['Value'] / 67216
                    secondary_data[f'Secondary-{i}'] = df
                    print(f"Loaded Secondary-{i} from {file_name}: {len(df)} rows")
                    break
        
        print(f"Total nodes loaded: {len(secondary_data)}")
        print(f"Periods: {len(periods_df)} rows")
        print(f"Primary: {len(primary_df)} rows")
        return periods_df, primary_df, secondary_data
        
    except Exception as e:
        print(f"Error loading data: {e}")
        traceback.print_exc()
        return None, None, None


def parse_date_range(data):
    """Parse and validate date range from request"""
    start_date_obj = data.get('start_date')
    end_date_obj = data.get('end_date')
    
    if not start_date_obj or not end_date_obj:
        return None, None, 'INVALID_DATE_RANGE'
    
    try:
        start_date = datetime(
            year=start_date_obj['year'],
            month=start_date_obj['month'],
            day=start_date_obj['day'],
            hour=0, minute=0, second=0
        )
        end_date = datetime(
            year=end_date_obj['year'],
            month=end_date_obj['month'],
            day=end_date_obj['day'],
            hour=23, minute=59, second=59, microsecond=999999
        )
        return start_date, end_date, None
    except (KeyError, ValueError):
        return None, None, 'INVALID_DATE_FORMAT'


def calculate_node_statistics(node_df, periods_df, start_date, end_date):
    """Calculate comprehensive statistics for a node"""
    mask = (node_df['timestamp'] >= start_date) & (node_df['timestamp'] <= end_date)
    df = node_df[mask].copy()
    
    if len(df) == 0:
        return None
    
    if len(df) > MAX_RECORDS:
        df = df.head(MAX_RECORDS)
    
    consumption_values = df['consumption_gb']
    
    min_consumption = float(consumption_values.min())
    max_consumption = float(consumption_values.max())
    avg_consumption = float(consumption_values.mean())
    std_consumption = float(consumption_values.std())
    
    # Share of primary
    period_mask = (periods_df['timestamp'] >= start_date) & (periods_df['timestamp'] <= end_date)
    total_consumed = periods_df[period_mask]['consumed_gb'].sum()
    node_total = consumption_values.sum()
    share_percent = float((node_total / total_consumed) * 100) if total_consumed > 0 else 0.0
    
    return {
        'min': min_consumption,
        'max': max_consumption,
        'avg': avg_consumption,
        'std': std_consumption,
        'share': share_percent,
        'total': node_total
    }


def build_timeseries(node_df, start_date, end_date):
    """Build time series with gap markers"""
    mask = (node_df['timestamp'] >= start_date) & (node_df['timestamp'] <= end_date)
    df = node_df[mask].copy().sort_values('timestamp')
    
    if len(df) == 0:
        return []
    
    if len(df) > MAX_RECORDS:
        df = df.head(MAX_RECORDS)
    
    timeseries = []
    prev_timestamp = None
    
    for idx, row in df.iterrows():
        timestamp = row['timestamp']
        epoch_ms = int(timestamp.timestamp() * 1000)
        value = row['consumption_gb']
        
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


def calculate_response_rate(node, periods_df, secondary_data, start_date, end_date):
    """Calculate how node responds to sanctioned limit reductions"""
    mask = (periods_df['timestamp'] >= start_date) & (periods_df['timestamp'] <= end_date)
    df = periods_df[mask].copy().sort_values('timestamp')
    
    if len(df) < 2:
        return {
            'response_rate_percent': 0.0,
            'times_responded': 0,
            'total_opportunities': 0,
            'status': 'INSUFFICIENT_DATA'
        }
    
    df['sanctioned_change'] = df['sanctioned_gb'].diff()
    reductions = df[df['sanctioned_change'] < -0.001]
    
    if len(reductions) == 0:
        return {
            'response_rate_percent': 0.0,
            'times_responded': 0,
            'total_opportunities': 0,
            'status': 'NO_REDUCTIONS'
        }
    
    times_responded = 0
    total_opportunities = 0
    
    if node not in secondary_data:
        return {
            'response_rate_percent': 0.0,
            'times_responded': 0,
            'total_opportunities': len(reductions),
            'status': 'NODE_DATA_MISSING'
        }
    
    node_df = secondary_data[node]
    
    for idx in reductions.index:
        idx_pos = df.index.get_loc(idx)
        if idx_pos > 0:
            curr_time = df.loc[idx, 'timestamp']
            prev_idx = df.index[idx_pos - 1]
            prev_time = df.loc[prev_idx, 'timestamp']
            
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
    
    if response_rate < 10:
        status = 'POOR'
    elif response_rate < 30:
        status = 'FAIR'
    else:
        status = 'GOOD'
    
    return {
        'response_rate_percent': float(response_rate),
        'times_responded': int(times_responded),
        'total_opportunities': int(total_opportunities),
        'status': status
    }


def calculate_correlations(node, secondary_data, start_date, end_date):
    """Calculate correlations with other nodes"""
    if node not in secondary_data:
        return {}
    
    node_df = secondary_data[node]
    mask = (node_df['timestamp'] >= start_date) & (node_df['timestamp'] <= end_date)
    node_data = node_df[mask].copy()
    
    if len(node_data) == 0:
        return {}
    
    correlations = {}
    
    for other_node, other_df in secondary_data.items():
        if other_node == node:
            continue
        
        mask = (other_df['timestamp'] >= start_date) & (other_df['timestamp'] <= end_date)
        other_data = other_df[mask].copy()
        
        if len(other_data) == 0:
            continue
        
        merged = pd.merge(
            node_data[['timestamp', 'consumption_gb']],
            other_data[['timestamp', 'consumption_gb']],
            on='timestamp',
            suffixes=('_node', '_other')
        )
        
        if len(merged) > 1:
            corr = merged['consumption_gb_node'].corr(merged['consumption_gb_other'])
            if not pd.isna(corr):
                correlations[other_node] = float(corr)
    
    return correlations


def calculate_violation_contribution(node, periods_df, secondary_data, start_date, end_date):
    """Calculate node's average consumption during violation periods"""
    mask = (periods_df['timestamp'] >= start_date) & (periods_df['timestamp'] <= end_date)
    df = periods_df[mask].copy()
    violation_df = df[df['consumed_gb'] > df['sanctioned_gb']]
    
    if len(violation_df) == 0 or node not in secondary_data:
        return 0.0
    
    node_df = secondary_data[node]
    violation_times = violation_df['timestamp'].tolist()
    node_violations = node_df[node_df['timestamp'].isin(violation_times)]
    
    if len(node_violations) == 0:
        return 0.0
    
    avg_during_violations = node_violations['consumption_gb'].mean()
    return float(avg_during_violations) if not pd.isna(avg_during_violations) else 0.0


# ============================================================================
# EXISTING ENDPOINTS
# ============================================================================

@app.route('/api/consumption-summary', methods=['POST'])
@is_request_authenticated
@cache_page(CACHE_DURATION)
def consumption_summary():
    """Network-wide summary statistics"""
    
    if request.method != 'POST':
        return jsonify({
            'content': {},
            'message': 'INVALID_REQUEST',
            'status': 400
        }), 400
    
    try:
        data = request.get_json()
        start_date, end_date, error = parse_date_range(data)
        
        if error:
            return jsonify({
                'content': {},
                'message': error,
                'status': 400
            }), 400
        
        periods_df, _, secondary_data = load_consumption_data()
        
        if periods_df is None:
            return jsonify({
                'content': {},
                'message': 'DATA_LOAD_FAILED',
                'status': 500
            }), 500
        
        mask = (periods_df['timestamp'] >= start_date) & (periods_df['timestamp'] <= end_date)
        df = periods_df[mask].copy()
        
        if len(df) == 0:
            return jsonify({
                'content': {},
                'message': 'NO_DATA_IN_RANGE',
                'status': 404
            }), 404
        
        total_periods = len(df)
        violations = int((df['consumed_gb'] > df['sanctioned_gb']).sum())
        violation_rate = float((violations / total_periods) * 100) if total_periods > 0 else 0.0
        
        avg_sanctioned = float(df['sanctioned_gb'].mean())
        avg_consumed = float(df['consumed_gb'].mean())
        max_consumed = float(df['consumed_gb'].max())
        min_consumed = float(df['consumed_gb'].min())
        
        df['overage'] = df['consumed_gb'] - df['sanctioned_gb']
        violation_df = df[df['overage'] > 0]
        
        avg_overage = float(violation_df['overage'].mean()) if len(violation_df) > 0 else 0.0
        max_overage = float(violation_df['overage'].max()) if len(violation_df) > 0 else 0.0
        
        df['hour'] = df['timestamp'].dt.hour
        hourly_violations = df.groupby('hour').apply(
            lambda x: int((x['consumed_gb'] > x['sanctioned_gb']).sum())
        ).to_dict()
        worst_hour = int(max(hourly_violations, key=hourly_violations.get)) if hourly_violations else 0
        
        num_nodes = len(secondary_data)
        poor_responders = 0
        for node in secondary_data.keys():
            response_data = calculate_response_rate(node, periods_df, secondary_data, start_date, end_date)
            if response_data['response_rate_percent'] < 10:
                poor_responders += 1
        
        content = {
            "total_periods": total_periods,
            "violations": violations,
            "violation_rate_percent": violation_rate,
            "consumption_statistics": [
                {"x": "Average Sanctioned (GB)", "y": avg_sanctioned},
                {"x": "Average Consumed (GB)", "y": avg_consumed},
                {"x": "Maximum Consumed (GB)", "y": max_consumed},
                {"x": "Minimum Consumed (GB)", "y": min_consumed}
            ],
            "overage_statistics": [
                {"x": "Average Overage (GB)", "y": avg_overage},
                {"x": "Maximum Overage (GB)", "y": max_overage}
            ],
            "worst_hour": worst_hour,
            "hourly_violations": [
                {"hour": hour, "count": count}
                for hour, count in sorted(hourly_violations.items())
            ],
            "node_summary": {
                "total_nodes": num_nodes,
                "nodes_responding_poorly": poor_responders
            }
        }
        
        return jsonify({
            'content': content,
            'message': 'DATA_FETCH_SUCCESSFUL',
            'status': 200
        }), 200
        
    except Exception as e:
        print(f"Error: {e}")
        traceback.print_exc()
        return jsonify({
            'content': {},
            'message': 'ANALYSIS_FAILED',
            'status': 500
        }), 500


@app.route('/api/consumption-analysis', methods=['POST'])
@is_request_authenticated
@cache_page(CACHE_DURATION)
def consumption_analysis():
    """Detailed per-node analysis"""
    
    if request.method != 'POST':
        return jsonify({
            'content': {},
            'message': 'INVALID_REQUEST',
            'status': 400
        }), 400
    
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                'content': {},
                'message': 'INVALID_REQUEST',
                'status': 400
            }), 400
    except:
        return jsonify({
            'content': {},
            'message': 'INVALID_REQUEST',
            'status': 400
        }), 400
    
    analysis_id = data.get('analysis_id')
    if not analysis_id:
        return jsonify({
            'content': {},
            'message': 'ANALYSIS_ID_REQUIRED',
            'status': 400
        }), 400
    
    start_date, end_date, error = parse_date_range(data)
    if error:
        return jsonify({
            'content': {},
            'message': error,
            'status': 400
        }), 400
    
    requested_nodes = data.get('nodes', None)
    
    periods_df, primary_df, secondary_data = load_consumption_data()
    
    if periods_df is None or secondary_data is None:
        return jsonify({
            'content': {},
            'message': 'DATA_LOAD_FAILED',
            'status': 500
        }), 500
    
    content = []
    available_nodes = list(secondary_data.keys())
    if requested_nodes:
        available_nodes = [n for n in available_nodes if n in requested_nodes]
    
    for node in available_nodes:
        try:
            node_df = secondary_data[node]
            
            stats = calculate_node_statistics(node_df, periods_df, start_date, end_date)
            if stats is None:
                continue
            
            timeseries = build_timeseries(node_df, start_date, end_date)
            response_data = calculate_response_rate(node, periods_df, secondary_data, start_date, end_date)
            correlations = calculate_correlations(node, secondary_data, start_date, end_date)
            violation_contrib = calculate_violation_contribution(node, periods_df, secondary_data, start_date, end_date)
            
            node_response = {
                "node": node,
                "consumption_statistics": [
                    {"x": "Minimum Consumption (GB)", "y": stats['min']},
                    {"x": "Maximum Consumption (GB)", "y": stats['max']},
                    {"x": "Average Consumption (GB)", "y": stats['avg']},
                    {"x": "Standard Deviation (GB)", "y": stats['std']},
                    {"x": "Share of Primary (%)", "y": stats['share']},
                    {"x": "Total Consumption (GB)", "y": stats['total']}
                ],
                "consumption_timeseries": timeseries,
                "response_to_control": response_data,
                "node_correlations": correlations,
                "violation_contribution_gb": violation_contrib
            }
            
            content.append(node_response)
            
        except Exception as e:
            print(f"Error processing node {node}: {e}")
            traceback.print_exc()
            continue
    
    if len(content) == 0:
        return jsonify({
            'content': {},
            'message': 'NO_DATA_IN_RANGE',
            'status': 404
        }), 404
    
    return jsonify({
        'content': content,
        'message': 'DATA_FETCH_SUCCESSFUL',
        'status': 200
    }), 200


# ============================================================================
# PROPOSED ANALYSIS ENDPOINTS - NOW IMPLEMENTED
# ============================================================================

@app.route('/api/analysis/fixed-share', methods=['POST'])
@is_request_authenticated
@cache_page(CACHE_DURATION)
def fixed_share_analysis():
    """Fixed share classification endpoint"""
    
    if request.method != 'POST':
        return jsonify({
            'content': {},
            'message': 'INVALID_REQUEST',
            'status': 400
        }), 400
    
    try:
        data = request.get_json()
        
        analysis_id = data.get('analysis_id')
        if not analysis_id:
            return jsonify({
                'content': {},
                'message': 'ANALYSIS_ID_REQUIRED',
                'status': 400
            }), 400
        
        start_date, end_date, error = parse_date_range(data)
        if error:
            return jsonify({
                'content': {},
                'message': error,
                'status': 400
            }), 400
        
        periods_df, _, secondary_data = load_consumption_data()
        
        if secondary_data is None:
            return jsonify({
                'content': {},
                'message': 'DATA_LOAD_FAILED',
                'status': 500
            }), 500
        
        # Calculate total consumption for all secondary nodes
        node_totals = {}
        for node, node_df in secondary_data.items():
            mask = (node_df['timestamp'] >= start_date) & (node_df['timestamp'] <= end_date)
            df = node_df[mask]
            if len(df) > 0:
                node_totals[node] = df['consumption_gb'].sum()
        
        total_all_nodes = sum(node_totals.values())
        
        if total_all_nodes == 0:
            return jsonify({
                'content': {},
                'message': 'NO_DATA_IN_RANGE',
                'status': 404
            }), 404
        
        # Calculate share and classify
        content = []
        for node, node_total in node_totals.items():
            share_percent = (node_total / total_all_nodes) * 100
            
            if share_percent > 15:
                classification = "HIGH"
            elif share_percent >= 5:
                classification = "MEDIUM"
            else:
                classification = "LOW"
            
            content.append({
                "node": node,
                "share_percent": float(share_percent),
                "class": classification
            })
        
        return jsonify({
            'content': content,
            'message': 'DATA_FETCH_SUCCESSFUL',
            'status': 200
        }), 200
        
    except Exception as e:
        print(f"Error: {e}")
        traceback.print_exc()
        return jsonify({
            'content': {},
            'message': 'ANALYSIS_FAILED',
            'status': 500
        }), 500


@app.route('/api/analysis/ratio', methods=['POST'])
@is_request_authenticated
@cache_page(CACHE_DURATION)
def ratio_analysis():
    """Ratio analysis endpoint"""
    
    if request.method != 'POST':
        return jsonify({
            'content': {},
            'message': 'INVALID_REQUEST',
            'status': 400
        }), 400
    
    try:
        data = request.get_json()
        
        analysis_id = data.get('analysis_id')
        if not analysis_id:
            return jsonify({
                'content': {},
                'message': 'ANALYSIS_ID_REQUIRED',
                'status': 400
            }), 400
        
        start_date, end_date, error = parse_date_range(data)
        if error:
            return jsonify({
                'content': {},
                'message': error,
                'status': 400
            }), 400
        
        requested_nodes = data.get('nodes', None)
        
        periods_df, _, secondary_data = load_consumption_data()
        
        if periods_df is None or secondary_data is None:
            return jsonify({
                'content': {},
                'message': 'DATA_LOAD_FAILED',
                'status': 500
            }), 500
        
        # Calculate network sanctioned total
        period_mask = (periods_df['timestamp'] >= start_date) & (periods_df['timestamp'] <= end_date)
        network_sanctioned_total = periods_df[period_mask]['sanctioned_gb'].sum()
        
        content = []
        available_nodes = list(secondary_data.keys())
        if requested_nodes:
            available_nodes = [n for n in available_nodes if n in requested_nodes]
        
        for node in available_nodes:
            node_df = secondary_data[node]
            mask = (node_df['timestamp'] >= start_date) & (node_df['timestamp'] <= end_date)
            df = node_df[mask]
            
            if len(df) == 0:
                continue
            
            node_total = df['consumption_gb'].sum()
            node_max = df['consumption_gb'].max()
            node_avg = df['consumption_gb'].mean()
            node_std = df['consumption_gb'].std()
            
            # Consumption per sanctioned unit
            consumption_per_sanctioned = (node_total / network_sanctioned_total) if network_sanctioned_total > 0 else 0.0
            
            # Peak to average
            peak_to_average = (node_max / node_avg) if node_avg > 0 else 0.0
            
            # Variation coefficient
            variation_coefficient = (node_std / node_avg) if node_avg > 0 else 0.0
            
            content.append({
                "node": node,
                "consumption_per_sanctioned_unit": float(consumption_per_sanctioned),
                "peak_to_average": float(peak_to_average),
                "variation_coefficient": float(variation_coefficient)
            })
        
        if len(content) == 0:
            return jsonify({
                'content': {},
                'message': 'NO_DATA_IN_RANGE',
                'status': 404
            }), 404
        
        return jsonify({
            'content': content,
            'message': 'DATA_FETCH_SUCCESSFUL',
            'status': 200
        }), 200
        
    except Exception as e:
        print(f"Error: {e}")
        traceback.print_exc()
        return jsonify({
            'content': {},
            'message': 'ANALYSIS_FAILED',
            'status': 500
        }), 500


@app.route('/api/analysis/trend', methods=['POST'])
@is_request_authenticated
@cache_page(CACHE_DURATION)
def trend_analysis():
    """Trend analysis endpoint"""
    
    if request.method != 'POST':
        return jsonify({
            'content': {},
            'message': 'INVALID_REQUEST',
            'status': 400
        }), 400
    
    try:
        data = request.get_json()
        
        analysis_id = data.get('analysis_id')
        if not analysis_id:
            return jsonify({
                'content': {},
                'message': 'ANALYSIS_ID_REQUIRED',
                'status': 400
            }), 400
        
        start_date, end_date, error = parse_date_range(data)
        if error:
            return jsonify({
                'content': {},
                'message': error,
                'status': 400
            }), 400
        
        requested_nodes = data.get('nodes', None)
        
        _, _, secondary_data = load_consumption_data()
        
        if secondary_data is None:
            return jsonify({
                'content': {},
                'message': 'DATA_LOAD_FAILED',
                'status': 500
            }), 500
        
        content = []
        growth_rates = []
        
        available_nodes = list(secondary_data.keys())
        if requested_nodes:
            available_nodes = [n for n in available_nodes if n in requested_nodes]
        
        for node in available_nodes:
            node_df = secondary_data[node]
            mask = (node_df['timestamp'] >= start_date) & (node_df['timestamp'] <= end_date)
            df = node_df[mask].copy()
            
            if len(df) < 2:
                continue
            
            # Convert timestamp to days since start
            df = df.sort_values('timestamp')
            df['days'] = (df['timestamp'] - df['timestamp'].min()).dt.total_seconds() / 86400
            
            # Linear regression
            slope, intercept, r_value, p_value, std_err = stats.linregress(df['days'], df['consumption_gb'])
            
            # Rate in GB per day
            rate_gb_per_day = float(slope)
            
            # Trend classification
            if rate_gb_per_day > TREND_THRESHOLD_POSITIVE:
                trend = "INCREASING"
            elif rate_gb_per_day < TREND_THRESHOLD_NEGATIVE:
                trend = "DECREASING"
            else:
                trend = "STABLE"
            
            growth_rates.append((node, rate_gb_per_day))
        
        # Calculate growth ranks
        growth_rates_sorted = sorted(growth_rates, key=lambda x: x[1], reverse=True)
        growth_rank_map = {node: rank + 1 for rank, (node, _) in enumerate(growth_rates_sorted)}
        
        for node, rate in growth_rates:
            if rate > TREND_THRESHOLD_POSITIVE:
                trend = "INCREASING"
            elif rate < TREND_THRESHOLD_NEGATIVE:
                trend = "DECREASING"
            else:
                trend = "STABLE"
            
            content.append({
                "node": node,
                "trend": trend,
                "rate_gb_per_day": float(rate),
                "growth_rank": growth_rank_map[node]
            })
        
        if len(content) == 0:
            return jsonify({
                'content': {},
                'message': 'NO_DATA_IN_RANGE',
                'status': 404
            }), 404
        
        return jsonify({
            'content': content,
            'message': 'DATA_FETCH_SUCCESSFUL',
            'status': 200
        }), 200
        
    except Exception as e:
        print(f"Error: {e}")
        traceback.print_exc()
        return jsonify({
            'content': {},
            'message': 'ANALYSIS_FAILED',
            'status': 500
        }), 500


@app.route('/api/analysis/peaks', methods=['POST'])
@is_request_authenticated
@cache_page(CACHE_DURATION)
def peaks_analysis():
    """Peak analysis endpoint"""
    
    if request.method != 'POST':
        return jsonify({
            'content': {},
            'message': 'INVALID_REQUEST',
            'status': 400
        }), 400
    
    try:
        data = request.get_json()
        
        analysis_id = data.get('analysis_id')
        if not analysis_id:
            return jsonify({
                'content': {},
                'message': 'ANALYSIS_ID_REQUIRED',
                'status': 400
            }), 400
        
        start_date, end_date, error = parse_date_range(data)
        if error:
            return jsonify({
                'content': {},
                'message': error,
                'status': 400
            }), 400
        
        requested_nodes = data.get('nodes', None)
        
        _, _, secondary_data = load_consumption_data()
        
        if secondary_data is None:
            return jsonify({
                'content': {},
                'message': 'DATA_LOAD_FAILED',
                'status': 500
            }), 500
        
        content = []
        available_nodes = list(secondary_data.keys())
        if requested_nodes:
            available_nodes = [n for n in available_nodes if n in requested_nodes]
        
        for node in available_nodes:
            node_df = secondary_data[node]
            mask = (node_df['timestamp'] >= start_date) & (node_df['timestamp'] <= end_date)
            df = node_df[mask].copy()
            
            if len(df) < 5:
                continue
            
            # Sort by consumption
            df_sorted_desc = df.sort_values('consumption_gb', ascending=False).head(5)
            df_sorted_asc = df.sort_values('consumption_gb', ascending=True).head(5)
            
            peak_periods = [
                {"x": int(row['timestamp'].timestamp() * 1000), "y": float(row['consumption_gb'])}
                for _, row in df_sorted_desc.iterrows()
            ]
            
            off_peak_periods = [
                {"x": int(row['timestamp'].timestamp() * 1000), "y": float(row['consumption_gb'])}
                for _, row in df_sorted_asc.iterrows()
            ]
            
            # Calculate ratio
            avg_peak = df_sorted_desc['consumption_gb'].mean()
            avg_offpeak = df_sorted_asc['consumption_gb'].mean()
            
            peak_to_offpeak_ratio = (avg_peak / avg_offpeak) if avg_offpeak > 0 else 0.0
            
            content.append({
                "node": node,
                "peak_periods": peak_periods,
                "off_peak_periods": off_peak_periods,
                "peak_to_off_peak_ratio": float(peak_to_offpeak_ratio)
            })
        
        if len(content) == 0:
            return jsonify({
                'content': {},
                'message': 'NO_DATA_IN_RANGE',
                'status': 404
            }), 404
        
        return jsonify({
            'content': content,
            'message': 'DATA_FETCH_SUCCESSFUL',
            'status': 200
        }), 200
        
    except Exception as e:
        print(f"Error: {e}")
        traceback.print_exc()
        return jsonify({
            'content': {},
            'message': 'ANALYSIS_FAILED',
            'status': 500
        }), 500


@app.route('/api/analysis/consistency', methods=['POST'])
@is_request_authenticated
@cache_page(CACHE_DURATION)
def consistency_analysis():
    """Consistency analysis endpoint"""
    
    if request.method != 'POST':
        return jsonify({
            'content': {},
            'message': 'INVALID_REQUEST',
            'status': 400
        }), 400
    
    try:
        data = request.get_json()
        
        analysis_id = data.get('analysis_id')
        if not analysis_id:
            return jsonify({
                'content': {},
                'message': 'ANALYSIS_ID_REQUIRED',
                'status': 400
            }), 400
        
        start_date, end_date, error = parse_date_range(data)
        if error:
            return jsonify({
                'content': {},
                'message': error,
                'status': 400
            }), 400
        
        requested_nodes = data.get('nodes', None)
        
        _, _, secondary_data = load_consumption_data()
        
        if secondary_data is None:
            return jsonify({
                'content': {},
                'message': 'DATA_LOAD_FAILED',
                'status': 500
            }), 500
        
        content = []
        available_nodes = list(secondary_data.keys())
        if requested_nodes:
            available_nodes = [n for n in available_nodes if n in requested_nodes]
        
        for node in available_nodes:
            node_df = secondary_data[node]
            mask = (node_df['timestamp'] >= start_date) & (node_df['timestamp'] <= end_date)
            df = node_df[mask]
            
            if len(df) == 0:
                continue
            
            std_gb = float(df['consumption_gb'].std())
            mean_gb = float(df['consumption_gb'].mean())
            
            std_percent_of_mean = (std_gb / mean_gb * 100) if mean_gb > 0 else 0.0
            
            pattern = "STABLE" if std_percent_of_mean < STABILITY_THRESHOLD else "ERRATIC"
            
            content.append({
                "node": node,
                "std_gb": std_gb,
                "std_percent_of_mean": float(std_percent_of_mean),
                "pattern": pattern
            })
        
        if len(content) == 0:
            return jsonify({
                'content': {},
                'message': 'NO_DATA_IN_RANGE',
                'status': 404
            }), 404
        
        return jsonify({
            'content': content,
            'message': 'DATA_FETCH_SUCCESSFUL',
            'status': 200
        }), 200
        
    except Exception as e:
        print(f"Error: {e}")
        traceback.print_exc()
        return jsonify({
            'content': {},
            'message': 'ANALYSIS_FAILED',
            'status': 500
        }), 500


@app.route('/api/analysis/ranking', methods=['POST'])
@is_request_authenticated
@cache_page(CACHE_DURATION)
def ranking_analysis():
    """Ranking analysis endpoint"""
    
    if request.method != 'POST':
        return jsonify({
            'content': {},
            'message': 'INVALID_REQUEST',
            'status': 400
        }), 400
    
    try:
        data = request.get_json()
        
        analysis_id = data.get('analysis_id')
        if not analysis_id:
            return jsonify({
                'content': {},
                'message': 'ANALYSIS_ID_REQUIRED',
                'status': 400
            }), 400
        
        start_date, end_date, error = parse_date_range(data)
        if error:
            return jsonify({
                'content': {},
                'message': error,
                'status': 400
            }), 400
        
        periods_df, _, secondary_data = load_consumption_data()
        
        if secondary_data is None:
            return jsonify({
                'content': {},
                'message': 'DATA_LOAD_FAILED',
                'status': 500
            }), 500
        
        # Calculate metrics for all nodes
        node_metrics = []
        
        for node, node_df in secondary_data.items():
            mask = (node_df['timestamp'] >= start_date) & (node_df['timestamp'] <= end_date)
            df = node_df[mask]
            
            if len(df) == 0:
                continue
            
            total = df['consumption_gb'].sum()
            average = df['consumption_gb'].mean()
            violation_contrib = calculate_violation_contribution(node, periods_df, secondary_data, start_date, end_date)
            
            node_metrics.append({
                'node': node,
                'total': total,
                'average': average,
                'violation': violation_contrib
            })
        
        if len(node_metrics) == 0:
            return jsonify({
                'content': {},
                'message': 'NO_DATA_IN_RANGE',
                'status': 404
            }), 404
        
        # Create rankings
        sorted_by_total = sorted(node_metrics, key=lambda x: x['total'], reverse=True)
        sorted_by_average = sorted(node_metrics, key=lambda x: x['average'], reverse=True)
        sorted_by_violation = sorted(node_metrics, key=lambda x: x['violation'], reverse=True)
        
        rank_total_map = {item['node']: rank + 1 for rank, item in enumerate(sorted_by_total)}
        rank_average_map = {item['node']: rank + 1 for rank, item in enumerate(sorted_by_average)}
        rank_violation_map = {item['node']: rank + 1 for rank, item in enumerate(sorted_by_violation)}
        
        N = len(node_metrics)
        
        content = []
        for item in node_metrics:
            node = item['node']
            rank_total = rank_total_map[node]
            
            # Percentile calculation
            percentile = ((N - rank_total) / (N - 1) * 100) if N > 1 else 100.0
            
            content.append({
                "node": node,
                "rank_total": rank_total,
                "rank_average": rank_average_map[node],
                "rank_violation": rank_violation_map[node],
                "percentile": float(percentile)
            })
        
        return jsonify({
            'content': content,
            'message': 'DATA_FETCH_SUCCESSFUL',
            'status': 200
        }), 200
        
    except Exception as e:
        print(f"Error: {e}")
        traceback.print_exc()
        return jsonify({
            'content': {},
            'message': 'ANALYSIS_FAILED',
            'status': 500
        }), 500


@app.route('/api/analysis/temporal', methods=['POST'])
@is_request_authenticated
@cache_page(CACHE_DURATION)
def temporal_analysis():
    """Temporal analysis endpoint"""
    
    if request.method != 'POST':
        return jsonify({
            'content': {},
            'message': 'INVALID_REQUEST',
            'status': 400
        }), 400
    
    try:
        data = request.get_json()
        
        analysis_id = data.get('analysis_id')
        if not analysis_id:
            return jsonify({
                'content': {},
                'message': 'ANALYSIS_ID_REQUIRED',
                'status': 400
            }), 400
        
        start_date, end_date, error = parse_date_range(data)
        if error:
            return jsonify({
                'content': {},
                'message': error,
                'status': 400
            }), 400
        
        requested_nodes = data.get('nodes', None)
        
        _, _, secondary_data = load_consumption_data()
        
        if secondary_data is None:
            return jsonify({
                'content': {},
                'message': 'DATA_LOAD_FAILED',
                'status': 500
            }), 500
        
        # Aggregate all requested nodes or all nodes
        available_nodes = list(secondary_data.keys())
        if requested_nodes:
            available_nodes = [n for n in available_nodes if n in requested_nodes]
        
        # Combine data from all nodes
        all_data = []
        for node in available_nodes:
            node_df = secondary_data[node]
            mask = (node_df['timestamp'] >= start_date) & (node_df['timestamp'] <= end_date)
            df = node_df[mask].copy()
            all_data.append(df)
        
        if len(all_data) == 0:
            return jsonify({
                'content': {},
                'message': 'NO_DATA_IN_RANGE',
                'status': 404
            }), 404
        
        combined_df = pd.concat(all_data, ignore_index=True)
        
        # Add day of week and hour
        combined_df['day_of_week'] = combined_df['timestamp'].dt.day_name()
        combined_df['hour'] = combined_df['timestamp'].dt.hour
        
        # Day of week pattern
        day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        day_averages = combined_df.groupby('day_of_week')['consumption_gb'].mean()
        
        day_of_week = []
        for day in day_order:
            if day in day_averages.index:
                day_of_week.append({
                    "day": day[:3].upper(),
                    "average_gb": float(day_averages[day])
                })
        
        # Heatmap
        heatmap_data = combined_df.groupby(['day_of_week', 'hour'])['consumption_gb'].mean().reset_index()
        heatmap = []
        for _, row in heatmap_data.iterrows():
            day = row['day_of_week'][:3].upper()
            heatmap.append({
                "day": day,
                "hour": int(row['hour']),
                "average_gb": float(row['consumption_gb'])
            })
        
        # Weekday vs weekend
        combined_df['is_weekday'] = combined_df['day_of_week'].isin(
            ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
        )
        
        weekday_avg = float(combined_df[combined_df['is_weekday']]['consumption_gb'].mean())
        weekend_avg = float(combined_df[~combined_df['is_weekday']]['consumption_gb'].mean())
        
        difference_percent = ((weekend_avg - weekday_avg) / weekday_avg * 100) if weekday_avg > 0 else 0.0
        
        content = {
            "day_of_week": day_of_week,
            "heatmap": heatmap,
            "weekday_average_gb": weekday_avg,
            "weekend_average_gb": weekend_avg,
            "difference_percent": float(difference_percent)
        }
        
        return jsonify({
            'content': content,
            'message': 'DATA_FETCH_SUCCESSFUL',
            'status': 200
        }), 200
        
    except Exception as e:
        print(f"Error: {e}")
        traceback.print_exc()
        return jsonify({
            'content': {},
            'message': 'ANALYSIS_FAILED',
            'status': 500
        }), 500


@app.route('/api/analysis/efficiency', methods=['POST'])
@is_request_authenticated
@cache_page(CACHE_DURATION)
def efficiency_analysis():
    """Efficiency analysis endpoint (requires per-node limits)"""
    
    if request.method != 'POST':
        return jsonify({
            'content': {},
            'message': 'INVALID_REQUEST',
            'status': 400
        }), 400
    
    try:
        data = request.get_json()
        
        analysis_id = data.get('analysis_id')
        if not analysis_id:
            return jsonify({
                'content': {},
                'message': 'ANALYSIS_ID_REQUIRED',
                'status': 400
            }), 400
        
        start_date, end_date, error = parse_date_range(data)
        if error:
            return jsonify({
                'content': {},
                'message': error,
                'status': 400
            }), 400
        
        requested_nodes = data.get('nodes', None)
        
        periods_df, _, secondary_data = load_consumption_data()
        
        if periods_df is None or secondary_data is None:
            return jsonify({
                'content': {},
                'message': 'DATA_LOAD_FAILED',
                'status': 500
            }), 500
        
        # Calculate proportional per-node limits
        # First get average consumption for each node across entire dataset
        node_averages = {}
        for node, node_df in secondary_data.items():
            avg = node_df['consumption_gb'].mean()
            node_averages[node] = avg
        
        sum_all_averages = sum(node_averages.values())
        
        # Get network sanctioned limit for the period
        period_mask = (periods_df['timestamp'] >= start_date) & (periods_df['timestamp'] <= end_date)
        period_data = periods_df[period_mask]
        
        content = []
        available_nodes = list(secondary_data.keys())
        if requested_nodes:
            available_nodes = [n for n in available_nodes if n in requested_nodes]
        
        for node in available_nodes:
            node_df = secondary_data[node]
            mask = (node_df['timestamp'] >= start_date) & (node_df['timestamp'] <= end_date)
            df = node_df[mask].copy()
            
            if len(df) == 0:
                continue
            
            # Merge with period data to get sanctioned limits at each timestamp
            merged = pd.merge(df, period_data[['timestamp', 'sanctioned_gb']], on='timestamp', how='inner')
            
            if len(merged) == 0:
                continue
            
            # Calculate proportional node limit
            node_proportion = node_averages[node] / sum_all_averages
            merged['node_limit'] = merged['sanctioned_gb'] * node_proportion
            
            # Calculate metrics
            within_limit_count = (merged['consumption_gb'] <= merged['node_limit']).sum()
            total_periods = len(merged)
            within_limit_percent = (within_limit_count / total_periods * 100) if total_periods > 0 else 0.0
            
            violation_count = (merged['consumption_gb'] > merged['node_limit']).sum()
            
            # Average overage
            merged['overage'] = merged['consumption_gb'] - merged['node_limit']
            overage_data = merged[merged['overage'] > 0]
            avg_overage = float(overage_data['overage'].mean()) if len(overage_data) > 0 else 0.0
            
            content.append({
                "node": node,
                "within_limit_percent": float(within_limit_percent),
                "violation_frequency": int(violation_count),
                "average_overage_gb": avg_overage
            })
        
        if len(content) == 0:
            return jsonify({
                'content': {},
                'message': 'NO_DATA_IN_RANGE',
                'status': 404
            }), 404
        
        return jsonify({
            'content': content,
            'message': 'DATA_FETCH_SUCCESSFUL',
            'status': 200
        }), 200
        
    except Exception as e:
        print(f"Error: {e}")
        traceback.print_exc()
        return jsonify({
            'content': {},
            'message': 'ANALYSIS_FAILED',
            'status': 500
        }), 500


# ============================================================================
# ERROR HANDLERS
# ============================================================================

@app.errorhandler(404)
def not_found(error):
    return jsonify({
        'content': {},
        'message': 'ENDPOINT_NOT_FOUND',
        'status': 404
    }), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({
        'content': {},
        'message': 'INTERNAL_SERVER_ERROR',
        'status': 500
    }), 500


if __name__ == '__main__':
    print("\n" + "="*70)
    print("NETWORK CONSUMPTION ANALYSIS API - COMPLETE VERSION")
    print("="*70)
    print("\nImplemented Endpoints:")
    print("  POST /api/consumption-summary")
    print("  POST /api/consumption-analysis")
    print("\nProposed Analysis Endpoints (NOW IMPLEMENTED):")
    print("  POST /api/analysis/fixed-share")
    print("  POST /api/analysis/ratio")
    print("  POST /api/analysis/trend")
    print("  POST /api/analysis/peaks")
    print("  POST /api/analysis/consistency")
    print("  POST /api/analysis/ranking")
    print("  POST /api/analysis/temporal")
    print("  POST /api/analysis/efficiency")
    print("\nTotal: 10 endpoints")
    print("\nFeatures:")
    print("  - Authentication required (Authorization header)")
    print("  - Response caching (5 seconds)")
    print("  - Record limit (20,000 per node)")
    print("  - Gap markers in time series (> 60 min)")
    print("  - Linear regression for trend analysis")
    print("  - Proportional limit allocation for efficiency")
    print("\nStarting server at http://localhost:5000")
    print("Press Ctrl+C to stop\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
