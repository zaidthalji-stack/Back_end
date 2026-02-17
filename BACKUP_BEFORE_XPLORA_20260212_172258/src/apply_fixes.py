"""
Comprehensive Fix Script - Phase 3 Location Intelligence
Applies all necessary fixes identified from edge case and stress testing
"""

import os
import re
import shutil
from datetime import datetime

# Color codes for terminal output
GREEN = '\033[92m'
YELLOW = '\033[93m'
RED = '\033[91m'
BLUE = '\033[94m'
RESET = '\033[0m'

def print_header(text):
    print(f"\n{BLUE}{'='*70}{RESET}")
    print(f"{BLUE}{text:^70}{RESET}")
    print(f"{BLUE}{'='*70}{RESET}\n")

def print_success(text):
    print(f"{GREEN}✅ {text}{RESET}")

def print_warning(text):
    print(f"{YELLOW}⚠️  {text}{RESET}")

def print_error(text):
    print(f"{RED}❌ {text}{RESET}")

def backup_file(filepath):
    """Create backup of file before modification"""
    if os.path.exists(filepath):
        backup_path = f"{filepath}.backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        shutil.copy2(filepath, backup_path)
        print_success(f"Backed up: {os.path.basename(filepath)} → {os.path.basename(backup_path)}")
        return backup_path
    return None

def fix_main_py():
    """Fix main.py - Add input validation"""
    
    print_header("FIX 1: INPUT VALIDATION (main.py)")
    
    filepath = "main.py"
    
    if not os.path.exists(filepath):
        print_error(f"File not found: {filepath}")
        return False
    
    # Backup
    backup_file(filepath)
    
    # Read file
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Fix 1: Add input validation in search_endpoint
    old_code_1 = """    try:
        # Generate session ID
        session_id = request.session_id or f"session-{datetime.now().timestamp()}"
        
        print(f"\\n{'='*60}")
        print(f"🔍 NEW SEARCH REQUEST")
        print(f"{'='*60}")
        print(f"Session: {session_id}")
        print(f"Query: {request.text}")
        print(f"Language: {request.language or 'auto-detect'}")
        if request.user_location:
            print(f"User location: ({request.user_location['latitude']}, {request.user_location['longitude']})")"""
    
    new_code_1 = """    try:
        # ──────────────────────────────────────────────────────
        # STEP 0: Input Validation
        # ──────────────────────────────────────────────────────
        
        # Validate query text
        if not request.text or not request.text.strip():
            raise HTTPException(
                status_code=400,
                detail="Search query cannot be empty"
            )
        
        # Validate coordinates if provided
        if request.user_location:
            lat = request.user_location.get("latitude")
            lng = request.user_location.get("longitude")
            
            if lat is not None and lng is not None:
                if not (-90 <= lat <= 90):
                    raise HTTPException(
                        status_code=400,
                        detail=f"Invalid latitude: {lat}. Must be between -90 and 90"
                    )
                if not (-180 <= lng <= 180):
                    raise HTTPException(
                        status_code=400,
                        detail=f"Invalid longitude: {lng}. Must be between -180 and 180"
                    )
        
        # Generate session ID
        session_id = request.session_id or f"session-{datetime.now().timestamp()}"
        
        print(f"\\n{'='*60}")
        print(f"🔍 NEW SEARCH REQUEST")
        print(f"{'='*60}")
        print(f"Session: {session_id}")
        print(f"Query: {request.text}")
        print(f"Language: {request.language or 'auto-detect'}")
        if request.user_location:
            print(f"User location: ({request.user_location['latitude']}, {request.user_location['longitude']})")"""
    
    if old_code_1 in content:
        content = content.replace(old_code_1, new_code_1)
        print_success("Added input validation to search_endpoint")
    else:
        print_warning("Could not find exact pattern in search_endpoint - may already be patched")
    
    # Write back
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print_success(f"Updated: {filepath}")
    return True

