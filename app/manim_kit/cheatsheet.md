# Manim Cheatsheet - Verified Working Patterns (v0.18+)

This document contains verified, working Manim Community Edition patterns.
**Always prefer these patterns over inventing new ones.**

---

## 1. SCENE STRUCTURE

```python
from manim import *
from app.manim_kit.base_scene import BaseExplainerScene
from app.manim_kit.style import *

class Scene_XX(BaseExplainerScene):
    def construct(self):
        self.show_title("Title")
        # ... animation code
        self.wait(1.0)  # Final pause
```

---

## 2. COMMON IMPORTS

```python
from manim import (
    Scene, VGroup, Dot, Arrow, Line, Circle, Rectangle,
    Square, Triangle, Polygon, Arc, Sector,
    Text, MathTex, Tex, Title,
    Axes, NumberLine, ComplexPlane, NumberPlane,
    Create, Write, FadeIn, FadeOut, Transform, ReplacementTransform,
    Rotate, MoveAlongPath, Succession, AnimationGroup,
    Wait, run_time, UP, DOWN, LEFT, RIGHT, ORIGIN,
    BLUE, RED, GREEN, YELLOW, PURPLE, ORANGE, WHITE, BLACK, GRAY,
    PI, TAU, DEGREES,
    np,  # numpy is re-exported
)
```

---

## 3. SHAPES & BASIC OBJECTS

### Dots and Points
```python
Dot(point=ORIGIN, radius=0.12, color=YELLOW)
Dot().move_to([1, 2, 0])  # x, y, z
```

### Lines and Arrows
```python
Line(start=[-2, 0, 0], end=[2, 0, 0], color=BLUE)
Arrow(start=ORIGIN, end=RIGHT*2, color=YELLOW, buff=0, 
      max_tip_length_to_length_ratio=0.15)
DoubleArrow(LEFT*2, RIGHT*2, color=GREEN)
```

### Circles and Arcs
```python
Circle(radius=1, color=YELLOW, stroke_width=3)
Arc(radius=1, start_angle=0, angle=PI/2, color=RED)
Sector(outer_radius=1, angle=PI/3, color=BLUE, fill_opacity=0.3)
```

### Polygons
```python
Square(side_length=2, color=GREEN)
Triangle(color=RED)
RegularPolygon(n=6, color=PURPLE)  # Hexagon
```

---

## 4. TEXT & MATH

### Plain Text
```python
Text("Hello World", font="Sans", weight=BOLD).scale(0.8)
Text("Small text", font="Sans").scale(0.5).set_color(GRAY)
```

### LaTeX Math (PREFERRED for equations)
```python
MathTex(r"f(x) = \int_{-\infty}^{\infty} \hat{f}(\xi) e^{2\pi i x \xi} d\xi")
MathTex(r"e^{i\pi}", r"+ 1", r"= 0")  # Separate terms for term-by-term animation
```

### Short LaTeX Labels
```python
Tex(r"\omega = 2\pi f").scale(0.7)
```

---

## 5. COORDINATE SYSTEMS

### Axes (2D Graphs)
```python
axes = Axes(
    x_range=[-3, 3, 1],
    y_range=[-2, 2, 1],
    x_length=8,
    y_length=4,
    axis_config={"include_numbers": True, "font_size": 20},
    tips=False,
)
style_axes(axes)  # From style.py
```

### Function Plotting
```python
# Simple function
graph = axes.plot(lambda x: np.sin(x), color=BLUE, x_range=[-3, 3])
graph = style_graph(graph, color=BLUE)

# Parametric
param = axes.plot_parametric_curve(
    lambda t: np.array([np.cos(t), np.sin(t), 0]),
    t_range=[0, TAU],
    color=RED
)

# Area under curve
area = axes.get_area(graph, x_range=[0, PI], color=BLUE, opacity=0.3)
```

### Number Line
```python
line = NumberLine(x_range=[-5, 5, 1], length=10, include_numbers=True)
line.add_numbers()  # Explicit if needed
```

### Complex Plane
```python
plane = ComplexPlane(
    x_range=[-3, 3],
    y_range=[-3, 3],
    background_line_style={"stroke_color": GRID_COLOR, "stroke_opacity": 0.3},
).set_height(5)
plane.add_coordinates()  # Adds axis labels
```

---

## 6. ANIMATIONS - THE CORE PATTERNS

