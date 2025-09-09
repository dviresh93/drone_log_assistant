#!/usr/bin/env python3
"""
Filesystem MCP Client
Implements MCP stdio protocol communication for filesystem operations.
Provides direct file reading capabilities to enhance the PX4 chatbot.
"""

import os
import sys
import json
import subprocess
import threading
import time
from typing import List, Dict, Optional, Any
from pathlib import Path
import logging

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

class FilesystemMCPClient:
    """MCP Filesystem Client using stdio protocol."""
    
    def __init__(self, base_path: str = ".", timeout: int = 30):
        """
        Initialize the MCP filesystem client.
        
        Args:
            base_path: Base directory for filesystem operations
            timeout: Timeout for operations in seconds
        """
        self.base_path = Path(base_path).resolve()
        self.timeout = timeout
        self.process = None
        self.request_id = 0
        self.lock = threading.Lock()
        self.logger = logging.getLogger(__name__)
        
        # Check if MCP filesystem is enabled
        self.enabled = os.getenv('MCP_FILESYSTEM_ENABLED', 'true').lower() == 'true'
        
        if not self.enabled:
            self.logger.info("MCP Filesystem client disabled via MCP_FILESYSTEM_ENABLED=false")
            return
            
        try:
            self._start_server()
        except Exception as e:
            self.logger.error(f"Failed to start MCP filesystem server: {e}")
            self.enabled = False
    
    def _start_server(self):
        """Start the MCP filesystem server as a subprocess."""
        try:
            # Start the MCP filesystem server
            self.process = subprocess.Popen(
                ['mcp-server-filesystem', str(self.base_path)],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )
            
            # Wait a moment for server to initialize and read stderr messages
            time.sleep(0.5)
            
            # Read and discard stderr messages (server status)
            while True:
                try:
                    stderr_line = self.process.stderr.readline()
                    if not stderr_line or "Allowed directories" in stderr_line:
                        break
                except:
                    break
            
            if self.process.poll() is not None:
                raise Exception("MCP server failed to start")
                
            self.logger.info(f"MCP filesystem server started for path: {self.base_path}")
            
            # Initialize the server connection
            if not self._initialize_server():
                raise Exception("Failed to initialize MCP server connection")
            
        except FileNotFoundError:
            raise Exception("mcp-server-filesystem not found. Install with: npm install -g @modelcontextprotocol/server-filesystem")
        except Exception as e:
            raise Exception(f"Failed to start MCP server: {e}")
    
    def _initialize_server(self):
        """Initialize the MCP server connection."""
        if not self.enabled or not self.process:
            return False
            
        try:
            # Send initialization request
            init_request = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {
                        "name": "px4-agent-filesystem-client",
                        "version": "1.0.0"
                    }
                }
            }
            
            request_str = json.dumps(init_request) + "\n"
            self.process.stdin.write(request_str)
            self.process.stdin.flush()
            
            # Read response
            response_line = self.process.stdout.readline()
            if response_line:
                response = json.loads(response_line.strip())
                if "result" in response:
                    self.logger.info("MCP server initialized successfully")
                    return True
                    
            return False
            
        except Exception as e:
            self.logger.error(f"Failed to initialize MCP server: {e}")
            return False

    def _send_tool_request(self, tool_name: str, arguments: Dict = None) -> Optional[Dict]:
        """
        Send a tool call request to the MCP server.
        
        Args:
            tool_name: Name of the tool to call
            arguments: Tool arguments
            
        Returns:
            Response from server or None if failed
        """
        if not self.enabled or not self.process:
            return None
            
        with self.lock:
            self.request_id += 1
            request_id = self.request_id
            
            request = {
                "jsonrpc": "2.0",
                "id": request_id,
                "method": "tools/call",
                "params": {
                    "name": tool_name,
                    "arguments": arguments or {}
                }
            }
            
            try:
                # Send request
                request_str = json.dumps(request) + "\n"
                self.process.stdin.write(request_str)
                self.process.stdin.flush()
                
                # Read response
                response_line = self.process.stdout.readline()
                if not response_line:
                    return None
                    
                response = json.loads(response_line.strip())
                
                # Check for errors
                if "error" in response:
                    self.logger.error(f"MCP server error: {response['error']}")
                    return None
                    
                return response.get("result")
                
            except Exception as e:
                self.logger.error(f"Error communicating with MCP server: {e}")
                return None
    
    def read_file(self, file_path: str) -> Optional[str]:
        """
        Read the contents of a file.
        
        Args:
            file_path: Path to the file (relative to base_path)
            
        Returns:
            File contents or None if failed
        """
        if not self.enabled:
            return None
            
        try:
            # Ensure path is relative to base_path
            full_path = Path(file_path)
            if full_path.is_absolute():
                # Convert to relative path if possible
                try:
                    file_path = str(full_path.relative_to(self.base_path))
                except ValueError:
                    self.logger.warning(f"File path {file_path} is outside base directory")
                    return None
            
            result = self._send_tool_request("read_file", {"path": file_path})
            if result and "content" in result:
                # Extract text content from the response
                content_items = result["content"]
                if content_items and len(content_items) > 0:
                    return content_items[0].get("text", "")
            return None
            
        except Exception as e:
            self.logger.error(f"Error reading file {file_path}: {e}")
            return None
    
    def list_directory(self, dir_path: str = ".") -> Optional[List[Dict]]:
        """
        List contents of a directory.
        
        Args:
            dir_path: Directory path (relative to base_path)
            
        Returns:
            List of file/directory info or None if failed
        """
        if not self.enabled:
            return None
            
        try:
            result = self._send_tool_request("list_directory", {"path": dir_path})
            if result and "content" in result:
                # Parse the text content to extract file/directory info
                content_items = result["content"]
                if content_items and len(content_items) > 0:
                    text_content = content_items[0].get("text", "")
                    # Parse the text format: [TYPE] name
                    entries = []
                    for line in text_content.strip().split('\n'):
                        if line.strip():
                            # Extract type and name from [TYPE] name format
                            if line.startswith('[') and ']' in line:
                                type_end = line.find(']')
                                entry_type = line[1:type_end]
                                name = line[type_end + 1:].strip()
                                entries.append({
                                    "name": name,
                                    "type": entry_type.lower()
                                })
                    return entries
            return None
            
        except Exception as e:
            self.logger.error(f"Error listing directory {dir_path}: {e}")
            return None
    
    def search_files(self, query: str, max_results: int = 10) -> Optional[List[Dict]]:
        """
        Search for files matching a query.
        
        Args:
            query: Search query
            max_results: Maximum number of results
            
        Returns:
            List of matching files or None if failed
        """
        if not self.enabled:
            return None
            
        try:
            result = self._send_tool_request("search_files", {
                "path": ".",
                "pattern": query
            })
            if result and "content" in result:
                # Parse the text content to extract file paths
                content_items = result["content"]
                if content_items and len(content_items) > 0:
                    text_content = content_items[0].get("text", "")
                    # Split by newlines and create file info
                    file_paths = text_content.strip().split('\n')
                    files = []
                    for path in file_paths[:max_results]:
                        if path.strip():
                            files.append({
                                "path": path.strip(),
                                "name": Path(path.strip()).name,
                                "type": "file"
                            })
                    return files
            return None
            
        except Exception as e:
            self.logger.error(f"Error searching files with query '{query}': {e}")
            return None
    
    def get_file_info(self, file_path: str) -> Optional[Dict]:
        """
        Get information about a file.
        
        Args:
            file_path: Path to the file
            
        Returns:
            File information or None if failed
        """
        if not self.enabled:
            return None
            
        try:
            result = self._send_tool_request("get_file_info", {"path": file_path})
            return result
            
        except Exception as e:
            self.logger.error(f"Error getting file info for {file_path}: {e}")
            return None
    
    def is_available(self) -> bool:
        """Check if the MCP filesystem client is available and working."""
        if not self.enabled:
            self.logger.info("MCP client disabled")
            return False
            
        if not self.process:
            self.logger.info("MCP process not started")
            return False
            
        try:
            # Try a simple operation to test connectivity
            result = self.list_directory(".")
            if result is not None:
                self.logger.info(f"MCP client available, found {len(result)} directory entries")
                return True
            else:
                self.logger.info("MCP client test failed - no directory listing result")
                return False
        except Exception as e:
            self.logger.error(f"MCP client test failed with exception: {e}")
            return False
    
    def close(self):
        """Close the MCP server connection."""
        if self.process:
            try:
                self.process.terminate()
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
            except Exception as e:
                self.logger.error(f"Error closing MCP server: {e}")
            finally:
                self.process = None
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


