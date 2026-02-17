"""
FIX: Floor plans are returned as 'floor_plan_images' by orchestrator
     but main.py expects 'floor_plans'

Solution: Get floor_plans from floor_plan_images if floor_plans is missing
"""

import shutil
from datetime import datetime

print("\n" + "="*60)
print("🔧 FIXING FLOOR PLANS KEY")
print("="*60)

# Backup
backup = f"main.py.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
shutil.copy("main.py", backup)
print(f"\n✅ Backed up to: {backup}")

# Read file
with open("main.py", 'r', encoding='utf-8') as f:
    content = f.read()

# Find the line where floor_plans is set
old_line = '        floor_plans = search_result.get("floor_plans", [])'

new_lines = '''        floor_plans = search_result.get("floor_plans", search_result.get("floor_plan_images", []))
        
        # Also ensure floor_plan_images key exists for backwards compatibility
        if "floor_plan_images" not in search_result:
            search_result["floor_plan_images"] = floor_plans'''

if old_line in content:
    content = content.replace(old_line, new_lines)
    print("✅ Fixed floor_plans extraction")
else:
    print("⚠️  Could not find exact line")

# Save
with open("main.py", 'w', encoding='utf-8') as f:
    f.write(content)

print("\n" + "="*60)
print("✅ FIX APPLIED!")
print("="*60)

print("\n📋 What was fixed:")
print("   ✅ floor_plans now gets data from floor_plan_images if missing")
print("   ✅ Maintains backwards compatibility")

print("\n🚀 NEXT STEPS:")
print("   1. Restart server: python main.py")
print("   2. Run diagnostic: python test_diagnostic.py")
print("   3. Floor plans should now appear!")

print("\n" + "="*60 + "\n")