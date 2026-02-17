"""
Test voice endpoints with sample audio
"""

import requests
import json
from pathlib import Path

BASE_URL = "http://localhost:8000"

def test_voice_endpoints():
    print("\n🚀 BAITAK VOICE ENDPOINTS TEST\n")
    
    # ============================================================
    # Test 1: Check if we have a test audio file
    # ============================================================
    
    print("="*60)
    print("📋 TEST 1: Setup")
    print("="*60)
    
    # Look for any audio files in current directory
    audio_files = list(Path('.').glob('*.webm')) + list(Path('.').glob('*.mp3')) + list(Path('.').glob('*.wav')) + list(Path('.').glob('*.m4a')) + list(Path('.').glob('*.mp4'))
        # Remove duplicates and filter out test output files
    audio_files = [
        f for f in set(audio_files) 
        if 'output' not in f.name.lower() and 'test_tts' not in f.name.lower()
    ]
    

    if not audio_files:
        print("❌ No audio files found for testing")
        print("\nTo test voice endpoints, you need an audio file.")
        print("\nOptions:")
        print("1. Record audio from your React Native app")
        print("2. Use your phone to record and save as .webm or .mp3")
        print("3. Use online tool: https://online-voice-recorder.com/")
        print("\nSave the file in this directory and run the test again.\n")
        return

            # Sort to get consistent results
    audio_files = sorted(audio_files, key=lambda x: x.name)
    test_audio = audio_files[0]
    print(f"✅ Found test audio: {test_audio}")
    print(f"   Size: {test_audio.stat().st_size / 1024:.2f} KB\n")
    
    # ============================================================
    # Test 2: Transcribe only
    # ============================================================
    
    print("="*60)
    print("📋 TEST 2: Transcribe Audio")
    print("="*60)
    
    try:
        with open(test_audio, 'rb') as f:
            response = requests.post(
                f"{BASE_URL}/voice/transcribe",
                files={'audio': (test_audio.name, f, 'audio/webm')}
            )
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Transcription successful!")
            print(f"   Text: {result['text']}")
            print(f"   Language: {result['language']}")
            print(f"   Duration: {result.get('duration', 0):.2f}s")
        else:
            print(f"❌ Error: {response.status_code}")
            print(f"   {response.text}")
    except Exception as e:
        print(f"❌ Exception: {e}")
    
    print()
    
    # ============================================================
    # Test 3: Voice Search (Transcribe + Search)
    # ============================================================
    
    print("="*60)
    print("📋 TEST 3: Voice Search (Full Flow)")
    print("="*60)
    
    try:
        with open(test_audio, 'rb') as f:
            response = requests.post(
                f"{BASE_URL}/voice/search",
                files={'audio': (test_audio.name, f, 'audio/webm')},
                data={'session_id': 'voice-test-001'}
            )
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Voice search successful!")
            print(f"   Message: {result['message'][:100]}...")
            print(f"   Properties: {len(result['properties'])}")
            print(f"   Transcribed: {result['metadata']['transcription']['transcribed_text']}")
            print(f"   Language: {result['metadata']['transcription']['detected_language']}")
        else:
            print(f"❌ Error: {response.status_code}")
            print(f"   {response.text}")
    except Exception as e:
        print(f"❌ Exception: {e}")
    
    print()
    
    # ============================================================
    # Test 4: TTS (Optional)
    # ============================================================
    
    print("="*60)
    print("📋 TEST 4: Text-to-Speech")
    print("="*60)
    
    try:
        response = requests.post(
            f"{BASE_URL}/voice/tts",
            params={
                'text': 'Found 60 properties in Dubai Marina',
                'voice': 'alloy'
            }
        )
        
        if response.status_code == 200:
            # Save audio
            output_file = 'test_tts_output.mp3'
            with open(output_file, 'wb') as f:
                f.write(response.content)
            print(f"✅ TTS successful!")
            print(f"   Saved to: {output_file}")
            print(f"   Size: {len(response.content) / 1024:.2f} KB")
        else:
            print(f"❌ Error: {response.status_code}")
    except Exception as e:
        print(f"❌ Exception: {e}")
    
    print()
    print("="*60)
    print("✅ VOICE TESTS COMPLETE")
    print("="*60)


if __name__ == "__main__":
    test_voice_endpoints()