from modules.mcp.mcp_server_proper import ProperMCPServer

if __name__ == "__main__":
    server = ProperMCPServer("px4-mcp", "1.0.0")
    # Register PX4 tool locally (no legacy dependencies)
    server.register_px4_tool()
    # Run FastAPI/uvicorn server
    server.run(host="0.0.0.0", port=8080)  