"""End-to-end: spawn the server over stdio and call the tool like Claude would."""
import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from test_service import make_docx


async def _call(folder):
    params = StdioServerParameters(command=sys.executable, args=["-m", "mark_it_down_mcp"])
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            tools = await s.list_tools()
            res = await s.call_tool("convert_to_markdown", {"path": str(folder)})
            return [t.name for t in tools.tools], res


def test_stdio_roundtrip(tmp_path):
    make_docx(tmp_path / "hello.docx", "hi there")
    names, res = asyncio.run(_call(tmp_path))
    assert names == ["convert_to_markdown"]
    assert not res.isError
    assert "hi there" in (tmp_path / "hello.md").read_text(encoding="utf-8")
