import sys
import os
from jinja2 import Environment, FileSystemLoader

# Add app to path
sys.path.append(os.getcwd())

def verify_template():
    print("Verifying template syntax...")
    template_dir = os.path.join(os.getcwd(), "app", "templates")
    env = Environment(loader=FileSystemLoader(template_dir))
    
    try:
        env.get_template("performance/score.html")
        print("SUCCESS: Template compiled successfully.")
    except Exception as e:
        print(f"FAILURE: Template syntax error: {e}")

if __name__ == "__main__":
    verify_template()
