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
from gi.repository import Gtk, Gdk

import drawing
import drawable
import dialogues


def draw_line(cr, rgb, x1, y1, x2, y2):
    """Draw a line on the given Cairo context."""
    if cr is None or rgb is None:
        return
    r, g, b = rgb
    cr.set_line_width(1)
    cr.set_source_rgb(r, g, b)
    cr.move_to(x1, y1)
    cr.line_to(x2, y2)
    cr.stroke()


def get_drawable_at_coords(x, y, current_chart):
    xdate = current_chart.translate_x_coord(x)
    date_hash = current_chart.dsget('date-hash')
    index = date_hash[str(xdate)]
    yprice = current_chart.translate_y_coord(y)
    subchart_title = current_chart.translate_x_y_into_subchart(x, y)
    if subchart_title is not None:
        subchart = current_chart.get_subchart(subchart_title)
        dr = subchart.get_drawable_at_coords(index, xdate, yprice, current_chart)
        if dr is not None:
            return dr
    return None


MOTION_NOTIFY = 1
BUTTON_PRESS = 2
BUTTON_RELEASE = 3


class BaseUI:
    def __init__(self):
        self.width = None
        self.height = None

    def motion_notify(self, current_chart, win, event, gtk_values):
        return self
    def button_press(self, current_chart, win, event, gtk_values):
        return self
    def button_release(self, current_chart, win, event, gtk_values):
        return self


class CancelBaseUI(BaseUI):
    def __init__(self):
        BaseUI.__init__(self)


class NullBaseUI(BaseUI):
    def __init__(self):
        BaseUI.__init__(self)

    def button_press(self, current_chart, win, event, gtk_values):
        if event.button == 3:
            if current_chart is None:
                return self
            x = event.x
            y = event.y
            xscale = current_chart.get_xscale()
            if xscale <= 2.0:
                num_either_side = 1
            elif xscale <= 5.0:
                num_either_side = 2
            elif xscale <= 10.0:
                num_either_side = 3
            else:
                num_either_side = 4
            if xscale < 1.0:
                xscale = 1.0
            dr = None
            for i in range(int(x - (num_either_side * xscale)),
                           int(x + (num_either_side * xscale + 1)),
                           int(xscale)):
                dr = get_drawable_at_coords(i, y, current_chart)
                if dr is not None:
                    break
            else:
                return self

            popup = dr.change_properties_popup()
            if popup:
                popup.popup(None, None, None, None, event.button, event.time)
                Gtk.main()
                gtk_values['da'].queue_draw()
                schedule_redraw(gtk_values)

                if "execute_charttools" in dir(dr):
                    rt = dr.execute_charttools()
                    return rt
        return self


class CrossHairs(BaseUI):
    def __init__(self):
        BaseUI.__init__(self)

    def motion_notify(self, current_chart, win, event, gtk_values):
        cr, red, event = line_drawing_common(self, current_chart, win, event, gtk_values)
        if cr is None:
            return self
        draw_line(cr, red.get_colour(), event.x, 0, event.x, self.height)
        draw_line(cr, red.get_colour(), 0, event.y, self.width, event.y)
        current_chart.display_all_values(cr, event.x, event.y)
        return self

    def button_press(self, current_chart, win, event, gtk_values):
        if event.button == 3:
            if current_chart is not None:
                schedule_redraw(gtk_values)
                return NullBaseUI()
        return self


class HorizontalLine(BaseUI):
    def __init__(self):
        BaseUI.__init__(self)

    def motion_notify(self, current_chart, win, event, gtk_values):
        cr, red, event = line_drawing_common(self, current_chart, win, event, gtk_values)
        if cr is None:
            return self
        draw_line(cr, red.get_colour(), 0, event.y, self.width, event.y)
        current_chart.display_x_values(cr, event.x, event.y)
        return self

    def button_press(self, current_chart, win, event, gtk_values):
        if event.button == 1:
            ypos = current_chart.translate_y_coord(event.y)
            subchart = current_chart.translate_x_y_into_subchart(x=event.x, y=event.y)
            if subchart is not None:
                sc = current_chart.get_subchart(subchart)
                sc.create_drawable("HorizontalLine", ypos=ypos)
            schedule_redraw(gtk_values)
            return NullBaseUI()
        elif event.button == 3:
            if current_chart is not None:
                schedule_redraw(gtk_values)
                return NullBaseUI()
        return self


