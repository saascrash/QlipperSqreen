from PIL import ImageDraw, Image
from ui.widget import Widget
from ui import theme
from ui.draw_helpers import draw_bar


class ProgressBar(Widget):
    def __init__(self, x, y, w, h, progress=0.0, bg_color=None, fg_color=None, show_text=True):
        super().__init__(x, y, w, h)
        self.progress = progress
        self.bg_color = bg_color or theme.PROGRESS_BG
        self.fg_color = fg_color or theme.PROGRESS_FG
        self.show_text = show_text

    def draw(self, draw: ImageDraw.Draw, image: Image.Image):
        draw_bar(draw, self.x, self.y, self.w, self.h,
                 self.progress, fg=self.fg_color, bg=self.bg_color,
                 show_text=self.show_text)
