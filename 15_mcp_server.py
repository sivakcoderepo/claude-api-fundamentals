"""
15_mcp_server.py -- A real MCP server, from scratch. No Claude involved yet.

Domain 2 of the exam is "Tool Design & MCP Integration." Everything up to
now (scripts 08-14) used tools that were plain Python functions living in
the SAME process as your agent loop. MCP (Model Context Protocol) is what
you reach for when the tool needs to live somewhere ELSE -- a separate
process, a separate machine, written by someone else entirely -- and you
still want Claude to be able to call it through that same tool_use /
tool_result shape you already know.

This script is the "somewhere else." It's a standalone program that knows
nothing about Claude or the Anthropic SDK. It just exposes two tools over
the MCP protocol and waits for a client to connect.

Needs:   pip install mcp

This script does not run standalone in a useful way -- it sits and waits
for a client to talk to it over stdin/stdout. Run it INDIRECTLY, through
16_mcp_raw_client.py, which starts this script as a subprocess. Don't run
`python 15_mcp_server.py` directly and expect to see output.
"""

from datetime import datetime, timezone

from mcp.server import MCPServer

# ---------------------------------------------------------------------------
# Create the server. The name "demo-tools" is how a client identifies which
# server it's talking to -- it has no connection to anything Claude-side.
# ---------------------------------------------------------------------------
mcp = MCPServer("demo-tools")


# ---------------------------------------------------------------------------
# @mcp.tool() registers a plain Python function as an MCP tool. Notice how
# little ceremony this needs compared to writing a `tools = [...]` schema
# dict by hand -- the library reads your function's type hints and
# docstring and BUILDS the schema for you. This is one real advantage of
# MCP: the schema and the implementation can't drift apart, because
# they're the same function.
# ---------------------------------------------------------------------------
@mcp.tool()
def get_server_time() -> str:
    """Get the current UTC time from the server."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


@mcp.tool()
def add_numbers(a: float, b: float) -> str:
    """Add two numbers together and return the sum."""
    return f"{a} + {b} = {a + b}"


# ---------------------------------------------------------------------------
# mcp.run(transport="stdio") starts the server listening on standard
# input/output. "stdio" means: a client launches this exact script as a
# child process and talks to it by writing to its stdin and reading its
# stdout. This is the simplest MCP transport -- no network, no ports, no
# auth -- which is why it's the right one to learn on first. Production
# MCP servers often use HTTP instead (see the mcp_connector docs), but the
# tool-calling mechanics are identical either way.
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    mcp.run(transport="stdio")