class VerticalLine(BaseUI):
    def __init__(self):
        BaseUI.__init__(self)

    def motion_notify(self, current_chart, win, event, gtk_values):
        cr, red, event = line_drawing_common(self, current_chart, win, event, gtk_values)
        if cr is None:
            return self
        draw_line(cr, red.get_colour(), event.x, 0, event.x, self.height)
        current_chart.display_y_values(cr, event.x, event.y)
        return self

    def button_press(self, current_chart, win, event, gtk_values):
        if current_chart is None:
            return self
        schedule_redraw(gtk_values)
        return NullBaseUI()


class TrendLine(BaseUI):
    def __init__(self):
        BaseUI.__init__(self)
        self.xstart = -1
        self.ystart = -1
        self.xend = -1
        self.yend = -1
        self.subchart = None
        self.xold = -1
        self.yold = -1
        self.xpix = -1
        self.ypix = -1

    def motion_notify(self, current_chart, win, event, gtk_values):
        if self.xstart != -1 and self.ystart != -1:
            if current_chart is None:
                return self
            yellow = drawing.colour('yellow')
            x = event.x
            y = event.y
            subchart = current_chart.translate_x_y_into_subchart(x, y)
            if subchart != self.subchart:
                return self

            da = gtk_values['da']
            s = gtk_values.get('secondary_pixmap')
            cr = da.get_window().cairo_create()

            xold = self.xold if self.xold != -1 else x
            yold = self.yold if self.yold != -1 else y
            xpix = self.xpix
            ypix = self.ypix

            # Restore the secondary surface (clean background)
            if s is not None:
                cr.set_source_surface(s, 0, 0)
                cr.paint()

            draw_line(cr, yellow.get_colour(), xpix, ypix, x, y)
            self.xold = x
            self.yold = y
        return self

    def button_press(self, current_chart, win, event, gtk_values):
        if event.button == 1:
            xstart = current_chart.translate_x_coord(event.x)
            ystart = current_chart.translate_y_coord(event.y)
            subchart = current_chart.translate_x_y_into_subchart(x=event.x, y=event.y)
            if subchart is not None:
                if self.xstart == -1 and self.ystart == -1:
                    self.xstart = xstart
                    self.ystart = ystart
                    self.subchart = subchart
                    self.xpix = event.x
                    self.ypix = event.y
        return self

    def button_release(self, current_chart, win, event, gtk_values):
        if event.button == 1:
            xend = current_chart.translate_x_coord(event.x)
            yend = current_chart.translate_y_coord(event.y)
            sb = current_chart.get_subchart(self.subchart)
            dr = sb.create_drawable("TrendLine",
                                    fs=current_chart.get_current_scale(),
                                    xstart=self.xstart,
                                    ystart=self.ystart,
                                    xend=xend,
                                    yend=yend)
            current_chart.dsregister(dr.get_title(), [])
            schedule_redraw(gtk_values)
            return NullBaseUI()
        return self


class TrendlineGuts:
    def __init__(self):
        pass

    def draw_trendline(self):
        raise NotImplementedError("draw_trendline method is supposed to be overridden")

    def motion_notify(self, current_chart, win, event, gtk_values):
        return self.generic_event_handler(MOTION_NOTIFY, current_chart, win, event, gtk_values)

    def button_press(self, current_chart, win, event, gtk_values):
        return self.generic_event_handler(BUTTON_PRESS, current_chart, win, event, gtk_values)

    def button_release(self, current_chart, win, event, gtk_values):
        return self.generic_event_handler(BUTTON_RELEASE, current_chart, win, event, gtk_values)

    def generic_event_handler(self, event_type, current_chart, win, event, gtk_values):
        if self.current_chart is None:
            self.current_chart = current_chart
        if self.gtk_values is None:
            self.gtk_values = gtk_values
        if event_type == MOTION_NOTIFY:
            self.obj = self.obj.motion_notify(current_chart, win, event, gtk_values)
        elif event_type == BUTTON_PRESS:
            self.obj = self.obj.button_press(current_chart, win, event, gtk_values)
        elif event_type == BUTTON_RELEASE:
            self.obj = self.obj.button_release(current_chart, win, event, gtk_values)
        if isinstance(self.obj, NullBaseUI):
            self.draw_trendline()
            schedule_redraw(self.gtk_values)
            return NullBaseUI()
        elif isinstance(self.obj, CancelBaseUI):
            schedule_redraw(self.gtk_values)
            return NullBaseUI()
        else:
            return self


