import os
import requests
from typing import List, Dict, Optional
from dotenv import load_dotenv

load_dotenv()

class MCPClient:
    def __init__(self, server_url: str = "http://localhost:8080"):
        self.server_url = server_url
        self.session = requests.Session()
        
    def search_code(self, query: str, max_results: int = 8) -> List[Dict]:
        """Search codebase using MCP server."""
        try:
            response = self.session.post(
                f"{self.server_url}/api/search",
                json={
                    "query": query,
                    "max_results": max_results,
                    "repos": ["freefly-systems/px4_agent"]
                }
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"MCP search error: {e}")
            return []

    def get_file_content(self, file_path: str) -> str:
        """Retrieve file content using MCP server."""
        try:
            response = self.session.get(
                f"{self.server_url}/api/file",
                params={"path": file_path, "repo": "freefly-systems/px4_agent"}
            )
            response.raise_for_status()
            return response.text
        except requests.RequestException as e:
            print(f"MCP file retrieval error: {e}")
            return ""

    def get_code_snippets(self, query: str, max_results: int = 8) -> List[Dict]:
        """Get relevant code snippets for a query."""
        results = self.search_code(query, max_results)
        snippets = []
        for result in results:
            content = self.get_file_content(result["path"])
            if content:
                snippet = {
                    "path": result["path"],
                    "content": content,
                    "score": result.get("score", 0.0),
                    "snippet": content[:1000]  # Limit to first 1000 chars
                }
                snippets.append(snippet)
        return snippets
