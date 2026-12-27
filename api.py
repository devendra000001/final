"""
Network Consumption Analytics API
Single unified endpoint - routes based on analysis_type in payload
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
                'content': None,
                'message': 'ERROR: Authentication required',
                'status': 'error'
            }), 401
        return f(*args, **kwargs)
    return decorated_function


# ============================================================================
# SINGLE UNIFIED ENDPOINT - ALL ANALYTICS
# ============================================================================

@app.route('/api/analyze', methods=['POST'])
@is_request_authenticated
@cache_page(CACHE_DURATION)
def analyze():
    """
    Single endpoint for all network consumption analytics
    
    Request payload must include:
    {
        "analysis_type": "consumption-summary" | "detailed-analysis" | "fixed-share" | 
                         "ratio" | "trend" | "peaks" | "consistency" | "ranking" | 
                         "temporal" | "efficiency",
        "data": [...],  // or primary_data/secondary_data for ratio analysis
        "start_date": "YYYY-MM-DD",
        "end_date": "YYYY-MM-DD"
    }
    
    Returns:
    {
        "content": { ... },
        "message": "...",
        "status": "success" | "error"
    }
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'content': None,
                'message': 'ERROR: No JSON payload provided',
                'status': 'error'
            }), 400
        
        analysis_type = data.get('analysis_type', '').lower()
        
        if not analysis_type:
            return jsonify({
                'content': None,
                'message': 'ERROR: analysis_type is required',
                'status': 'error'
            }), 400
        
        # Route to appropriate analysis function
        if analysis_type == 'consumption-summary':
            return handle_consumption_summary(data)
        
        elif analysis_type == 'detailed-analysis':
            return handle_detailed_analysis(data)
        
        elif analysis_type == 'fixed-share':
            return handle_fixed_share_analysis(data)
        
        elif analysis_type == 'ratio':
            return handle_ratio_analysis(data)
        
        elif analysis_type == 'trend':
            return handle_trend_analysis(data)
        
        elif analysis_type == 'peaks':
            return handle_peak_analysis(data)
        
        elif analysis_type == 'consistency':
            return handle_consistency_analysis(data)
        
        elif analysis_type == 'ranking':
            return handle_ranking_analysis(data)
        
        elif analysis_type == 'temporal':
            return handle_temporal_analysis(data)
        
        elif analysis_type == 'efficiency':
            return handle_efficiency_analysis(data)
        
        else:
            return jsonify({
                'content': None,
                'message': f'ERROR: Unknown analysis_type "{analysis_type}"',
                'status': 'error'
            }), 400
    
    except Exception as e:
        return jsonify({
            'content': None,
            'message': f'ERROR: {str(e)}',
            'status': 'error'
        }), 500


# ============================================================================
# ANALYSIS HANDLERS
# ============================================================================

def handle_consumption_summary(payload):
    """Handle consumption summary analysis"""
    try:
        if 'data' not in payload or not payload['data']:
            return jsonify({
                'content': None,
                'message': 'ERROR: data array is required',
                'status': 'error'
            }), 400
        
        df = pd.DataFrame(payload['data'])
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        # Calculate summary statistics
        summary = calculate_summary_statistics(df)
        
        # Time range
        start_ts = int(df['timestamp'].min().timestamp() * 1000)
        end_ts = int(df['timestamp'].max().timestamp() * 1000)
        
        # Node count
        node_count = df['node'].nunique() if 'node' in df.columns else 1
        
        content = {
            'total_consumption_gb': round(summary['total'], 2),
            'average_consumption_gb': round(summary['mean'], 2),
            'max_consumption_gb': round(summary['max'], 2),
            'min_consumption_gb': round(summary['min'], 2),
            'node_count': node_count,
            'time_range': {
                'start': start_ts,
                'end': end_ts
            }
        }
        
        return jsonify({
            'content': content,
            'message': 'Consumption summary calculated successfully',
            'status': 'success'
        })
    
    except Exception as e:
        return jsonify({
            'content': None,
            'message': f'ERROR: {str(e)}',
            'status': 'error'
        }), 500


def handle_detailed_analysis(payload):
    """Handle detailed per-node analysis"""
    try:
        if 'data' not in payload or not payload['data']:
            return jsonify({
                'content': None,
                'message': 'ERROR: data array is required',
                'status': 'error'
            }), 400
        
        df = pd.DataFrame(payload['data'])
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        if 'node' not in df.columns:
            return jsonify({
                'content': None,
                'message': 'ERROR: node field is required for detailed analysis',
                'status': 'error'
            }), 400
        
        # Group by node and calculate statistics
        nodes = []
        for node_name in df['node'].unique():
            node_df = df[df['node'] == node_name].copy()
            stats = calculate_node_statistics(node_df)
            
            nodes.append({
                'node': node_name,
                'total_consumption_gb': round(stats['total'], 2),
                'average_consumption_gb': round(stats['mean'], 2),
                'max_consumption_gb': round(stats['max'], 2),
                'min_consumption_gb': round(stats['min'], 2),
                'trend': stats['trend'],
                'consistency_rating': stats['consistency'],
                'peak_count': stats['peak_count']
            })
        
        # Sort by total consumption
        nodes.sort(key=lambda x: x['total_consumption_gb'], reverse=True)
        
        content = {
            'nodes': nodes,
            'total_nodes': len(nodes)
        }
        
        return jsonify({
            'content': content,
            'message': 'Detailed analysis completed successfully',
            'status': 'success'
        })
    
    except Exception as e:
        return jsonify({
            'content': None,
            'message': f'ERROR: {str(e)}',
            'status': 'error'
        }), 500


