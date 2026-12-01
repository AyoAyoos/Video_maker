# Manim Video Agent

An agentic platform that turns a topic (e.g. "Why does the Fourier transform work?") into a finished 3Blue1Brown-style explainer video: plan, script, Manim animation, voiceover, and final MP4, with minimal human input.

**Stack:** Python 3.11+, Manim Community Edition, NVIDIA NIM (OpenAI-compatible API) for planning/coding/review, Gemini TTS for voiceover, LangGraph, ffmpeg, Streamlit (UI)

---

## 🎬 Demo

```bash
python -m app.main "Why does the Fourier transform work?"
```

Outputs a complete narrated video in `workspace/run_<timestamp>_<topic>/final/final.mp4`

---

## 🏗 Architecture

```
Topic
  |
  v
[1 Planner] ---------> lesson outline (JSON)
  |
  v
[2 Storyboarder] ----> per-scene narration + visual description (JSON)
  |
  v   (for each scene, in parallel or in sequence)
[3 Manim Coder] ------> scene_XX.py
  |
  v
[4 Renderer] ---------> low-quality preview render
  |   \
  |    \-- error? --> [5 Fixer] --(retry up to N)--> back to Renderer
  v
[6 Visual Reviewer] --> checks frames vs storyboard (optional loop back to Coder)
  |
  v
[7 Voiceover] --------> scene_XX.wav (TTS from narration)
  |
  v
[8 Assembler] --------> sync audio + video, concat scenes (ffmpeg)
  |
  v
final.mp4  (+ captions .srt)
```

**Key Features:**
- **Render-Fix Loop**: Automatic code fixing with LLM (max 4 attempts)
- **Visual Review**: A vision model checks rendered frames against storyboard
- **3b1b Style**: Dark theme, smooth transforms, color-coded concepts, MathTex equations
- **Phased Development**: Start with single scene, build up to full pipeline
- **Streamlit UI**: Web interface for topic input, progress tracking, preview

---

## 📁 Project Structure

```
manim-video-agent/
├── README.md
├── pyproject.toml
├── requirements.txt
├── .env.example                  # NVIDIA_API_KEY=, GEMINI_API_KEY=
├── .gitignore
│
├── app/
│   ├── __init__.py
│   ├── main.py                   # CLI entrypoint: python -m app.main "topic"
│   ├── config.py                 # settings, model names, retry limits, quality flags
│   │
│   ├── graph/
│   │   ├── __init__.py
│   │   ├── state.py              # VideoState (TypedDict / Pydantic) shared by all nodes
│   │   ├── workflow.py           # LangGraph graph: nodes + conditional edges
│   │   └── nodes/
│   │       ├── planner.py        # topic -> outline
│   │       ├── storyboarder.py   # outline -> scenes (narration + visuals)
│   │       ├── coder.py          # scene -> Manim code
│   │       ├── renderer.py       # run manim in subprocess, capture stderr
│   │       ├── fixer.py          # code + traceback -> patched code
│   │       ├── reviewer.py       # frames -> vision model critique
│   │       ├── voiceover.py      # narration -> audio
│   │       ├── assembler.py      # ffmpeg merge + concat
│   │       └── routing.py        # conditional-edge predicates for the retry loops
│   │
│   ├── llm/
│   │   ├── __init__.py
│   │   ├── client.py             # NVIDIA NIM wrapper: text, JSON mode, vision, retries
│   │   └── schemas.py            # Pydantic models for structured outputs
│   │
│   ├── prompts/
│   │   ├── planner.md
│   │   ├── storyboarder.md
│   │   ├── coder.md              # includes the Manim cheat sheet + style rules
│   │   ├── fixer.md
│   │   └── reviewer.md
│   │
│   ├── manim_kit/
│   │   ├── cheatsheet.md         # verified working Manim patterns (fed to coder)
│   │   ├── style.py              # shared colors, fonts, helpers (3b1b-like theme)
│   │   └── base_scene.py         # BaseExplainerScene with dark bg, title helper, etc.
│   │
│   ├── tts/
│   │   ├── __init__.py
│   │   └── engine.py             # Gemini TTS with gTTS / system TTS fallbacks
│   │
│   ├── utils/
│   │   ├── sandbox.py            # subprocess runner with timeout + resource limits
│   │   ├── frames.py             # extract key frames from rendered video
│   │   ├── ffmpeg.py             # merge audio/video, concat, burn captions
│   │   └── logging.py
│   │
│   └── ui/
│       └── streamlit_app.py      # Phase 4: topic input, progress, preview, download
│
├── workspace/                    # generated per run (git-ignored)
│   └── run_2026-12-01_fourier/
│       ├── outline.json
│       ├── storyboard.json
│       ├── scenes/
│       │   ├── scene_01.py
│       │   └── scene_02.py
│       ├── renders/
│       │   ├── scene_01.mp4
│       │   └── scene_02.mp4
│       ├── audio/
│       │   ├── scene_01.wav
│       │   └── scene_02.wav
│       ├── logs/
│       └── final.mp4
│
└── tests/
    ├── test_schemas.py
    ├── test_sandbox.py
    └── test_render_fix_loop.py
```

