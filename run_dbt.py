import os
import subprocess
from dotenv import load_dotenv
import sys

def run_dbt(args):
    load_dotenv(override=True)
    
    # Update environment with .env values
    env = os.environ.copy()
    
    cmd = ["dbt"] + args + ["--profiles-dir", "."]
    print(f"Running: {' '.join(cmd)}")
    
    result = subprocess.run(cmd, env=env, cwd="dbt_project")
    return result.returncode

if __name__ == "__main__":
    sys.exit(run_dbt(sys.argv[1:]))