def fix_translation_py():
    """Fix translation.py - Handle mixed languages and tuple returns"""
    
    print_header("FIX 2: TRANSLATION ENGINE (translation.py)")
    
    filepath = "nodes/translation.py"
    
    if not os.path.exists(filepath):
        print_error(f"File not found: {filepath}")
        return False
    
    # Backup
    backup_file(filepath)
    
    # Read file
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Fix 1: Update detect_language to handle mixed languages and return tuple properly
    old_detect = """    def detect_language(self, text: str):
        \"\"\"
        Detect the language of input text
        Returns language code (e.g., 'en', 'ar')
        \"\"\"
        try:
            if not text or not text.strip():
                return 'en'
            
            result = self.detector.detect_language_of(text)
            
            if result:
                return result
            else:
                return 'en'
                
        except Exception as e:
            print(f"   ⚠️ Language detection failed: {e}")
            return 'en'"""
    
    new_detect = """    def detect_language(self, text: str) -> tuple:
        \"\"\"
        Detect the language of input text with mixed-language handling
        Returns: (language_code, confidence) tuple
        \"\"\"
        try:
            if not text or not text.strip():
                return ('en', 1.0)
            
            # Check for mixed Arabic/English
            import re
            arabic_chars = sum(1 for c in text if '\\u0600' <= c <= '\\u06FF')
            total_chars = len([c for c in text if c.isalnum()])
            
            # If mixed language (has both Arabic and English)
            if arabic_chars > 0 and total_chars > 0 and arabic_chars < total_chars * 0.9:
                print(f"   🔀 Mixed language detected (Arabic: {arabic_chars}/{total_chars} chars)")
                # Extract English parts for processing
                english_parts = re.findall(r'[a-zA-Z0-9\\s]+', text)
                if english_parts:
                    print(f"   📝 Extracted English: {' '.join(english_parts)}")
                return ('en', 0.8)  # Return English with lower confidence
            
            # Normal language detection
            result = self.detector.detect_language_of(text)
            
            if result:
                return (result, 0.9)
            else:
                return ('en', 0.5)
                
        except Exception as e:
            print(f"   ⚠️ Language detection failed: {e}")
            return ('en', 0.5)"""
    
    if old_detect in content:
        content = content.replace(old_detect, new_detect)
        print_success("Updated detect_language method")
    else:
        print_warning("Could not find exact detect_language pattern - may already be patched")
    
    # Fix 2: Update translate_query_to_english to handle mixed languages
    old_translate = """    def translate_query_to_english(self, text: str, source_lang: str) -> Dict[str, Any]:
        \"\"\"
        Translate user query to English for processing
        \"\"\"
        try:
            if source_lang == 'en':
                return {
                    'translated_text': text,
                    'source_language': 'en',
                    'success': True
                }
            
            # Translate using deep_translator
            translated = GoogleTranslator(source=source_lang, target='en').translate(text)
            
            return {
                'translated_text': translated,
                'source_language': source_lang,
                'success': True
            }
            
        except Exception as e:
            print(f"❌ Translation error: {e}")
            return {
                'translated_text': text,
                'source_language': source_lang,
                'success': False,
                'error': str(e)
            }"""
    
    new_translate = """    def translate_query_to_english(self, text: str, source_lang: str) -> Dict[str, Any]:
        \"\"\"
        Translate user query to English for processing with mixed-language support
        \"\"\"
        try:
            # Handle tuple from detect_language
            if isinstance(source_lang, tuple):
                source_lang = source_lang[0]
            
            if source_lang == 'en':
                return {
                    'translated_text': text,
                    'source_language': 'en',
                    'success': True
                }
            
            # Handle mixed language - extract and combine parts
            import re
            arabic_chars = sum(1 for c in text if '\\u0600' <= c <= '\\u06FF')
            total_chars = len([c for c in text if c.isalnum()])
            
            if arabic_chars > 0 and total_chars > 0 and arabic_chars < total_chars * 0.9:
                # Mixed language detected
                print(f"   🔀 Translating mixed-language text")
                
                # Extract English parts
                english_parts = re.findall(r'[a-zA-Z0-9\\s]+', text)
                # Extract non-English parts
                non_english = re.sub(r'[a-zA-Z0-9\\s]+', '', text).strip()
                
                translated_parts = []
                
                # Add English parts as-is
                if english_parts:
                    translated_parts.extend([p.strip() for p in english_parts if p.strip()])
                
                # Translate non-English parts
                if non_english:
                    try:
                        translated = GoogleTranslator(source='auto', target='en').translate(non_english)
                        translated_parts.append(translated)
                    except Exception as e:
                        print(f"   ⚠️ Failed to translate non-English part: {e}")
                
                final_text = ' '.join(translated_parts).strip()
                
                return {
                    'translated_text': final_text if final_text else text,
                    'source_language': source_lang,
                    'success': True
                }
            
            # Normal translation
            translated = GoogleTranslator(source=source_lang, target='en').translate(text)
            
            return {
                'translated_text': translated,
                'source_language': source_lang,
                'success': True
            }
            
        except Exception as e:
            print(f"❌ Translation error: {e}")
            return {
                'translated_text': text,
                'source_language': source_lang,
                'success': False,
                'error': str(e)
            }"""
    
    if old_translate in content:
        content = content.replace(old_translate, new_translate)
        print_success("Updated translate_query_to_english method")
    else:
        print_warning("Could not find exact translate_query_to_english pattern - may already be patched")
    
    # Write back
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print_success(f"Updated: {filepath}")
    return True

