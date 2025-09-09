#!/usr/bin/env python3
"""
Setup script for PX4 MCP Server
Handles installation and configuration of the PX4 MCP server.
"""

import os
import sys
import subprocess
import json
from pathlib import Path

def check_python_version():
    """Check if Python version is compatible."""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required")
        sys.exit(1)
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} detected")

def install_dependencies():
    """Install required Python dependencies."""
    print("📦 Installing Python dependencies...")
    
    requirements = [
        "mcp>=1.0.0",
        "openai>=1.0.0",
        "sentence-transformers>=2.0.0",
        "chromadb>=0.4.0",
        "python-dotenv>=1.0.0",
        "click>=8.0.0",
        "rich>=13.0.0",
        "numpy>=1.21.0",
        "requests>=2.28.0"
    ]
    
    try:
        subprocess.check_call([
            sys.executable, "-m", "pip", "install"
        ] + requirements)
        print("✅ Python dependencies installed successfully")
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install Python dependencies: {e}")
        sys.exit(1)

def check_px4_firmware():
    """Check if PX4 firmware is available."""
    px4_path = Path("./PX4_firmware")
    if not px4_path.exists():
        print("⚠️  PX4 firmware directory not found")
        print("   Please clone the PX4 firmware repository:")
        print("   git clone https://github.com/PX4/PX4-Autopilot.git PX4_firmware")
        return False
    else:
        print("✅ PX4 firmware directory found")
        return True

def check_embeddings():
    """Check if embeddings database exists."""
    embeddings_path = Path("./px4_embeddings")
    if not embeddings_path.exists():
        print("⚠️  PX4 embeddings database not found")
        print("   Run the embedding generator to create the database:")
        print("   python embedding_generator.py")
        return False
    else:
        print("✅ PX4 embeddings database found")
        return True

def create_config_file():
    """Create MCP server configuration file."""
    config = {
        "name": "px4-mcp-server",
        "description": "MCP Server for PX4 Autopilot expertise and code search",
        "version": "1.0.0",
        "command": "python",
        "args": ["px4_mcp_server_stdlib.py"],
        "env": {
            "PYTHONPATH": ".",
            "MCP_FILESYSTEM_ENABLED": "true"
        }
    }
    
    config_path = Path("mcp-server-px4.json")
    with open(config_path, "w") as f:
        json.dump(config, f, indent=2)
    
    print(f"✅ MCP server configuration created: {config_path}")
    return config_path

def create_env_file():
    """Create .env file if it doesn't exist."""
    env_path = Path(".env")
    if not env_path.exists():
        env_content = """# PX4 MCP Server Environment Variables

# OpenAI API Key for advanced AI-powered responses
# OPENAI_API_KEY=your_openai_api_key_here

# Optional: Use a different OpenAI model
OPENAI_MODEL=gpt-4-turbo

# Optional: Enable more detailed logging
LOG_LEVEL=INFO

# Optional: Use a different embedding model
EMBEDDING_MODEL=all-MiniLM-L6-v2

# MCP Filesystem Configuration
MCP_FILESYSTEM_ENABLED=true
MCP_FILESYSTEM_TIMEOUT=30
"""
        with open(env_path, "w") as f:
            f.write(env_content)
        print("✅ .env file created")
        print("   Please edit .env and add your OpenAI API key")
    else:
        print("✅ .env file already exists")

def test_server():
    """Test the MCP server."""
    print("🧪 Testing MCP server...")
    
    try:
        # Test basic import
        import px4_mcp_server_stdlib
        print("✅ MCP server imports successfully")
        
        # Test knowledge base
        from px4_chatbot import PX4KnowledgeBase
        kb = PX4KnowledgeBase()
        print("✅ PX4 knowledge base initialized")
        
        print("✅ MCP server test passed")
        return True
        
    except Exception as e:
        print(f"❌ MCP server test failed: {e}")
        return False

def print_usage_instructions():
    """Print usage instructions."""
    print("\n" + "="*60)
    print("🎉 PX4 MCP Server Setup Complete!")
    print("="*60)
    
    print("\n📋 Usage Instructions:")
    print("1. Add your OpenAI API key to the .env file")
    print("2. Ensure PX4 firmware is available in ./PX4_firmware")
    print("3. Generate embeddings: python embedding_generator.py")
    print("4. Start the MCP server: python px4_mcp_server_stdlib.py")
    
    print("\n🔧 Integration with Chat Agents:")
    print("Add this to your chat agent's MCP configuration:")
    print("""
    {
      "mcpServers": {
        "px4": {
          "command": "python",
          "args": ["px4_mcp_server_stdlib.py"],
          "env": {
            "PYTHONPATH": ".",
            "MCP_FILESYSTEM_ENABLED": "true"
          }
        }
      }
    }
    """)
    
    print("\n🛠️  Available Tools:")
    tools = [
        "px4_query - Process PX4-related queries",
        "px4_code_search - Search PX4 codebase",
        "px4_domain_knowledge - Get PX4 domain knowledge",
        "px4_question_categorize - Categorize questions",
        "px4_flight_modes - Get available flight modes",
        "px4_common_issues - Get common PX4 issues",
        "px4_sensor_calibration - Get sensor calibration info",
        "px4_flight_modes_info - Get detailed flight mode info"
    ]
    
    for tool in tools:
        print(f"   • {tool}")
    
    print("\n📚 Documentation:")
    print("   • PX4 Documentation: https://docs.px4.io/")
    print("   • MCP Protocol: https://modelcontextprotocol.io/")
    print("   • GitHub: https://github.com/your-org/px4-mcp-server")

def main():
    """Main setup function."""
    print("🚀 Setting up PX4 MCP Server...")
    print("="*40)
    
    # Check Python version
    check_python_version()
    
    # Install dependencies
    install_dependencies()
    
    # Check PX4 firmware
    px4_available = check_px4_firmware()
    
    # Check embeddings
    embeddings_available = check_embeddings()
    
    # Create configuration files
    create_config_file()
    create_env_file()
    
    # Test server
    test_success = test_server()
    
    # Print instructions
    print_usage_instructions()
    
    if not px4_available or not embeddings_available:
        print("\n⚠️  Setup completed with warnings:")
        if not px4_available:
            print("   - PX4 firmware not found")
        if not embeddings_available:
            print("   - PX4 embeddings not found")
        print("   Please complete the missing components for full functionality.")
    elif test_success:
        print("\n✅ Setup completed successfully!")
    else:
        print("\n❌ Setup completed with errors. Please check the logs above.")

if __name__ == "__main__":
    main() 