"""
Add performance imports to main.py
"""

with open("main.py", 'r', encoding='utf-8') as f:
    content = f.read()

# Backup
import shutil
from datetime import datetime
backup = f"main.py.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
shutil.copy("main.py", backup)
print(f"✅ Backed up: {backup}")

# Add imports after market intelligence imports
insertion_point = "from nodes.location_aliases_v2 import create_location_handler"

if insertion_point in content:
    new_imports = """from nodes.location_aliases_v2 import create_location_handler

# Performance optimization imports
from fastapi.middleware.gzip import GZipMiddleware
from performance_optimization import PerformanceOptimizer

# Global performance optimizer
perf_optimizer = None"""
    
    content = content.replace(
        insertion_point,
        new_imports
    )
    
    print("✅ Added performance imports")
    
    # Add GZip middleware after CORS
    if "GZipMiddleware" not in content and "allow_headers=[\"*\"]" in content:
        cors_section = content.find("allow_headers=[\"*\"],")
        if cors_section > 0:
            # Find the closing parenthesis
            close_paren = content.find("\n)", cors_section)
            if close_paren > 0:
                gzip_code = "\n)\n\n# Step 3: Response Compression\napp.add_middleware(GZipMiddleware, minimum_size=1000)\n"
                content = content[:close_paren] + gzip_code + content[close_paren+2:]
                print("✅ Added GZip middleware")
    
    with open("main.py", 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("✅ main.py updated!")
    print("\nNow run: python main.py")
else:
    print("❌ Could not find insertion point")