class AndrewsPitchFork(TrendlineGuts, BaseUI):

    def add_drawables(self, drawables):
        self.drawables = drawables

    def get_drawables(self):
        return self.drawables

    class SelectSubchart(BaseUI):
        def __init__(self, parent):
            BaseUI.__init__(self)
            self.parent = parent

        def return_next_class(self):
            return AndrewsPitchFork.SelectFirstPoint(self.parent)

        def button_press(self, current_chart, win, event, gtk_values):
            if event.button == 1:
                subchart_name = current_chart.translate_x_y_into_subchart(x=event.x, y=event.y)
                if subchart_name is not None:
                    self.parent.subchart = subchart_name
                    subchart_obj = current_chart.get_subchart(subchart_name)
                    dr = subchart_obj.list_drawables()
                    dsNames = []
                    for d in dr:
                        ds = subchart_obj.get_drawable(d)
                        for dd in ds.list_dataseries():
                            dsNames.append(d + ':' + dd)
                        self.parent.add_drawables(dsNames)
                    return self.return_next_class()
            return self

    class SelectPointWithDrawable(BaseUI):
        def __init__(self, parent, varname):
            BaseUI.__init__(self)
            self.parent = parent
            self.parent.obj = NullBaseUI()
            self.cancelled = 0
            rt = dialogues.chose_point(parent.get_drawables())
            if rt != "cancelled":
                self.parent.convert(varname, rt.split(":")[1])
            else:
                self.cancelled = 1
            return None

    class SelectorVerticalLine(BaseUI):
        def __init__(self, parent, next_class, xvar_name, yvar_name):
            BaseUI.__init__(self)
            self.vertical_line = VerticalLine()
            self.parent = parent
            self.next_class = next_class
            self.xvar_name = xvar_name
            self.yvar_name = yvar_name

        def return_next_class(self):
            return eval(self.next_class)

        def motion_notify(self, current_chart, win, event, gtk_values):
            self.vertical_line.motion_notify(current_chart, win, event, gtk_values)
            return self

        def button_press(self, current_chart, win, event, gtk_values):
            if event.button == 1:
                setattr(self.parent, self.xvar_name,
                        current_chart.translate_x_coord(event.x))
                subchart = current_chart.translate_x_y_into_subchart(x=event.x, y=event.y)
                if subchart == self.parent.subchart:
                    p = AndrewsPitchFork.SelectPointWithDrawable(self.parent, self.yvar_name)
                    if p.cancelled == 1:
                        return CancelBaseUI()
                    else:
                        return self.return_next_class()
            elif event.button == 2 or event.button == 3:
                return CancelBaseUI()
            return self

    class SelectFirstPoint(SelectorVerticalLine):
        def __init__(self, parent):
            AndrewsPitchFork.SelectorVerticalLine.__init__(self, parent,
                    "AndrewsPitchFork.SelectSecondPoint(self.parent)",
                    "xfirstpoint", "yfirstpoint")
            self.parent = parent

    class SelectSecondPoint(SelectorVerticalLine):
        def __init__(self, parent):
            AndrewsPitchFork.SelectorVerticalLine.__init__(self, parent,
                    "AndrewsPitchFork.SelectThirdPoint(self.parent)",
                    "xsecondpoint", "ysecondpoint")
            self.parent = parent

    class SelectThirdPoint(SelectorVerticalLine):
        def __init__(self, parent):
            AndrewsPitchFork.SelectorVerticalLine.__init__(self, parent,
                    "NullBaseUI()", "xthirdpoint", "ythirdpoint")
            self.parent = parent

    def __init__(self):
        BaseUI.__init__(self)
        self.subchart = None
        self.obj = AndrewsPitchFork.SelectSubchart(self)
        self.xfirstpoint = -1
        self.yfirstpoint = -1
        self.xsecondpoint = -1
        self.ysecondpoint = -1
        self.xthirdpoint = -1
        self.ythirdpoint = -1
        self.drawables = []
        self.current_chart = None
        self.gtk_values = None

    def draw_pitchforks(self):
        date_hash = self.current_chart.dsget('date-hash')
        date = self.current_chart.dsget('date')
        yvalues = []
        yvalues.append(self.current_chart.translate_name_x_into_value(
            self.xfirstpoint, self.yfirstpoint))
        yvalues.append(self.current_chart.translate_name_x_into_value(
            self.xsecondpoint, self.ysecondpoint))
        yvalues.append(self.current_chart.translate_name_x_into_value(
            self.xthirdpoint, self.ythirdpoint))
        ymidpoint = abs(yvalues[1] - yvalues[2]) / 2
        xmidpoint = abs(date_hash[str(self.xsecondpoint)] - date_hash[str(self.xthirdpoint)]) // 2
        if self.xsecondpoint < self.xthirdpoint:
            xmidpoint = date[date_hash[str(self.xsecondpoint)] + xmidpoint]
        elif self.xsecondpoint > self.xthirdpoint:
            xmidpoint = date[date_hash[str(self.xthirdpoint)] + xmidpoint]
        if yvalues[1] < yvalues[2]:
            ymidpoint += yvalues[1]
        elif yvalues[1] > yvalues[2]:
            ymidpoint += yvalues[2]
        gradient = (ymidpoint - yvalues[0]) / (date_hash[str(xmidpoint)] - date_hash[str(self.xfirstpoint)])
        lright = abs(gradient - yvalues[1])
        lleft = abs(gradient - yvalues[2])
        xright = date[date_hash[str(self.xsecondpoint)] - 1]
        xleft = date[date_hash[str(self.xthirdpoint)] - 1]
        sc = self.current_chart.get_subchart(self.subchart)
        dr = sc.create_drawable("TrendLine",
                                fs=self.current_chart.get_current_scale(),
                                xstart=self.xfirstpoint,
                                ystart=yvalues[0],
                                xend=xmidpoint,
                                yend=ymidpoint)
        self.current_chart.dsregister(dr.get_title(), [])
        dr.set_continue_right(1)
        dr = sc.create_drawable("TrendLine",
                                fs=self.current_chart.get_current_scale(),
                                xstart=xleft,
                                ystart=lleft,
                                xend=self.xthirdpoint,
                                yend=yvalues[2])
        dr.set_continue_right(1)
        self.current_chart.dsregister(dr.get_title(), [])
        dr = sc.create_drawable("TrendLine",
                                fs=self.current_chart.get_current_scale(),
                                xstart=xright,
                                ystart=lright,
                                xend=self.xsecondpoint,
                                yend=yvalues[1])
        dr.set_continue_right(1)
        self.current_chart.dsregister(dr.get_title(), [])

    def draw_trendline(self):
        self.draw_pitchforks()

    def convert(self, varname, name):
        setattr(self, varname, name)


