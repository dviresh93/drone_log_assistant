#!/bin/bash
# Enhanced setup script for PX4 Agent with advanced embeddings

set -e

echo "🚀 Setting up Enhanced PX4 Agent..."

# Check if PX4_firmware directory exists
if [ ! -d "PX4_firmware" ]; then
    echo "📥 Adding PX4 firmware as submodule..."
    git submodule add git@github.com:Auterion/PX4_firmware_private_Freefly.git PX4_firmware
    echo "✅ Submodule added successfully"
else
    echo "📁 PX4_firmware directory already exists, updating submodule..."
    git submodule update --init --recursive
    echo "✅ Submodule updated"
fi

# Install Python dependencies
echo "📦 Installing Python dependencies..."
pip install -r requirements.txt
echo "✅ Dependencies installed"

# Generate embeddings with smart processing
echo "🧠 Generating embeddings for PX4 firmware..."
echo "   This may take 10-30 minutes depending on your system..."
python embedding_generator.py process --smart-update

echo ""
echo "🎉 Setup complete!"
echo ""
echo "📖 Usage examples:"
echo ""
echo "  🔍 Search for similar code:"
echo "    python embedding_generator.py search -q 'flight controller initialization'"
echo "    python embedding_generator.py search -q 'sensor calibration' -m commander"
echo "    python embedding_generator.py search -q 'attitude control' -l cpp -c 5-15"
echo ""
echo "  📊 View database statistics:"
echo "    python embedding_generator.py stats"
echo ""
echo "  🔄 Update embeddings after PX4 firmware changes:"
echo "    cd PX4_firmware && git pull origin main && cd .."
echo "    python embedding_generator.py process --smart-update"
echo ""
echo "  🔧 Force regenerate all embeddings:"
echo "    python embedding_generator.py process --force-update"
echo ""
echo "🎯 Advanced search options:"
echo "  -m, --module      Filter by PX4 module (commander, navigator, etc.)"
echo "  -l, --language    Filter by language (c, cpp, python, etc.)"
echo "  -t, --chunk-type  Filter by type (function, class, documentation, etc.)"
echo "  -c, --complexity  Filter by complexity range (e.g., '5-15')"
echo "  -f, --function    Filter by function name"
echo "  -n, --limit       Number of results (default: 10)"
echo ""
echo "💡 The system uses git-aware smart updates - only changed files are reprocessed!" 