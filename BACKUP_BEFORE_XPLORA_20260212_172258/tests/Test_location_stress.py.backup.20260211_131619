"""
Stress Testing & Performance Validation
Tests system behavior under load, memory usage, and response time consistency
"""

import asyncio
import aiohttp
import time
import statistics
from typing import List, Dict, Any
import psutil
import os

BASE_URL = "http://localhost:8000"

# Stress test scenarios
STRESS_SCENARIOS = [
    {
        "name": "Light Load (10 req/s for 30s)",
        "requests_per_second": 10,
        "duration_seconds": 30,
        "expected_success_rate": 0.95
    },
    {
        "name": "Medium Load (25 req/s for 60s)",
        "requests_per_second": 25,
        "duration_seconds": 60,
        "expected_success_rate": 0.90
    },
    {
        "name": "Heavy Load (50 req/s for 30s)",
        "requests_per_second": 50,
        "duration_seconds": 30,
        "expected_success_rate": 0.85
    },
    {
        "name": "Spike Test (100 req/s for 10s)",
        "requests_per_second": 100,
        "duration_seconds": 10,
        "expected_success_rate": 0.80
    }
]

# Test queries (realistic variety)
TEST_QUERIES = [
    "2 bedroom apartment in Dubai Marina",
    "apartments within 2km of Dubai Mall",
    "properties 15 minutes from Downtown",
    "3 bedroom villa near JBR",
    "properties near me",
    "apartments under 100000 AED in Business Bay",
    "corner unit with balcony near Burj Khalifa",
    "1 bedroom furnished apartment in DIFC",
    "properties within 5km of Palm Jumeirah",
    "villas 20 minutes walking from Marina"
]


