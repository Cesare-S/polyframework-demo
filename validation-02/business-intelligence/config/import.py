import sys
from pathlib import Path
sys.path.insert(0,"app/services/python")
from metrics import save

try:
    save(Path(sys.argv[1]))
except Exception as error:
    sys.exit(f"Import failed: {error}")