### Creation Animations
```python
self.play(Create(mobject), run_time=1.0)        # Draw stroke
self.play(Write(mobject), run_time=0.5)         # Write text/math
self.play(FadeIn(mobject), run_time=0.5)        # Fade in
self.play(DrawBorderThenFill(mobject), run_time=1.0)  # Border then fill
```

### Transformations
```python
self.play(Transform(old_obj, new_obj), run_time=1.5)           # Morph
self.play(ReplacementTransform(old_obj, new_obj), run_time=1.0) # Replace
self.play(TransformMatchingTex(old_tex, new_tex), run_time=1.5) # Match LaTeX terms
self.play(TransformMatchingShapes(old_shape, new_shape), run_time=1.0)
```

### Movement & Rotation
```python
self.play(obj.animate.shift(RIGHT*2), run_time=1.0)
self.play(obj.animate.move_to([1, 2, 0]), run_time=1.0)
self.play(obj.animate.scale(1.5), run_time=1.0)
self.play(Rotate(obj, angle=PI/2, about_point=ORIGIN), run_time=1.0)
self.play(obj.animate.rotate(PI/4), run_time=1.0)
```

### Along Path
```python
path = Arc(radius=2, start_angle=0, angle=PI)
self.play(MoveAlongPath(obj, path), run_time=2.0)
```

### Color/Style Changes
```python
self.play(obj.animate.set_color(RED), run_time=0.5)
self.play(obj.animate.set_stroke(width=5), run_time=0.5)
self.play(obj.animate.set_fill(RED, opacity=0.5), run_time=0.5)
```

---

## 7. COMPOSITION & TIMING

### Sequential (one after another)
```python
self.play(Create(a), run_time=1.0)
self.play(Create(b), run_time=1.0)
# OR
self.play(Succession(Create(a), Create(b), lag_ratio=0.5))
```

### Parallel (at the same time)
```python
self.play(Create(a), Create(b), run_time=1.0)
# OR with different run_times
self.play(AnimationGroup(Create(a), Create(b), lag_ratio=0.2))
```

### Staggered (cascading)
```python
self.play(LaggedStart(*[Create(obj) for obj in objects], lag_ratio=0.1))
```

### Wait / Pause
```python
self.wait(0.5)           # Short pause
self.wait(1.0)           # Normal pause
self.wait(2.0)           # Long pause (for narration)
```

---

## 8. 3BLUE1BROWN SIGNATURE PATTERNS

### Phasor / Rotating Vector
```python
# Create phasor
phasor = VGroup(
    Arrow(ORIGIN, RIGHT, color=YELLOW, buff=0, stroke_width=4),
    Dot(ORIGIN, color=YELLOW, radius=0.12),
    Dot(RIGHT, color=YELLOW, radius=0.08)
)

# Rotate smoothly
self.play(Rotate(phasor, angle=TAU, about_point=ORIGIN, run_time=4, rate_func=linear))
```

### Center of Mass Visualization
```python
# For winding machine: track center of mass of points
points = VGroup(*[Dot(axes.c2p(x, np.sin(x)), color=BLUE, radius=0.06) for x in np.linspace(0, 4*PI, 50)])
com = Dot(color=RED, radius=0.15)

def update_com(dot):
    pts = [p.get_center() for p in points]
    dot.move_to(np.mean(pts, axis=0) if pts else ORIGIN)

com.add_updater(update_com)
self.add(com)
```

### Frequency Spectrum Bars
```python
from manim import BarChart

chart = BarChart(
    values=[1, 3, 5, 2, 4],
    bar_names=["f1", "f2", "f3", "f4", "f5"],
    y_range=[0, 6, 1],
    bar_colors=[BLUE, RED, GREEN, YELLOW, PURPLE],
    bar_width=0.6,
)
chart.scale(0.8)
```

### Equation Build-Up (term by term)
```python
eq = MathTex(r"f(x)", "=", r"\sum_{n}", r"c_n", r"e^{inx}")
# eq[0] = f(x), eq[1] = =, eq[2] = sum, eq[3] = c_n, eq[4] = e^{inx}

self.play(Write(eq[0]), run_time=0.5)
self.play(Write(eq[1]), run_time=0.3)
self.play(Write(eq[2]), run_time=0.5)
self.play(Write(eq[3]), run_time=0.5)
self.play(Write(eq[4]), run_time=0.5)
```

