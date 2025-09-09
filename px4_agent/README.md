# PX4 Agent - Intelligent PX4 Autopilot Assistant

An advanced AI-powered assistant for PX4 autopilot development, configuration, and troubleshooting. Combines semantic code search with comprehensive PX4 domain expertise.

## 🚀 Features

- **🧠 Intelligent Code Search**: Vector database with semantic search across entire PX4 codebase
- **🤖 Expert Chatbot**: AI-powered assistant with deep PX4 knowledge 
- **📊 Smart Analytics**: Code complexity analysis, module identification, and insights
- **⚡ Git-Aware Updates**: Incremental processing of only changed files
- **🎯 Advanced Filtering**: Search by module, language, complexity, function names
- **💬 Interactive Chat**: Natural language interface for PX4 questions
- **🔄 Smart Re-ranking**: Advanced context re-ranking for better relevance
- **📈 Response Evaluation**: Automatic quality assessment and improvement

## 🎯 What Can You Ask?

- *"How do I calibrate the compass on Pixhawk 6X?"*
- *"What's the difference between Position and Altitude mode?"*
- *"Show me the attitude controller code"*
- *"How to configure failsafes in PX4?"*
- *"What sensors are required for autonomous flight?"*
- *"How to set up SITL simulation?"*
- *"Find all functions related to mission planning"*

## 🚀 Quick Start

### 1. Initial Setup
```bash
# Clone this repository
git clone <your-repo-url>
cd px4_agent

# Run the complete setup (clones PX4 firmware + generates embeddings)
./setup.sh
```

### 2. Configure API Key (Optional - for AI-powered responses)
```bash
# Setup chatbot with .env configuration
./setup_chatbot.sh

# Edit .env file to add your OpenAI API key
nano .env
# Change: OPENAI_API_KEY=your_openai_api_key_here
# To: OPENAI_API_KEY=sk-your-actual-key-here
```

### 3. Start Chatting with PX4!
```bash
# Interactive chat mode
python px4_chatbot.py

# Or ask a single question
python px4_chatbot.py -q "How do I configure a Pixhawk?"

# Show detailed evaluation
python px4_chatbot.py -q "How to setup failsafes?" --show-eval
```

### 4. Advanced Code Search
```bash
# Search by topic
python embedding_generator.py search -q "attitude control"

# Filter by module and language
python embedding_generator.py search -q "sensor calibration" -m commander -l cpp

# Find specific functions
python embedding_generator.py search -q "flight controller" -f "control_attitude"

# View database statistics
python embedding_generator.py stats
```

## 🤖 Chatbot Modes

### Rule-Based Mode (Default)
- No API key required
- Uses PX4 knowledge base + vector search
- Great for code lookup and basic questions
- Includes evaluation and re-ranking

### AI-Powered Mode (With .env Configuration)
- Requires OpenAI API key in `.env` file
- Advanced natural language understanding
- Automatic response improvement
- More detailed explanations and context

```bash
# Configuration in .env file
OPENAI_API_KEY=sk-your-key-here
OPENAI_MODEL=gpt-4  # Optional: change model
LOG_LEVEL=INFO      # Optional: set logging level
```

## 📊 What's Inside

```
px4_agent/
├── PX4_firmware/           # PX4 autopilot codebase (submodule)
├── px4_embeddings/         # Vector database with code embeddings
├── px4_chatbot.py          # 🤖 Intelligent PX4 assistant
├── px4_evaluator.py        # 📊 Advanced evaluation & re-ranking
├── embedding_generator.py  # 🧠 Enhanced code search engine
├── demo_evaluation.py      # 🎯 Evaluation system demo
├── .env.example           # 🔑 Environment configuration template
├── setup.sh               # 🚀 One-command setup
├── setup_chatbot.sh       # 🤖 Chatbot-specific setup
└── requirements.txt       # 📦 Python dependencies
```

## 🎯 Example Interactions

### Configuration Help
```
You: How do I calibrate sensors on Pixhawk?

PX4 Assistant (Quality: 0.85): 🔧 PX4 Configuration Help

For sensor calibration in PX4:
1. Connect to QGroundControl
2. Go to Vehicle Setup > Sensors  
3. Follow the calibration wizard for each sensor
4. Mandatory: Compass, Accelerometer, Gyroscope

📄 Relevant Code References (re-ranked for relevance):
• src/modules/sensors/sensor_calibration.cpp
• src/modules/commander/calibration_routines.cpp
```

