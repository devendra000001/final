"""
Test the single unified /api/analyze endpoint
"""

import requests
import json

API_URL = "http://localhost:5001/api/analyze"
AUTH_HEADER = {"Authorization": "Bearer network-analysis-secret-key-2024"}

# Sample data
sample_data = [
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 45.2},
    {"timestamp": "2026-11-12 00:30:00", "consumption_gb": 47.8},
    {"timestamp": "2026-11-12 00:45:00", "consumption_gb": 43.5},
    {"timestamp": "2026-11-12 01:00:00", "consumption_gb": 48.1},
    {"timestamp": "2026-11-12 01:15:00", "consumption_gb": 52.3},
]

sample_data_with_nodes = [
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 45.2, "node": "Primary"},
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 12.3, "node": "Secondary-1"},
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 8.7, "node": "Secondary-2"},
    {"timestamp": "2026-11-12 00:30:00", "consumption_gb": 47.8, "node": "Primary"},
    {"timestamp": "2026-11-12 00:30:00", "consumption_gb": 11.9, "node": "Secondary-1"},
    {"timestamp": "2026-11-12 00:30:00", "consumption_gb": 9.1, "node": "Secondary-2"},
]

sample_data_with_sanctioned = [
    {"timestamp": "2026-11-12 00:15:00", "consumption_gb": 45.2, "sanctioned_gb": 50.0},
    {"timestamp": "2026-11-12 00:30:00", "consumption_gb": 52.3, "sanctioned_gb": 50.0},
    {"timestamp": "2026-11-12 00:45:00", "consumption_gb": 48.1, "sanctioned_gb": 50.0},
]

def test_analysis(analysis_type, payload):
    """Test a specific analysis type"""
    print(f"\n{'='*70}")
    print(f"Testing: {analysis_type}")
    print(f"{'='*70}")
    
    response = requests.post(
        API_URL,
        json=payload,
        headers=AUTH_HEADER
    )
    
    result = response.json()
    
    if result['status'] == 'success':
        print("✓ SUCCESS")
        print(f"Message: {result['message']}")
        print(f"Content keys: {list(result['content'].keys())}")
        print(f"Content preview:")
        print(json.dumps(result['content'], indent=2)[:500])
    else:
        print("✗ FAILED")
        print(f"Message: {result['message']}")
    
    return result['status'] == 'success'

def run_all_tests():
    """Run all 10 analysis types"""
    results = {}
    
    # 1. Consumption Summary
    results['consumption-summary'] = test_analysis('consumption-summary', {
        "analysis_type": "consumption-summary",
        "data": sample_data,
        "start_date": "2026-11-12",
        "end_date": "2026-11-22"
    })
    
    # 2. Detailed Analysis
    results['detailed-analysis'] = test_analysis('detailed-analysis', {
        "analysis_type": "detailed-analysis",
        "data": sample_data_with_nodes,
        "start_date": "2026-11-12",
        "end_date": "2026-11-22"
    })
    
    # 3. Fixed Share
    results['fixed-share'] = test_analysis('fixed-share', {
        "analysis_type": "fixed-share",
        "data": sample_data_with_sanctioned,
        "start_date": "2026-11-12",
        "end_date": "2026-11-22"
    })
    
    # 4. Ratio
    results['ratio'] = test_analysis('ratio', {
        "analysis_type": "ratio",
        "primary_data": sample_data[:3],
        "secondary_data": sample_data[2:],
        "start_date": "2026-11-12",
        "end_date": "2026-11-22"
    })
    
    # 5. Trend
    results['trend'] = test_analysis('trend', {
        "analysis_type": "trend",
        "data": sample_data,
        "start_date": "2026-11-12",
        "end_date": "2026-11-22"
    })
    
    # 6. Peaks
    results['peaks'] = test_analysis('peaks', {
        "analysis_type": "peaks",
        "data": sample_data,
        "start_date": "2026-11-12",
        "end_date": "2026-11-22"
    })
    
    # 7. Consistency
    results['consistency'] = test_analysis('consistency', {
        "analysis_type": "consistency",
        "data": sample_data,
        "start_date": "2026-11-12",
        "end_date": "2026-11-22"
    })
    
    # 8. Ranking
    results['ranking'] = test_analysis('ranking', {
        "analysis_type": "ranking",
        "data": sample_data_with_nodes,
        "start_date": "2026-11-12",
        "end_date": "2026-11-22"
    })
    
    # 9. Temporal
    results['temporal'] = test_analysis('temporal', {
        "analysis_type": "temporal",
        "data": sample_data,
        "start_date": "2026-11-12",
        "end_date": "2026-11-22"
    })
    
    # 10. Efficiency
    results['efficiency'] = test_analysis('efficiency', {
        "analysis_type": "efficiency",
        "data": sample_data_with_sanctioned,
        "start_date": "2026-11-12",
        "end_date": "2026-11-22"
    })
    
    # Summary
    print(f"\n{'='*70}")
    print("SUMMARY")
    print(f"{'='*70}")
    passed = sum(results.values())
    total = len(results)
    print(f"Passed: {passed}/{total}")
    
    for analysis_type, success in results.items():
        status = "✓" if success else "✗"
        print(f"  {status} {analysis_type}")

if __name__ == "__main__":
    print("Starting API tests...")
    print("Make sure the API is running: python api.py")
    
    try:
        run_all_tests()
    except requests.exceptions.ConnectionError:
        print("\n✗ ERROR: Could not connect to API")
        print("Make sure the API is running on http://localhost:5001")
