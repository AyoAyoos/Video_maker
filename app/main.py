"""CLI entrypoint for the Manim Video Agent."""

import sys
import argparse
from pathlib import Path
from datetime import datetime
import uuid

from app.config import config
from app.graph.workflow import run_video_generation
from app.utils.logging import setup_logging, RunLogger

def main() -> int:
    parser = argparse.ArgumentParser(
        description="Manim Video Agent - Generate 3Blue1Brown-style explainer videos",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m app.main "Why does the Fourier transform work?"
  python -m app.main "Quantum entanglement explained" --quality qh
  python -m app.main "Neural networks" --output-dir ./my_videos
        """
    )
    
    parser.add_argument(
        "topic",
        nargs="?",
        type=str,
        help="The topic for the explainer video",
    )
    parser.add_argument(
        "--topic",
        dest="topic_opt",
        type=str,
        default=None,
        help="Topic for the explainer video (same as positional topic)",
    )
    
    parser.add_argument(
        "--quality",
        choices=["ql", "qm", "qh", "qk"],
        default=config.preview_quality,
        help="Render quality (default: ql for preview)",
    )
    
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("workspace"),
        help="Base output directory (default: workspace)",
    )
    
    parser.add_argument(
        "--run-name",
        type=str,
        default=None,
        help="Custom run name (default: auto-generated with timestamp)",
    )
    
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="Logging level (default: INFO)",
    )
    
    args = parser.parse_args()
    args.topic = args.topic_opt or args.topic
    if not args.topic:
        parser.error("topic is required (positional or --topic)")
    
    # Validate config
    try:
        config.validate()
    except ValueError as e:
        print(f"Configuration error: {e}", file=sys.stderr)
        print("Set NVIDIA_API_KEY in .env (nvapi-... secret, not the key ID)", file=sys.stderr)
        return 1
    
    # Generate run directory name
    if args.run_name:
        run_name = args.run_name
    else:
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        topic_slug = "".join(c if c.isalnum() else "_" for c in args.topic[:30])
        run_name = f"run_{timestamp}_{topic_slug}"
    
    run_dir = args.output_dir / run_name
    run_dir.mkdir(parents=True, exist_ok=True)
    
    # Setup logging
    log_level = getattr(__import__("logging"), args.log_level)
    setup_logging(level=log_level, log_file=run_dir / "logs" / "main.log")
    
    # Create run-specific logger
    run_logger = RunLogger(run_dir, "main")
    run_logger.info(f"Starting video generation for: {args.topic}")
    run_logger.info(f"Run directory: {run_dir}")
    run_logger.info(f"Quality: {args.quality}")
    
    # Override quality for this run
    original_quality = config.override_preview_quality(args.quality)
    
    try:
        # Run the workflow
        final_state = run_video_generation(args.topic, str(run_dir))
        
        final_video = final_state.get("final_video")
        if final_video:
            run_logger.info(f"✅ Video generation complete!")
            run_logger.info(f"Final video: {final_video}")
            print(f"\n✅ Success! Video saved to: {final_video}")
            return 0
        else:
            run_logger.error("❌ Video generation failed - no final video produced")
            print("\n❌ Failed to generate video. Check logs for details.")
            return 1
            
    except KeyboardInterrupt:
        run_logger.warning("Interrupted by user")
        print("\n⚠️  Interrupted")
        return 130
    except Exception as e:
        run_logger.exception(f"Video generation failed: {e}")
        print(f"\n❌ Error: {e}")
        return 1
    finally:
        config.override_preview_quality(original_quality)


if __name__ == "__main__":
    sys.exit(main())