### Transform Equation Parts
```python
eq1 = MathTex(r"f(x)", "=", r"\int")
eq2 = MathTex(r"f(x)", "=", r"\frac{1}{2\pi}", r"\int")

self.play(TransformMatchingTex(eq1, eq2), run_time=1.5)
```

---

## 9. CAMERA & VIEWPORT

### Zoom / Pan
```python
# Zoom in on object
self.play(self.camera.frame.animate.scale(0.5).move_to(obj), run_time=1.5)

# Pan across
self.play(self.camera.frame.animate.shift(RIGHT*4), run_time=2.0)

# Reset
self.play(self.camera.frame.animate.move_to(ORIGIN).set(width=14), run_time=1.0)
```

---

## 10. UPDATERS (for dynamic animations)

### ValueTracker for parameter animation
```python
tracker = ValueTracker(0)

def update_func(mob):
    val = tracker.get_value()
    mob.become(create_mobject_at_value(val))  # Recreate or modify

mob.add_updater(update_func)
self.play(tracker.animate.set_value(10), run_time=5, rate_func=linear)
mob.remove_updater(update_func)
```

### AlwaysRedraw (simpler but less efficient)
```python
mob = always_redraw(lambda: create_mobject_at_value(tracker.get_value()))
self.add(mob)
self.play(tracker.animate.set_value(10), run_time=5)
```

---

## 11. COMMON PITFALLS TO AVOID

| ❌ Don't | ✅ Do |
|----------|-------|
| `self.add(obj)` | `self.play(FadeIn(obj))` |
| `Scene` base class | `BaseExplainerScene` |
| Custom VMobject subclasses | Built-in shapes + VGroup |
| `always_redraw` for complex logic | `ValueTracker` + updater |
| `ThreeDScene` | 2D with camera tricks |
| Hardcoded colors | `from app.manim_kit.style import *` |
| `MathTex("x^2")` | `MathTex(r"x^2")` (raw strings!) |
| No `self.wait()` | Generous `self.wait()` between steps |
| `obj.set_color()` | `obj.animate.set_color()` in play() |

---

## 12. DEBUGGING TIPS

### Quick Render Test
```bash
manim -ql scene_file.py Scene_XX --media_dir ./test_renders
```

### Print Object Position
```python
print(obj.get_center())  # In construct(), shows in terminal
```

### Inspect Mobject Structure
```python
print([type(s).__name__ for s in obj.submobjects])
```

---

## 13. PERFORMANCE TIPS

1. **Limit points**: `np.linspace(0, 10, 200)` not 2000
2. **Reuse mobjects**: Transform instead of create/destroy
3. **Batch animations**: Group parallel plays
4. **Preview quality**: `-ql` for development, `-qh` only for final
5. **Clean up**: `self.remove(obj)` or `FadeOut` when done

---

## 14. EXAMPLE: COMPLETE MINIMAL SCENE

```python
from manim import *
from app.manim_kit.base_scene import BaseExplainerScene
from app.manim_kit.style import *

class Scene_01(BaseExplainerScene):
    """The Winding Machine - Fourier Transform intuition."""
    
    def construct(self):
        self.show_title("The Winding Machine")
        self.wait(0.5)
        
        # 1. Draw sine wave
        axes = self.create_axes(x_range=[0, 4*PI], y_range=[-1.5, 1.5], x_length=10)
        wave = self.plot_function(axes, lambda x: np.sin(x), color=BLUE)
        self.play(Create(axes), Create(wave), run_time=1.5)
        self.wait(0.5)
        
        # 2. Winding circle
        circle = Circle(radius=1, color=YELLOW, stroke_width=2).shift(3*UP)
        self.play(Create(circle), run_time=1.0)
        self.wait(0.5)
        
        # 3. Rotating vector (phasor)
        phasor = self.create_phasor(color=YELLOW).move_to(circle.get_center())
        self.play(FadeIn(phasor), run_time=0.5)
        
        # 4. Wind at matching frequency
        self.play(
            Rotate(phasor[0], angle=4*TAU, about_point=circle.get_center()),
            run_time=4,
            rate_func=linear
        )
        self.wait(1.0)
        
        # 5. Show frequency peak
        self.show_equation(r"\hat{f}(\xi) = \int f(x) e^{-2\pi i x \xi} dx")
        self.wait(1.0)
```