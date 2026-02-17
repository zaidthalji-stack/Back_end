"""
Master Test Runner - Phase 3 Location Intelligence
Runs all test suites in sequence with detailed reporting
"""

import asyncio
import subprocess
import sys
import time
from datetime import datetime

TEST_SUITES = [
    {
        "name": "Integration Tests",
        "file": "test_location_integration.py",
        "description": "Basic location search functionality",
        "duration_estimate": "30s"
    },
    {
        "name": "Comprehensive Validation",
        "file": "test_location_comprehensive.py",
        "description": "Data accuracy and business logic validation",
        "duration_estimate": "2-3 min"
    },
    {
        "name": "Edge Cases",
        "file": "test_location_edge_cases.py",
        "description": "Error handling and boundary conditions",
        "duration_estimate": "3-5 min"
    },
    {
        "name": "Stress Testing",
        "file": "test_location_stress.py",
        "description": "Performance under load and consistency",
        "duration_estimate": "10-15 min"
    }
]


def print_header(text: str):
    """Print formatted header"""
    print("\n" + "="*70)
    print(f"  {text}")
    print("="*70)


def print_section(text: str):
    """Print formatted section"""
    print("\n" + "-"*70)
    print(f"  {text}")
    print("-"*70)


def run_test_suite(suite: dict) -> dict:
    """Run a single test suite"""
    
    print_section(f"Running: {suite['name']}")
    print(f"Description: {suite['description']}")
    print(f"Estimated duration: {suite['duration_estimate']}")
    print(f"File: {suite['file']}")
    print()
    
    start_time = time.time()
    
    try:
        # Run the test file
        result = subprocess.run(
            [sys.executable, suite['file']],
            capture_output=True,
            text=True,
            timeout=1200  # 20 minute timeout
        )
        
        duration = time.time() - start_time
        
        # Determine if passed based on output
        passed = result.returncode == 0
        
        # Print output
        if result.stdout:
            print(result.stdout)
        
        if result.stderr and result.returncode != 0:
            print("STDERR:")
            print(result.stderr)
        
        return {
            "name": suite['name'],
            "file": suite['file'],
            "passed": passed,
            "duration": duration,
            "returncode": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr
        }
        
    except subprocess.TimeoutExpired:
        duration = time.time() - start_time
        print(f"\n⚠️ TEST TIMEOUT after {duration:.1f}s")
        return {
            "name": suite['name'],
            "file": suite['file'],
            "passed": False,
            "duration": duration,
            "error": "Timeout"
        }
    except Exception as e:
        duration = time.time() - start_time
        print(f"\n❌ TEST ERROR: {str(e)}")
        return {
            "name": suite['name'],
            "file": suite['file'],
            "passed": False,
            "duration": duration,
            "error": str(e)
        }


def print_summary(results: list):
    """Print final test summary"""
    
    print_header("FINAL TEST SUMMARY")
    
    total_duration = sum(r['duration'] for r in results)
    passed = sum(1 for r in results if r['passed'])
    failed = len(results) - passed
    
    print(f"\n📊 Results:")
    print(f"   Total test suites: {len(results)}")
    print(f"   ✅ Passed: {passed}")
    print(f"   ❌ Failed: {failed}")
    print(f"   ⏱️  Total duration: {total_duration/60:.1f} minutes")
    
    print(f"\n📋 Suite Details:")
    for result in results:
        status = "✅ PASSED" if result['passed'] else "❌ FAILED"
        duration_str = f"{result['duration']:.1f}s"
        print(f"   {status} {result['name']:30s} ({duration_str:>8s})")
        
        if not result['passed']:
            if 'error' in result:
                print(f"      Error: {result['error']}")
            elif result.get('returncode') != 0:
                print(f"      Return code: {result['returncode']}")
    
    # Overall verdict
    print()
    if failed == 0:
        print("🎉 " + "="*66)
        print("   ALL TESTS PASSED! Phase 3 is production-ready.")
        print("="*70)
    else:
        print("⚠️  " + "="*66)
        print("   SOME TESTS FAILED. Review issues before production deployment.")
        print("="*70)
    
    return failed == 0


def check_server_running():
    """Check if the backend server is running"""
    
    import aiohttp
    
    async def ping():
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get("http://localhost:8000/health", timeout=aiohttp.ClientTimeout(total=5)) as response:
                    return response.status == 200 or response.status == 503
        except:
            return False
    
    return asyncio.run(ping())


def main():
    """Main test runner"""
    
    print_header("PHASE 3 LOCATION INTELLIGENCE - COMPREHENSIVE TEST SUITE")
    print(f"\nStarted at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Python: {sys.version.split()[0]}")
    print(f"Working directory: {sys.argv[0]}")
    
    # Check if server is running
    print("\n🔍 Checking backend server...")
    if not check_server_running():
        print("❌ Backend server is not running!")
        print("   Please start the server first: python main.py")
        print("   Then run this test suite again.")
        return False
    print("✅ Backend server is running")
    
    # Ask user which tests to run
    print("\n" + "="*70)
    print("Available test suites:")
    for i, suite in enumerate(TEST_SUITES, 1):
        print(f"  {i}. {suite['name']}")
        print(f"     {suite['description']}")
        print(f"     Duration: {suite['duration_estimate']}")
        print()
    
    print("Options:")
    print("  - Enter numbers separated by spaces (e.g., '1 2 3') to run specific tests")
    print("  - Enter 'all' to run all tests")
    print("  - Enter 'quick' to run only integration tests")
    print("  - Enter 'skip-stress' to run all except stress tests")
    
    choice = input("\nYour choice: ").strip().lower()
    
    # Determine which tests to run
    selected_suites = []
    
    if choice == 'all':
        selected_suites = TEST_SUITES
    elif choice == 'quick':
        selected_suites = [TEST_SUITES[0]]
    elif choice == 'skip-stress':
        selected_suites = TEST_SUITES[:3]
    else:
        try:
            indices = [int(x) - 1 for x in choice.split()]
            selected_suites = [TEST_SUITES[i] for i in indices if 0 <= i < len(TEST_SUITES)]
        except:
            print("❌ Invalid input. Running all tests by default.")
            selected_suites = TEST_SUITES
    
    if not selected_suites:
        print("❌ No valid test suites selected")
        return False
    
    print(f"\n✅ Running {len(selected_suites)} test suite(s)")
    
    # Run selected test suites
    results = []
    start_time = time.time()
    
    for i, suite in enumerate(selected_suites, 1):
        print(f"\n[{i}/{len(selected_suites)}]")
        result = run_test_suite(suite)
        results.append(result)
        
        # Small delay between test suites
        if i < len(selected_suites):
            print("\n⏸️  Pausing 5 seconds before next suite...")
            time.sleep(5)
    
    total_duration = time.time() - start_time
    
    # Print summary
    success = print_summary(results)
    
    print(f"\nCompleted at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Total time: {total_duration/60:.1f} minutes")
    
    return success


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)