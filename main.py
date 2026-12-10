import random
from fastmcp import FastMCP
import json
mcp = FastMCP(name="remote MCP server")

@mcp.tool
def roll_dice(n_dice: int = 1) -> list[int]:
    "Roll n_dice 6-sided dice and return the results"
    return [random.randint(1, 6) for _ in range(n_dice)]

@mcp.tool
def add_numbers(a: float, b: float) -> float:
    """add two numbers"""
    return a+b

@mcp.resource("info://server")
def server_info() ->str:
    "Get information about this server"
    info = {
        "name": "demo remote mcp server",
        "version": "1.0.0",
        "description": "this is basic demo remote mcp server",
        "tools": ['rool_dice', 'add_numbers'],
        "author": "Aman Puskar"
    }
    return json.dumps(info, indent = 2)


if __name__ == "__main__":
    mcp.run(transport="http", host="0.0.0.0", port=8000)