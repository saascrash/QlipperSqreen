from PIL import ImageDraw, Image
from ui.widget import Widget
from ui import theme


class Label(Widget):
    def __init__(self, x, y, w, h, text="", color=None, font_size=None, bold=False, align="left"):
        super().__init__(x, y, w, h)
        self.text = text
        self.color = color or theme.TEXT
        self.font_size = font_size or theme.FONT_MD
        self.bold = bold
        self.align = align

    def draw(self, draw: ImageDraw.Draw, image: Image.Image):
        if not self.text:
            return
        f = theme.font(self.font_size, bold=self.bold)
        tw, th = theme.textsize_cached(draw, self.text, self.font_size, self.bold)

        if self.align == "center":
            tx = self.x + (self.w - tw) // 2
        elif self.align == "right":
            tx = self.x + self.w - tw
        else:
            tx = self.x

        ty = self.y + (self.h - th) // 2
        draw.text((tx, ty), self.text, fill=self.color, font=f)
