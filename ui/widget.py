from PIL import ImageDraw, Image


class Widget:
    def __init__(self, x, y, w, h):
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        self.visible = True
        self.enabled = True
        self.on_tap_cb = None

    def draw(self, draw: ImageDraw.Draw, image: Image.Image):
        pass

    def hit_test(self, tx, ty):
        pad = 2  # Slight expansion for finger-friendly touch on small screen
        return (self.visible and self.enabled and
                self.x - pad <= tx < self.x + self.w + pad and
                self.y - pad <= ty < self.y + self.h + pad)

    def on_tap(self):
        if self.on_tap_cb and self.enabled:
            self.on_tap_cb()