---

## 🚀 Quick Start

### Prerequisites

1. **Python 3.11+**
2. **System dependencies for Manim:**
   - `ffmpeg`
   - `Cairo` graphics library
   - `Pango` text layout
   - LaTeX distribution (TeX Live / MiKTeX / MacTeX)

   ```bash
   # Ubuntu/Debian
   sudo apt-get install ffmpeg libcairo2-dev libpango1.0-dev texlive-latex-base
   
   # macOS (Homebrew)
   brew install ffmpeg cairo pango mactex
   
   # Windows
   # Install from: https://github.com/ManimCommunity/manim#installation
   ```

3. **API Keys**
   - **NVIDIA NIM** *(required)* - used for planning, coding and visual review.
     Get a key from the [NVIDIA API Catalog](https://build.nvidia.com/).
   - **Gemini** *(optional)* - used for the voiceover only.
     Get a key from [Google AI Studio](https://aistudio.google.com/apikey).

### Installation

```bash
# Clone and enter directory
cd manim-video-agent

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure API keys
cp .env.example .env
# Edit .env and add your NVIDIA_API_KEY (Gemini is optional, for TTS)
```

### Run CLI

```bash
# Generate a video (preview quality - fast)
python -m app.main "Why does the Fourier transform work?"

# High quality final render
python -m app.main "Quantum entanglement explained" --quality qh

# Custom output directory
python -m app.main "Neural networks" --output-dir ./my_videos
```

### Run Streamlit UI (Phase 4)

```bash
streamlit run app/ui/streamlit_app.py
```

Open http://localhost:8501 in your browser.

---

## ⚙️ Configuration

Edit `.env` or set environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `NVIDIA_API_KEY` | *(required)* | NVIDIA NIM key for planning, coding and review |
| `NVIDIA_BASE_URL` | `https://integrate.api.nvidia.com/v1` | NVIDIA NIM endpoint |
| `NVIDIA_MODEL` | `nvidia/nemotron-3.5-super-vl-120b-a12b` | Model for planning, coding and review |
| `GEMINI_API_KEY` | *(optional)* | Google Gemini key, used for voiceover only |
| `GEMINI_MODEL_SPEECH` | `gemini-3.8-flash-tts` | Model for voiceover |
| `MAX_FIX_ATTEMPTS` | `4` | Max render-fix retries per scene |
| `MAX_REVIEW_ATTEMPTS` | `2` | Max visual review retries per scene |
| `PREVIEW_QUALITY` | `ql` | Preview: `ql`=480p15, `qm`=720p30 |
| `FINAL_QUALITY` | `qh` | Final: `qh`=1080p60, `qk`=2160p60 |
| `RENDER_TIMEOUT_SEC` | `120` | Manim render timeout |

---

## 🧪 Testing

```bash
# Run all tests
pytest tests/ -v

# Run specific test
pytest tests/test_render_fix_loop.py -v
```

---

## 📦 Phased Roadmap

| Phase | Goal | Done When |
|-------|------|-----------|
| **1** | Single scene: topic → LLM → Manim code → render → auto-fix | A 20s clip renders with no human edits |
| **2** | Planner + storyboarder + multi-scene | 3-5 scene video renders and concatenates |
| **3** | Voiceover + sync + captions | Narrated `final.mp4` produced end-to-end |
| **4** | Visual reviewer + Streamlit UI | One-click topic → video with live progress |
| **5** | Polish | Scene caching, resume failed runs, cost tracking, template library |

---

## 🔧 Extending

### Add Custom Visual Components

Edit `app/manim_kit/cheatsheet.md` with new verified patterns, or create reusable components in `app/manim_kit/`.

### Modify Prompts

Edit files in `app/prompts/` to adjust agent behavior.

### Change TTS Engine

Modify `app/tts/engine.py` to use different TTS providers.

---

## ⚠️ Known Limitations

- **Manim version pinned**: Uses Community Edition v0.18+ APIs
- **2D only**: No 3D scenes (reliability)
- **Preview quality default**: Use `--quality qh` for final output
- **LaTeX required**: For MathTex equations
- **API costs**: Each video uses ~50-200k tokens depending on complexity

---

## 📄 License

MIT License - feel free to use and modify.

---

## 🙏 Acknowledgments

- **3Blue1Brown** for the iconic visual style
- **Manim Community** for the animation engine
- **NVIDIA NIM** for the LLM and vision capabilities
- **Google Gemini** for the text-to-speech engine
- **LangGraph** for the workflow orchestration