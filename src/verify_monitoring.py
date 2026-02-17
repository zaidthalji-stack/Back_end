"""
QUICK VERIFICATION SCRIPT
=========================
Run this to verify monitoring is working correctly

Usage: python verify_monitoring.py
"""

import requests
import time
import sys
from typing import Dict, Any


BASE_URL = "http://localhost:8000"
COLORS = {
    'green': '\033[92m',
    'red': '\033[91m',
    'yellow': '\033[93m',
    'blue': '\033[94m',
    'reset': '\033[0m'
}


def print_status(message: str, status: str):
    """Print colored status message"""
    color = COLORS.get(status, COLORS['reset'])
    reset = COLORS['reset']
    symbol = {
        'success': '✅',
        'fail': '❌',
        'warning': '⚠️',
        'info': 'ℹ️'
    }.get(status, '•')
    
    print(f"{color}{symbol} {message}{reset}")


def test_endpoint(name: str, url: str, method: str = "GET", json_data: Dict = None) -> Dict[str, Any]:
    """Test an endpoint and return results"""
    try:
        if method == "GET":
            response = requests.get(url, timeout=5)
        else:
            response = requests.post(url, json=json_data, timeout=5)
        
        return {
            'success': response.status_code < 400,
            'status_code': response.status_code,
            'data': response.json() if response.headers.get('content-type', '').startswith('application/json') else None
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }


def main():
    print("\n" + "="*60)
    print("🔍 XPLORA SEARCH ENGINE - MONITORING VERIFICATION")
    print("="*60 + "\n")
    
    # Test 1: Server running
    print_status("Testing if server is running...", 'info')
    result = test_endpoint("Health Check", f"{BASE_URL}/health")
    
    if not result['success']:
        print_status("Server is not running or not accessible", 'fail')
        print_status(f"Error: {result.get('error', 'Unknown error')}", 'fail')
        print_status("Start server with: python main.py", 'info')
        sys.exit(1)
    
    print_status("Server is running", 'success')
    
    # Test 2: Check version
    data = result['data']
    version = data.get('version', 'unknown')
    print_status(f"Server version: {version}", 'info')
    
    # Test 3: Check monitoring status
    print("\n" + "-"*60)
    print_status("Checking monitoring status...", 'info')
    
    monitoring = data.get('monitoring')
    if not monitoring:
        print_status("Monitoring module not integrated yet", 'warning')
        print_status("Follow MONITORING_INTEGRATION_GUIDE.txt to add monitoring", 'info')
    else:
        # Check Sentry
        sentry = monitoring.get('sentry', {})
        if sentry.get('enabled'):
            print_status(f"Sentry: ENABLED (env: {sentry.get('environment')})", 'success')
        else:
            print_status("Sentry: DISABLED", 'warning')
            if not sentry.get('configured'):
                print_status("  Set SENTRY_DSN in .env to enable", 'info')
        
        # Check Prometheus
        prometheus = monitoring.get('prometheus', {})
        if prometheus.get('enabled'):
            print_status("Prometheus: ENABLED", 'success')
        else:
            print_status("Prometheus: DISABLED", 'warning')
            print_status("  Set PROMETHEUS_ENABLED=true in .env to enable", 'info')
    
    # Test 4: Check metrics endpoint
    print("\n" + "-"*60)
    print_status("Testing metrics endpoint...", 'info')
    
    metrics_result = test_endpoint("Metrics", f"{BASE_URL}/metrics")
    if metrics_result['success'] and metrics_result.get('data', {}).get('error'):
        print_status("Metrics endpoint exists but monitoring disabled", 'warning')
    elif metrics_result['success']:
        print_status("Metrics endpoint: WORKING", 'success')
        print_status("View metrics at: http://localhost:8000/metrics", 'info')
    else:
        print_status("Metrics endpoint not found", 'warning')
        print_status("Add metrics endpoint to main.py", 'info')
    
    # Test 5: Check dependencies
    print("\n" + "-"*60)
    print_status("Checking dependencies...", 'info')
    
    deps = data.get('dependencies', {})
    for dep_name, dep_info in deps.items():
        status = dep_info.get('status', 'unknown')
        latency = dep_info.get('latency_ms', 0)
        
        if status == 'healthy' or status == 'configured':
            print_status(f"{dep_name}: {status} ({latency:.0f}ms)", 'success')
        elif status == 'degraded':
            print_status(f"{dep_name}: {status}", 'warning')
        else:
            print_status(f"{dep_name}: {status}", 'fail')
    
    # Test 6: Quick search test
    print("\n" + "-"*60)
    print_status("Testing search endpoint...", 'info')
    
    search_data = {
        "text": "test query",
        "session_id": "verification-test"
    }
    search_result = test_endpoint("Search", f"{BASE_URL}/search", "POST", search_data)
    
    if search_result['success']:
        print_status("Search endpoint: WORKING", 'success')
        result_data = search_result.get('data', {})
        if result_data:
            prop_count = len(result_data.get('properties', []))
            print_status(f"  Returned {prop_count} properties", 'info')
    else:
        status_code = search_result.get('status_code')
        if status_code == 500:
            print_status("Search endpoint exists but returned error (may need DB)", 'warning')
        else:
            print_status("Search endpoint: FAILED", 'fail')
    
    # Test 7: Markets endpoint
    print("\n" + "-"*60)
    print_status("Testing markets endpoint...", 'info')
    
    markets_result = test_endpoint("Markets", f"{BASE_URL}/markets")
    if markets_result['success']:
        print_status("Markets endpoint: WORKING", 'success')
        markets_data = markets_result.get('data', {})
        cities = markets_data.get('supported_cities', [])
        print_status(f"  Supported cities: {', '.join(cities)}", 'info')
    else:
        print_status("Markets endpoint: FAILED", 'fail')
    
    # Summary
    print("\n" + "="*60)
    print_status("VERIFICATION COMPLETE", 'success')
    print("="*60)
    
    print("\n📋 Next Steps:")
    if not monitoring:
        print("  1. Follow MONITORING_INTEGRATION_GUIDE.txt to add monitoring")
        print("  2. Update .env with SENTRY_DSN and enable monitoring")
        print("  3. Run this script again to verify")
    elif not monitoring.get('sentry', {}).get('enabled'):
        print("  1. Set SENTRY_ENABLED=true in .env")
        print("  2. Set SENTRY_DSN=your-dsn-here in .env")
        print("  3. Restart server and run this script again")
    elif not monitoring.get('prometheus', {}).get('enabled'):
        print("  1. Set PROMETHEUS_ENABLED=true in .env")
        print("  2. Restart server")
        print("  3. View metrics at http://localhost:8000/metrics")
    else:
        print("  ✅ All monitoring features are enabled!")
        print("  • View metrics: http://localhost:8000/metrics")
        print("  • Check Sentry dashboard for errors")
        print("  • Run tests: pytest test_main.py -v")
    
    print("\n")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nVerification cancelled by user")
        sys.exit(0)