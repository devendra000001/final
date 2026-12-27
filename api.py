"""
Network Consumption Analytics API
Single API file - all endpoints with function block architecture
"""

from flask import Flask, request, jsonify
from functools import wraps
import pandas as pd
import time
import traceback

# Import all function blocks
from analytics_functions import *

app = Flask(__name__)
app.config['SECRET_KEY'] = 'network-consumption-analysis-2024'

# Cache
response_cache = {}
CACHE_DURATION = 5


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


# ============================================================================
# ENDPOINT 1: CONSUMPTION SUMMARY
# ============================================================================

@app.route('/api/consumption-summary', methods=['POST'])
@is_request_authenticated
@cache_page(CACHE_DURATION)
def consumption_summary():
    """
    Network-wide summary statistics
    
    Request: {
        "analysis_id": <int>,
        "periods_data": [{"timestamp": <iso>, "sanctioned_gb": <float>, "consumed_gb": <float>}],
        "secondary_nodes_data": [{"timestamp": <iso>, "node_id": <str>, "consumption_gb": <float>}]
    }
    """
    
    if request.method != 'POST':
        return jsonify({
            'content': {},
            'message': 'INVALID_REQUEST',
            'status': 400
        }), 400
    
    try:
        data = request.get_json()
        
        if not data or 'periods_data' not in data:
            return jsonify({
                'content': {},
                'message': 'INVALID_REQUEST',
                'status': 400
            }), 400
        
        # Convert to DataFrames
        periods_df = pd.DataFrame(data['periods_data'])
        periods_df['timestamp'] = pd.to_datetime(periods_df['timestamp'])
        
        secondary_df = pd.DataFrame(data.get('secondary_nodes_data', []))
        if not secondary_df.empty:
            secondary_df['timestamp'] = pd.to_datetime(secondary_df['timestamp'])
        
        # Calculate summary statistics
        summary_stats = calculate_summary_statistics(periods_df)
        
        # Calculate node summary if secondary data provided
        if not secondary_df.empty:
            node_summary = calculate_node_summary(secondary_df, periods_df)
            summary_stats['node_summary'] = node_summary
        else:
            summary_stats['node_summary'] = {
                "total_nodes": 0,
                "nodes_responding_poorly": 0
            }
        
        return jsonify({
            'content': summary_stats,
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
# ENDPOINT 2: CONSUMPTION ANALYSIS
# ============================================================================

@app.route('/api/consumption-analysis', methods=['POST'])
@is_request_authenticated
@cache_page(CACHE_DURATION)
def consumption_analysis():
    """
    Detailed per-node analysis
    
    Request: {
        "analysis_id": <int>,
        "nodes": [<str>],  // Optional - specific nodes to analyze
        "node_data": [{"node_id": <str>, "timestamp": <iso>, "consumption_gb": <float>}],
        "periods_data": [{"timestamp": <iso>, "sanctioned_gb": <float>, "consumed_gb": <float>}],
        "all_nodes_data": [{"timestamp": <iso>, "node_id": <str>, "consumption_gb": <float>}]  // For correlations
    }
    """
    
    if request.method != 'POST':
        return jsonify({
            'content': {},
            'message': 'INVALID_REQUEST',
            'status': 400
        }), 400
    
    try:
        data = request.get_json()
        
        if not data or 'analysis_id' not in data:
            return jsonify({
                'content': {},
                'message': 'ANALYSIS_ID_REQUIRED',
                'status': 400
            }), 400
        
        if 'node_data' not in data or 'periods_data' not in data:
            return jsonify({
                'content': {},
                'message': 'INVALID_REQUEST',
                'status': 400
            }), 400
        
        # Convert to DataFrames
        node_df = pd.DataFrame(data['node_data'])
        node_df['timestamp'] = pd.to_datetime(node_df['timestamp'])
        
        periods_df = pd.DataFrame(data['periods_data'])
        periods_df['timestamp'] = pd.to_datetime(periods_df['timestamp'])
        
        all_nodes_df = pd.DataFrame(data.get('all_nodes_data', []))
        if not all_nodes_df.empty:
            all_nodes_df['timestamp'] = pd.to_datetime(all_nodes_df['timestamp'])
        
        # Filter by requested nodes if specified
        requested_nodes = data.get('nodes', None)
        if requested_nodes:
            node_df = node_df[node_df['node_id'].isin(requested_nodes)]
        
        content = []
        
        # Analyze each node
        for node_id in node_df['node_id'].unique():
            node_specific_df = node_df[node_df['node_id'] == node_id]
            
            # Calculate statistics
            stats = calculate_node_statistics(node_specific_df, periods_df)
            if stats is None:
                continue
            
            # Build timeseries
            timeseries = build_timeseries_with_gaps(node_specific_df)
            
            # Response to control
            response_data = calculate_response_to_control(node_specific_df, periods_df)
            
            # Correlations (if all nodes data provided)
            correlations = {}
            if not all_nodes_df.empty:
                node_specific_df_with_id = node_specific_df.copy()
                node_specific_df_with_id['node_id'] = node_id
                correlations = calculate_node_correlations(node_specific_df_with_id, all_nodes_df)
            
            # Violation contribution
            violation_contrib = calculate_violation_contribution(node_specific_df, periods_df)
            
            content.append({
                "node": node_id,
                "consumption_statistics": stats,
                "consumption_timeseries": timeseries,
                "response_to_control": response_data,
                "node_correlations": correlations,
                "violation_contribution_gb": violation_contrib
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
# ENDPOINT 3: FIXED SHARE ANALYSIS
# ============================================================================

@app.route('/api/analysis/fixed-share', methods=['POST'])
@is_request_authenticated
@cache_page(CACHE_DURATION)
def fixed_share_analysis():
    """
    Request: {
        "analysis_id": <int>,
        "secondary_nodes_data": [{"node_id": <str>, "consumption_gb": <float>}]
    }
    """
    
    try:
        data = request.get_json()
        
        if not data or 'analysis_id' not in data:
            return jsonify({
                'content': {},
                'message': 'ANALYSIS_ID_REQUIRED',
                'status': 400
            }), 400
        
        secondary_df = pd.DataFrame(data['secondary_nodes_data'])
        content = calculate_fixed_share(secondary_df)
        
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
# ENDPOINT 4: RATIO ANALYSIS
# ============================================================================

@app.route('/api/analysis/ratio', methods=['POST'])
@is_request_authenticated
@cache_page(CACHE_DURATION)
def ratio_analysis():
    """
    Request: {
        "analysis_id": <int>,
        "nodes": [<str>],  // Optional
        "node_data": [{"node_id": <str>, "consumption_gb": <float>}],
        "network_sanctioned_total": <float>
    }
    """
    
    try:
        data = request.get_json()
        
        if not data or 'analysis_id' not in data:
            return jsonify({
                'content': {},
                'message': 'ANALYSIS_ID_REQUIRED',
                'status': 400
            }), 400
        
        node_df = pd.DataFrame(data['node_data'])
        network_sanctioned = data.get('network_sanctioned_total', 0.0)
        
        requested_nodes = data.get('nodes', None)
        if requested_nodes:
            node_df = node_df[node_df['node_id'].isin(requested_nodes)]
        
        content = []
        for node_id in node_df['node_id'].unique():
            node_specific = node_df[node_df['node_id'] == node_id]
            metrics = calculate_ratio_metrics(node_specific, network_sanctioned)
            metrics['node'] = node_id
            content.append(metrics)
        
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
# ENDPOINT 5: TREND ANALYSIS
# ============================================================================

@app.route('/api/analysis/trend', methods=['POST'])
@is_request_authenticated
@cache_page(CACHE_DURATION)
def trend_analysis():
    """
    Request: {
        "analysis_id": <int>,
        "nodes": [<str>],  // Optional
        "node_data": [{"node_id": <str>, "timestamp": <iso>, "consumption_gb": <float>}]
    }
    """
    
    try:
        data = request.get_json()
        
        if not data or 'analysis_id' not in data:
            return jsonify({
                'content': {},
                'message': 'ANALYSIS_ID_REQUIRED',
                'status': 400
            }), 400
        
        node_df = pd.DataFrame(data['node_data'])
        node_df['timestamp'] = pd.to_datetime(node_df['timestamp'])
        
        requested_nodes = data.get('nodes', None)
        if requested_nodes:
            node_df = node_df[node_df['node_id'].isin(requested_nodes)]
        
        # Calculate growth ranks
        rank_map = rank_nodes_by_growth(node_df)
        
        content = []
        for node_id in node_df['node_id'].unique():
            node_specific = node_df[node_df['node_id'] == node_id]
            trend_data = calculate_trend(node_specific)
            trend_data['node'] = node_id
            trend_data['growth_rank'] = rank_map.get(node_id, 0)
            content.append(trend_data)
        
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
# ENDPOINT 6: PEAKS ANALYSIS
# ============================================================================

@app.route('/api/analysis/peaks', methods=['POST'])
@is_request_authenticated
@cache_page(CACHE_DURATION)
def peaks_analysis():
    """
    Request: {
        "analysis_id": <int>,
        "nodes": [<str>],  // Optional
        "node_data": [{"node_id": <str>, "timestamp": <iso>, "consumption_gb": <float>}]
    }
    """
    
    try:
        data = request.get_json()
        
        if not data or 'analysis_id' not in data:
            return jsonify({
                'content': {},
                'message': 'ANALYSIS_ID_REQUIRED',
                'status': 400
            }), 400
        
        node_df = pd.DataFrame(data['node_data'])
        node_df['timestamp'] = pd.to_datetime(node_df['timestamp'])
        
        requested_nodes = data.get('nodes', None)
        if requested_nodes:
            node_df = node_df[node_df['node_id'].isin(requested_nodes)]
        
        content = []
        for node_id in node_df['node_id'].unique():
            node_specific = node_df[node_df['node_id'] == node_id]
            peaks_data = calculate_peaks(node_specific)
            peaks_data['node'] = node_id
            content.append(peaks_data)
        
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
# ENDPOINT 7: CONSISTENCY ANALYSIS
# ============================================================================

@app.route('/api/analysis/consistency', methods=['POST'])
@is_request_authenticated
@cache_page(CACHE_DURATION)
def consistency_analysis():
    """
    Request: {
        "analysis_id": <int>,
        "nodes": [<str>],  // Optional
        "node_data": [{"node_id": <str>, "consumption_gb": <float>}]
    }
    """
    
    try:
        data = request.get_json()
        
        if not data or 'analysis_id' not in data:
            return jsonify({
                'content': {},
                'message': 'ANALYSIS_ID_REQUIRED',
                'status': 400
            }), 400
        
        node_df = pd.DataFrame(data['node_data'])
        
        requested_nodes = data.get('nodes', None)
        if requested_nodes:
            node_df = node_df[node_df['node_id'].isin(requested_nodes)]
        
        content = []
        for node_id in node_df['node_id'].unique():
            node_specific = node_df[node_df['node_id'] == node_id]
            consistency_data = calculate_consistency(node_specific)
            consistency_data['node'] = node_id
            content.append(consistency_data)
        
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
# ENDPOINT 8: RANKING ANALYSIS
# ============================================================================

@app.route('/api/analysis/ranking', methods=['POST'])
@is_request_authenticated
@cache_page(CACHE_DURATION)
def ranking_analysis():
    """
    Request: {
        "analysis_id": <int>,
        "node_data": [{"node_id": <str>, "consumption_gb": <float>}],
        "periods_data": [{"timestamp": <iso>, "sanctioned_gb": <float>, "consumed_gb": <float>}]
    }
    """
    
    try:
        data = request.get_json()
        
        if not data or 'analysis_id' not in data:
            return jsonify({
                'content': {},
                'message': 'ANALYSIS_ID_REQUIRED',
                'status': 400
            }), 400
        
        node_df = pd.DataFrame(data['node_data'])
        periods_df = pd.DataFrame(data['periods_data'])
        periods_df['timestamp'] = pd.to_datetime(periods_df['timestamp'])
        
        content = calculate_rankings(node_df, periods_df)
        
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
# ENDPOINT 9: TEMPORAL ANALYSIS
# ============================================================================

@app.route('/api/analysis/temporal', methods=['POST'])
@is_request_authenticated
@cache_page(CACHE_DURATION)
def temporal_analysis():
    """
    Request: {
        "analysis_id": <int>,
        "node_data": [{"timestamp": <iso>, "consumption_gb": <float>}]
    }
    """
    
    try:
        data = request.get_json()
        
        if not data or 'analysis_id' not in data:
            return jsonify({
                'content': {},
                'message': 'ANALYSIS_ID_REQUIRED',
                'status': 400
            }), 400
        
        node_df = pd.DataFrame(data['node_data'])
        node_df['timestamp'] = pd.to_datetime(node_df['timestamp'])
        
        content = calculate_temporal_patterns(node_df)
        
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
# ENDPOINT 10: EFFICIENCY ANALYSIS
# ============================================================================

@app.route('/api/analysis/efficiency', methods=['POST'])
@is_request_authenticated
@cache_page(CACHE_DURATION)
def efficiency_analysis():
    """
    Request: {
        "analysis_id": <int>,
        "nodes": [<str>],  // Optional
        "node_data": [{"node_id": <str>, "timestamp": <iso>, "consumption_gb": <float>}],
        "periods_data": [{"timestamp": <iso>, "sanctioned_gb": <float>}],
        "all_nodes_data": [{"node_id": <str>, "consumption_gb": <float>}]  // For proportional allocation
    }
    """
    
    try:
        data = request.get_json()
        
        if not data or 'analysis_id' not in data:
            return jsonify({
                'content': {},
                'message': 'ANALYSIS_ID_REQUIRED',
                'status': 400
            }), 400
        
        node_df = pd.DataFrame(data['node_data'])
        node_df['timestamp'] = pd.to_datetime(node_df['timestamp'])
        
        periods_df = pd.DataFrame(data['periods_data'])
        periods_df['timestamp'] = pd.to_datetime(periods_df['timestamp'])
        
        all_nodes_df = pd.DataFrame(data['all_nodes_data'])
        
        requested_nodes = data.get('nodes', None)
        if requested_nodes:
            node_df = node_df[node_df['node_id'].isin(requested_nodes)]
        
        content = []
        for node_id in node_df['node_id'].unique():
            node_specific = node_df[node_df['node_id'] == node_id]
            efficiency_data = calculate_efficiency(node_specific, periods_df, all_nodes_df)
            efficiency_data['node'] = node_id
            content.append(efficiency_data)
        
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
    print("NETWORK CONSUMPTION ANALYTICS API")
    print("="*70)
    print("\n10 Endpoints - Function Block Architecture")
    print("\nCore Endpoints:")
    print("  POST /api/consumption-summary")
    print("  POST /api/consumption-analysis")
    print("\nAnalysis Endpoints:")
    print("  POST /api/analysis/fixed-share")
    print("  POST /api/analysis/ratio")
    print("  POST /api/analysis/trend")
    print("  POST /api/analysis/peaks")
    print("  POST /api/analysis/consistency")
    print("  POST /api/analysis/ranking")
    print("  POST /api/analysis/temporal")
    print("  POST /api/analysis/efficiency")
    print("\nData is passed IN the request (no DB/CSV loading)")
    print("All calculations done by function blocks in analytics_functions.py")
    print("\nStarting server at http://localhost:5000")
    print("Press Ctrl+C to stop\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