### Code Search with Evaluation
```
You: Show me attitude controller code

PX4 Assistant (Quality: 0.92): 📄 Found 15 relevant code references:

1. src/modules/mc_att_control/mc_att_control_main.cpp (Score: 0.847)
   Multicopter attitude controller implementation
   
2. src/modules/fw_att_control/fw_att_control_main.cpp (Score: 0.823)  
   Fixed-wing attitude controller

🔍 Evaluation Details:
   Overall Score: 0.92 | Completeness: 0.95 | PX4 Specificity: 0.88
```

### Flight Operations
```
You: What's the difference between Position and Altitude mode?

PX4 Assistant (Quality: 0.78): 🚁 PX4 Flight Operations

Position Mode:
• Full GPS-based position control
• Stick inputs control velocity in horizontal plane
• Requires GPS lock and position estimate

Altitude Mode:  
• Altitude hold with manual horizontal control
• Stick inputs directly control roll/pitch
• Only requires barometer (no GPS needed)
```

## 🔧 Advanced Features

### Smart Re-ranking & Evaluation
The system includes advanced evaluation capabilities:

```bash
# Demo the evaluation system
python demo_evaluation.py

# See evaluation details
python px4_chatbot.py -q "How to configure PX4?" --show-eval
```

**Features:**
- **Context Re-ranking**: Prioritizes PX4-specific code over generic results
- **Quality Scoring**: Evaluates completeness, accuracy, actionability, safety
- **Automatic Improvement**: Uses AI to enhance poor responses
- **Performance Tracking**: Monitors system effectiveness

### Git-Aware Updates
The system only processes changed files, making updates incredibly fast:

```bash
# Update PX4 firmware
cd PX4_firmware && git pull origin main && cd ..

# Smart update (only processes changed files - takes ~2 minutes vs 30 minutes)
python embedding_generator.py process --smart-update
```

### Rich Search Filters
```bash
# Find complex functions in specific modules
python embedding_generator.py search -q "control algorithm" -m mc_att_control -c 10-25

# Search by programming language
python embedding_generator.py search -q "sensor driver" -l c

# Find specific chunk types
python embedding_generator.py search -q "initialization" -t function
```

### Database Analytics
```bash
python embedding_generator.py stats
```
Shows:
- Total code chunks processed
- Language distribution (C/C++/Python/etc.)
- Module breakdown
- Database size and performance metrics
- Evaluation system performance

## 🛠️ Requirements

- Python 3.8+
- Git with SSH access to PX4 repository
- ~4GB disk space for PX4 firmware + embeddings
- Optional: OpenAI API key for advanced AI responses (configured in `.env`)

## ⚙️ Configuration

All configuration is managed through the `.env` file:

```bash
# Copy example and edit
cp .env.example .env
nano .env
```

**Available Settings:**
- `OPENAI_API_KEY`: Your OpenAI API key for AI-powered responses
- `OPENAI_MODEL`: OpenAI model to use (default: gpt-4)
- `LOG_LEVEL`: Logging level (DEBUG, INFO, WARNING, ERROR)
- `EMBEDDING_MODEL`: Sentence transformer model (default: all-MiniLM-L6-v2)

## 🤝 Contributing

This project helps developers work more efficiently with PX4. Contributions welcome!

- Add new PX4 knowledge domains
- Improve search algorithms  
- Enhance chatbot responses
- Add new analysis features
- Improve evaluation metrics

## 📚 Based on PX4 Documentation

This assistant incorporates knowledge from the official [PX4 Autopilot User Guide](https://docs.px4.io/main/en), covering:

- Flight controllers (Pixhawk series, CUAV, etc.)
- Flight modes and operations
- Sensor integration and calibration  
- Safety features and failsafes
- Development and customization
- Troubleshooting and maintenance

## ⚡ Performance

- **Initial setup**: 10-30 minutes (one-time)
- **Incremental updates**: ~2 minutes (only changed files)
- **Search queries**: Near-instantaneous  
- **Database size**: ~200MB for full PX4 codebase
- **Memory usage**: ~2GB during processing, ~500MB during search
- **Response evaluation**: ~50ms per response
- **Re-ranking**: ~100ms for 8 chunks

## 🔒 Security

- **API Keys**: Stored securely in `.env` file (never committed to git)
- **Local Processing**: Vector database and search run entirely locally
- **Privacy**: No data sent to external services except OpenAI API calls (optional)

---

🚁 **Happy flying with PX4!** 🚁