class AssistedTrendline(TrendlineGuts, BaseUI):

    def add_drawables(self, drawables):
        self.drawables = drawables

    def get_drawables(self):
        return self.drawables

    class SelectSubchart(BaseUI):
        def __init__(self, parent):
            BaseUI.__init__(self)
            self.parent = parent

        def return_next_class(self):
            return AssistedTrendline.VerticalLineStart(self.parent)

        def button_press(self, current_chart, win, event, gtk_values):
            if event.button == 1:
                subchart_name = current_chart.translate_x_y_into_subchart(x=event.x, y=event.y)
                if subchart_name is not None:
                    self.parent.subchart = subchart_name
                    subchart_obj = current_chart.get_subchart(subchart_name)
                    dr = subchart_obj.list_drawables()
                    dsNames = []
                    for d in dr:
                        ds = subchart_obj.get_drawable(d)
                        for dd in ds.list_dataseries():
                            dsNames.append(d + ':' + dd)
                        self.parent.add_drawables(dsNames)
                    return self.return_next_class()
            elif event.button == 2 or event.button == 3:
                return CancelBaseUI()
            return self

    class VerticalLineStart(BaseUI):
        def __init__(self, parent):
            BaseUI.__init__(self)
            self.vertical_line = VerticalLine()
            self.parent = parent

        def return_next_class(self):
            return AssistedTrendline.VerticalLineEnd(self.parent)

        def motion_notify(self, current_chart, win, event, gtk_values):
            self.vertical_line.motion_notify(current_chart, win, event, gtk_values)
            return self

        def button_press(self, current_chart, win, event, gtk_values):
            if event.button == 1:
                xstart = current_chart.translate_x_coord(event.x)
                subchart = current_chart.translate_x_y_into_subchart(x=event.x, y=event.y)
                if subchart == self.parent.subchart:
                    self.parent.xstart = xstart
                    self.parent.obj = NullBaseUI()
                    p = AssistedTrendline.SelectFirstPointWithDrawables(self.parent)
                    if p.cancelled == 1:
                        return CancelBaseUI()
                    else:
                        return self.return_next_class()
            elif event.button == 2 or event.button == 3:
                return CancelBaseUI()
            return self

    class SelectFirstPointWithDrawables(BaseUI):
        def __init__(self, parent):
            BaseUI.__init__(self)
            self.parent = parent
            self.cancelled = 0
            self.parent.obj = NullBaseUI()
            rt = dialogues.chose_point(parent.get_drawables())
            if rt != "cancelled":
                self.parent.convert_start_name_to_value(rt)
            else:
                self.cancelled = 1
            return None

        def motion_notify(self, current_chart, win, event, gtk_values):
            return self
        def button_press(self, current_chart, win, event, gtk_values):
            return self
        def button_release(self, current_chart, win, event, gtk_values):
            return self

    class VerticalLineEnd(BaseUI):
        def __init__(self, parent):
            BaseUI.__init__(self)
            self.vertical_line = VerticalLine()
            self.parent = parent

        def return_next_class(self):
            return NullBaseUI()

        def motion_notify(self, current_chart, win, event, gtk_values):
            self.vertical_line.motion_notify(current_chart, win, event, gtk_values)
            return self

        def button_press(self, current_chart, win, event, gtk_values):
            if event.button == 1:
                xend = current_chart.translate_x_coord(event.x)
                subchart = current_chart.translate_x_y_into_subchart(x=event.x, y=event.y)
                if subchart == self.parent.subchart:
                    self.parent.gtk_values = gtk_values
                    self.parent.xend = xend
                    self.parent.obj = NullBaseUI()
                    p = AssistedTrendline.SelectEndPointWithDrawables(self.parent)
                    if p.cancelled == 1:
                        return CancelBaseUI()
                    else:
                        return self.return_next_class()
            elif event.button == 2 or event.button == 3:
                return CancelBaseUI()
            return self

    class SelectEndPointWithDrawables(BaseUI):
        def __init__(self, parent):
            BaseUI.__init__(self)
            self.parent = parent
            self.parent.obj = NullBaseUI()
            self.cancelled = 0
            rt = dialogues.chose_point(parent.get_drawables())
            if rt != "cancelled":
                self.parent.convert_end_name_to_values(rt)
            else:
                self.cancelled = 1
            return None

        def return_next_class(self):
            return NullBaseUI()

        def motion_notify(self, current_chart, win, event, gtk_values):
            return self
        def button_press(self, current_chart, win, event, gtk_values):
            return self
        def button_release(self, current_chart, win, event, gtk_values):
            return self

    def __init__(self):
        BaseUI.__init__(self)
        TrendlineGuts.__init__(self)
        self.obj = AssistedTrendline.SelectSubchart(self)
        self.xstart = -1
        self.ystart = -1
        self.xend = -1
        self.subchart = None
        self.drawables = []
        self.current_chart = None
        self.gtk_values = None

    def convert_start_name_to_value(self, name):
        self.ystart = self.current_chart.translate_name_x_into_value(
            self.xstart, name.split(':')[1])

    def convert_end_name_to_values(self, name):
        self.yend = self.current_chart.translate_name_x_into_value(
            self.xend, name.split(':')[1])

    def draw_trendline(self):
        sc = self.current_chart.get_subchart(self.subchart)
        tr = sc.create_drawable("TrendLine",
                                fs=self.current_chart.get_current_scale(),
                                xstart=self.xstart,
                                ystart=self.ystart,
                                xend=self.xend,
                                yend=self.yend)
        self.current_chart.dsregister(tr.get_title(), [])


