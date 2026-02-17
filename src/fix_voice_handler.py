"""
Fix voice_handler.py to load .env file
Run: python fix_voice_handler.py
"""

import os

print("🔧 Fixing voice_handler.py...")

# Check if file exists
if not os.path.exists("voice_handler.py"):
    print("❌ voice_handler.py not found")
    print("   Are you in the src directory?")
    exit(1)

# Read the file
with open("voice_handler.py", 'r', encoding='utf-8') as f:
    content = f.read()

# Check if dotenv already added
if "from dotenv import load_dotenv" in content:
    print("✅ dotenv already in voice_handler.py")
else:
    # Add dotenv at the very top
    new_content = "from dotenv import load_dotenv\nload_dotenv()\n\n" + content
    
    # Backup
    with open("voice_handler.py.backup", 'w', encoding='utf-8') as f:
        f.write(content)
    
    # Save
    with open("voice_handler.py", 'w', encoding='utf-8') as f:
        f.write(new_content)
    
    print("✅ Added dotenv to voice_handler.py")
    print("✅ Backup: voice_handler.py.backup")

print("\n🚀 Now run: python main.py")