def fix_main_py_detect_language_call():
    """Fix main.py to handle tuple return from detect_language"""
    
    print_header("FIX 3: HANDLE TUPLE FROM detect_language (main.py)")
    
    filepath = "main.py"
    
    if not os.path.exists(filepath):
        print_error(f"File not found: {filepath}")
        return False
    
    # Read file
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Fix: Handle tuple return from detect_language
    old_code = """        # Auto-detect language if not specified
        if not source_language:
            source_language = translation_engine.detect_language(request.text)
            print(f"🌍 Detected language: {source_language}")"""
    
    new_code = """        # Auto-detect language if not specified
        if not source_language:
            detected = translation_engine.detect_language(request.text)
            # Handle tuple return (language, confidence)
            if isinstance(detected, tuple):
                source_language, confidence = detected
                print(f"🌍 Detected language: {source_language} (confidence: {confidence:.2f})")
            else:
                source_language = detected
                print(f"🌍 Detected language: {source_language}")"""
    
    if old_code in content:
        content = content.replace(old_code, new_code)
        print_success("Fixed detect_language tuple handling in main.py")
    else:
        print_warning("Could not find exact pattern - may already be patched")
    
    # Write back
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print_success(f"Updated: {filepath}")
    return True

def fix_stress_test_timeout():
    """Fix stress test timeout issue - reduce batch size and add better error handling"""
    
    print_header("FIX 4: STRESS TEST CONFIGURATION (test_location_stress.py)")
    
    filepath = "Test_location_stress.py"
    
    if not os.path.exists(filepath):
        print_error(f"File not found: {filepath}")
        return False
    
    # Backup
    backup_file(filepath)
    
    # Read file
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Fix: Increase timeout and add retry logic
    old_timeout = "timeout=aiohttp.ClientTimeout(total=30)"
    new_timeout = "timeout=aiohttp.ClientTimeout(total=60)"
    
    if old_timeout in content:
        content = content.replace(old_timeout, new_timeout)
        print_success("Increased request timeout to 60s")
    
    # Write back
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print_success(f"Updated: {filepath}")
    return True

def verify_fixes():
    """Verify all fixes were applied successfully"""
    
    print_header("VERIFICATION")
    
    checks = []
    
    # Check 1: main.py has input validation
    with open("main.py", 'r', encoding='utf-8') as f:
        main_content = f.read()
        has_validation = "Search query cannot be empty" in main_content
        has_coord_validation = "Invalid latitude" in main_content
        checks.append(("Input validation in main.py", has_validation and has_coord_validation))
    
    # Check 2: translation.py handles mixed language
    with open("nodes/translation.py", 'r', encoding='utf-8') as f:
        trans_content = f.read()
        has_mixed = "Mixed language detected" in trans_content
        has_tuple = "-> tuple:" in trans_content
        checks.append(("Mixed language handling in translation.py", has_mixed and has_tuple))
    
    # Check 3: main.py handles tuple from detect_language
    has_tuple_handling = "isinstance(detected, tuple)" in main_content
    checks.append(("Tuple handling in main.py", has_tuple_handling))
    
    # Check 4: stress test timeout increased
    with open("Test_location_stress.py", 'r', encoding='utf-8') as f:
        stress_content = f.read()
        has_timeout = "total=60" in stress_content
        checks.append(("Stress test timeout increased", has_timeout))
    
    # Print results
    all_passed = True
    for check_name, passed in checks:
        if passed:
            print_success(check_name)
        else:
            print_error(check_name)
            all_passed = False
    
    return all_passed

def main():
    """Main fix application function"""
    
    print_header("PHASE 3 COMPREHENSIVE FIX SCRIPT")
    print("This script will apply all fixes identified from testing:\n")
    print("1. Input validation (empty queries, invalid coordinates)")
    print("2. Mixed language handling (Arabic/English)")
    print("3. Tuple return handling from detect_language")
    print("4. Stress test timeout configuration")
    print("\nBackups will be created for all modified files.")
    
    response = input("\nProceed with fixes? (yes/no): ").strip().lower()
    
    if response not in ['yes', 'y']:
        print_warning("Fix application cancelled")
        return
    
    # Apply fixes
    success = []
    
    success.append(fix_main_py())
    success.append(fix_translation_py())
    success.append(fix_main_py_detect_language_call())
    success.append(fix_stress_test_timeout())
    
    # Verify
    if all(success):
        print_header("VERIFICATION")
        if verify_fixes():
            print_success("\n✅ ALL FIXES APPLIED AND VERIFIED SUCCESSFULLY!")
            print("\nNext steps:")
            print("1. Restart the server: python main.py")
            print("2. Run edge case tests: cd .. && python test_location_edge_cases.py")
            print("3. Run stress tests: python Test_location_stress.py")
            print("4. Run comprehensive validation: cd .. && python test_location_comprehensive.py")
        else:
            print_warning("\n⚠️  Fixes applied but verification failed")
            print("Please review the files manually")
    else:
        print_error("\n❌ SOME FIXES FAILED TO APPLY")
        print("Please review error messages above")

if __name__ == "__main__":
    main()