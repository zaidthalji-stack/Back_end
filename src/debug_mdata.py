"""
Debug: Print the exact structure of search_result from orchestrator
Add this temporarily to main.py to see what we're getting
"""

print("\n" + "="*60)
print("ADD THIS CODE TO main.py AFTER LINE 598")
print("(right after: search_result = await orchestrate_search(...))")
print("="*60)

debug_code = '''
        # DEBUG: Print orchestrator response structure
        print("\\n🔍 ORCHESTRATOR RESPONSE DEBUG:")
        print(f"   search_result keys: {list(search_result.keys())}")
        if 'metadata' in search_result and isinstance(search_result['metadata'], dict):
            print(f"   metadata keys: {list(search_result['metadata'].keys())}")
            print(f"   metadata contents: {search_result['metadata']}")
        print()
'''

print(debug_code)

print("\n" + "="*60)
print("INSTRUCTIONS:")
print("="*60)
print("1. Add the code above to main.py after line 598")
print("2. Restart server")
print("3. Make ONE search request")
print("4. Look at server logs to see metadata structure")
print("5. Share the output with me")
print("="*60 + "\n")