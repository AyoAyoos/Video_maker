"""Streamlit UI for the Manim Video Agent."""

import streamlit as st
import asyncio
import threading
import time
from pathlib import Path
from datetime import datetime
import json

# Add parent directory to path for imports
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from app.config import config
from app.graph.workflow import run_video_generation
from app.utils.logging import setup_logging, RunLogger

_gen_lock = threading.Lock()
_gen_thread: threading.Thread | None = None
_gen_status = {
    "generation_running": False,
    "generation_complete": False,
    "final_video_path": None,
    "run_dir": None,
    "progress_log": [],
    "current_state": None,
}


def init_session_state():
    """Initialize Streamlit session state from the thread-safe generation status."""
    with _gen_lock:
        st.session_state.generation_running = _gen_status["generation_running"]
        st.session_state.generation_complete = _gen_status["generation_complete"]
        st.session_state.final_video_path = _gen_status["final_video_path"]
        st.session_state.run_dir = _gen_status["run_dir"]
        st.session_state.progress_log = list(_gen_status["progress_log"])
        st.session_state.current_state = _gen_status["current_state"]


def add_log(message: str, level: str = "INFO"):
    """Add a log message to the progress log."""
    timestamp = datetime.now().strftime("%H:%M:%S")
    with _gen_lock:
        _gen_status["progress_log"].append({
            "timestamp": timestamp,
            "level": level,
            "message": message,
        })


def run_generation_thread(topic: str, run_dir: Path, quality: str):
    """Run video generation in a background thread."""
    original_quality = config.preview_quality
    try:
        run_logger = RunLogger(run_dir, "streamlit")
        run_logger.info(f"Starting video generation for: {topic}")
        original_quality = config.override_preview_quality(quality)
        final_state = run_video_generation(topic, str(run_dir))
        final_video = final_state.get("final_video")
        if final_video:
            with _gen_lock:
                _gen_status["final_video_path"] = final_video
                _gen_status["current_state"] = final_state
            add_log(f"✅ Generation complete! Video: {final_video}", "SUCCESS")
        else:
            add_log("❌ Generation failed - no final video", "ERROR")
    except Exception as e:
        add_log(f"❌ Error: {str(e)}", "ERROR")
        with _gen_lock:
            _gen_status["current_state"] = {"error": str(e)}
    finally:
        config.override_preview_quality(original_quality)
        with _gen_lock:
            _gen_status["generation_running"] = False
            _gen_status["generation_complete"] = True


