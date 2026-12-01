"""LangGraph workflow definition for the video generation pipeline."""

from typing import Literal
from langgraph.graph import StateGraph, START, END
from langgraph.graph.state import CompiledStateGraph

from app.graph.state import VideoState
from app.graph.nodes import (
    planner_node,
    storyboarder_node,
    coder_node,
    renderer_node,
    fixer_node,
    reviewer_node,
    voiceover_node,
    assembler_node,
    should_continue_render,
    should_continue_review,
    route_after_render,
    route_after_review,
)
from app.config import config


def create_workflow() -> CompiledStateGraph:
    """Create and compile the video generation workflow graph."""
    
    # Build the graph
    workflow = StateGraph(VideoState)
    
    # Add nodes
    workflow.add_node("planner", planner_node)
    workflow.add_node("storyboarder", storyboarder_node)
    workflow.add_node("coder", coder_node)
    workflow.add_node("renderer", renderer_node)
    workflow.add_node("fixer", fixer_node)
    workflow.add_node("reviewer", reviewer_node)
    workflow.add_node("voiceover", voiceover_node)
    workflow.add_node("assembler", assembler_node)
    
    # Define edges
    workflow.add_edge(START, "planner")
    workflow.add_edge("planner", "storyboarder")
    
    # Fan-out to coder for each scene (handled by coder_node processing all scenes)
    workflow.add_edge("storyboarder", "coder")
    
    # Render loop with fixer
    workflow.add_edge("coder", "renderer")
    workflow.add_conditional_edges(
        "renderer",
        route_after_render,
        {
            "reviewer": "reviewer",
            "fixer": "fixer",
            "failed": "voiceover",
            "voiceover": "voiceover",
        }
    )
    workflow.add_edge("fixer", "renderer")
    
    # Review loop
    workflow.add_conditional_edges(
        "reviewer",
        route_after_review,
        {
            "voiceover": "voiceover",
            "coder": "coder",
            "approve": "voiceover",
        }
    )
    
    # Voiceover and assembly
    workflow.add_edge("voiceover", "assembler")
    workflow.add_edge("assembler", END)
    
    # Compile the workflow
    compiled = workflow.compile()
    
    return compiled


# Global workflow instance
video_workflow = create_workflow()


def run_video_generation(topic: str, run_dir: str) -> VideoState:
    """
    Run the complete video generation workflow.
    
    Args:
        topic: The topic to create a video about
        run_dir: Directory for this run's outputs
        
    Returns:
        Final VideoState with final_video path
    """
    initial_state: VideoState = {
        "topic": topic,
        "run_dir": run_dir,
        "outline": None,
        "scenes": [],
        "artifacts": {},
        "final_video": None,
    }
    
    final_state = video_workflow.invoke(initial_state)
    return final_state