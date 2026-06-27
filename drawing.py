#!/usr/bin/env python3
#    chase
#    Copyright (C) 2003 Bruce Woodward

#    chase is free software; you can redistribute it and/or modify
#    it under the terms of the GNU General Public License as published by
#    the Free Software Foundation; either version 2 of the License, or
#    (at your option) any later version.

#    chase is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU General Public License for more details.
#    You should have received a copy of the GNU General Public License
#    along with chase; see the file COPYING. If not, write to the Free Software
#    Foundation, Inc., 675 Mass Ave, Cambridge, MA 02139, USA.

import gi
gi.require_version('Gtk', '3.0')
gi.require_version('Pango', '1.0')
gi.require_version('PangoCairo', '1.0')
from gi.repository import Pango, PangoCairo
import cairo

_vals = {}
_vals['win'] = None
_vals['ppixmap'] = None   # cairo.ImageSurface
_vals['spixmap'] = None   # cairo.ImageSurface

_colour_map = {
    'red':    (1.0, 0.0, 0.0),
    'green':  (0.0, 0.7, 0.0),
    'blue':   (0.0, 0.0, 1.0),
    'yellow': (1.0, 1.0, 0.0),
    'white':  (1.0, 1.0, 1.0),
    'grey':   (0.5, 0.5, 0.5),
    'gray':   (0.5, 0.5, 0.5),
    'black':  (0.0, 0.0, 0.0),
}


def set_window(win):
    _vals['win'] = win

def get_window():
    return _vals['win']


# Stubs kept for API compatibility; Chart.py called these but Cairo draws directly.
def get_drawline_func(): return None
def set_drawline_func(func): pass
def get_drawrectangle_func(): return None
def set_drawrectangle_func(func): pass
def get_drawtext_func(): return None
def set_drawtext_func(func): pass
def get_drawpoints_func(): return None
def set_drawpoints_func(func): pass


def set_primary_pixmap(p):
    _vals['ppixmap'] = p
def get_primary_pixmap():
    return _vals['ppixmap']

def set_secondary_pixmap(p):
    _vals['spixmap'] = p
def get_secondary_pixmap():
    return _vals['spixmap']


class colour:
    def __init__(self, colour=None):
        self.colour = colour
        self.rgb = (1.0, 1.0, 1.0)
        if colour is not None:
            self.set_colour(colour)

    def set_colour(self, colour):
        w = get_window()
        if w is None:
            raise RuntimeError("Window not set")
        self.colour = colour
        self.rgb = _colour_map.get(colour.lower(), (1.0, 1.0, 1.0))
        return 1

    def get_colour(self):
        return self.rgb

    def get_colour_name(self):
        return self.colour


def _draw_on(surface, draw_func):
    if surface is None:
        return
    cr = cairo.Context(surface)
    draw_func(cr)


def drawline(colour, x1, y1, x2, y2):
    r, g, b = colour.get_colour()
    def draw(cr):
        cr.set_line_width(1)
        cr.set_source_rgb(r, g, b)
        cr.move_to(x1, y1)
        cr.line_to(x2, y2)
        cr.stroke()
    _draw_on(get_primary_pixmap(), draw)
    _draw_on(get_secondary_pixmap(), draw)


def drawrectangle(colour, x1, y1, width, height, fill):
    r, g, b = colour.get_colour()
    def draw(cr):
        cr.set_source_rgb(r, g, b)
        cr.rectangle(x1, y1, width, height)
        if fill:
            cr.fill()
        else:
            cr.stroke()
    _draw_on(get_primary_pixmap(), draw)
    _draw_on(get_secondary_pixmap(), draw)


def _draw_text_on(surface, font_obj, r, g, b, x, y, text):
    if surface is None:
        return
    cr = cairo.Context(surface)
    cr.set_source_rgb(r, g, b)
    layout = PangoCairo.create_layout(cr)
    if font_obj and font_obj.get_font():
        layout.set_font_description(font_obj.get_font())
    layout.set_text(str(text), -1)
    cr.move_to(x, y)
    PangoCairo.show_layout(cr, layout)


def drawtext(font, colour, x, y, text):
    r, g, b = colour.get_colour()
    _draw_text_on(get_primary_pixmap(), font, r, g, b, x, y, text)
    _draw_text_on(get_secondary_pixmap(), font, r, g, b, x, y, text)


def drawtext_onsec(font, colour, x, y, text):
    r, g, b = colour.get_colour()
    _draw_text_on(get_secondary_pixmap(), font, r, g, b, x, y, text)


def drawpoints(colour, points):
    r, g, b = colour.get_colour()
    def draw(cr):
        cr.set_source_rgb(r, g, b)
        for (x, y) in points:
            cr.rectangle(x, y, 1, 1)
            cr.fill()
    _draw_on(get_primary_pixmap(), draw)
    _draw_on(get_secondary_pixmap(), draw)


class font:
    def __init__(self, name=None):
        self.font_name = name
        self._font = None
        if name is not None:
            self.set_font(name)

    def set_font(self, name):
        # Map old X11 font names (e.g. '6x10') to Pango
        self._font = Pango.FontDescription('Monospace 8')
        return self._font

    def get_font(self):
        return self._font


def set_xscale(xscale):
    _vals['xscale'] = xscale
def get_xscale():
    return _vals.get('xscale')

def set_yscale(yscale):
    _vals['yscale'] = yscale
def get_yscale():
    return _vals.get('yscale')

def set_start_bar(sbar):
    _vals['start_bar'] = sbar
def get_start_bar():
    return _vals.get('start_bar')

def set_numbars(nbar):
    _vals['numbars'] = nbar
def get_numbars():
    return _vals.get('numbars')
