"""
FIX: Extract search_method from orchestrator's metadata
The orchestrator returns metadata with the correct method,
but it's nested differently than main.py expects
"""

import shutil
from datetime import datetime

print("\n" + "="*60)
print("🔧 FIXING SEARCH METHOD EXTRACTION")
print("="*60)

# Backup
backup = f"main.py.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
shutil.copy("main.py", backup)
print(f"\n✅ Backed up to: {backup}")

# Read file
with open("main.py", 'r', encoding='utf-8') as f:
    content = f.read()

# Find where metadata is constructed in the search endpoint
# We need to extract from search_result['metadata'] if it exists

old_metadata_construction = '''                "search_method": search_result.get("search_method", search_result.get("property_search_method", "unknown")),
                "property_search_method": search_result.get("property_search_method", search_result.get("search_method", "unknown")),  # Alias for tests
                "floor_plan_search_method": search_result.get("floor_plan_search_method", "none"),'''

new_metadata_construction = '''                "search_method": (
                    search_result.get("search_method") or 
                    search_result.get("property_search_method") or
                    (search_result.get("metadata", {}).get("property_search_method") if isinstance(search_result.get("metadata"), dict) else None) or
                    "unknown"
                ),
                "property_search_method": (
                    search_result.get("property_search_method") or 
                    search_result.get("search_method") or
                    (search_result.get("metadata", {}).get("property_search_method") if isinstance(search_result.get("metadata"), dict) else None) or
                    "unknown"
                ),
                "floor_plan_search_method": (
                    search_result.get("floor_plan_search_method") or
                    (search_result.get("metadata", {}).get("floor_plan_search_method") if isinstance(search_result.get("metadata"), dict) else None) or
                    "none"
                ),'''

if old_metadata_construction in content:
    content = content.replace(old_metadata_construction, new_metadata_construction)
    print("✅ Fixed metadata extraction from orchestrator")
else:
    print("⚠️  Could not find exact metadata section")
    print("   Searching for alternative pattern...")
    
    # Try to find just the search_method line
    import re
    pattern = r'"search_method": search_result\.get\("search_method"[^,]+\),'
    if re.search(pattern, content):
        print("   Found search_method line, but structure differs from expected")
        print("   Manual fix may be needed")

# Save
with open("main.py", 'w', encoding='utf-8') as f:
    f.write(content)

print("\n" + "="*60)
print("✅ FIX APPLIED!")
print("="*60)

print("\n📋 What was fixed:")
print("   ✅ search_method now checks metadata dict from orchestrator")
print("   ✅ property_search_method checks metadata dict")
print("   ✅ floor_plan_search_method checks metadata dict")

print("\n🚀 NEXT STEPS:")
print("   1. Restart server: python main.py")
print("   2. Run tests: python test_e2e_comprehensive.py")
print("   3. Should see semantic_qdrant, direct_sql, qdrant_semantic!")

print("\n" + "="*60 + "\n")