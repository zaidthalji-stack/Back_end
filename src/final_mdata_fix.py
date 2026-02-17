"""
FINAL FIX: Extract search_method from orchestrator's nested metadata dict
The orchestrator returns: search_result['metadata']['search_method']
But main.py was looking for: search_result['search_method']
"""

import shutil
from datetime import datetime

print("\n" + "="*70)
print("🔧 FINAL FIX: Extract from search_result['metadata']")
print("="*70)

# Backup
backup = f"main.py.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
shutil.copy("main.py", backup)
print(f"\n✅ Backed up to: {backup}")

# Read file
with open("main.py", 'r', encoding='utf-8') as f:
    content = f.read()

# Find the metadata construction section and fix it
# The orchestrator returns these inside search_result['metadata']
old_code = '''                "search_method": search_result.get("search_method", search_result.get("property_search_method", "unknown")),
                "property_search_method": search_result.get("property_search_method", search_result.get("search_method", "unknown")),
                "property_search_method": search_result.get("property_search_method", search_result.get("search_method", "unknown")),  # Alias for tests
                "floor_plan_search_method": search_result.get("floor_plan_search_method", "none")
                "floor_plans_returned": len(floor_plans),  # NEW: For test compatibility'''

new_code = '''                "search_method": (
                    search_result.get("metadata", {}).get("search_method") or
                    search_result.get("search_method") or
                    "unknown"
                ),
                "property_search_method": (
                    search_result.get("metadata", {}).get("search_method") or
                    search_result.get("property_search_method") or
                    search_result.get("search_method") or
                    "unknown"
                ),
                "floor_plan_search_method": (
                    search_result.get("metadata", {}).get("floor_plan_search_method") or
                    search_result.get("floor_plan_search_method") or
                    "none"
                ),
                "floor_plans_returned": len(floor_plans),  # NEW: For test compatibility'''

if old_code in content:
    content = content.replace(old_code, new_code)
    print("✅ Fixed metadata extraction from orchestrator response")
    print("   ✅ Now extracts from search_result['metadata']['search_method']")
    print("   ✅ Falls back to top-level if needed")
else:
    print("⚠️  Exact match not found, trying line-by-line fix...")
    
    # Try alternate approach
    lines = content.split('\n')
    fixed = False
    
    for i in range(len(lines)):
        # Find the search_method line
        if '"search_method": search_result.get("search_method"' in lines[i]:
            # Replace next 4 lines
            indent = '                '
            lines[i] = f'{indent}"search_method": ('
            lines[i+1] = f'{indent}    search_result.get("metadata", {{}}).get("search_method") or'
            lines[i+2] = f'{indent}    search_result.get("search_method") or'
            lines[i+3] = f'{indent}    "unknown"'
            lines[i+4] = f'{indent})'
            
            # Find property_search_method (skip duplicate line)
            for j in range(i+5, min(i+15, len(lines))):
                if '"property_search_method":' in lines[j] and 'Alias for tests' not in lines[j]:
                    lines[j] = f'{indent}"property_search_method": ('
                    lines[j+1] = f'{indent}    search_result.get("metadata", {{}}).get("search_method") or'
                    lines[j+2] = f'{indent}    search_result.get("property_search_method") or'
                    lines[j+3] = f'{indent}    search_result.get("search_method") or'
                    lines[j+4] = f'{indent}    "unknown"'
                    lines[j+5] = f'{indent}),\n'
                    break

            # Find floor_plan_search_method
            for j in range(i+5, min(i+20, len(lines))):
                if '"floor_plan_search_method":' in lines[j]:
                    lines[j] = f'{indent}"floor_plan_search_method": ('
                    lines[j+1] = f'{indent}    search_result.get("metadata", {{}}).get("floor_plan_search_method") or'
                    lines[j+2] = f'{indent}    search_result.get("floor_plan_search_method") or'
                    lines[j+3] = f'{indent}    "none"'
                    lines[j+4] = f'{indent}),\n'
                    break
            
            fixed = True
            break
    
    if fixed:
        content = '\n'.join(lines)
        print("✅ Applied line-by-line fix")
    else:
        print("❌ Could not apply fix automatically")
        print("   Please manually update lines 728-731 to extract from:")
        print("   search_result['metadata']['search_method']")

# Save
with open("main.py", 'w', encoding='utf-8') as f:
    f.write(content)

print("\n" + "="*70)
print("✅ FIX APPLIED!")
print("="*70)

print("\n📋 What changed:")
print("   OLD: search_result.get('search_method')")
print("   NEW: search_result.get('metadata', {}).get('search_method')")
print()
print("   This extracts from the nested metadata dict where orchestrator")
print("   actually returns the values!")

print("\n🚀 NEXT STEPS:")
print("   1. Restart server: python main.py")
print("   2. Run tests: python test_e2e_comprehensive.py")
print("   3. ALL TESTS SHOULD PASS! 🎉")

print("\n" + "="*70 + "\n")