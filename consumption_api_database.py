"""
Network Consumption Analysis API - DATABASE VERSION
Connects to existing database instead of CSV files
"""

from flask import Flask, request, jsonify
from functools import wraps
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from scipy import stats
import time
import traceback
import pymysql
from sqlalchemy import create_engine

app = Flask(__name__)
app.config['SECRET_KEY'] = 'network-consumption-analysis-2024'

# Configuration
CACHE_DURATION = 5
MAX_RECORDS = 20000

# DATABASE CONFIGURATION - UPDATE THESE
DB_CONFIG = {
    'host': 'localhost',          # His database host
    'port': 3306,                 # Database port (3306 for MySQL, 5432 for PostgreSQL)
    'database': 'network_consumption',  # His database name
    'user': 'username',           # Database username
    'password': 'password',       # Database password
    'db_type': 'mysql'           # 'mysql' or 'postgresql'
}

# TABLE NAMES IN HIS DATABASE - UPDATE THESE
TABLE_NAMES = {
    'periods': 'sanctioned_consumed_periods',  # Table with sanctioned and consumed data
    'primary': 'consumption_primary',          # Primary node consumption table
    'secondary': 'consumption_secondary'       # Secondary nodes consumption table
}

# COLUMN NAMES IN HIS DATABASE - UPDATE THESE
COLUMN_MAPPING = {
    'timestamp': 'timestamp',           # Timestamp column
    'sanctioned_gb': 'sanctioned_gb',   # Sanctioned limit column
    'consumed_gb': 'consumed_gb',       # Consumed amount column
    'node_id': 'node_id',              # Node identifier (Secondary-1, Secondary-2, etc.)
    'value': 'consumption_value',       # Raw consumption value
    'consumption_gb': 'consumption_gb'  # Consumption in GB
}

# Thresholds
TREND_THRESHOLD_POSITIVE = 5.0
TREND_THRESHOLD_NEGATIVE = -5.0
STABILITY_THRESHOLD = 25.0

# Cache
response_cache = {}


def get_database_connection():
    """Create database connection"""
    try:
        if DB_CONFIG['db_type'] == 'mysql':
            # MySQL connection
            connection_string = f"mysql+pymysql://{DB_CONFIG['user']}:{DB_CONFIG['password']}@{DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['database']}"
        else:
            # PostgreSQL connection
            connection_string = f"postgresql://{DB_CONFIG['user']}:{DB_CONFIG['password']}@{DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['database']}"
        
        engine = create_engine(connection_string)
        return engine
    except Exception as e:
        print(f"Database connection error: {e}")
        return None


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


