"""Run the installed upstream MCP server with disposable data inside the project cache."""
import os
from pathlib import Path
import sys

cache = Path(__file__).resolve().parents[2] / ".cache" / "blender-mcp"
cache.mkdir(parents=True, exist_ok=True)
sys.pycache_prefix = str(cache / "pycache")
os.environ.update(TEMP=str(cache), TMP=str(cache), APPDATA=str(cache / "appdata"), DISABLE_TELEMETRY="true", BLENDER_HOST="127.0.0.1", BLENDER_PORT="9876", BLENDERMCP_ADDONS_DIR=r"C:\Users\qhd\AppData\Roaming\Blender Foundation\Blender\5.2\scripts\addons")
from blender_mcp.server import main
main()