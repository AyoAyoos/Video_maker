"""3Blue1Brown-inspired color palette and style constants for Manim."""

from manim import *

# ============================================================
# COLOR PALETTE (3b1b-inspired)
# ============================================================
BACKGROUND = "#0d0d0d"      # Near black background
FOREGROUND = "#ffffff"      # White text/lines

# Primary concept colors
BLUE = "#3b82f6"            # Primary: main concept, input signals
RED = "#ef4444"             # Secondary: contrast, frequency, output
GREEN = "#22c55e"           # Positive: growth, convergence, correct
YELLOW = "#eab308"          # Highlight: attention, winding, center of mass
PURPLE = "#a855f7"          # Tertiary: phase, complex components
ORANGE = "#f97316"          # Transition: warning, change
TEAL = "#14b8a6"            # Alternative: secondary signals

# Neutral
GRAY = "#6b7280"            # Muted text, axes, grid
LIGHT_GRAY = "#9ca3af"      # Lighter muted
DARK_GRAY = "#374151"       # Darker muted

# Semantic aliases
CONCEPT_PRIMARY = BLUE
CONCEPT_SECONDARY = RED
CONCEPT_HIGHLIGHT = YELLOW
CONCEPT_POSITIVE = GREEN
CONCEPT_TERTIARY = PURPLE
AXIS_COLOR = GRAY
GRID_COLOR = DARK_GRAY
TEXT_PRIMARY = FOREGROUND
TEXT_MUTED = GRAY

# ============================================================
# STYLE CONSTANTS
# ============================================================
# Stroke widths
STROKE_THIN = 1.5
STROKE_NORMAL = 2.5
STROKE_THICK = 4.0
STROKE_VERY_THICK = 6.0

# Dot radii
DOT_SMALL = 0.08
DOT_NORMAL = 0.12
DOT_LARGE = 0.18

# Font sizes (relative scaling)
TITLE_SCALE = 1.2
EQUATION_SCALE = 1.0
LABEL_SCALE = 0.7
SMALL_LABEL_SCALE = 0.5

# Animation timing
FAST_RUN_TIME = 0.5
NORMAL_RUN_TIME = 1.0
SLOW_RUN_TIME = 1.5
VERY_SLOW_RUN_TIME = 2.0

# Wait times
WAIT_MICRO = 0.2
WAIT_SHORT = 0.5
WAIT_NORMAL = 1.0
WAIT_LONG = 1.5

# Layout margins
MARGIN_TOP = 0.85
MARGIN_BOTTOM = -0.85
MARGIN_LEFT = -6.5
MARGIN_RIGHT = 6.5

# ============================================================
# HELPER FUNCTIONS
# ============================================================
def apply_dark_theme(scene: "Scene") -> None:
    """Apply dark background to a scene."""
    scene.camera.background_color = BACKGROUND


def style_axes(axes: Axes, x_color: str = AXIS_COLOR, y_color: str = AXIS_COLOR) -> Axes:
    """Apply consistent styling to Axes."""
    axes.axes.set_stroke(width=STROKE_NORMAL)
    axes.x_axis.set_color(x_color)
    axes.y_axis.set_color(y_color)
    return axes


def style_graph(graph: VMobject, color: str = BLUE, width: float = STROKE_THICK) -> VMobject:
    """Apply consistent styling to a function graph."""
    graph.set_stroke(color=color, width=width)
    return graph


def style_math_tex(tex: MathTex, scale: float = EQUATION_SCALE, color: str = FOREGROUND) -> MathTex:
    """Apply consistent styling to MathTex."""
    tex.scale(scale).set_color(color)
    return tex


def style_text(text: Text, scale: float = LABEL_SCALE, color: str = FOREGROUND) -> Text:
    """Apply consistent styling to Text."""
    text.scale(scale).set_color(color)
    return text