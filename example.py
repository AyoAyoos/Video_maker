#!/usr/bin/env python3
"""
Example script demonstrating the Manim Video Agent.
Run this after setting up the environment and adding NVIDIA_API_KEY to .env
"""

import asyncio
from pathlib import Path
from app.graph.workflow import run_video_generation
from app.utils.logging import setup_logging


async def main():
    # Setup logging
    setup_logging()
    
    topic = "Why does the Fourier transform work?"
    
    # Create run directory
    from datetime import datetime
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    topic_slug = "".join(c if c.isalnum() else "_" for c in topic[:30])
    run_dir = Path("workspace") / f"run_{timestamp}_{topic_slug}"
    run_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"🎬 Generating video for: {topic}")
    print(f"📁 Run directory: {run_dir}")
    
    # Run the workflow
    final_state = run_video_generation(topic, str(run_dir))
    
    final_video = final_state.get("final_video")
    if final_video:
        print(f"\n✅ Success! Video saved to: {final_video}")
    else:
        print("\n❌ Generation failed. Check logs for details.")
        # Print artifact statuses for debugging
        for scene_id, artifact in final_state.get("artifacts", {}).items():
            print(f"  Scene {scene_id}: {artifact.get('status')} - {artifact.get('last_error', 'OK')}")


if __name__ == "__main__":
    asyncio.run(main())