def handle_fixed_share_analysis(payload):
    """Handle fixed share (sanctioned vs consumed) analysis"""
    try:
        if 'data' not in payload or not payload['data']:
            return jsonify({
                'content': None,
                'message': 'ERROR: data array is required',
                'status': 'error'
            }), 400
        
        df = pd.DataFrame(payload['data'])
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        if 'sanctioned_gb' not in df.columns:
            return jsonify({
                'content': None,
                'message': 'ERROR: sanctioned_gb field is required',
                'status': 'error'
            }), 400
        
        # Calculate comparison
        total_sanctioned = df['sanctioned_gb'].sum()
        total_consumed = df['consumption_gb'].sum()
        difference = total_consumed - total_sanctioned
        percentage = (total_consumed / total_sanctioned * 100) if total_sanctioned > 0 else 0
        
        # Breach analysis
        breaches = df[df['consumption_gb'] > df['sanctioned_gb']]
        breach_count = len(breaches)
        
        content = {
            'total_sanctioned_gb': round(total_sanctioned, 2),
            'total_consumed_gb': round(total_consumed, 2),
            'difference_gb': round(difference, 2),
            'utilization_percentage': round(percentage, 2),
            'breach_count': breach_count,
            'status': 'over_limit' if difference > 0 else 'within_limit'
        }
        
        return jsonify({
            'content': content,
            'message': 'Fixed share analysis completed successfully',
            'status': 'success'
        })
    
    except Exception as e:
        return jsonify({
            'content': None,
            'message': f'ERROR: {str(e)}',
            'status': 'error'
        }), 500


def handle_ratio_analysis(payload):
    """Handle primary to secondary ratio analysis"""
    try:
        if 'primary_data' not in payload or 'secondary_data' not in payload:
            return jsonify({
                'content': None,
                'message': 'ERROR: primary_data and secondary_data are required',
                'status': 'error'
            }), 400
        
        primary_df = pd.DataFrame(payload['primary_data'])
        secondary_df = pd.DataFrame(payload['secondary_data'])
        
        primary_df['timestamp'] = pd.to_datetime(primary_df['timestamp'])
        secondary_df['timestamp'] = pd.to_datetime(secondary_df['timestamp'])
        
        # Calculate totals
        primary_total = primary_df['consumption_gb'].sum()
        secondary_total = secondary_df['consumption_gb'].sum()
        ratio = primary_total / secondary_total if secondary_total > 0 else 0
        
        content = {
            'primary_consumption_gb': round(primary_total, 2),
            'secondary_consumption_gb': round(secondary_total, 2),
            'ratio': round(ratio, 2),
            'primary_percentage': round((primary_total / (primary_total + secondary_total)) * 100, 2) if (primary_total + secondary_total) > 0 else 0,
            'secondary_percentage': round((secondary_total / (primary_total + secondary_total)) * 100, 2) if (primary_total + secondary_total) > 0 else 0
        }
        
        return jsonify({
            'content': content,
            'message': 'Ratio analysis completed successfully',
            'status': 'success'
        })
    
    except Exception as e:
        return jsonify({
            'content': None,
            'message': f'ERROR: {str(e)}',
            'status': 'error'
        }), 500


def handle_trend_analysis(payload):
    """Handle trend analysis"""
    try:
        if 'data' not in payload or not payload['data']:
            return jsonify({
                'content': None,
                'message': 'ERROR: data array is required',
                'status': 'error'
            }), 400
        
        df = pd.DataFrame(payload['data'])
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        trend_result = calculate_trend(df)
        
        content = {
            'trend_direction': trend_result['direction'],
            'daily_change_gb': round(trend_result['slope'], 2),
            'r_squared': round(trend_result['r_squared'], 4),
            'confidence': trend_result['confidence'],
            'timeseries': build_timeseries_with_gaps(df)
        }
        
        return jsonify({
            'content': content,
            'message': 'Trend analysis completed successfully',
            'status': 'success'
        })
    
    except Exception as e:
        return jsonify({
            'content': None,
            'message': f'ERROR: {str(e)}',
            'status': 'error'
        }), 500


