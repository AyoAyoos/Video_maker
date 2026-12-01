# Manim Video Agent: End-to-End Spec

An agentic platform that turns a topic (e.g. "Why does the Fourier transform work?") into a finished 3Blue1Brown-style explainer video: plan, script, Manim animation, voiceover, and final MP4, with minimal human input.

**Stack:** Python 3.11+, Manim Community Edition, Gemini API (`google-genai`), LangGraph, ffmpeg, Streamlit (UI, later phase)

---

## 1. End-to-End Flow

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

---

## 2. Project File Structure

```
manim-video-agent/
├── README.md
├── pyproject.toml
├── requirements.txt
├── .env.example                  # GEMINI_API_KEY=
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
│   │       ├── reviewer.py       # frames -> Gemini vision critique
│   │       ├── voiceover.py      # narration -> audio
│   │       └── assembler.py      # ffmpeg merge + concat
│   │
│   ├── llm/
│   │   ├── __init__.py
│   │   ├── client.py             # Gemini wrapper: text, JSON mode, vision, retries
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
│   │   └── engine.py             # Gemini TTS (or Piper / gTTS fallback)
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
    ├── test_sandbox.py
    ├── test_schemas.py
    └── test_render_fix_loop.py
```

---

## 3. Shared State (`graph/state.py`)

```python
class SceneSpec(BaseModel):
    id: int
    title: str
    narration: str
    visual_description: str       # what appears on screen, step by step
    duration_hint_sec: int

class SceneArtifact(BaseModel):
    scene_id: int
    code: str = ""
    render_path: str | None = None
    audio_path: str | None = None
    attempts: int = 0
    last_error: str | None = None
    status: Literal["pending", "coded", "rendered", "failed", "approved"] = "pending"

class VideoState(TypedDict):
    topic: str
    run_dir: str
    outline: dict | None
    scenes: list[SceneSpec]
    artifacts: dict[int, SceneArtifact]
    final_video: str | None
```

---

## 4. Node Responsibilities

| Node | Input | Output | Notes |
|---|---|---|---|
| **Planner** | topic | outline JSON (hook, 4 to 8 beats, takeaway) | JSON mode; aim for one core insight, as 3b1b does |
| **Storyboarder** | outline | list of `SceneSpec` | Narration written to be spoken; visuals described concretely |
| **Coder** | `SceneSpec` + cheatsheet | `scene_XX.py` | One scene per call; always subclass `BaseExplainerScene` |
| **Renderer** | scene file | mp4 or stderr | `manim -ql`, 60s timeout, run in subprocess |
| **Fixer** | code + traceback | patched code | Max 4 attempts, then mark scene failed or simplify |
| **Reviewer** | 3 to 5 sampled frames + storyboard | pass/fail + notes | Catches overlap, off-screen objects, unreadable text |
| **Voiceover** | narration | wav | Measure audio duration to drive scene timing |
| **Assembler** | video + audio per scene | `final.mp4` | Pad or trim to audio length; concat; optional captions |

---

## 5. Workflow Logic (`graph/workflow.py`)

```
START -> planner -> storyboarder -> fan out per scene:
    coder -> renderer
        renderer --success--> reviewer
        renderer --error and attempts < MAX--> fixer -> renderer
        renderer --error and attempts >= MAX--> mark_failed
    reviewer --pass--> voiceover
    reviewer --fail and attempts < MAX--> coder (with critique) -> renderer
-> assembler -> END
```

Key rule: **every loop has a hard retry cap** so cost and time stay bounded.

---

## 6. The Render-Fix Loop (core of the system)

```python
def render_scene(scene_path: Path, scene_class: str, quality="ql") -> RenderResult:
    cmd = ["manim", f"-{quality}", str(scene_path), scene_class,
           "--media_dir", str(run_dir / "renders")]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if proc.returncode != 0:
        return RenderResult(ok=False, error=proc.stderr[-3000:])
    return RenderResult(ok=True, path=find_output(...))
```

Fixer prompt receives: current code, last 3000 chars of traceback, and the instruction to "return the full corrected file only, no explanation."

---

## 7. Prompt Design Notes

- **coder.md** must include: the Manim version, the `BaseExplainerScene` contract, the cheat sheet, a list of **forbidden or unreliable APIs**, and the rule "use `self.wait()` generously so narration can fit."
- **Structured outputs:** ask for JSON only, validate with Pydantic, auto-retry on parse failure.
- **Style guide (3b1b-like):** dark background, smooth `Transform` animations, `MathTex` for equations, color-coded concepts, one idea per scene, build visuals gradually.
- Keep each scene to roughly 15 to 45 seconds.

---

## 8. Config (`config.py`)

```python
GEMINI_MODEL_TEXT   = "gemini-2.5-pro"     # planning + coding
GEMINI_MODEL_FAST   = "gemini-2.5-flash"   # fixer, reviewer
MAX_FIX_ATTEMPTS    = 4
MAX_REVIEW_ATTEMPTS = 2
PREVIEW_QUALITY     = "ql"                 # 480p15
FINAL_QUALITY       = "qh"                 # 1080p60
RENDER_TIMEOUT_SEC  = 120
```

(Check the current model names in the Gemini docs and adjust.)

---

## 9. Setup

```bash
git clone <repo> && cd manim-video-agent
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# system deps for Manim
#  - ffmpeg, Cairo, Pango, and a LaTeX distribution (TeX Live / MiKTeX)

cp .env.example .env         # add GEMINI_API_KEY
python -m app.main "Why does the Fourier transform work?"
```

`requirements.txt` (starter):

```
manim
google-genai
langgraph
pydantic
python-dotenv
streamlit
```

---

## 10. Phased Roadmap

| Phase | Goal | Done when |
|---|---|---|
| **1** | Single scene: topic -> Gemini -> Manim code -> render -> auto-fix | A 20s clip renders with no human edits |
| **2** | Planner + storyboarder + multi-scene | 3 to 5 scene video renders and concatenates |
| **3** | Voiceover + sync + captions | Narrated `final.mp4` produced end-to-end |
| **4** | Visual reviewer + Streamlit UI | One-click topic -> video with live progress |
| **5** | Polish | Scene caching, resume failed runs, cost tracking, template library |

---

## 11. Risks and Mitigations

| Risk | Mitigation |
|---|---|
| LLM invents Manim APIs | Cheat sheet + fixer loop + pinned Manim version |
| Render time and cost | Preview at `-ql`, final render only on approved scenes |
| Unsafe generated code | Run in subprocess with timeout; ideally Docker sandbox |
| Audio/visual desync | Generate audio first, then pad scene `wait()` to match its duration |
| Low visual quality | Reviewer agent + reusable `BaseExplainerScene` theme |
| Runaway API spend | Hard retry caps + per-run token logging |

---

## 12. Future Ideas

- Reusable "visual component" library (number lines, graphs, vector fields) the coder can call instead of writing from scratch
- RAG over good Manim examples (3b1b's open-source videos repo) for few-shot prompting
- Multi-language narration
- Background music and sound design
- Human-in-the-loop checkpoints (approve the outline, approve each scene preview)