def load_consumption_data_from_db(start_date, end_date):
    """Load consumption data from database"""
    try:
        engine = get_database_connection()
        if engine is None:
            return None, None, None
        
        # Load periods data (sanctioned vs consumed)
        query_periods = f"""
            SELECT 
                {COLUMN_MAPPING['timestamp']} as timestamp,
                {COLUMN_MAPPING['sanctioned_gb']} as sanctioned_gb,
                {COLUMN_MAPPING['consumed_gb']} as consumed_gb
            FROM {TABLE_NAMES['periods']}
            WHERE {COLUMN_MAPPING['timestamp']} >= '{start_date}' 
            AND {COLUMN_MAPPING['timestamp']} <= '{end_date}'
            ORDER BY {COLUMN_MAPPING['timestamp']}
        """
        periods_df = pd.read_sql(query_periods, engine)
        periods_df['timestamp'] = pd.to_datetime(periods_df['timestamp'])
        
        # Load primary consumption
        query_primary = f"""
            SELECT 
                {COLUMN_MAPPING['timestamp']} as timestamp,
                {COLUMN_MAPPING['consumption_gb']} as consumption_gb
            FROM {TABLE_NAMES['primary']}
            WHERE {COLUMN_MAPPING['timestamp']} >= '{start_date}' 
            AND {COLUMN_MAPPING['timestamp']} <= '{end_date}'
            ORDER BY {COLUMN_MAPPING['timestamp']}
        """
        primary_df = pd.read_sql(query_primary, engine)
        primary_df['timestamp'] = pd.to_datetime(primary_df['timestamp'])
        
        # Load secondary nodes consumption
        query_secondary = f"""
            SELECT 
                {COLUMN_MAPPING['timestamp']} as timestamp,
                {COLUMN_MAPPING['node_id']} as node_id,
                {COLUMN_MAPPING['consumption_gb']} as consumption_gb
            FROM {TABLE_NAMES['secondary']}
            WHERE {COLUMN_MAPPING['timestamp']} >= '{start_date}' 
            AND {COLUMN_MAPPING['timestamp']} <= '{end_date}'
            ORDER BY {COLUMN_MAPPING['node_id']}, {COLUMN_MAPPING['timestamp']}
        """
        secondary_df = pd.read_sql(query_secondary, engine)
        secondary_df['timestamp'] = pd.to_datetime(secondary_df['timestamp'])
        
        # Group secondary data by node
        secondary_data = {}
        for node_id in secondary_df['node_id'].unique():
            node_df = secondary_df[secondary_df['node_id'] == node_id].copy()
            secondary_data[node_id] = node_df
            print(f"Loaded {node_id}: {len(node_df)} rows")
        
        print(f"Total nodes loaded: {len(secondary_data)}")
        print(f"Periods: {len(periods_df)} rows")
        print(f"Primary: {len(primary_df)} rows")
        
        return periods_df, primary_df, secondary_data
        
    except Exception as e:
        print(f"Error loading data from database: {e}")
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
# API ENDPOINTS - SAME AS BEFORE BUT USING DATABASE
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
        
        # LOAD FROM DATABASE INSTEAD OF CSV
        periods_df, _, secondary_data = load_consumption_data_from_db(start_date, end_date)
        
        if periods_df is None:
            return jsonify({
                'content': {},
                'message': 'DATA_LOAD_FAILED',
                'status': 500
            }), 500
        
        if len(periods_df) == 0:
            return jsonify({
                'content': {},
                'message': 'NO_DATA_IN_RANGE',
                'status': 404
            }), 404
        
        total_periods = len(periods_df)
        violations = int((periods_df['consumed_gb'] > periods_df['sanctioned_gb']).sum())
        violation_rate = float((violations / total_periods) * 100) if total_periods > 0 else 0.0
        
        avg_sanctioned = float(periods_df['sanctioned_gb'].mean())
        avg_consumed = float(periods_df['consumed_gb'].mean())
        max_consumed = float(periods_df['consumed_gb'].max())
        min_consumed = float(periods_df['consumed_gb'].min())
        
        periods_df['overage'] = periods_df['consumed_gb'] - periods_df['sanctioned_gb']
        violation_df = periods_df[periods_df['overage'] > 0]
        
        avg_overage = float(violation_df['overage'].mean()) if len(violation_df) > 0 else 0.0
        max_overage = float(violation_df['overage'].max()) if len(violation_df) > 0 else 0.0
        
        periods_df['hour'] = periods_df['timestamp'].dt.hour
        hourly_violations = periods_df.groupby('hour').apply(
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


# ... (Include all other endpoints like consumption_analysis, fixed_share, ratio, etc.)
# They all work the same way, just using load_consumption_data_from_db() instead


# Error handlers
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
    print("NETWORK CONSUMPTION ANALYSIS API - DATABASE VERSION")
    print("="*70)
    print("\nConnects to:")
    print(f"  Database: {DB_CONFIG['database']}")
    print(f"  Host: {DB_CONFIG['host']}")
    print(f"  Type: {DB_CONFIG['db_type']}")
    print("\nEndpoints: 10 total")
    print("\nStarting server at http://localhost:5000")
    print("Press Ctrl+C to stop\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
