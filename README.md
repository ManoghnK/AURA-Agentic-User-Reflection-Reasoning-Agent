# ✨ AURA - Agentic User-Reflection Reasoning Assistant

**AI-powered LinkedIn post generation through reflection-based reasoning**

AURA uses a unique 6-module pipeline to help you create authentic, personalized LinkedIn posts across four distinct content types. Instead of generic AI writing, AURA guides you through thoughtful reflection questions to extract your genuine insights and experiences.

![AURA Interface](Results/careerlearningdemo.png)

## 🎯 Features

- **4 Post Types**: AI Trend/News, Career Learning, Project Update, Personal Insight
- **Reflection-Based**: Generates personalized questions to extract authentic content
- **Fine-Tuned Model**: Uses custom-trained Mistral-7B via Colab API for high-quality outputs
- **Smart Content Retrieval**: 
  - Fetches news (NewsAPI), papers (arXiv), discussions (HackerNews)
  - GitHub README extraction with markdown cleaning
  - URL content extraction for Career Learning
  - PDF/DOCX file support
- **Abstractive Summarization**: Uses facebook/bart-large-cnn for intelligent content summaries
- **Iterative Refinement**: Refine posts with natural language commands
- **Modern UI**: Next.js chat interface with copy-to-clipboard functionality

## 🏗️ System Architecture

![System Architecture](Results/systemarchitecture.png)

The AURA system follows a 6-module pipeline architecture that processes user input through multiple stages of content retrieval, semantic analysis, reflection generation, and post creation.

## 📋 Prerequisites

### Required
- **Python 3.10+** (Python 3.14 recommended)
- **Node.js 18+** (for Next.js frontend)
- **Google Colab account** (free tier works)
- **ngrok account** (free tier works) - Get token from https://dashboard.ngrok.com

### Optional
- **NewsAPI key** - For AI Trend/News posts (100 requests/day free tier)
- **GitHub Personal Access Token** - For private repo access (5000 requests/hour)
- **GPU** - Local GPU optional; Colab provides free GPU compute

### Supported Platforms
- macOS (tested on Apple Silicon M1/M2/M3)
- Linux (Ubuntu 20.04+)
- Windows 10/11 with WSL2

## 🚀 Quick Start

### 1. Clone the Repository

```bash
git clone <repository-url>
cd AURA
```

### 2. 🔥 Run the Colab API Server (REQUIRED FIRST STEP)

**This must be running before starting the backend!**

1. **Open the notebook**: Upload `AURA.ipynb` to Google Colab or open it directly
2. **Set your ngrok token**: 
   - Get your token from https://dashboard.ngrok.com/get-started/your-authtoken
   - Replace `YOUR_TOKEN_HERE` in the last cell with your actual token
3. **Run the cells**: 
   - Start FastAPI server
   - **Start ngrok tunnel** - This is the critical cell!
4. **Copy the ngrok URL**: Look for output like:
   ```
   ======================================================================
     YOUR URL:
   ======================================================================
   
   https://xxxx-xx-xxx-xxx-xx.ngrok-free.app
   
   ======================================================================
   COLAB_API_URL=https://xxxx-xx-xxx-xxx-xx.ngrok-free.app
   ======================================================================
   ```
5. **Keep the cell running**: Do not stop the last cell - it keeps the server alive

**What the notebook does:**
- Loads `mistralai/Mistral-7B-Instruct-v0.2` (reflection/question generation)
- Loads `Manoghn/voicecraft-mistral-7b` (fine-tuned post generation)
- Creates FastAPI endpoints: `/health` and `/api/generate`
- Exposes via ngrok tunnel for external access
- Provides GPU acceleration (T4/P100/A100 depending on Colab tier)

**Important notes:**
- ⚠️ Must be running BEFORE starting backend
- Free Colab sessions timeout after ~12 hours of inactivity
- If disconnected, re-run all cells and update COLAB_API_URL in `.env`
- Pro tip: Use Colab Pro for longer sessions and better GPUs

### 3. Backend Setup

```bash
# Create virtual environment
python3 -m venv .venv

# Activate it
source .venv/bin/activate  # On macOS/Linux
# OR
.venv\Scripts\activate  # On Windows

# Install dependencies
pip install -r requirements.txt

# Verify installation
python -c "import fastapi, transformers, torch; print('✅ All core packages installed')"
```

**Troubleshooting Installation:**
```bash
# If torch installation fails on Apple Silicon Mac:
pip install torch --index-url https://download.pytorch.org/whl/cpu

# If you encounter version conflicts:
pip install --upgrade pip
pip install -r requirements.txt --force-reinstall

# Check Python version (must be 3.10+):
python --version
```

