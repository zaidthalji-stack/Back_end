"""
Voice Handler - Whisper Transcription & TTS
"""

from typing import Dict, Any, Optional
import os
import tempfile
from pathlib import Path
from openai import AsyncOpenAI
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class VoiceHandler:
    """
    Handles voice input/output
    - Whisper transcription
    - Language detection
    - (Optional) TTS response
    """
    
    def __init__(self):
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY not set")
        
        self.client = AsyncOpenAI(api_key=api_key)
        
        # Supported audio formats
        self.supported_formats = ['.mp3', '.mp4', '.mpeg', '.mpga', '.m4a', '.wav', '.webm']
        
        # Whisper supported languages (subset relevant to Dubai)
        self.supported_languages = {
            'en': 'English',
            'ar': 'Arabic',
            'fr': 'French',
            'hi': 'Hindi',
            'ur': 'Urdu',
            'es': 'Spanish',
            'ru': 'Russian',
            'zh': 'Chinese',
        }
    
    async def transcribe_audio(
        self,
        audio_file_path: str,
        language: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Transcribe audio file using Whisper
        
        Args:
            audio_file_path: Path to audio file
            language: Optional language hint (e.g., 'ar', 'en')
        
        Returns:
            {
                "text": str,
                "language": str,
                "duration": float,
                "confidence": float
            }
        """
        
        # Validate file exists
        if not os.path.exists(audio_file_path):
            raise FileNotFoundError(f"Audio file not found: {audio_file_path}")
        
        # Validate format
        file_ext = Path(audio_file_path).suffix.lower()
        if file_ext not in self.supported_formats:
            raise ValueError(f"Unsupported audio format: {file_ext}. Supported: {self.supported_formats}")
        
        print(f"🎤 Transcribing audio file: {audio_file_path}")
        print(f"   Format: {file_ext}")
        print(f"   Size: {os.path.getsize(audio_file_path) / 1024:.2f} KB")
        
        try:
            # Open and transcribe
            with open(audio_file_path, 'rb') as audio_file:
                # Use Whisper API
                transcript = await self.client.audio.transcriptions.create(
                    model="whisper-1",
                    file=audio_file,
                    language=language,  # Optional hint
                    response_format="verbose_json"  # Get language detection
                )
            
            # Extract results
            text = transcript.text.strip()
            detected_language = transcript.language or 'en'
            
            print(f"✅ Transcription complete")
            print(f"   Text: {text}")
            print(f"   Language: {detected_language}")
            
            return {
                "text": text,
                "language": detected_language,
                "duration": getattr(transcript, 'duration', 0.0),
                "success": True
            }
            
        except Exception as e:
            print(f"❌ Transcription error: {str(e)}")
            return {
                "text": "",
                "language": "en",
                "duration": 0.0,
                "success": False,
                "error": str(e)
            }
    
    async def transcribe_from_bytes(
        self,
        audio_bytes: bytes,
        filename: str = "recording.webm",
        language: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Transcribe audio from bytes (for API uploads)
        """
        
        # Save to temp file
        temp_dir = tempfile.gettempdir()
        temp_path = os.path.join(temp_dir, filename)
        
        try:
            # Write bytes to temp file
            with open(temp_path, 'wb') as f:
                f.write(audio_bytes)
            
            # Transcribe
            result = await self.transcribe_audio(temp_path, language)
            
            return result
            
        finally:
            # Cleanup
            if os.path.exists(temp_path):
                os.remove(temp_path)
    
    async def text_to_speech(
        self,
        text: str,
        language: str = 'en',
        voice: str = 'alloy'
    ) -> bytes:
        """
        Convert text to speech (optional feature)
        
        Args:
            text: Text to convert
            language: Language code
            voice: OpenAI voice (alloy, echo, fable, onyx, nova, shimmer)
        
        Returns:
            Audio bytes (MP3)
        """
        
        print(f"🔊 Generating speech: {text[:50]}...")
        
        try:
            response = await self.client.audio.speech.create(
                model="tts-1",
                voice=voice,
                input=text
            )
            
            audio_bytes = response.content
            
            print(f"✅ TTS complete: {len(audio_bytes)} bytes")
            
            return audio_bytes
            
        except Exception as e:
            print(f"❌ TTS error: {str(e)}")
            raise


# Singleton
voice_handler = VoiceHandler()


# Test function
async def test_voice_handler():
    """Test voice handler"""
    
    print("\n" + "="*60)
    print("🧪 TESTING VOICE HANDLER")
    print("="*60)
    
    # Test with a sample audio file (you'd need to provide this)
    # For now, just show the interface
    
    print("\n✅ Voice handler initialized")
    print(f"   Supported formats: {voice_handler.supported_formats}")
    print(f"   Supported languages: {list(voice_handler.supported_languages.keys())}")
    
    print("\n" + "="*60)
    print("✅ VOICE TESTS COMPLETE")
    print("="*60 + "\n")


if __name__ == "__main__":
    import asyncio
    asyncio.run(test_voice_handler())