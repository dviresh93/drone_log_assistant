#!/usr/bin/env python3
"""
Configuration setup script for ulog_parser_webapp.
Helps users set up their local configuration files.
"""

import os
import yaml
from pathlib import Path
from config.config_loader import ConfigLoader

def create_local_config():
    """Create a local configuration file with user input."""
    config_dir = Path("config")
    local_config_path = config_dir / "app_config_local.yaml"
    
    print("🔧 Setting up local configuration...")
    print("This will create app_config_local.yaml with your settings.")
    print("This file will be ignored by git for security.\n")
    
    # Check if local config already exists
    if local_config_path.exists():
        response = input("Local config already exists. Overwrite? (y/N): ")
        if response.lower() != 'y':
            print("Setup cancelled.")
            return
    
    # Get user preferences
    config = {}
    
    # LLM Provider
    print("\n1. LLM Provider Configuration")
    print("Choose your LLM provider:")
    print("  a) Ollama (local, free, no API key needed)")
    print("  b) OpenAI (cloud, requires API key)")
    
    provider_choice = input("Enter choice (a/b) [a]: ").lower() or 'a'
    
    if provider_choice == 'a':
        config["llm"] = {"provider": "ollama"}
        print("✅ Using Ollama (local LLM)")
    else:
        config["llm"] = {"provider": "openai"}
        print("✅ Using OpenAI (cloud LLM)")
    
    # OpenAI Configuration (if selected)
    if provider_choice == 'b':
        print("\n2. OpenAI Configuration")
        api_key = input("Enter your OpenAI API key: ").strip()
        if api_key:
            config["security"] = {"openai_api_key": api_key}
            print("✅ OpenAI API key configured")
        else:
            print("⚠️  No API key provided, will use rule-based responses")
    
    # MCP Server Configuration
    print("\n3. PX4 Agent MCP Server Configuration")
    px4_url = input("Enter PX4 Agent URL [http://localhost:8080]: ").strip()
    if px4_url:
        config["mcp"] = {"px4_agent_url": px4_url}
    else:
        config["mcp"] = {"px4_agent_url": "http://localhost:8080"}
    print("✅ PX4 Agent URL configured")
    
    # Logging Configuration
    print("\n4. Logging Configuration")
    print("Choose logging level:")
    print("  a) DEBUG (most verbose)")
    print("  b) INFO (recommended)")
    print("  c) WARNING (less verbose)")
    print("  d) ERROR (least verbose)")
    
    log_choice = input("Enter choice (a/b/c/d) [b]: ").lower() or 'b'
    log_levels = {'a': 'DEBUG', 'b': 'INFO', 'c': 'WARNING', 'd': 'ERROR'}
    config["logging"] = {"level": log_levels.get(log_choice, 'INFO')}
    print(f"✅ Logging level set to {log_levels.get(log_choice, 'INFO')}")
    
    # Performance Configuration
    print("\n5. Performance Configuration")
    enable_cache = input("Enable caching? (Y/n): ").lower() or 'y'
    config["performance"] = {"enable_caching": enable_cache == 'y'}
    print(f"✅ Caching {'enabled' if enable_cache == 'y' else 'disabled'}")
    
    # Write configuration
    try:
        # Ensure config directory exists
        config_dir.mkdir(exist_ok=True)
        
        with open(local_config_path, 'w', encoding='utf-8') as f:
            yaml.dump(config, f, default_flow_style=False, indent=2)
        
        print(f"\n✅ Configuration saved to {local_config_path}")
        print("This file is ignored by git for security.")
        
    except Exception as e:
        print(f"❌ Error saving configuration: {e}")
        return
    
    # Test configuration
    print("\n6. Testing Configuration...")
    test_config()

def test_config():
    """Test the configuration by loading it."""
    try:
        config = ConfigLoader()
        config.print_config_summary()
        
        print("\n✅ Configuration loaded successfully!")
        
        # Check for potential issues
        if config.get_llm_provider() == "openai" and not config.is_openai_configured():
            print("⚠️  Warning: OpenAI selected but no API key configured")
        
        if not config.is_ollama_configured() and config.get_llm_provider() == "ollama":
            print("⚠️  Warning: Ollama selected but not properly configured")
        
        print("\n🎉 Configuration setup complete!")
        print("You can now start the application.")
        
    except Exception as e:
        print(f"❌ Error testing configuration: {e}")

def show_current_config():
    """Show the current configuration."""
    try:
        config = ConfigLoader()
        config.print_config_summary()
    except Exception as e:
        print(f"❌ Error loading configuration: {e}")

def main():
    """Main setup function."""
    print("🚀 ulog_parser_webapp Configuration Setup")
    print("=" * 50)
    
    while True:
        print("\nChoose an option:")
        print("1. Create new local configuration")
        print("2. Show current configuration")
        print("3. Exit")
        
        choice = input("\nEnter choice (1-3): ").strip()
        
        if choice == '1':
            create_local_config()
        elif choice == '2':
            show_current_config()
        elif choice == '3':
            print("Goodbye!")
            break
        else:
            print("Invalid choice. Please try again.")

if __name__ == "__main__":
    main() 