### 4. Frontend Setup

```bash
cd aura-frontend
npm install
cd ..
```

### 5. Configure Environment

```bash
# Copy the example file
cp .env.example .env

# Edit .env with your Colab ngrok URL from Step 2
nano .env  # or use any text editor
```

Your `.env` file should contain:
```bash
# ============================================================================
# REQUIRED: Colab API Configuration
# ============================================================================
USE_COLAB_API=true
COLAB_API_URL=https://xxxx-xx-xxx-xxx-xx.ngrok-free.app

# ============================================================================
# OPTIONAL: External API Keys
# ============================================================================
# NewsAPI - For AI Trend/News posts (get from: https://newsapi.org/)
NEWSAPI_KEY=your_newsapi_key_here

# GitHub - For private repos (get from: https://github.com/settings/tokens)
GITHUB_TOKEN=your_github_token_here

# ============================================================================
# MODEL CONFIGURATION
# ============================================================================
# Fine-tuned model repository (leave as default)
HUGGINGFACE_MODEL_REPO=Manoghn/voicecraft-mistral-7b

# ============================================================================
# SERVER CONFIGURATION
# ============================================================================
HOST=0.0.0.0
PORT=7860
```

### 6. Run AURA

**⚠️ STARTUP ORDER IS CRITICAL:**

```bash
# Step 1: Ensure Colab notebook is running with ngrok tunnel
#         (See Step 2 above - cell must show "Running... don't stop this cell")

# Step 2: Start Backend (Terminal 1)
source .venv/bin/activate
python app.py
# Wait for: "✅ Uvicorn running on http://0.0.0.0:7860"

# Step 3: Start Frontend (Terminal 2)
cd aura-frontend
npm run dev
# Wait for: "✓ Ready on http://localhost:3000"
```

Access the app at: `http://localhost:3000`

