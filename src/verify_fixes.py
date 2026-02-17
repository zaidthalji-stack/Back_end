"""
Final Verification and Fix Script
Run from src directory to verify all fixes are applied
"""

print("="*70)
print("FINAL VERIFICATION AND FIX")
print("="*70)

# Check 1: main.py input validation
print("\n1. Checking main.py input validation...")
with open('main.py', 'r', encoding='utf-8') as f:
    main_content = f.read()
    
has_empty_check = "Search query cannot be empty" in main_content
has_coord_check = "Invalid latitude" in main_content

if has_empty_check and has_coord_check:
    print("   ✅ Input validation present")
else:
    print("   ❌ Input validation missing")

# Check 2: main.py tuple handling
print("\n2. Checking main.py tuple handling...")
has_tuple_handling = "isinstance(detected, tuple)" in main_content

if has_tuple_handling:
    print("   ✅ Tuple handling present")
else:
    print("   ⚠️ Tuple handling missing - applying fix...")
    
    # Find the language detection code
    if 'source_language = translation_engine.detect_language(request.text)' in main_content:
        # Apply fix
        old_pattern = '''source_language = translation_engine.detect_language(request.text)
            print(f"🌍 Detected language: {source_language}")'''
        
        new_pattern = '''detected = translation_engine.detect_language(request.text)
            # Handle tuple return (language, confidence)
            if isinstance(detected, tuple):
                source_language, confidence = detected
                print(f"🌍 Detected language: {source_language} (confidence: {confidence:.2f})")
            else:
                source_language = detected
                print(f"🌍 Detected language: {source_language}")'''
        
        main_content = main_content.replace(old_pattern, new_pattern)
        
        with open('main.py', 'w', encoding='utf-8') as f:
            f.write(main_content)
        
        print("   ✅ Applied tuple handling fix")
    else:
        print("   ⚠️ Cannot find language detection code - may use different pattern")

# Check 3: translation.py returns tuple
print("\n3. Checking translation.py detect_language...")
with open('nodes/translation.py', 'r', encoding='utf-8') as f:
    trans_content = f.read()

has_tuple_return = ("-> tuple:" in trans_content or "-> Tuple[str, float]:" in trans_content)
has_mixed_language = "Mixed language detected" in trans_content

if has_tuple_return:
    print("   ✅ Returns tuple")
else:
    print("   ❌ Does not return tuple")

if has_mixed_language:
    print("   ✅ Mixed language handling present")
else:
    print("   ❌ Mixed language handling missing")

# Check 4: translation.py handles tuple input
print("\n4. Checking translation.py translate_query_to_english...")
has_tuple_input = "isinstance(source_lang, tuple)" in trans_content

if has_tuple_input:
    print("   ✅ Handles tuple input")
else:
    print("   ❌ Does not handle tuple input")

# Check 5: stress test timeout
print("\n5. Checking stress test timeout...")
with open('Test_location_stress.py', 'r', encoding='utf-8') as f:
    stress_content = f.read()

has_60s_timeout = "total=60" in stress_content

if has_60s_timeout:
    print("   ✅ Timeout set to 60s")
else:
    print("   ❌ Timeout not 60s")

# Summary
print("\n" + "="*70)
print("SUMMARY")
print("="*70)

checks = [
    ("Input validation", has_empty_check and has_coord_check),
    ("Tuple handling (main.py)", "isinstance(detected, tuple)" in main_content),  # Re-check after fix
    ("Tuple return (translation.py)", has_tuple_return),
    ("Mixed language handling", has_mixed_language),
    ("Tuple input handling", has_tuple_input),
    ("Stress test timeout", has_60s_timeout)
]

passed = sum(1 for _, check in checks if check)
total = len(checks)

for name, result in checks:
    status = "✅" if result else "❌"
    print(f"{status} {name}")

print(f"\nPassed: {passed}/{total}")

if passed == total:
    print("\n🎉 ALL FIXES VERIFIED!")
    print("\nReady to test:")
    print("1. Restart server: taskkill /F /IM python.exe && python main.py")
    print("2. Run edge cases: cd .. && python test_location_edge_cases.py")
    print("3. Run stress test: cd src && python Test_location_stress.py")
else:
    print(f"\n⚠️ {total - passed} check(s) failed")
    print("\nManual fixes may be needed. Check MANUAL_FIXES.py for details.")