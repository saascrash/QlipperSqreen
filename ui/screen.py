from PIL import ImageDraw, Image
from state import PrinterState


class Screen:
    title = ""

    def __init__(self, app):
        self.app = app
        self.widgets = []

    def build(self):
        pass

    def on_enter(self):
        pass

    def on_exit(self):
        pass

    def update(self, state: PrinterState):
        pass

    def render(self, draw: ImageDraw.Draw, image: Image.Image):
        for w in self.widgets:
            if w.visible:
                w.draw(draw, image)

    def handle_touch(self, event_type, x, y):
        from ui.numeric_spinner import NumericSpinner
        from ui.slider import Slider

        if event_type == "down":
            for w in reversed(self.widgets):
                if w.hit_test(x, y):
                    if hasattr(w, "pressed"):
                        w.pressed = True
                    return True
        elif event_type == "up":
            # Clear all pressed states
            for w in self.widgets:
                if hasattr(w, "pressed"):
                    w.pressed = False
            # Hit-test in reverse Z-order
            for w in reversed(self.widgets):
                if w.hit_test(x, y):
                    if isinstance(w, NumericSpinner):
                        w.on_tap_at(x)
                    elif isinstance(w, Slider):
                        w.set_from_x(x)
                    else:
                        w.on_tap()
                    return True
        return False
