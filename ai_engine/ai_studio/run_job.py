"""Run a command and record its exit code:  python run_job.py <exit file> <command...>"""
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    code = subprocess.call(sys.argv[2:])
    Path(sys.argv[1]).write_text(str(code))
    sys.exit(code)
