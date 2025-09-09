#!/bin/bash
# Setup script for PX4 Expert Chatbot

set -e

echo "🤖 Setting up PX4 Expert Chatbot..."

# Check if embeddings exist
if [ ! -d "px4_embeddings" ]; then
    echo "⚠️  No embeddings found. Please run ./setup.sh first to generate embeddings."
    echo "   This will:"
    echo "   1. Clone PX4 firmware"
    echo "   2. Generate code embeddings"
    echo "   3. Set up the knowledge base"
    echo ""
    read -p "Would you like to run the full setup now? (y/n): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        ./setup.sh
    else
        echo "❌ Cannot proceed without embeddings. Run ./setup.sh first."
        exit 1
    fi
fi

# Install additional dependencies for chatbot
echo "📦 Installing chatbot dependencies..."
echo "   Installing OpenAI client (compatible with v1.0.0+)..."
pip install "openai>=1.0.0" python-dotenv

# Setup .env file if it doesn't exist
if [ ! -f ".env" ]; then
    echo ""
    echo "🔑 Setting up environment configuration..."
    echo "   Copying .env.example to .env"
    cp .env.example .env
    echo ""
    echo "⚠️  IMPORTANT: Edit the .env file to add your OpenAI API key!"
    echo "   1. Get your API key from: https://platform.openai.com/account/api-keys"
    echo "   2. Edit .env file and replace 'your_openai_api_key_here' with your actual key"
    echo "   3. Or run: echo 'OPENAI_API_KEY=sk-your-key-here' > .env"
    echo ""
else
    echo "✅ .env file already exists"
fi

echo ""
echo "🎉 PX4 Expert Chatbot setup complete!"
echo ""
echo "🚀 Usage:"
echo ""
echo "  🗣️  Interactive chat:"
echo "    python px4_chatbot.py"
echo ""
echo "  ❓ Single question:"
echo "    python px4_chatbot.py -q 'How do I calibrate sensors?'"
echo ""
echo "  🔍 With evaluation details:"
echo "    python px4_chatbot.py -q 'How to configure PX4?' --show-eval"
echo ""
echo "💡 The chatbot works in two modes:"
echo "   • Rule-based: Uses PX4 knowledge + vector search (no API key needed)"
echo "   • AI-powered: Uses GPT-4 for advanced responses (requires OpenAI API key in .env)"
echo ""
echo "🔧 Configuration:"
echo "   • Edit .env file to set your OpenAI API key"
echo "   • The system automatically loads environment variables from .env"
echo "   • Compatible with OpenAI API v1.0.0+"
echo ""
echo "🎯 Example questions to try:"
echo "   • 'How do I configure a Pixhawk 6X?'"
echo "   • 'What's the difference between Position and Altitude mode?'"
echo "   • 'Show me the attitude controller code'"
echo "   • 'How to set up failsafes?'"
echo "   • 'What sensors are required for autonomous flight?'" 