class ParrallelTrendline(BaseUI):

    class SelectDrawables(BaseUI):
        def __init__(self, parent):
            self.parent = parent
            BaseUI.__init__(self)

    def __init__(self):
        BaseUI.__init__(self)


class ParrallelTrendlineFromExisting(BaseUI):
    def __init__(self, gradient, yscale, xscale):
        BaseUI.__init__(self)
        self.gradient = gradient
        self.yscale = yscale
        self.xscale = xscale
        self.m = self.gradient * (self.yscale / self.xscale)
        self.m = -self.m
        self.xstart = None
        self.ystart = None

    def motion_notify(self, current_chart, win, event, gtk_values):
        da = gtk_values['da']
        tmp_width = da.get_allocated_width()
        tmp_height = da.get_allocated_height()
        if event.x >= tmp_width or event.y >= tmp_height:
            return self

        yellow = drawing.colour('yellow')
        cr, red, event = line_drawing_common(self, current_chart, win, event, gtk_values)
        if cr is None:
            return self
        x1 = event.x
        y1 = event.y
        y2 = self.m * (self.width - x1) + y1
        if y2 > self.height:
            y2 = self.height
        if self.m != 0:
            x2 = (y2 - y1) / self.m + x1
        else:
            x2 = self.width
        draw_line(cr, yellow.get_colour(), x1, y1, x2, y2)
        self.xstart = x1
        self.ystart = y1
        self.xend = x2
        self.yend = y2
        return self

    def button_press(self, current_chart, win, event, gtk_values):
        if event.button == 1 and self.xstart is not None and self.ystart is not None:
            sb = current_chart.translate_x_y_into_subchart(x=self.xstart, y=self.ystart)
            if sb is not None:
                sb = current_chart.get_subchart(sb)
                xend = self.xstart + self.xscale
                yend = self.m * (xend - self.xstart) + self.ystart
                if self.m != 0:
                    xend = (yend - self.ystart) / self.m + self.xstart
                dr = sb.create_drawable("TrendLine",
                                        fs=current_chart.get_current_scale(),
                                        xstart=current_chart.translate_x_coord(self.xstart),
                                        ystart=current_chart.translate_y_coord(self.ystart),
                                        xend=current_chart.translate_x_coord(xend),
                                        yend=current_chart.translate_y_coord(yend))
                current_chart.dsregister(dr.get_title(), [])
                dr.set_continue_right(1)
                schedule_redraw(gtk_values)
                return NullBaseUI()
            else:
                return self
        elif event.button == 3:
            schedule_redraw(gtk_values)
            return NullBaseUI()
        return self

    def button_release(self, current_chart, win, event, gtk_values):
        return self


def schedule_redraw(gtk_values):
    gtk_values['redraw'] = 1
    gtk_values['da'].queue_draw()


def line_drawing_common(obj, current_chart, win, event, gtk_values):
    """Restore the secondary surface to the window and return a Cairo context for overlay drawing."""
    if current_chart is None:
        return None, None, event
    da = gtk_values['da']
    obj.height = da.get_allocated_height()
    obj.width = da.get_allocated_width()
    s = gtk_values.get('secondary_pixmap')
    cr = da.get_window().cairo_create()
    if s is not None:
        cr.set_source_surface(s, 0, 0)
        cr.paint()
    red = drawing.colour('red')
    return cr, red, event
