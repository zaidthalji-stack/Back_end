"""
Apply ONLY the metadata extraction fix to main.py
Fixes lines 728-732 to extract from nested metadata dict
"""

# Read the current main.py in the same directory
with open('main.py', 'r', encoding='utf-8') as f:
    content = f.read()

# The broken section
old_code = '''                "search_method": search_result.get("search_method", search_result.get("property_search_method", "unknown")),
                "property_search_method": search_result.get("property_search_method", search_result.get("search_method", "unknown")),
                "property_search_method": search_result.get("property_search_method", search_result.get("search_method", "unknown")),  # Alias for tests
                "floor_plan_search_method": search_result.get("floor_plan_search_method", "none")
                "floor_plans_returned": len(floor_plans),  # NEW: For test compatibility'''

# The fixed section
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
                "floor_plan_search_method": str(
                    search_result.get("metadata", {}).get("floor_plan_search_method") or
                    search_result.get("floor_plan_search_method") or
                    "none"
                ).lower(),
                "floor_plans_returned": len(floor_plans),  # NEW: For test compatibility'''

# Apply fix
if old_code in content:
    content = content.replace(old_code, new_code)
    print("✅ Applied metadata extraction fix")
    
    # Backup first
    import shutil
    from datetime import datetime
    backup = f"main.py.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    shutil.copy("main.py", backup)
    print(f"✅ Backed up to: {backup}")
    
    # Write fixed version
    with open('main.py', 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("\n✅ Fixed main.py written!")
    print("\n🚀 Now run:")
    print("   python main.py")
    print("   python test_e2e_comprehensive.py")
else:
    print("❌ Could not find exact match to replace")
    print("\n⚠️  The code might have already been fixed or is different.")
    print("\nLet me check what's on lines 728-732...")
    
    lines = content.split('\n')
    print("\nLines 728-732:")
    for i in range(727, min(733, len(lines))):
        print(f"{i+1}: {lines[i]}")