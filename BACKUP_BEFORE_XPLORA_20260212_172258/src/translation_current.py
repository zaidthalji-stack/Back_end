"""
Translation Layer
Auto-detect language, translate queries, and translate results back
Supports: English, Arabic, French, Hindi, Urdu, Chinese, Spanish
Uses deep-translator (more reliable than googletrans)
"""

from typing import Dict, Any, List, Optional, Tuple
import os
from langdetect import detect, LangDetectException
from deep_translator import GoogleTranslator
import re


class TranslationEngine:
    """
    Handles multi-language support for property search
    - Auto-detect user's language
    - Translate query to English for search
    - Translate results back to user's language
    """
    
    def __init__(self):
        # Supported languages
        self.supported_languages = {
            'en': 'English',
            'ar': 'Arabic',
            'fr': 'French',
            'hi': 'Hindi',
            'ur': 'Urdu',
            'zh-CN': 'Chinese (Simplified)',
            'zh-TW': 'Chinese (Traditional)',
            'es': 'Spanish',
            'ru': 'Russian',
            'de': 'German',
            'it': 'Italian',
            'ja': 'Japanese',
            'ko': 'Korean',
            'pt': 'Portuguese',
            'tr': 'Turkish',
        }
        
        # Common real estate terms (don't translate these)
        self.preserve_terms = [
            'Dubai Marina', 'JBR', 'Downtown Dubai', 'Business Bay',
            'Palm Jumeirah', 'JLT', 'DIFC', 'Silicon Oasis',
            'Emaar', 'Damac', 'Nakheel', 'Binghatti', 'Azizi',
            'AED', 'sqft', 'BR', 'Studio',
        ]
    
    def detect_language(self, text: str) -> Tuple[str, float]:
        """
        Detect the language of input text
        
        Returns:
            (language_code, confidence)
        """
        try:
            # Check for Arabic characters explicitly
            arabic_chars = sum(1 for c in text if '\u0600' <= c <= '\u06FF')
            if arabic_chars > len(text) * 0.3:  # If 30%+ Arabic chars
                print(f"🌍 Detected language: Arabic (by character analysis)")
                return ('ar', 1.0)
            
            # Remove numbers and special chars for better detection
            clean_text = re.sub(r'[0-9\s\-\_\.\,\!\?]+', ' ', text).strip()
            
            if not clean_text or len(clean_text) < 3:
                return ('en', 1.0)  # Default to English
            
            lang = detect(clean_text)
            
            # Map to supported languages
            if lang == 'zh-cn':
                lang = 'zh-CN'
            elif lang == 'zh-tw':
                lang = 'zh-TW'
            
            if lang not in self.supported_languages:
                lang = 'en'
            
            print(f"🌍 Detected language: {self.supported_languages.get(lang, 'English')}")
            
            return (lang, 0.9)
            
        except LangDetectException as e:
            print(f"⚠️ Language detection failed: {e}, defaulting to English")
            return ('en', 1.0)
        except Exception as e:
            print(f"⚠️ Unexpected error in language detection: {e}")
            return ('en', 1.0)
    
    def translate_query_to_english(
        self, 
        text: str,
        source_lang: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Translate user query to English for processing
        
        Returns:
            {
                "original_text": str,
                "translated_text": str,
                "source_language": str,
                "confidence": float,
                "needs_translation_back": bool
            }
        """
        
        # Detect language if not provided
        if not source_lang:
            source_lang, confidence = self.detect_language(text)
        else:
            confidence = 1.0
        
        # No translation needed if already English
        if source_lang == 'en':
            return {
                "original_text": text,
                "translated_text": text,
                "source_language": "en",
                "confidence": 1.0,
                "needs_translation_back": False
            }
        
        try:
            # Preserve proper nouns and technical terms
            preserved_text = text
            preservation_map = {}
            
            for i, term in enumerate(self.preserve_terms):
                if term.lower() in text.lower():
                    placeholder = f"__PRESERVE_{i}__"
                    preserved_text = re.sub(
                        re.escape(term), 
                        placeholder, 
                        preserved_text, 
                        flags=re.IGNORECASE
                    )
                    preservation_map[placeholder] = term
            
            # Translate using deep-translator
            translator = GoogleTranslator(source=source_lang, target='en')
            translated_text = translator.translate(preserved_text)
            
            # Restore preserved terms
            for placeholder, original in preservation_map.items():
                translated_text = translated_text.replace(placeholder, original)
            
            print(f"🔄 Translated: '{text}' → '{translated_text}'")
            
            return {
                "original_text": text,
                "translated_text": translated_text,
                "source_language": source_lang,
                "confidence": confidence,
                "needs_translation_back": True
            }
            
        except Exception as e:
            print(f"❌ Translation error: {e}")
            # Fallback: return original text
            return {
                "original_text": text,
                "translated_text": text,
                "source_language": source_lang,
                "confidence": 0.5,
                "needs_translation_back": False
            }
    
    def translate_response_to_user_language(
        self,
        text: str,
        target_lang: str
    ) -> str:
        """
        Translate AI response back to user's language
        """
        
        if target_lang == 'en':
            return text
        
        try:
            # Preserve numbers, prices, and property IDs
            number_pattern = r'(AED\s*[\d,]+|\d+\s*BR|\d+\s*sqft|Property ID:\s*[\w\-]+)'
            numbers = re.findall(number_pattern, text)
            
            preserved_text = text
            preservation_map = {}
            
            for i, num in enumerate(numbers):
                placeholder = f"__NUM_{i}__"
                preserved_text = preserved_text.replace(num, placeholder)
                preservation_map[placeholder] = num
            
            # Preserve location names
            for i, term in enumerate(self.preserve_terms):
                if term in preserved_text:
                    placeholder = f"__LOC_{i}__"
                    preserved_text = preserved_text.replace(term, placeholder)
                    preservation_map[placeholder] = term
            
            # Translate
            translator = GoogleTranslator(source='en', target=target_lang)
            translated_text = translator.translate(preserved_text)
            
            # Restore preserved content
            for placeholder, original in preservation_map.items():
                translated_text = translated_text.replace(placeholder, original)
            
            print(f"🔄 Response translated to {self.supported_languages.get(target_lang)}")
            
            return translated_text
            
        except Exception as e:
            print(f"❌ Response translation error: {e}")
            return text  # Fallback to English
    
    def translate_property_fields(
        self,
        property_data: Dict[str, Any],
        target_lang: str
    ) -> Dict[str, Any]:
        """
        Translate specific property fields to user's language
        """
        
        if target_lang == 'en':
            return property_data
        
        translatable_fields = [
            'Property_Type',
            'Furnishing',
            'Features',
            'Location',
            'Community',
        ]
        
        translated = property_data.copy()
        
        try:
            translator = GoogleTranslator(source='en', target=target_lang)
            
            for field in translatable_fields:
                if field in property_data and property_data[field]:
                    value = property_data[field]
                    
                    if isinstance(value, str):
                        translated[field] = translator.translate(value)
                    elif isinstance(value, list):
                        translated[field] = [
                            translator.translate(item)
                            for item in value if isinstance(item, str)
                        ]
            
            return translated
            
        except Exception as e:
            print(f"❌ Property translation error: {e}")
            return property_data
    
    def get_language_name(self, lang_code: str) -> str:
        """Get human-readable language name"""
        return self.supported_languages.get(lang_code, 'English')


# Singleton instance
translation_engine = TranslationEngine()


# Test function
def test_translation():
    """Test translation engine"""
    
    print("\n" + "="*60)
    print("🧪 TESTING TRANSLATION ENGINE")
    print("="*60)
    
    # Test 1: Arabic query
    print("\n📊 Test 1: Arabic to English")
    arabic_query = "شقة في دبي مارينا"
    result = translation_engine.translate_query_to_english(arabic_query)
    print(f"   Original: {result['original_text']}")
    print(f"   Translated: {result['translated_text']}")
    print(f"   Language: {result['source_language']}")
    
    # Test 2: French query
    print("\n📊 Test 2: French to English")
    french_query = "appartement 2 chambres à Dubai Marina"
    result = translation_engine.translate_query_to_english(french_query)
    print(f"   Original: {result['original_text']}")
    print(f"   Translated: {result['translated_text']}")
    
    # Test 3: English query (no translation)
    print("\n📊 Test 3: English (no translation)")
    english_query = "2 bedroom apartment in Downtown Dubai"
    result = translation_engine.translate_query_to_english(english_query)
    print(f"   Original: {result['original_text']}")
    print(f"   Needs translation back: {result['needs_translation_back']}")
    
    # Test 4: Response translation back to Arabic
    print("\n📊 Test 4: Response to Arabic")
    english_response = "I found 10 properties in Dubai Marina. Prices range from AED 950,000 to AED 2,500,000."
    arabic_response = translation_engine.translate_response_to_user_language(
        english_response,
        'ar'
    )
    print(f"   English: {english_response}")
    print(f"   Arabic: {arabic_response}")
    
    print("\n" + "="*60)
    print("✅ TRANSLATION TESTS COMPLETE")
    print("="*60 + "\n")


if __name__ == "__main__":
    test_translation()