def handle_peak_analysis(payload):
    """Handle peak consumption analysis"""
    try:
        if 'data' not in payload or not payload['data']:
            return jsonify({
                'content': None,
                'message': 'ERROR: data array is required',
                'status': 'error'
            }), 400
        
        df = pd.DataFrame(payload['data'])
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        peaks = calculate_peaks(df, top_n=10)
        
        content = {
            'peak_count': len(peaks),
            'peaks': peaks
        }
        
        return jsonify({
            'content': content,
            'message': 'Peak analysis completed successfully',
            'status': 'success'
        })
    
    except Exception as e:
        return jsonify({
            'content': None,
            'message': f'ERROR: {str(e)}',
            'status': 'error'
        }), 500


def handle_consistency_analysis(payload):
    """Handle consistency/stability analysis"""
    try:
        if 'data' not in payload or not payload['data']:
            return jsonify({
                'content': None,
                'message': 'ERROR: data array is required',
                'status': 'error'
            }), 400
        
        df = pd.DataFrame(payload['data'])
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        consistency_result = calculate_consistency(df)
        
        content = {
            'coefficient_of_variation': round(consistency_result['cv'], 2),
            'consistency_rating': consistency_result['rating'],
            'stability': consistency_result['stability'],
            'mean_consumption_gb': round(consistency_result['mean'], 2),
            'std_deviation_gb': round(consistency_result['std'], 2)
        }
        
        return jsonify({
            'content': content,
            'message': 'Consistency analysis completed successfully',
            'status': 'success'
        })
    
    except Exception as e:
        return jsonify({
            'content': None,
            'message': f'ERROR: {str(e)}',
            'status': 'error'
        }), 500


def handle_ranking_analysis(payload):
    """Handle node ranking analysis"""
    try:
        if 'data' not in payload or not payload['data']:
            return jsonify({
                'content': None,
                'message': 'ERROR: data array is required',
                'status': 'error'
            }), 400
        
        df = pd.DataFrame(payload['data'])
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        if 'node' not in df.columns:
            return jsonify({
                'content': None,
                'message': 'ERROR: node field is required for ranking analysis',
                'status': 'error'
            }), 400
        
        rankings = calculate_rankings(df)
        
        content = {
            'rankings': rankings
        }
        
        return jsonify({
            'content': content,
            'message': 'Ranking analysis completed successfully',
            'status': 'success'
        })
    
    except Exception as e:
        return jsonify({
            'content': None,
            'message': f'ERROR: {str(e)}',
            'status': 'error'
        }), 500


def handle_temporal_analysis(payload):
    """Handle temporal pattern analysis"""
    try:
        if 'data' not in payload or not payload['data']:
            return jsonify({
                'content': None,
                'message': 'ERROR: data array is required',
                'status': 'error'
            }), 400
        
        df = pd.DataFrame(payload['data'])
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        temporal_result = calculate_temporal_patterns(df)
        
        content = {
            'hourly_averages': temporal_result['hourly_averages'],
            'peak_hours': temporal_result['peak_hours'],
            'low_hours': temporal_result['low_hours']
        }
        
        return jsonify({
            'content': content,
            'message': 'Temporal pattern analysis completed successfully',
            'status': 'success'
        })
    
    except Exception as e:
        return jsonify({
            'content': None,
            'message': f'ERROR: {str(e)}',
            'status': 'error'
        }), 500


def handle_efficiency_analysis(payload):
    """Handle efficiency analysis"""
    try:
        if 'data' not in payload or not payload['data']:
            return jsonify({
                'content': None,
                'message': 'ERROR: data array is required',
                'status': 'error'
            }), 400
        
        df = pd.DataFrame(payload['data'])
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        if 'sanctioned_gb' not in df.columns:
            return jsonify({
                'content': None,
                'message': 'ERROR: sanctioned_gb field is required',
                'status': 'error'
            }), 400
        
        efficiency_result = calculate_efficiency(df)
        
        content = {
            'utilization_rate': round(efficiency_result['utilization_rate'], 2),
            'efficiency_rating': efficiency_result['rating'],
            'waste_gb': round(efficiency_result['waste'], 2),
            'recommendations': efficiency_result['recommendations']
        }
        
        return jsonify({
            'content': content,
            'message': 'Efficiency analysis completed successfully',
            'status': 'success'
        })
    
    except Exception as e:
        return jsonify({
            'content': None,
            'message': f'ERROR: {str(e)}',
            'status': 'error'
        }), 500


# ============================================================================
# SERVER START
# ============================================================================

if __name__ == '__main__':
    print("=" * 70)
    print("NETWORK CONSUMPTION ANALYTICS API")
    print("=" * 70)
    print("Single unified endpoint: POST /api/analyze")
    print("Include 'analysis_type' in payload to route to specific analysis")
    print("-" * 70)
    print("Available analysis types:")
    print("  - consumption-summary")
    print("  - detailed-analysis")
    print("  - fixed-share")
    print("  - ratio")
    print("  - trend")
    print("  - peaks")
    print("  - consistency")
    print("  - ranking")
    print("  - temporal")
    print("  - efficiency")
    print("=" * 70)
    app.run(host='0.0.0.0', port=5001, debug=True)
