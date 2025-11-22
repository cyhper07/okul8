import sys
import os
import traceback

# Add current directory to path
sys.path.append(os.getcwd())

print("Starting font test...", flush=True)

try:
    from app.services.report_service import register_turkish_fonts
    print("Import successful", flush=True)

    print("Calling register_turkish_fonts...", flush=True)
    success = register_turkish_fonts()
    
    if success:
        print("SUCCESS: Fonts registered successfully!", flush=True)
        font_dir = os.path.join(os.getcwd(), 'app', 'services', 'fonts')
        print(f"Font directory: {font_dir}", flush=True)
        if os.path.exists(font_dir):
            print(f"Files: {os.listdir(font_dir)}", flush=True)
        else:
            print("Font directory does not exist!", flush=True)
    else:
        print("FAILURE: Font registration failed.", flush=True)

except Exception as e:
    print(f"ERROR: {e}", flush=True)
    traceback.print_exc()
