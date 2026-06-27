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

import YScale
import utils
import drawing
import drawable
from Scale import *

_default_font_desc = Pango.FontDescription('Monospace 8')


class Subchart:
    def __init__(self, title, container):
        self.drawables = {}
        self.title = title
        self.horizontal_grid_lines = 0
        self.vertical_grid_lines = 0

        self.x = -1
        self.y = -1
        self.width = -1
        self.height = -1

        self.yscale = -1
        self.highest_high = -1
        self.lowest_low = -1
        self.container = container

    def recalc(self):
        for d in self.drawables.keys():
            self.drawables[d].recalc()

    def get_xscale(self):
        return self.container.get_xscale()

    def get_highest_high(self):
        return self.highest_high

    def is_horizontal_grid_lines_on(self):
        return self.horizontal_grid_lines
    def is_vertical_grid_lines_on(self):
        return self.vertical_grid_lines
    def set_horizontal_grid_lines_off(self):
        self.horizontal_grid_lines = 0
    def set_vertical_grid_lines_off(self):
        self.vertical_grid_lines = 0
    def set_horizontal_grid_lines_on(self):
        self.horizontal_grid_lines = 1
    def set_vertical_grid_lines_on(self):
        self.vertical_grid_lines = 1

    def set_x(self, x): self.x = x
    def get_x(self): return self.x
    def set_y(self, y): self.y = y
    def get_y(self): return self.y
    def set_width(self, width): self.width = width
    def get_width(self): return self.width
    def set_height(self, height): self.height = height
    def get_height(self): return self.height

    def draw(self, start_bar, numbars, xscale, dataset, x1, y1,
             height, width, yscale_area, recalc, chart_scale):
        highest = None
        lowest = None
        self.set_x(x1)
        self.set_y(y1)
        self.set_height(height)
        self.set_width(width)
        # Remove drawables flagged for deletion
        to_delete = [d for d in self.drawables if self.drawables[d].get_delete_this()]
        for d in to_delete:
            self.drawables[d].delete()
            del self.drawables[d]
        if recalc:
            for d in self.drawables.keys():
                if self.drawables[d].is_hidden():
                    continue
                self.drawables[d].calc(start_bar, numbars, dataset)
        # Prime highest/lowest
        for d in self.drawables.keys():
            if highest is not None and lowest is not None:
                break
            if self.drawables[d].is_hidden():
                continue
            h = self.drawables[d].highest(dataset, start_bar, start_bar + numbars)
            if h is not None:
                highest = h
            l = self.drawables[d].lowest(dataset, start_bar, start_bar + numbars)
            if l is not None:
                lowest = l
        # Calculate highest/lowest
        for d in self.drawables.keys():
            if self.drawables[d].is_hidden():
                continue
            tmp = self.drawables[d].highest(dataset, start_bar, start_bar + numbars)
            if tmp is not None:
                if highest is None or tmp > highest:
                    highest = tmp
            tmp = self.drawables[d].lowest(dataset, start_bar, start_bar + numbars)
            if tmp is not None:
                if lowest is None or tmp < lowest:
                    lowest = tmp
        if highest is None or lowest is None:
            return
        rng = highest - lowest
        if rng == 0.0:
            rng = 0.10
        yscale = height / rng
        self.set_yscale(yscale)
        self.highest_high = highest
        YScale.draw(highest, lowest, x1 + width, x1, y1, height, width,
                    yscale, lowest, yscale_area,
                    self.horizontal_grid_lines)
        for d in self.drawables.keys():
            if self.drawables[d].is_hidden():
                continue
            self.drawables[d].draw(start_bar, numbars, xscale,
                                   dataset, yscale, lowest,
                                   x1, y1, height, width)

    def set_yscale(self, yscale):
        self.yscale = yscale
    def get_yscale(self):
        return self.yscale

    def create_drawable(self, drawable_name, **args):
        complete_name = "drawable.mk" + drawable_name
        args['container'] = self
        dr = eval(complete_name)(**args)
        if 'title' in args:
            title = args['title']
        else:
            title = dr.get_title()
        self._add_drawable(title, dr)
        return dr

    def _add_drawable(self, title, draw_obj):
        self.drawables[title] = draw_obj
        return self

    def del_drawable(self, title):
        if title in self.drawables:
            del self.drawables[title]
        return self

    def get_drawable(self, title):
        if title in self.drawables:
            return self.drawables[title]
        else:
            return None

    def list_drawables(self):
        return list(self.drawables.keys())

    def num_drawables(self):
        return len(self.drawables.keys())

    def drawable_exists(self, title):
        return title in self.drawables

    def xycoordinates_partof_subchart(self, x, y):
        sx = self.get_x()
        sy = self.get_y()
        swidth = self.get_width()
        sheight = self.get_height()
        if x >= sx and x <= sx + swidth and y >= sy and y <= sy + sheight:
            return 1
        else:
            return 0

    def ycoordinates_partof_subchart(self, y):
        sy = self.get_y()
        sheight = self.get_height()
        if y >= sy and y <= sy + sheight:
            return 1
        else:
            return 0

    def convert_pixel_to_price(self, p):
        return self.get_highest_high() - \
               ((float(p) - float(self.get_y())) / self.get_yscale())

    def convert_price_to_pixel(self, p):
        pass

    def get_drawable_at_coords(self, index, xdate, yprice, cc):
        yscale = 1 / self.get_yscale() * 10
        for d in self.drawables.keys():
            draw_obj = self.drawables[d]
            (upper, lower) = draw_obj.get_value_at_index(index, cc)
            if upper is None:
                continue
            if lower is None:
                if yprice >= upper - yscale and yprice <= upper + yscale:
                    return draw_obj
            elif yprice >= lower - yscale and yprice <= upper + yscale:
                return draw_obj
        return None

    def _draw_text_on_cr(self, cr, text, y_pos):
        cr.set_source_rgb(0.0, 0.7, 0.0)
        layout = PangoCairo.create_layout(cr)
        layout.set_font_description(_default_font_desc)
        layout.set_text(str(text), -1)
        cr.move_to(0, y_pos)
        PangoCairo.show_layout(cr, layout)

    def display_values(self, cr, date, x, y, dataset):
        displaystring = "%.0f " % (date,)
        for d in self.drawables.keys():
            dr = self.drawables[d]
            drvalue = dr.get_value_at_x(x, dataset, date)
            if drvalue is None:
                continue
            for l in drvalue:
                displaystring += "%s:%.2f " % (l[0], l[1])
        y_pos = int(self.get_y() - 5)
        self._draw_text_on_cr(cr, displaystring, y_pos)

    def display_y_values(self, cr, yvalue):
        displaystring = "%.2f " % (yvalue,)
        y_pos = int(self.get_y() - 5)
        self._draw_text_on_cr(cr, displaystring, y_pos)

    def display_x_values(self, cr, date):
        displaystring = "%.0f " % (date,)
        y_pos = int(self.get_y() - 5)
        self._draw_text_on_cr(cr, displaystring, y_pos)

    def translate(self, old_ds, new_ds, oldscale, newscale):
        for l in self.drawables.keys():
            d = self.drawables[l]
            d.scale_translate(old_ds, new_ds, oldscale, newscale)

    def get_drawables_state(self):
        state = []
        for x in self.drawables.keys():
            obj = self.drawables[x]
            if hasattr(obj, 'saveStr'):
                state.append(obj.saveStr())
        return state
