"""About AIOS: what it is, where to find us, and how to support the project."""
import math, sys
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk
from .common import _

APP_ID = "org.aios.About"
SOCIAL = [
    ("Telegram", "https://t.me/orqoyinTM", "telegram"),
    ("Instagram", "https://instagram.com/orqoyinTM", "instagram"),
    ("YouTube", "https://youtube.com/@orqoyinTM", "youtube"),
    ("X", "https://x.com/orqoyinTM", "x"),
]
CARDS = [
    ("visa", "Visa", "4466 1369 5181 9771", "K.A."),
    ("uzcard", "Uzcard", "5614 6814 3408 6314", "A.H."),
]
CSS = """
window.aios-about { background: linear-gradient(180deg, #0d1838 0%, #08112a 100%); color: #f0f4fa; }
window.aios-about headerbar { background: transparent; box-shadow: none; }
.about-title { font-size: 34px; font-weight: 800; }
.about-tag { font-size: 15px; opacity: 0.8; }
.about-h { font-size: 12px; font-weight: 700; letter-spacing: 1.4px; opacity: 0.6; }
.social { background: alpha(#ffffff, 0.07); border-radius: 16px; padding: 10px 16px; }
.social:hover { background: alpha(#19b3c2, 0.28); }
.cardbtn { border-radius: 12px; }
"""


def rrect(cr, x, y, w, h, r):
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    cr.close_path()


def draw_icon(kind, cr, s):
    import cairo
    if kind == "telegram":
        cr.set_source_rgb(0.16, 0.62, 0.86)
        cr.arc(s / 2, s / 2, s / 2, 0, 2 * math.pi)
        cr.fill()
        cr.set_source_rgb(1, 1, 1)
        pts = [(0.21, 0.49), (0.78, 0.25), (0.66, 0.76), (0.47, 0.62), (0.39, 0.72), (0.37, 0.57)]
        for i, (x, y) in enumerate(pts):
            cr.line_to(x * s, y * s) if i else cr.move_to(x * s, y * s)
        cr.close_path()
        cr.fill()
        cr.set_source_rgba(0.16, 0.62, 0.86, 0.9)
        cr.set_line_width(s * 0.03)
        cr.move_to(0.37 * s, 0.57 * s)
        cr.line_to(0.62 * s, 0.38 * s)
        cr.stroke()
    elif kind == "instagram":
        g = cairo.LinearGradient(0, s, s, 0)
        g.add_color_stop_rgb(0, 0.99, 0.69, 0.20)
        g.add_color_stop_rgb(0.5, 0.88, 0.17, 0.42)
        g.add_color_stop_rgb(1, 0.38, 0.22, 0.80)
        cr.set_source(g)
        rrect(cr, 0, 0, s, s, s * 0.28)
        cr.fill()
        cr.set_source_rgb(1, 1, 1)
        cr.set_line_width(s * 0.075)
        rrect(cr, s * 0.2, s * 0.2, s * 0.6, s * 0.6, s * 0.18)
        cr.stroke()
        cr.arc(s / 2, s / 2, s * 0.14, 0, 2 * math.pi)
        cr.stroke()
        cr.arc(s * 0.68, s * 0.32, s * 0.04, 0, 2 * math.pi)
        cr.fill()
    elif kind == "youtube":
        cr.set_source_rgb(1, 0.0, 0.0)
        rrect(cr, 0, s * 0.18, s, s * 0.64, s * 0.2)
        cr.fill()
        cr.set_source_rgb(1, 1, 1)
        cr.move_to(s * 0.41, s * 0.36)
        cr.line_to(s * 0.68, s * 0.5)
        cr.line_to(s * 0.41, s * 0.64)
        cr.close_path()
        cr.fill()
    elif kind == "x":
        cr.set_source_rgb(0, 0, 0)
        cr.arc(s / 2, s / 2, s / 2, 0, 2 * math.pi)
        cr.fill()
        cr.set_source_rgb(1, 1, 1)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_line_width(s * 0.09)
        cr.move_to(s * 0.3, s * 0.27)
        cr.line_to(s * 0.7, s * 0.73)
        cr.stroke()
        cr.set_line_width(s * 0.05)
        cr.move_to(s * 0.7, s * 0.27)
        cr.line_to(s * 0.3, s * 0.73)
        cr.stroke()


class Icon(Gtk.DrawingArea):
    def __init__(self, kind, size=30):
        super().__init__()
        self.set_content_width(size)
        self.set_content_height(size)
        self.set_draw_func(lambda a, cr, w, h: draw_icon(kind, cr, min(w, h)))


