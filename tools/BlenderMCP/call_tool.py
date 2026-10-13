"""Call a Blender MCP tool before or outside a Codex tool-catalog reload."""
import asyncio
import base64
from datetime import timedelta
import json
import os
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[2]
cache = root / ".cache" / "blender-mcp"
cache.mkdir(parents=True, exist_ok=True)
sys.pycache_prefix = str(cache / "pycache")
os.environ.update(TEMP=str(cache), TMP=str(cache), PYTHONPYCACHEPREFIX=sys.pycache_prefix)
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    tool = sys.argv[1] if len(sys.argv) > 1 else "list"
    arguments = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8-sig")) if len(sys.argv) > 2 else {}
    server = StdioServerParameters(command=str(root / "tools" / "BlenderMCP" / ".venv" / "Scripts" / "python.exe"), args=[str(root / "tools" / "BlenderMCP" / "server_bootstrap.py")], env=dict(os.environ))
    with (cache / "mcp-client.log").open("a", encoding="utf-8") as log:
        async with stdio_client(server, errlog=log) as (reader, writer):
            async with ClientSession(reader, writer, read_timeout_seconds=timedelta(seconds=60)) as session:
                await session.initialize()
                if tool == "list":
                    result = (await session.list_tools()).model_dump(mode="json", by_alias=True)
                else:
                    result = (await session.call_tool(tool, arguments)).model_dump(mode="json", by_alias=True)
    for index, block in enumerate(result.get("content", [])):
        if block.get("type") == "image":
            image_path = cache / f"{tool}-{index}.png"
            image_path.write_bytes(base64.b64decode(block.pop("data"), validate=True))
            block["path"] = str(image_path)
    (cache / "last-result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=True, indent=2))
    assert not result.get("isError"), result
    assert not any(block.get("text", "").startswith("Error executing code:") for block in result.get("content", [])), result

if __name__ == "__main__":
    asyncio.run(main())