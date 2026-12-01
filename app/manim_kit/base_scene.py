"""Base scene class for 3Blue1Brown-style explainer videos."""

from typing import Optional
from manim import *
from app.manim_kit.style import *


class BaseExplainerScene(Scene):
    """
    Base class for all explainer scenes.
    
    Provides:
    - Dark background (3b1b style)
    - Animated title helper
    - Equation display helper
    - Bullet points helper
    - Standard timing constants
    """
    
    def setup(self) -> None:
        """Initialize scene with dark theme."""
        self.camera.background_color = BACKGROUND
    
    def show_title(self, title: str, subtitle: Optional[str] = None, 
                   run_time: float = NORMAL_RUN_TIME) -> VGroup:
        """
        Display an animated title at the top of the screen.
        
        Args:
            title: Main title text
            subtitle: Optional subtitle below title
            run_time: Animation duration
            
        Returns:
            VGroup containing title (and subtitle if provided)
        """
        title_text = Text(title, font="Sans", weight=BOLD).scale(TITLE_SCALE)
        title_text.to_edge(UP, buff=0.5)
        
        animations = [Write(title_text, run_time=run_time)]
        group = VGroup(title_text)
        
        if subtitle:
            sub_text = Text(subtitle, font="Sans").scale(LABEL_SCALE).set_color(GRAY)
            sub_text.next_to(title_text, DOWN, buff=0.2)
            animations.append(FadeIn(sub_text, shift=0.2*UP, run_time=run_time))
            group.add(sub_text)
        
        self.play(*animations)
        self.wait(WAIT_SHORT)
        return group
    
    def show_equation(self, latex: str, position: Optional[np.ndarray] = None,
                      run_time: float = NORMAL_RUN_TIME, 
                      term_by_term: bool = False) -> MathTex:
        """
        Display a LaTeX equation with fade-in animation.
        
        Args:
            latex: LaTeX string (e.g., r"f(x) = \int_{-\infty}^{\infty} ...")
            position: Where to place (default: center)
            run_time: Animation duration
            term_by_term: If True, write each term separately
            
        Returns:
            The created MathTex object
        """
        eq = MathTex(latex)
        style_math_tex(eq)
        
        if position is not None:
            eq.move_to(position)
        
        if term_by_term:
            # Animate each term separately for complex equations
            for term in eq:
                self.play(Write(term, run_time=run_time / len(eq)))
                self.wait(WAIT_MICRO)
        else:
            self.play(Write(eq, run_time=run_time))
        
        self.wait(WAIT_SHORT)
        return eq
    
    def show_bullet_points(self, points: list[str], 
                           position: Optional[np.ndarray] = None,
                           run_time: float = NORMAL_RUN_TIME,
                           color: str = FOREGROUND,
                           bullet_char: str = "▸") -> VGroup:
        """
        Display animated bullet points.
        
        Args:
            points: List of point strings
            position: Top-left position (default: left side, upper area)
            run_time: Animation duration per point
            color: Text color
            bullet_char: Bullet character
            
        Returns:
            VGroup of all bullet points
        """
        if position is None:
            position = np.array([MARGIN_LEFT + 1, 2, 0])
        
        bullets = VGroup()
        for i, point in enumerate(points):
            bullet = Text(f"{bullet_char} {point}", font="Sans").scale(LABEL_SCALE).set_color(color)
            bullet.move_to(position + i * DOWN * 0.7)
            bullets.add(bullet)
        
        for bullet in bullets:
            self.play(FadeIn(bullet, shift=0.3*RIGHT, run_time=run_time / len(points)))
            self.wait(WAIT_MICRO)
        
        self.wait(WAIT_SHORT)
        return bullets
    
    def clear_screen(self, *mobjects: Mobject, run_time: float = FAST_RUN_TIME) -> None:
        """Fade out all given mobjects (or everything if none given)."""
        if not mobjects:
            mobjects = self.mobjects
        self.play(*[FadeOut(m, run_time=run_time) for m in mobjects])
        self.wait(WAIT_MICRO)
    
    def pause_for_narration(self, duration: float = WAIT_NORMAL) -> None:
        """Explicit pause to let narration catch up."""
        self.wait(duration)
    
    def highlight_region(self, mobject: VMobject, color: str = YELLOW, 
                         run_time: float = FAST_RUN_TIME) -> SurroundingRectangle:
        """Create a highlighting rectangle around a mobject."""
        rect = SurroundingRectangle(mobject, color=color, buff=0.15)
        rect.set_stroke(width=STROKE_THICK)
        self.play(Create(rect, run_time=run_time))
        self.wait(WAIT_MICRO)
        return rect
    
    def indicate(self, mobject: VMobject, color: str = YELLOW,
                 run_time: float = FAST_RUN_TIME) -> None:
        """Briefly highlight a mobject with a flash."""
        self.play(Indicate(mobject, color=color, run_time=run_time))
        self.wait(WAIT_MICRO)