# Test function
def test_mcp_client():
    """Test the MCP filesystem client."""
    print("🧪 Testing MCP Filesystem Client...")
    
    # Enable debug logging
    logging.basicConfig(level=logging.DEBUG)
    
    client = FilesystemMCPClient()
    
    if not client.is_available():
        print("❌ MCP client not available")
        return
    
    print("✅ MCP client is available")
    
    # Test directory listing
    print("\n📁 Testing directory listing...")
    entries = client.list_directory(".")
    if entries:
        print(f"✅ Found {len(entries)} entries")
        for entry in entries[:5]:  # Show first 5
            print(f"   - {entry.get('name', 'unknown')} ({entry.get('type', 'unknown')})")
    else:
        print("❌ Directory listing failed")
    
    # Test file reading
    print("\n📄 Testing file reading...")
    test_file = "README.md"
    content = client.read_file(test_file)
    if content:
        print(f"✅ Successfully read {test_file} ({len(content)} characters)")
        print(f"   Preview: {content[:100]}...")
    else:
        print(f"❌ Failed to read {test_file}")
    
    # Test file search
    print("\n🔍 Testing file search...")
    search_results = client.search_files("px4", max_results=5)
    if search_results:
        print(f"✅ Found {len(search_results)} files matching 'px4'")
        for result in search_results[:3]:
            print(f"   - {result.get('path', 'unknown')}")
    else:
        print("❌ File search failed")
    
    client.close()
    print("\n✅ MCP client test completed")


if __name__ == "__main__":
    test_mcp_client() 