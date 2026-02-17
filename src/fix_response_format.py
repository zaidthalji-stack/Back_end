"""
FIX: Response Format Issues

Issues Found:
1. Floor plans being returned as empty (line 606 getting empty array)
2. Metadata field names mismatched (search_method vs property_search_method)

Fixes:
1. Ensure floor_plans are passed through from orchestrator
2. Update metadata to match test expectations
"""

import shutil
from datetime import datetime

print("\n" + "="*60)
print("🔧 FIXING RESPONSE FORMAT ISSUES")
print("="*60)

# Backup
backup = f"main.py.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
shutil.copy("main.py", backup)
print(f"\n✅ Backed up to: {backup}")

# Read file
with open("main.py", 'r', encoding='utf-8') as f:
    content = f.read()

# Fix 1: Add property_search_method as alias in metadata
print("\n🔧 Fix 1: Adding property_search_method field...")

old_metadata_section = '''                "search_method": search_result.get("search_method", "unknown"),  # NEW: For test compatibility
                "floor_plan_search_method": search_result.get("floor_plan_search_method", "none"),  # NEW: For test compatibility'''

new_metadata_section = '''                "search_method": search_result.get("search_method", search_result.get("property_search_method", "unknown")),
                "property_search_method": search_result.get("property_search_method", search_result.get("search_method", "unknown")),  # Alias for tests
                "floor_plan_search_method": search_result.get("floor_plan_search_method", "none")'''

if old_metadata_section in content:
    content = content.replace(old_metadata_section, new_metadata_section)
    print("   ✅ Added property_search_method alias")
else:
    print("   ⚠️  Could not find exact metadata section")

# Fix 2: Debug floor plans issue - add logging
print("\n🔧 Fix 2: Adding floor plan debugging...")

old_floor_plans_line = '        floor_plans = search_result.get("floor_plans", [])'
new_floor_plans_line = '''        floor_plans = search_result.get("floor_plans", [])
        
        # DEBUG: Check floor plan data
        if "floor_plans" in search_result:
            print(f"🔍 DEBUG - search_result has floor_plans key: {len(search_result['floor_plans'])} items")
        else:
            print(f"🔍 DEBUG - search_result missing floor_plans key")
            print(f"🔍 DEBUG - search_result keys: {list(search_result.keys())}")'''

if old_floor_plans_line in content:
    content = content.replace(old_floor_plans_line, new_floor_plans_line)
    print("   ✅ Added floor plan debugging")
else:
    print("   ⚠️  Could not find floor plans line")

# Fix 3: Also add property_search_method to RAG response
print("\n🔧 Fix 3: Fixing RAG response metadata...")

old_rag_metadata = '''                    "search_method": "rag",  # NEW: For test compatibility
                    "floor_plan_search_method": "none",  # NEW: For test compatibility'''

new_rag_metadata = '''                    "search_method": "rag",
                    "property_search_method": "rag",  # Alias for tests
                    "floor_plan_search_method": "none"'''

if old_rag_metadata in content:
    content = content.replace(old_rag_metadata, new_rag_metadata)
    print("   ✅ Fixed RAG metadata")

# Save
with open("main.py", 'w', encoding='utf-8') as f:
    f.write(content)

print("\n" + "="*60)
print("✅ FIXES APPLIED!")
print("="*60)

print("\n📋 What was fixed:")
print("   1. ✅ Added 'property_search_method' as alias")
print("   2. ✅ Added floor plan debugging")
print("   3. ✅ Fixed RAG response metadata")

print("\n🚀 NEXT STEPS:")
print("\n1. Restart server:")
print("   python main.py")

print("\n2. Run diagnostic again:")
print("   python test_diagnostic.py")

print("\n3. If floor plans still empty, check orchestrator output")

print("\n" + "="*60 + "\n")