class StressTester:
    def __init__(self, base_url: str = BASE_URL):
        self.base_url = base_url
        self.results = []
        self.process = psutil.Process(os.getpid())
        
    async def single_request(
        self,
        session: aiohttp.ClientSession,
        query: str,
        request_id: int
    ) -> Dict[str, Any]:
        """Execute a single search request and track metrics"""
        
        start_time = time.time()
        result = {
            "request_id": request_id,
            "query": query,
            "success": False,
            "status_code": None,
            "response_time_ms": 0,
            "properties_count": 0,
            "error": None
        }
        
        try:
            payload = {
                "text": query,
                "session_id": f"stress-{request_id}",
                "user_location": {"latitude": 25.0812, "longitude": 55.1448}
            }
            
            async with session.post(
                f"{self.base_url}/search",
                json=payload,
                timeout=aiohttp.ClientTimeout(total=60)
            ) as response:
                result["status_code"] = response.status
                result["response_time_ms"] = round((time.time() - start_time) * 1000, 2)
                
                if response.status == 200:
                    data = await response.json()
                    result["success"] = True
                    result["properties_count"] = len(data.get("properties", []))
                else:
                    result["error"] = f"HTTP {response.status}"
                    
        except asyncio.TimeoutError:
            result["response_time_ms"] = round((time.time() - start_time) * 1000, 2)
            result["error"] = "Timeout (>30s)"
        except Exception as e:
            result["response_time_ms"] = round((time.time() - start_time) * 1000, 2)
            result["error"] = str(e)
        
        return result
    
    async def run_stress_scenario(
        self,
        scenario: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Run a single stress test scenario"""
        
        name = scenario["name"]
        rps = scenario["requests_per_second"]
        duration = scenario["duration_seconds"]
        expected_success = scenario["expected_success_rate"]
        
        print(f"\n{'='*60}")
        print(f"🔥 {name}")
        print(f"{'='*60}")
        print(f"Rate: {rps} req/s")
        print(f"Duration: {duration}s")
        print(f"Total requests: {rps * duration}")
        print(f"Expected success: {expected_success*100}%")
        
        results = []
        request_id = 0
        start_time = time.time()
        
        # Track system resources
        initial_memory = self.process.memory_info().rss / 1024 / 1024  # MB
        memory_samples = [initial_memory]
        
        async with aiohttp.ClientSession() as session:
            while (time.time() - start_time) < duration:
                batch_start = time.time()
                
                # Create batch of requests
                tasks = []
                for _ in range(rps):
                    query = TEST_QUERIES[request_id % len(TEST_QUERIES)]
                    tasks.append(self.single_request(session, query, request_id))
                    request_id += 1
                
                # Execute batch concurrently
                batch_results = await asyncio.gather(*tasks, return_exceptions=True)
                
                # Process results
                for result in batch_results:
                    if isinstance(result, Exception):
                        results.append({
                            "success": False,
                            "error": str(result),
                            "response_time_ms": 0
                        })
                    else:
                        results.append(result)
                
                # Sample memory
                current_memory = self.process.memory_info().rss / 1024 / 1024
                memory_samples.append(current_memory)
                
                # Wait for next second
                elapsed = time.time() - batch_start
                if elapsed < 1.0:
                    await asyncio.sleep(1.0 - elapsed)
                
                # Progress update
                progress = (time.time() - start_time) / duration * 100
                print(f"   Progress: {progress:.1f}% | Requests: {len(results)}", end='\r')
        
        print()  # New line after progress
        
        # Calculate metrics
        total_requests = len(results)
        successful_requests = sum(1 for r in results if r["success"])
        failed_requests = total_requests - successful_requests
        success_rate = successful_requests / total_requests if total_requests > 0 else 0
        
        response_times = [r["response_time_ms"] for r in results if r["success"]]
        
        if response_times:
            avg_response = statistics.mean(response_times)
            median_response = statistics.median(response_times)
            p95_response = sorted(response_times)[int(len(response_times) * 0.95)]
            p99_response = sorted(response_times)[int(len(response_times) * 0.99)]
            max_response = max(response_times)
            min_response = min(response_times)
        else:
            avg_response = median_response = p95_response = p99_response = max_response = min_response = 0
        
        memory_increase = max(memory_samples) - initial_memory
        
        # Determine if passed
        passed = success_rate >= expected_success and avg_response < 20000  # 20s threshold
        
        result_summary = {
            "name": name,
            "passed": passed,
            "total_requests": total_requests,
            "successful_requests": successful_requests,
            "failed_requests": failed_requests,
            "success_rate": success_rate,
            "avg_response_ms": round(avg_response, 2),
            "median_response_ms": round(median_response, 2),
            "p95_response_ms": round(p95_response, 2),
            "p99_response_ms": round(p99_response, 2),
            "max_response_ms": round(max_response, 2),
            "min_response_ms": round(min_response, 2),
            "memory_increase_mb": round(memory_increase, 2),
            "initial_memory_mb": round(initial_memory, 2),
            "peak_memory_mb": round(max(memory_samples), 2)
        }
        
        # Print results
        print(f"\n📊 Results:")
        print(f"   Total requests: {total_requests}")
        print(f"   Successful: {successful_requests} ({success_rate*100:.1f}%)")
        print(f"   Failed: {failed_requests}")
        print(f"\n⚡ Response Times:")
        print(f"   Avg: {avg_response:.2f}ms")
        print(f"   Median: {median_response:.2f}ms")
        print(f"   P95: {p95_response:.2f}ms")
        print(f"   P99: {p99_response:.2f}ms")
        print(f"   Min: {min_response:.2f}ms")
        print(f"   Max: {max_response:.2f}ms")
        print(f"\n💾 Memory:")
        print(f"   Initial: {initial_memory:.2f} MB")
        print(f"   Peak: {max(memory_samples):.2f} MB")
        print(f"   Increase: {memory_increase:.2f} MB")
        
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"\n{status}")
        
        if not passed:
            if success_rate < expected_success:
                print(f"   ⚠️ Success rate below threshold: {success_rate*100:.1f}% < {expected_success*100}%")
            if avg_response >= 20000:
                print(f"   ⚠️ Average response time too high: {avg_response:.2f}ms")
        
        return result_summary
    
    async def run_consistency_test(self) -> Dict[str, Any]:
        """Test response time consistency over extended period"""
        
        print(f"\n{'='*60}")
        print(f"⏱️ CONSISTENCY TEST (5 minutes)")
        print(f"{'='*60}")
        
        query = "2 bedroom apartment in Dubai Marina"
        duration = 300  # 5 minutes
        interval = 10  # Test every 10 seconds
        
        results = []
        start_time = time.time()
        
        async with aiohttp.ClientSession() as session:
            iteration = 0
            while (time.time() - start_time) < duration:
                result = await self.single_request(session, query, iteration)
                results.append(result)
                
                elapsed = int(time.time() - start_time)
                print(f"   {elapsed}s: {result['response_time_ms']:.2f}ms | Status: {result['status_code']}", end='\r')
                
                iteration += 1
                await asyncio.sleep(interval)
        
        print()  # New line
        
        # Calculate consistency metrics
        response_times = [r["response_time_ms"] for r in results if r["success"]]
        
        if len(response_times) > 1:
            avg = statistics.mean(response_times)
            stdev = statistics.stdev(response_times)
            cv = (stdev / avg) * 100 if avg > 0 else 0  # Coefficient of variation
        else:
            avg = stdev = cv = 0
        
        successful = sum(1 for r in results if r["success"])
        
        print(f"\n📊 Consistency Metrics:")
        print(f"   Total tests: {len(results)}")
        print(f"   Successful: {successful}")
        print(f"   Avg response: {avg:.2f}ms")
        print(f"   Std dev: {stdev:.2f}ms")
        print(f"   Coefficient of variation: {cv:.2f}%")
        
        # Good consistency if CV < 50%
        passed = cv < 50 and (successful / len(results)) > 0.90
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"\n{status}")
        
        return {
            "name": "Consistency Test",
            "passed": passed,
            "total_tests": len(results),
            "successful_tests": successful,
            "avg_response_ms": round(avg, 2),
            "stdev_ms": round(stdev, 2),
            "coefficient_of_variation": round(cv, 2)
        }
    
    async def run_all_tests(self):
        """Run all stress tests"""
        
        print("\n" + "="*60)
        print("💪 STRESS TESTING & PERFORMANCE VALIDATION")
        print("="*60)
        print(f"Testing: {self.base_url}")
        
        all_results = []
        
        # Run stress scenarios
        for scenario in STRESS_SCENARIOS:
            result = await self.run_stress_scenario(scenario)
            all_results.append(result)
            
            # Cool down between tests
            print("\n⏸️  Cooling down for 10 seconds...")
            await asyncio.sleep(10)
        
        # Run consistency test
        consistency_result = await self.run_consistency_test()
        all_results.append(consistency_result)
        
        # Final summary
        self._print_final_summary(all_results)
    
    def _print_final_summary(self, results: List[Dict[str, Any]]):
        """Print final test summary"""
        
        print("\n" + "="*60)
        print("📊 FINAL SUMMARY")
        print("="*60)
        
        passed = sum(1 for r in results if r["passed"])
        failed = len(results) - passed
        
        print(f"Total scenarios: {len(results)}")
        print(f"✅ Passed: {passed}")
        print(f"❌ Failed: {failed}")
        
        if failed == 0:
            print("\n🎉 ALL STRESS TESTS PASSED!")
            print("   System is production-ready under load")
        else:
            print("\n⚠️ SOME TESTS FAILED")
            print("   Failed scenarios:")
            for r in results:
                if not r["passed"]:
                    print(f"   - {r['name']}")


if __name__ == "__main__":
    tester = StressTester()
    asyncio.run(tester.run_all_tests())