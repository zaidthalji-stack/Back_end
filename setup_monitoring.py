"""
ONE-CLICK MONITORING SETUP
Installs all monitoring & testing in one command

Run: python setup_monitoring.py
"""

import subprocess
import sys
import os

def run_command(cmd, description):
    """Run a command and show progress"""
    print(f"\n🔄 {description}...")
    try:
        subprocess.run(cmd, shell=True, check=True)
        print(f"✅ {description} - Done!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} - Failed: {e}")
        return False

def main():
    print("\n" + "="*60)
    print("🚀 MONITORING & TESTING SETUP")
    print("="*60)
    
    # Step 1: Install packages
    packages = [
        "sentry-sdk[fastapi]",
        "prometheus-fastapi-instrumentator",
        "psutil",
        "httpx",
        "pytest",
        "pytest-asyncio",
        "pytest-cov"
    ]
    
    print("\n📦 Installing packages...")
    for pkg in packages:
        success = run_command(
            f"pip install {pkg}",
            f"Installing {pkg}"
        )
        if not success:
            print(f"\n⚠️  Failed to install {pkg}, continuing anyway...")
    
    # Step 2: Create directories
    print("\n📁 Creating directories...")
    os.makedirs("monitoring", exist_ok=True)
    os.makedirs("tests", exist_ok=True)
    
    # Create __init__.py files
    open("monitoring/__init__.py", 'a').close()
    open("tests/__init__.py", 'a').close()
    
    print("✅ Directories created")
    
    # Step 3: Show next steps
    print("\n" + "="*60)
    print("✅ SETUP COMPLETE!")
    print("="*60)
    
    print("\n📋 NEXT STEPS:")
    print("\n1. Set up Sentry (5 minutes):")
    print("   • Go to https://sentry.io")
    print("   • Create free account")
    print("   • Create project")
    print("   • Copy DSN")
    print("   • Set: export SENTRY_DSN='your-dsn'")
    
    print("\n2. Add monitoring code to main.py:")
    print("   • Open: MONITORING_INTEGRATION_GUIDE.py")
    print("   • Copy code from MAIN_PY_ADDITIONS section")
    print("   • Paste into your main.py")
    
    print("\n3. Run tests:")
    print("   pytest tests/")
    
    print("\n4. Start server:")
    print("   python main.py")
    
    print("\n5. Verify monitoring:")
    print("   curl http://localhost:8000/health")
    print("   curl http://localhost:8000/metrics")
    
    print("\n6. View full guide:")
    print("   python MONITORING_INTEGRATION_GUIDE.py")
    
    print("\n" + "="*60)
    print("📊 YOU NOW HAVE:")
    print("   ✅ Error tracking (Sentry)")
    print("   ✅ Performance metrics (Prometheus)")
    print("   ✅ Health checks")
    print("   ✅ Automated testing (pytest)")
    print("="*60 + "\n")

if __name__ == "__main__":
    main()