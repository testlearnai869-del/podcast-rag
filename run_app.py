"""Start the web interface.

    python run_app.py

Then open http://localhost:8000 in your browser.
"""
import sys
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from config import require_api_key

require_api_key()

import uvicorn

print("Starting server at http://localhost:8000")
print("Press Ctrl+C to stop.\n")
webbrowser.open("http://localhost:8000")

uvicorn.run("web.app:app", host="0.0.0.0", port=8000, reload=False)
