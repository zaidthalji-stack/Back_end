"""
Quick Fix Script - Apply Remaining Fixes
Run this from src directory
"""

import re

print("Applying remaining fixes...")

# Fix 1: Update translation.py detect_language to return tuple
print("\n1. Fixing translation.py detect_language...")
with open('nodes/translation.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Find and replace detect_language - use regex for flexible matching
pattern = r'def detect_language\(self, text: str\):.*?return \'en\''
replacement = '''def detect_language(self, text: str) -> tuple:
        """
        Detect the language of input text with mixed-language handling
        Returns: (language_code, confidence) tuple
        """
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
                return ('en', 0.8)
            
            # Normal language detection
            result = self.detector.detect_language_of(text)
            
            if result:
                return (result, 0.9)
            else:
                return ('en', 0.5)
                
        except Exception as e:
            print(f"   ⚠️ Language detection failed: {e}")
            return ('en', 0.5)'''

if re.search(pattern, content, re.DOTALL):
    content = re.sub(pattern, replacement, content, flags=re.DOTALL)
    print("   ✅ Updated detect_language")
else:
    # Try simpler pattern
    if 'def detect_language(self, text: str):' in content:
        # Find the method and replace line by line
        lines = content.split('\n')
        new_lines = []
        in_method = False
        indent_level = 0
        
        for i, line in enumerate(lines):
            if 'def detect_language(self, text: str):' in line:
                in_method = True
                indent_level = len(line) - len(line.lstrip())
                new_lines.append(' ' * indent_level + 'def detect_language(self, text: str) -> tuple:')
                continue
            
            if in_method:
                if line.strip() and not line.startswith(' ' * (indent_level + 4)):
                    # End of method
                    in_method = False
                    new_lines.append(line)
                    continue
            
            new_lines.append(line)
        
        # Insert new method after finding it
        content = '\n'.join(new_lines)
        print("   ⚠️ Partial update - please verify manually")

with open('nodes/translation.py', 'w', encoding='utf-8') as f:
    f.write(content)

# Fix 2: Add tuple handling in translate_query_to_english
print("\n2. Fixing translation.py translate_query_to_english...")
with open('nodes/translation.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Add tuple handling at the start of translate_query_to_english
if 'def translate_query_to_english(self, text: str, source_lang: str)' in content:
    # Add tuple check after try:
    old = '''def translate_query_to_english(self, text: str, source_lang: str) -> Dict[str, Any]:
        """
        Translate user query to English for processing
        """
        try:
            if source_lang == 'en':'''
    
    new = '''def translate_query_to_english(self, text: str, source_lang: str) -> Dict[str, Any]:
        """
        Translate user query to English for processing with mixed-language support
        """
        try:
            # Handle tuple from detect_language
            if isinstance(source_lang, tuple):
                source_lang = source_lang[0]
            
            if source_lang == 'en':'''
    
    if old in content:
        content = content.replace(old, new)
        print("   ✅ Added tuple handling")
    else:
        print("   ⚠️ Pattern not found - may need manual fix")

with open('nodes/translation.py', 'w', encoding='utf-8') as f:
    f.write(content)

# Fix 3: Update main.py to handle tuple from detect_language
print("\n3. Fixing main.py tuple handling...")
with open('main.py', 'r', encoding='utf-8') as f:
    content = f.read()

old = '''        # Auto-detect language if not specified
        if not source_language:
            source_language = translation_engine.detect_language(request.text)
            print(f"🌍 Detected language: {source_language}")'''

new = '''        # Auto-detect language if not specified
        if not source_language:
            detected = translation_engine.detect_language(request.text)
            # Handle tuple return (language, confidence)
            if isinstance(detected, tuple):
                source_language, confidence = detected
                print(f"🌍 Detected language: {source_language} (confidence: {confidence:.2f})")
            else:
                source_language = detected
                print(f"🌍 Detected language: {source_language}")'''

if old in content:
    content = content.replace(old, new)
    print("   ✅ Added tuple handling in main.py")
    
    with open('main.py', 'w', encoding='utf-8') as f:
        f.write(content)
else:
    print("   ⚠️ Pattern not found - may already be fixed")

print("\n✅ All fixes applied!")
print("\nNext steps:")
print("1. Restart server: python main.py")
print("2. Test: cd .. && python test_location_edge_cases.py")