import httpx
import asyncio
import uvicorn
from pydantic import ValidationError
import argparse
from mcp.server.fastmcp import FastMCP

from tools import (
    electricity_complaint,
    road_complaint,
    water_complaint
)


mcp = FastMCP(
    name="complaint",
    stateless_http = True,
    streamable_http_path = "/mcp",
)

mcp.add_tool(electricity_complaint)
mcp.add_tool(road_complaint)
mcp.add_tool(water_complaint)

if __name__=="__main__":
    mcp_server = mcp._mcp_server

    app = mcp.stremable_http_app()

    uvicorn.run(
        app,
        host = "0.0.0.0",
        port = "8080",
        log_level = "info",
    )
