from PIL import ImageDraw, Image
from ui.widget import Widget
from ui import theme


class Button(Widget):
    def __init__(self, x, y, w, h, label, color=None, text_color=None,
                 font_size=None, on_tap=None, icon_fn=None):
        super().__init__(x, y, w, h)
        self.label = label
        self.color = color or theme.BUTTON
        self.text_color = text_color or theme.TEXT
        self.font_size = font_size or theme.FONT_SM
        self.on_tap_cb = on_tap
        self.icon_fn = icon_fn
        self.pressed = False

    def draw(self, draw: ImageDraw.Draw, image: Image.Image):
        if not self.enabled:
            bg = theme.BUTTON_DISABLED
            fg = theme.TEXT_DISABLED
        elif self.pressed:
            bg = theme.BUTTON_PRESSED
            fg = self.text_color
        else:
            bg = self.color
            fg = self.text_color

        # Button face
        draw.rectangle([self.x, self.y, self.x + self.w - 1, self.y + self.h - 1],
                        fill=bg)

        if self.enabled and not self.pressed:
            # Raised 3D bevel
            draw.line([(self.x, self.y), (self.x + self.w - 2, self.y)],
                      fill=theme.EDGE_LIGHT)
            draw.line([(self.x, self.y), (self.x, self.y + self.h - 2)],
                      fill=theme.EDGE_LIGHT)
            draw.line([(self.x + self.w - 1, self.y), (self.x + self.w - 1, self.y + self.h - 1)],
                      fill=theme.EDGE_DARK)
            draw.line([(self.x, self.y + self.h - 1), (self.x + self.w - 1, self.y + self.h - 1)],
                      fill=theme.EDGE_DARK)
        elif self.pressed:
            # Sunken bevel when pressed
            draw.line([(self.x, self.y), (self.x + self.w - 2, self.y)],
                      fill=theme.EDGE_DARK)
            draw.line([(self.x, self.y), (self.x, self.y + self.h - 2)],
                      fill=theme.EDGE_DARK)
            draw.line([(self.x + self.w - 1, self.y), (self.x + self.w - 1, self.y + self.h - 1)],
                      fill=theme.EDGE_LIGHT)
            draw.line([(self.x, self.y + self.h - 1), (self.x + self.w - 1, self.y + self.h - 1)],
                      fill=theme.EDGE_LIGHT)

        # Text offset 1px down-right when pressed (classic Windows behavior)
        offset = 1 if self.pressed else 0

        if self.icon_fn and not self.label:
            cx = self.x + self.w // 2 + offset
            cy = self.y + self.h // 2 + offset
            self.icon_fn(draw, cx, cy, min(self.w, self.h) - 8, fg)
        elif self.label:
            f = theme.font(self.font_size)
            tw, th = theme.textsize_cached(draw, self.label, self.font_size)
            tx = self.x + (self.w - tw) // 2 + offset
            ty = self.y + (self.h - th) // 2 + offset
            draw.text((tx, ty), self.label, fill=fg, font=f)