# ============================================================
# SPECIALIZED SCENE BASE CLASSES
# ============================================================

class GraphScene(BaseExplainerScene):
    """Base scene with pre-configured axes for function plotting."""
    
    def create_axes(self, x_range: list = [-3, 3], y_range: list = [-2, 2],
                    x_length: float = 8, y_length: float = 4,
                    show_numbers: bool = True) -> Axes:
        """Create styled axes for graphing."""
        axes = Axes(
            x_range=x_range + [1] if len(x_range) == 2 else x_range,
            y_range=y_range + [1] if len(y_range) == 2 else y_range,
            x_length=x_length,
            y_length=y_length,
            axis_config={
                "stroke_color": AXIS_COLOR,
                "stroke_width": STROKE_NORMAL,
                "include_numbers": show_numbers,
                "font_size": 20,
            },
            tips=False,
        )
        return style_axes(axes)
    
    def plot_function(self, axes: Axes, func, color: str = BLUE,
                      x_range: Optional[list] = None) -> VMobject:
        """Plot a function on axes with consistent styling."""
        graph = axes.plot(func, x_range=x_range, color=color)
        return style_graph(graph, color=color)


class ComplexPlaneScene(BaseExplainerScene):
    """Base scene with complex plane for Fourier/phasor visualizations."""
    
    def create_complex_plane(self, x_range: list = [-3, 3], y_range: list = [-3, 3],
                             size: float = 5) -> ComplexPlane:
        """Create a styled complex plane."""
        plane = ComplexPlane(
            x_range=x_range,
            y_range=y_range,
            background_line_style={
                "stroke_color": GRID_COLOR,
                "stroke_width": 1,
                "stroke_opacity": 0.3,
            },
            axis_config={
                "stroke_color": AXIS_COLOR,
                "stroke_width": STROKE_NORMAL,
            },
        ).set_height(size)
        return plane
    
    def create_phasor(self, angle: float = 0, length: float = 1,
                      color: str = YELLOW, radius: float = DOT_NORMAL) -> VGroup:
        """Create a rotating phasor (arrow + center dot)."""
        arrow = Arrow(
            ORIGIN, 
            length * RIGHT, 
            color=color, 
            buff=0, 
            stroke_width=STROKE_THICK,
            max_tip_length_to_length_ratio=0.15
        ).rotate(angle)
        
        center_dot = Dot(ORIGIN, color=color, radius=radius)
        tip_dot = Dot(arrow.get_end(), color=color, radius=radius * 0.7)
        
        return VGroup(arrow, center_dot, tip_dot)
    
    def rotate_phasor(self, phasor: VGroup, angle: float, 
                      run_time: float = NORMAL_RUN_TIME, **kwargs) -> Animation:
        """Create a smooth rotation animation for a phasor."""
        return Rotate(phasor, angle=angle, about_point=ORIGIN, run_time=run_time, **kwargs)


class NumberLineScene(BaseExplainerScene):
    """Base scene with number line for 1D visualizations."""
    
    def create_number_line(self, x_range: list = [-5, 5], length: float = 10,
                           include_numbers: bool = True, **kwargs) -> NumberLine:
        """Create a styled number line."""
        line = NumberLine(
            x_range=x_range + [1] if len(x_range) == 2 else x_range,
            length=length,
            include_numbers=include_numbers,
            label_direction=DOWN,
            font_size=24,
            **kwargs
        )
        line.set_stroke(AXIS_COLOR, STROKE_NORMAL)
        return line