**Deployment Checklist:**
- ✅ Colab notebook running with ngrok URL visible
- ✅ COLAB_API_URL set in `.env` matches ngrok output
- ✅ Backend running on port 7860 (check http://localhost:7860/health)
- ✅ Frontend running on port 3000

## 📂 Project Structure

```
AURA/
├── .env                          # API keys and configuration
├── .env.example                  # Configuration template
├── requirements.txt              # Python dependencies
├── config.py                     # Backend configuration
├── app.py                        # FastAPI backend server
├── AURA.ipynb                    # 🔥 Colab notebook for GPU inference
│
├── modules/                      # Core pipeline modules
│   ├── __init__.py
│   ├── module1_topic_initializer.py      # Input validation
│   ├── module2_content_retriever.py      # Multi-source content fetching
│   ├── module3_semantic_analyzer.py      # Complexity analysis
│   ├── module4_reflection_generator.py   # Question generation (Colab)
│   ├── module5_draft_generator.py        # Post generation (Colab)
│   └── module6_refinement_engine.py      # Post refinement (Colab)
│
├── utils/                        # Utility functions
│   └── colab_api_client.py      # Colab API integration
│
└── aura-frontend/                # Next.js frontend
    ├── src/
    │   ├── app/                  # Next.js app router
    │   ├── components/           # React components
    │   │   ├── chat/            # Chat UI (MessageBubble, SummaryCard, DraftCard)
    │   │   ├── sidebar/         # Sidebar navigation
    │   │   └── settings/        # Settings drawer
    │   ├── store/               # Zustand state management
    │   └── hooks/               # Custom React hooks
    ├── public/                   # Static assets
    └── package.json             # Node.js dependencies
```

## 🎨 How AURA Works

### 6-Module Pipeline

1. **Topic Initialization**: Validates input and determines strategy
2. **Content Retrieval**: Fetches relevant content (news, papers, GitHub repos)
3. **Complexity Analysis**: Analyzes content to determine question count
4. **Reflection Q&A**: Generates personalized questions + follow-ups
5. **Draft Generation**: Creates LinkedIn post from your reflections
6. **Iterative Refinement**: Refines post based on your feedback

### Workflow Example

```
User: "Gemini 3 release"
↓
AURA: Fetches news, analyzes complexity
↓
AURA: "What aspects of Gemini 3 interest you most?"
User: Answers question
↓
AURA: Generates 3 follow-up questions
User: Answers both
↓
AURA: Repeats for 3 total questions
↓
AURA: Generates draft post
↓
User: "make it shorter"
AURA: Refines draft
↓
User: "done"
AURA: Saves post ✅
```

## 🎭 Post Types

### 📰 AI Trend / News
- **Input**: News topic or trend (e.g., "GPT-5 release")
- **Content**: Fetches latest news articles (NewsAPI), research papers (arXiv), and community discussions (HackerNews)
- **Retrieval**: External sources only
- **Questions**: 3 initial + 2 follow-ups per question
- **Style**: Third-person, analytical, forward-thinking

![AI Trend Demo](Results/aitrenddemo.png)

### 🎓 Career Learning
- **Input**: Article/blog URL (e.g., "https://blog.example.com/python-tips")
- **Content**: Extracts and summarizes content from provided URL
- **Retrieval**: User content only (no external sources)
- **Questions**: 3 initial + 2 follow-ups per question
- **Style**: First-person, reflective, lesson-focused
- **Note**: Paste URL directly as topic; content is automatically extracted

![Career Learning Demo](Results/careerlearningdemo.png)

### 🚀 Project Update
- **Input**: GitHub repository URL (e.g., "https://github.com/user/project")
- **Content**: Fetches README, analyzes repository structure, finds related arXiv papers
- **Retrieval**: GitHub repo + related research papers
- **Questions**: 3 initial + 2 follow-ups per question
- **Style**: Technical, achievement-focused, problem-solution narrative
- **Features**:
  - Automatic README extraction (supports main/master branches)
  - Markdown cleaning (removes code blocks, headers, artifacts)
  - Fallback to raw GitHub URL if PyGithub unavailable

![Project Update Demo](Results/projectdemo.png)

### 💭 Personal Insight
- **Input**: Your personal thoughts or experience
- **Content**: Your direct input + light external context (HackerNews)
- **Retrieval**: Minimal external sources for perspective
- **Questions**: 3 initial + 2 follow-ups per question
- **Style**: Vulnerable, authentic, growth-oriented

## 📊 Performance & Evaluation

### Model Performance Metrics

AURA uses a fine-tuned Mistral-7B model that has been evaluated on multiple quality dimensions:

#### ROUGE Scores
![ROUGE Metrics](Results/ROUGE_metrics.png)

ROUGE (Recall-Oriented Understudy for Gisting Evaluation) scores measure the quality of generated summaries and posts against reference texts.

#### Custom Quality Metrics
![Custom Metrics 1](Results/custom_metrics.png)

![Custom Metrics 2](Results/custom_metrics2.png)

Our evaluation framework assesses posts across multiple dimensions:
- **Authenticity**: How genuine and personal the post feels
- **Clarity**: Readability and message coherence
- **Engagement**: Potential for audience interaction
- **Professionalism**: Appropriate tone for LinkedIn
- **Relevance**: Content alignment with the topic

## 🔧 Configuration

### Environment Variables

Add `.env`:

```bash
# NewsAPI - Required for AI Trend/News posts
NEWSAPI_KEY=your_key_here

# GitHub - Required for private repos, optional for public
GITHUB_TOKEN=your_token_here

# Colab API - Required for model inference
USE_COLAB_API=true
COLAB_API_URL=https://your-ngrok-url.ngrok-free.app

# HuggingFace Model - Fine-tuned Mistral-7B
HUGGINGFACE_MODEL_REPO=Manoghn/voicecraft-mistral-7b

# Server settings
HOST=0.0.0.0
PORT=7860
```

### Runtime Configuration

You can also set API keys in the UI Settings panel:
- NewsAPI Key
- GitHub Token
- Toggle Colab API usage
- Toggle high-quality mode

## 🧠 Content Retrieval Details

### Module 2: ContentRetrieverEnhanced

**AI Trend/News:**
- NewsAPI: Latest articles (last 30 days)
- arXiv: Recent papers (last 2 years)
- HackerNews: Community discussions

**Career Learning:**
- URL content extraction with BeautifulSoup
- Targets article/main containers
- Removes navigation, scripts, boilerplate
- Falls back to meta description if needed

**Project Update:**
- GitHub README via PyGithub or raw URL fallback
- Markdown cleaning (code blocks, headers, bullets removed)
- Related arXiv papers (last 5 years)
- Handles both main/master branches

**Personal Insight:**
- User input processing
- Light HackerNews context for perspective

### Summarization Pipeline

1. **Primary**: facebook/bart-large-cnn (abstractive)
   - Runs on CPU to avoid CUDA conflicts
   - Min 50 words, max 200 words
   - High-quality natural language summaries

2. **Fallback**: Extractive summary
   - First 200 words of combined text
   - Used when abstractive fails or unavailable

3. **Per-Item Summaries**:
   - Individual mini-summaries for each source
   - Displayed in UI with copy functionality
   - Includes title, URL, and preview

## 🐛 Troubleshooting

### Backend Issues

**Port already in use (7860):**
```bash
# Find and kill process
lsof -ti:7860 | xargs kill -9
# Or use different port
uvicorn app:app --host 0.0.0.0 --port 8000
```

**Import errors:**
```bash
# Ensure virtual environment is activated
source .venv/bin/activate
# Reinstall dependencies
pip install --upgrade -r requirements.txt
```

**Models won't load:**
```bash
# Check PyTorch installation
python -c "import torch; print(torch.__version__)"

# Check transformers
python -c "import transformers; print(transformers.__version__)"
```

**NewsAPI/GitHub rate limits:**
- NewsAPI: 100 requests/day on free tier
- GitHub: 60/hour without token, 5000/hour with token
- Set tokens in UI Settings or `.env`

**Colab API connection failed:**
- Verify ngrok tunnel is active in Colab
- Check COLAB_API_URL in `.env` matches ngrok URL
- Toggle USE_COLAB_API=false to use local fallback

### Frontend Issues

**Port already in use (3000):**
```bash
# Find and kill process
lsof -ti:3000 | xargs kill -9
# Or use different port
npm run dev -- -p 3001
```

**Module not found errors:**
```bash
# Remove node_modules and reinstall
rm -rf node_modules package-lock.json
npm install
```

**API connection refused:**
- Verify backend is running on http://localhost:7860
- Check browser console for CORS errors
- Ensure `.env.local` not overriding API URL

**UI not updating after changes:**
```bash
# Clear Next.js cache
rm -rf .next
npm run dev
```

### Common Issues

**"Failed to connect to Colab API" or "Connection refused":**
- ⚠️ **Most common issue**: Colab notebook not running
- Solution: Go to Colab, ensure last cell shows "Running... don't stop this cell"
- Verify ngrok URL in `.env` matches current Colab output
- Test manually: `curl https://your-ngrok-url.ngrok-free.app/health`

**Colab session disconnected:**
- Colab sessions timeout after ~12 hours of inactivity
- Re-run all cells in the notebook
- Copy the NEW ngrok URL (it changes each time)
- Update COLAB_API_URL in `.env`
- Restart backend: `python app.py`

**Questions not generating:**
- Verify Colab API is running and accessible
- Check module 4 logs for model inference errors
- Test endpoint: `curl -X POST https://your-ngrok-url/api/generate -H "Content-Type: application/json" -d '{"prompt":"test","model_id":"reflection"}'`

**Draft generation slow (>30 seconds):**
- Colab API (Mistral-7B) typically takes 5-15 seconds
- Slow = Colab GPU may be idle/disconnected
- Check Colab runtime status (should show GPU connected)
- Free tier uses slower GPUs (T4) vs Pro (A100)

**Summaries showing "(Content could not be extracted)":**
- **Career Learning URL**: Page may block scraping; try different URL or use PDF upload
- **Project Update**: Ensure GitHub repo is public or GITHUB_TOKEN is set
- **Check backend logs**: `/tmp/aura-backend.log` for detailed errors

**Out of memory:**
- Models require ~8GB RAM minimum
- For CPU-only: Reduce batch sizes or use smaller models

## 📖 Usage Tips

1. **Be specific in reflections**: More detail = better posts
2. **Use refinement**: Try "shorter", "more professional", "add emojis", etc.
3. **Switch post types**: Each type has different style and questions
4. **Review summary**: Read content summary before answering questions
5. **Career Learning**: Paste URLs directly as topics for automatic content extraction
6. **Project Update**: Use GitHub URLs (e.g., `https://github.com/user/repo`) for automatic README extraction
7. **Use copy buttons**: Summary and draft cards have copy-to-clipboard functionality
8. **PDF/DOCX support**: Upload documents directly for Career Learning posts
9. **Watch Colab connection**: If draft generation fails, check Colab GPU status and ngrok tunnel
10. **Iterate with refinement**: Generate multiple drafts with different tones to find the perfect post

## 🔐 Security Notes

- API keys stored in `.env` (not committed to git)
- Session data not persisted (cleared on restart)
- No user authentication (local use only)

## 📝 License

MIT License - See LICENSE file

## 👤 Author

Created by Manoghn

---

**Ready to create authentic LinkedIn posts?**

**Step 1**: Open `AURA.ipynb` in Colab → Run all cells → Copy ngrok URL  
**Step 2**: Update `COLAB_API_URL` in `.env`  
**Step 3**: `python app.py` (backend on port 7860)  
**Step 4**: `cd aura-frontend && npm run dev` (frontend on port 3000)  
**Step 5**: Open http://localhost:3000 and start reflecting! ✨

**Remember**: Keep the Colab notebook running while using the app!