def main():
    global _gen_thread
    st.set_page_config(
        page_title="Manim Video Agent",
        page_icon="🎬",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    
    init_session_state()
    
    # Custom CSS
    st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #3b82f6;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        font-size: 1.1rem;
        color: #6b7280;
        margin-bottom: 2rem;
    }
    .log-entry {
        font-family: monospace;
        font-size: 0.85rem;
        padding: 0.25rem 0;
    }
    .log-INFO { color: #3b82f6; }
    .log-SUCCESS { color: #22c55e; font-weight: bold; }
    .log-WARNING { color: #f97316; }
    .log-ERROR { color: #ef4444; }
    .stVideo { border-radius: 8px; }
    </style>
    """, unsafe_allow_html=True)
    
    # Header
    st.markdown('<div class="main-header">🎬 Manim Video Agent</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Generate 3Blue1Brown-style explainer videos from any topic</div>', unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.header("⚙️ Settings")
        
        try:
            config.validate()
            st.success(f"✅ NVIDIA NIM ready ({config.nvidia_model})")
        except ValueError as e:
            st.error("❌ NVIDIA API not configured")
            st.info(str(e))
        
        st.divider()
        
        quality = st.selectbox(
            "Render Quality",
            ["ql (480p15)", "qm (720p30)", "qh (1080p60)", "qk (2160p60)"],
            index=0,
            help="Preview quality for faster iteration",
        )
        quality_flag = quality.split()[0]
        
        st.divider()
        
        st.subheader("📊 Generation Stats")
        if st.session_state.current_state:
            state = st.session_state.current_state
            if "scenes" in state:
                st.metric("Scenes Planned", len(state["scenes"]))
            if "artifacts" in state:
                approved = sum(1 for a in state["artifacts"].values() if a.get("status") == "approved")
                st.metric("Scenes Approved", approved)
        
        st.divider()
        
        if st.button("🗑️ Clear History", use_container_width=True):
            with _gen_lock:
                _gen_status["progress_log"] = []
                _gen_status["generation_complete"] = False
                _gen_status["final_video_path"] = None
                _gen_status["current_state"] = None
            st.rerun()
    
    # Main content area
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("📝 Topic Input")
        
        topic = st.text_area(
            "Enter your topic:",
            placeholder="e.g., Why does the Fourier transform work?\nHow do neural networks learn?\nWhat is quantum entanglement?",
            height=100,
            help="Describe the topic you want an explainer video for",
        )
        
        # Example topics
        st.caption("Example topics:")
        example_cols = st.columns(3)
        examples = [
            "Why does the Fourier transform work?",
            "How do neural networks learn?",
            "What is quantum entanglement?",
            "The math behind Bitcoin",
            "How does JPEG compression work?",
            "Why is pi irrational?",
        ]
        for i, ex in enumerate(examples):
            with example_cols[i % 3]:
                if st.button(ex, key=f"ex_{i}", use_container_width=True):
                    st.session_state.topic_input = ex
                    st.rerun()
        
        # Use session state for topic if set by example
        if "topic_input" in st.session_state:
            topic = st.session_state.topic_input
            del st.session_state.topic_input
        
        # Generate button
        try:
            config.validate()
            nvidia_ok = True
        except ValueError:
            nvidia_ok = False
        generate_disabled = st.session_state.generation_running or not topic.strip() or not nvidia_ok
        
        if st.button(
            "🚀 Generate Video",
            type="primary",
            disabled=generate_disabled,
            use_container_width=True,
        ):
            # Setup run directory
            timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            topic_slug = "".join(c if c.isalnum() else "_" for c in topic[:30])
            run_name = f"run_{timestamp}_{topic_slug}"
            run_dir = Path("workspace") / run_name
            run_dir.mkdir(parents=True, exist_ok=True)
            
            with _gen_lock:
                already_running = (
                    _gen_status["generation_running"]
                    or (_gen_thread is not None and _gen_thread.is_alive())
                )
                if already_running:
                    started = False
                else:
                    _gen_status["run_dir"] = run_dir
                    _gen_status["generation_running"] = True
                    _gen_status["generation_complete"] = False
                    _gen_status["final_video_path"] = None
                    _gen_status["progress_log"] = []
                    _gen_status["current_state"] = None
                    started = True

            if started:
                _gen_thread = threading.Thread(
                    target=run_generation_thread,
                    args=(topic, run_dir, quality_flag),
                    daemon=True,
                )
                _gen_thread.start()
            
            st.rerun()
        
        if generate_disabled:
            if not nvidia_ok:
                st.warning("⚠️ Set NVIDIA_API_KEY in .env")
            elif not topic.strip():
                st.warning("⚠️ Please enter a topic")
            else:
                st.info("⏳ Generation in progress...")
    
    with col2:
        st.subheader("📺 Preview")
        
        if st.session_state.final_video_path and Path(st.session_state.final_video_path).exists():
            st.video(st.session_state.final_video_path)
            
            # Download button
            with open(st.session_state.final_video_path, "rb") as f:
                video_bytes = f.read()
            st.download_button(
                label="⬇️ Download Video",
                data=video_bytes,
                file_name="explainer_video.mp4",
                mime="video/mp4",
                use_container_width=True,
            )
        elif st.session_state.generation_running:
            st.info("🎬 Generating video... check progress log below")
        else:
            st.info("👈 Enter a topic and click Generate to create a video")
    
    # Progress Log
    st.divider()
    st.subheader("📋 Progress Log")
    
    if st.session_state.progress_log:
        log_container = st.container(height=400)
        with log_container:
            for entry in st.session_state.progress_log:
                level_class = f"log-{entry['level']}"
                st.markdown(
                    f'<div class="log-entry {level_class}">'
                    f'[{entry["timestamp"]}] {entry["level"]}: {entry["message"]}'
                    f'</div>',
                    unsafe_allow_html=True,
                )
    else:
        st.caption("No logs yet. Start a generation to see progress.")
    
    # Auto-refresh while generating
    if st.session_state.generation_running:
        time.sleep(1)
        st.rerun()
    
    # Show final state details when complete
    if st.session_state.generation_complete and st.session_state.current_state:
        with st.expander("📊 Generation Details", expanded=False):
            state = st.session_state.current_state
            
            if "outline" in state and state["outline"]:
                st.json(state["outline"])
            
            if "scenes" in state:
                st.write(f"**Scenes ({len(state['scenes'])}):**")
                for scene in state["scenes"]:
                    st.write(f"  {scene['id']}. {scene['title']} (~{scene['duration_hint_sec']}s)")
            
            if "artifacts" in state:
                st.write("**Artifacts:**")
                for scene_id, artifact in state["artifacts"].items():
                    status = artifact.get("status", "unknown")
                    st.write(f"  Scene {scene_id}: {status}")


if __name__ == "__main__":
    main()