class CardArt(Gtk.DrawingArea):
    W, H = 340, 208

    def __init__(self, kind, number, holder):
        super().__init__()
        self.kind, self.number, self.holder = kind, number, holder
        self.set_content_width(self.W)
        self.set_content_height(self.H)
        self.set_halign(Gtk.Align.CENTER)
        self.set_draw_func(self.draw)

    def draw(self, area, cr, w, h):
        import cairo
        x0, y0 = (w - self.W) / 2, 0
        cr.translate(x0, y0)
        W, H = self.W, self.H
        g = cairo.LinearGradient(0, 0, W, H)
        if self.kind == "visa":
            g.add_color_stop_rgb(0, 0.06, 0.12, 0.42)
            g.add_color_stop_rgb(1, 0.16, 0.38, 0.85)
        else:
            g.add_color_stop_rgb(0, 0.00, 0.30, 0.38)
            g.add_color_stop_rgb(1, 0.02, 0.62, 0.55)
        cr.set_source(g)
        rrect(cr, 0, 0, W, H, 18)
        cr.fill()
        # soft shine
        sg = cairo.RadialGradient(W * 0.85, -20, 0, W * 0.85, -20, W * 0.8)
        sg.add_color_stop_rgba(0, 1, 1, 1, 0.22)
        sg.add_color_stop_rgba(1, 1, 1, 1, 0)
        cr.set_source(sg)
        rrect(cr, 0, 0, W, H, 18)
        cr.fill()
        # chip
        cr.set_source_rgb(0.93, 0.80, 0.45)
        rrect(cr, 26, 62, 46, 34, 6)
        cr.fill()
        cr.set_source_rgba(0.5, 0.38, 0.1, 0.55)
        cr.set_line_width(1)
        for yy in (73, 85):
            cr.move_to(26, yy)
            cr.line_to(72, yy)
        cr.move_to(49, 62)
        cr.line_to(49, 96)
        cr.stroke()
        # logo
        cr.set_source_rgb(1, 1, 1)
        if self.kind == "visa":
            cr.select_font_face("sans-serif", cairo.FONT_SLANT_ITALIC, cairo.FONT_WEIGHT_BOLD)
            cr.set_font_size(40)
            cr.move_to(W - 118, 52)
            cr.show_text("VISA")
        else:
            # Uzcard: a mark of two interlocked arcs and the word
            cr.set_line_width(5)
            cr.set_source_rgb(1, 1, 1)
            cr.arc(W - 150, 38, 13, 0.3, 2 * math.pi - 0.3)
            cr.stroke()
            cr.set_source_rgb(0.97, 0.78, 0.2)
            cr.arc(W - 136, 38, 13, math.pi + 0.3, 3 * math.pi - 0.3)
            cr.stroke()
            cr.set_source_rgb(1, 1, 1)
            cr.select_font_face("sans-serif", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            cr.set_font_size(23)
            cr.move_to(W - 112, 46)
            cr.show_text("UZCARD")
        # number and holder
        cr.set_source_rgb(1, 1, 1)
        cr.select_font_face("monospace", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        cr.set_font_size(23)
        cr.move_to(26, 138)
        cr.show_text(self.number)
        cr.set_source_rgba(1, 1, 1, 0.75)
        cr.select_font_face("sans-serif", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        cr.set_font_size(11)
        cr.move_to(26, 168)
        cr.show_text(_("CARD HOLDER"))
        cr.set_source_rgb(1, 1, 1)
        cr.select_font_face("sans-serif", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        cr.set_font_size(18)
        cr.move_to(26, 190)
        cr.show_text(self.holder)


class AboutWindow(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title=_("About AIOS"), default_width=560, default_height=760)
        self.add_css_class("aios-about")
        self.toasts = Adw.ToastOverlay()
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin_top=6, margin_bottom=30, margin_start=24, margin_end=24)
        logo = Gtk.Image.new_from_icon_name("org.aios.Assistant")
        logo.set_pixel_size(96)
        box.append(logo)
        t = Gtk.Label(label="AIOS")
        t.add_css_class("about-title")
        box.append(t)
        tag = Gtk.Label(label=_("AIOS - Orqoyin Computer Operating System with primitive offline AI"), wrap=True,
                        justify=Gtk.Justification.CENTER)
        tag.add_css_class("about-tag")
        box.append(tag)

        box.append(self._head(_("FOLLOW US  ·  @orqoyinTM")))
        grid = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=2, min_children_per_line=2,
                           row_spacing=10, column_spacing=10, homogeneous=True)
        for name, url, kind in SOCIAL:
            b = Gtk.Button()
            b.add_css_class("flat")
            b.add_css_class("social")
            row = Gtk.Box(spacing=12)
            row.append(Icon(kind))
            col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            n = Gtk.Label(label=name, xalign=0)
            n.add_css_class("heading")
            h = Gtk.Label(label="@orqoyinTM", xalign=0)
            h.add_css_class("caption")
            h.add_css_class("dim-label")
            col.append(n)
            col.append(h)
            row.append(col)
            b.set_child(row)
            b.set_tooltip_text(url)
            b.connect("clicked", lambda _b, u=url: Gio.AppInfo.launch_default_for_uri(u, None))
            grid.append(b)
        box.append(grid)

        box.append(self._head(_("SUPPORT US")))
        for kind, name, number, holder in CARDS:
            card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            card.append(CardArt(kind, number, holder))
            cp = Gtk.Button(label=_("Copy the %s card number") % name, halign=Gtk.Align.CENTER)
            cp.add_css_class("pill")
            cp.connect("clicked", lambda _b, n=number: self.copy(n))
            card.append(cp)
            box.append(card)
        thanks = Gtk.Label(label=_("Thank you. AIOS is made by a small team and stays free."), wrap=True, justify=Gtk.Justification.CENTER)
        thanks.add_css_class("dim-label")
        box.append(thanks)

        sc = Gtk.ScrolledWindow(vexpand=True, child=box)
        tv = Adw.ToolbarView(content=sc)
        tv.set_top_bar_style(Adw.ToolbarStyle.FLAT)
        tv.add_top_bar(Adw.HeaderBar())
        self.toasts.set_child(tv)
        self.set_content(self.toasts)

    @staticmethod
    def _head(text):
        l = Gtk.Label(label=text, margin_top=18)
        l.add_css_class("about-h")
        return l

    def copy(self, number):
        Gdk.Display.get_default().get_clipboard().set(number.replace(" ", ""))
        self.toasts.add_toast(Adw.Toast(title=_("Card number copied")))


class App(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID)

    def do_startup(self):
        Adw.Application.do_startup(self)
        Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.FORCE_DARK)
        p = Gtk.CssProvider()
        p.load_from_string(CSS)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    def do_activate(self):
        (self.props.active_window or AboutWindow(self)).present()


def main():
    return App().run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
