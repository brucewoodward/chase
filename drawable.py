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
from gi.repository import Gtk

import sys
import drawing
import utils
import DataSet
import Date
import TranslateDate
import ObjState
from Scale import *

import CommonExceptions
import GtkUtils
import ChartTools

drawable_name_to_class = {'Bar Chart': 'BarChart',
                          'Candle Stick': 'CandleStick',
                          'Swing Chart': 'SwingChart',
                          'RSI': 'RSI',
                          'SMA': 'SMA',
                          'EMA': 'EMA'}


def list_available_drawables():
    return ['Bar Chart', 'Candle Stick', 'Swing Chart', 'RSI', 'SMA', 'EMA']

def list_available_indicators():
    return ['RSI', 'SMA', 'EMA']

def list_available_chart():
    return ['Bar Chart', 'Candle Stick', 'Swing Chart']

def new_drawable_from_name(name):
    new_class = eval(drawable_name_to_class[name] + '()')
    return new_class

def set_end(dataset, end):
    if end == -1:
        return len(dataset.get('date'))
    else:
        return end


trendline_title_suffix = 1


class base_drawable:

    def __init__(self, fs, container):
        self.delete_this = 0
        self.title = ''
        self.calculated = 0
        self.scalable = 1
        self.translated = 1
        self.hidden = 0
        self.first_scale = fs
        self.in_scale = 1
        self.container = container

    def recalc(self):
        pass

    def set_container(self, container):
        self.container = container
    def get_container(self):
        return self.container

    def get_xscale(self):
        return self.container.get_xscale()

    def get_delete_this(self):
        return self.delete_this
    def set_delete_this(self):
        self.delete_this = 1

    def _set_title(self, title):
        self.title = title
    def _get_title(self):
        return self.title

    def _set_calculated(self):
        self.calculated = 1
    def _set_not_calculated(self):
        self.calculated = 0
    def _get_calculated(self):
        return self.calculated

    def _set_scalable(self):
        self.scalable = 1
    def _set_not_scalable(self):
        self.scalable = 0
    def _get_scalable(self):
        return self.scalable

    def set_hidden(self):
        self.hidden = 1
    def get_hidden(self):
        return self.hidden
    def set_not_hidden(self):
        self.hidden = 0
    def is_hidden(self):
        return 1 if self.hidden else 0

    def set_first_scale(self, s):
        self.first_scale = s
    def get_first_scale(self):
        return self.first_scale

    def get_in_scale(self):
        return self.in_scale
    def set_in_scale(self, boolean):
        self.in_scale = boolean
    def set_not_in_scale(self):
        self.in_scale = 0

    def list_dataseries(self):
        return [self._get_title()]

    def get_yscale(self):
        return self.container.get_yscale()

    def delete(self):
        pass

    def scale_translate(self, dailyds, new_ds, oldscale, new_scale):
        print("scale_translate method is supposed to be overridden by inheriting code.")


HISTOGRAM = 1
LINE = 2


def mkSingleSeries(**args):
    return SingleSeries(args['title'], args['fs'], args['container'])


class SingleSeries(base_drawable):
    def __init__(self, title, fs, container):
        base_drawable.__init__(self, fs, container)
        self._set_title(title)
        self.style = HISTOGRAM
        self.colour = 'yellow'

    def delete(self):
        pass

    def calc(self, start_bar, numbars, dataset):
        pass

    def draw(self, start_bar, numbars, xscale, ds, yscale, lowest, x1, y1,
             height, width):
        if self.style == HISTOGRAM:
            self._draw_histogram(start_bar, numbars, xscale, ds, yscale,
                                 lowest, x1, y1, height, width)
        elif self.style == LINE:
            self._draw_line(start_bar, numbars, xscale, ds, yscale, lowest,
                            x1, y1, height, width)
        else:
            print("invalid style of SingleSeries")
            sys.exit(1)

    def highest(self, dataset, start=0, end=-1):
        values = dataset.get(self._get_title())
        if end == -1:
            end = len(values)
        return max(values[start:end])

    def lowest(self, dataset, start=0, end=-1):
        values = dataset.get(self._get_title())
        if end == -1:
            end = len(values)
        return min(values[start:end])

    def change_properties_popup(self):
        pass

    def get_value_at_index(self, index, cc):
        values = cc.dsget(self._get_title())
        return (values[index], None)

    def _draw_histogram(self, start_bar, numbars, xscale, ds, yscale, lowest,
                        x1, y1, height, width):
        values = ds.get(self._get_title())
        colour = drawing.colour()
        colour.set_colour(self.colour)
        for i in range(start_bar, start_bar + numbars):
            x = ((i - start_bar) * xscale) + x1
            yhigh = y1 + height - ((values[i] - lowest) * yscale)
            drawing.drawline(colour, x, yhigh, x, y1 + height)

    def _draw_line(self, start_bar, numbars, xscale, ds, yscale, lowest,
                   x1, y1, height, width):
        pass

    def get_value_at_x(self, x, dataset, date):
        date_hash = dataset.get('date-hash')
        i = date_hash[str(date)]
        values = dataset.get(self._get_title())
        if values[i] is not None:
            return [(self._get_title(), values[i])]
        else:
            return None

    def scale_translate(self, dailyds, newds, oldscale, newscale):
        headers = newds.get_headers()
        ddate = Date.Date()
        title = self._get_title()
        if title not in headers:
            newds.register(title, [])
        if newscale == SCALE_DAILY:
            pass
        elif newscale == SCALE_WEEKLY:
            date = dailyds.get('date')
            oldvalues = dailyds.get(title)
            newdates = newds.get('date')
            values = newds.get(title)
            if len(values) != 0:
                return
            numdaysinweek = 1
            averagevalue = oldvalues[0]
            for i in range(0, len(date)):
                if not TranslateDate.are_dates_in_same_week(date[i - 1], date[i]):
                    if averagevalue == 0.0 or numdaysinweek == 0:
                        values.append(0.0)
                    else:
                        values.append(float(averagevalue) / float(numdaysinweek))
                        averagevalue = 0.0
                        numdaysinweek = 1
                else:
                    averagevalue += oldvalues[i]
                    numdaysinweek += 1
            values.append(averagevalue / numdaysinweek)


def mkBarChart(**args):
    fs = args['fs']
    del args['fs']
    container = args['container']
    del args['container']
    return BarChart(fs, container)


class BarChart(base_drawable):

    class BarChartStyle:
        def __init__(self):
            pass

    class EquiVolumeChart(BarChartStyle):
        def __init__(self):
            pass

        def draw(self, parent, start_bar, numbars, xscale, ds, yscale, lowest,
                 x1, y1, height, width):
            red = drawing.colour('red')
            blue = drawing.colour('blue')
            volume = ds.get('volume')
            open_ = ds.get(parent.open)
            high = ds.get(parent.high)
            low = ds.get(parent.low)
            close = ds.get(parent.close)
            maxVolume = max(volume[start_bar:start_bar + numbars])
            numPixels = xscale
            for i in range(start_bar, start_bar + numbars):
                w = ((volume[i] / maxVolume) * numPixels) * 1.25 + 3
                x = ((i - start_bar) * xscale) + x1 - (w / 2)
                yhigh = y1 + height - ((high[i] - lowest) * yscale)
                ylow = y1 + height - ((low[i] - lowest) * yscale)
                yclose = y1 + height - ((close[i] - lowest) * yscale)
                if close[i] > open_[i]:
                    drawing.drawrectangle(blue, x, yclose, w, abs(yclose - ylow), 1)
                    drawing.drawrectangle(blue, x, yhigh, w - 1, abs(yhigh - yclose) + 1, 0)
                else:
                    drawing.drawrectangle(red, x, yhigh, w, abs(yhigh - yclose) + 1, 1)
                    drawing.drawrectangle(red, x, yclose, w - 1, abs(yclose - ylow), 0)

    class StdBarChart(BarChartStyle):
        def __init__(self):
            pass

        def draw(self, parent, start_bar, numbars, xscale, ds, yscale, lowest,
                 x1, y1, height, width):
            tick_length = 2
            green = drawing.colour('green')
            end = start_bar + numbars
            open_ = ds.get(parent.open)
            high = ds.get(parent.high)
            low = ds.get(parent.low)
            close = ds.get(parent.close)
            if xscale >= 15.0:
                tick_length = 3
            for i in range(start_bar, end):
                x = ((i - start_bar) * xscale) + x1
                yhigh = y1 + height - ((high[i] - lowest) * yscale)
                ylow = y1 + height - ((low[i] - lowest) * yscale)
                yclose = y1 + height - ((close[i] - lowest) * yscale)
                yopen = y1 + height - ((open_[i] - lowest) * yscale)
                drawing.drawline(green, x, yhigh, x, ylow)
                drawing.drawline(green, x, yclose, x + tick_length, yclose)
                drawing.drawline(green, x, yopen, x - tick_length, yopen)

    class CandleStickChart(BarChartStyle):
        def __init__(self):
            pass

        def draw(self, parent, start_bar, numbars, xscale, ds, yscale, lowest,
                 x1, y1, height, width):
            bar_width = 1
            green = drawing.colour('green')
            end = start_bar + numbars
            open_ = ds.get(parent.open)
            high = ds.get(parent.high)
            low = ds.get(parent.low)
            close = ds.get(parent.close)
            if xscale >= 15.0:
                bar_width = 2
            body_width = bar_width * 2 + 1
            for i in range(start_bar, end):
                x = ((i - start_bar) * xscale) + x1
                yhigh = y1 + height - ((high[i] - lowest) * yscale)
                ylow = y1 + height - ((low[i] - lowest) * yscale)
                yclose = y1 + height - ((close[i] - lowest) * yscale)
                yopen = y1 + height - ((open_[i] - lowest) * yscale)
                if open_[i] > close[i]:
                    fill = True
                    drawing.drawline(green, x, yhigh, x, yopen)
                    drawing.drawline(green, x, yclose, x, ylow)
                    drawing.drawrectangle(green, x - bar_width, yopen,
                                          body_width, abs(yopen - yclose) + 1, fill)
                else:
                    fill = False
                    drawing.drawline(green, x, yhigh, x, yclose)
                    drawing.drawline(green, x, yopen, x, ylow)
                    drawing.drawrectangle(green, x - bar_width, yclose,
                                          body_width, abs(yopen - yclose) + 1, fill)

    class TrueRangeChart(BarChartStyle):
        def __init__(self):
            pass

        def draw(self, parent, start_bar, numbars, xscale, ds, yscale, lowest,
                 x1, y1, height, width):
            pass

    def __init__(self, fs, container, **headers):
        base_drawable.__init__(self, fs, container)
        if not headers:
            self.open = 'open'
            self.close = 'close'
            self.high = 'high'
            self.low = 'low'
        else:
            self.open = headers['open']
            self.high = headers['high']
            self.low = headers['low']
            self.close = headers['close']
        self.style_obj = BarChart.StdBarChart()

    def list_dataseries(self):
        return ['open', 'high', 'low', 'close']

    def calc(self, start_bar, numbars, dataset):
        pass

    def change_style_to(self, style):
        self.style_obj = style

    def draw(self, start_bar, numbars, xscale, ds, yscale,
             lowest, x1, y1, height, width):
        self.style_obj.draw(self, start_bar, numbars, xscale,
                            ds, yscale, lowest, x1, y1, height, width)

    def highest(self, dataset, start=0, end=-1):
        high = dataset.get(self.high)
        if end == -1:
            end = len(high)
        return max(high[start:end])

    def lowest(self, dataset, start=0, end=-1):
        low = dataset.get(self.low)
        if end == -1:
            end = len(low)
        return min(low[start:end])

    def change_properties(self):
        pass

    def get_value_at_index(self, index, cc):
        high = cc.dsget('high')
        low = cc.dsget('low')
        return (high[index], low[index])

    def get_value_at_x(self, x, dataset, date):
        date_hash = dataset.get('date-hash')
        i = date_hash[str(date)]
        open_ = dataset.get(self.open)
        high = dataset.get(self.high)
        low = dataset.get(self.low)
        close = dataset.get(self.close)
        return [('open', open_[i]), ('high', high[i]), ('low', low[i]),
                ('close', close[i])]

    def scale_translate(self, dailyds, newds, oldscale, newscale):
        headers = newds.get_headers()
        if 'open' not in headers:
            newds.register('open', [])
        if 'high' not in headers:
            newds.register('high', [])
        if 'low' not in headers:
            newds.register('low', [])
        if 'close' not in headers:
            newds.register('close', [])
        if len(newds.get('open')) != 0:
            return
        if newscale == SCALE_WEEKLY:
            date = dailyds.get('date')
            open_ = dailyds.get('open')
            high = dailyds.get('high')
            low = dailyds.get('low')
            close = dailyds.get('close')
            wopen = newds.get('open')
            whigh = newds.get('high')
            wlow = newds.get('low')
            wclose = newds.get('close')
            highest = high[0]
            lowest = low[0]
            weeklyopen = open_[0]
            for i in range(1, len(date)):
                if TranslateDate.are_dates_in_same_week(date[i - 1], date[i]):
                    if high[i] > highest:
                        highest = high[i]
                    if low[i] < lowest:
                        lowest = low[i]
                else:
                    wopen.append(weeklyopen)
                    wclose.append(close[i - 1])
                    whigh.append(highest)
                    wlow.append(lowest)
                    weeklyopen = open_[i]
                    highest = high[i]
                    lowest = low[i]
            wopen.append(weeklyopen)
            wclose.append(close[i])
            whigh.append(highest)
            wlow.append(lowest)

    def popup_style_barchart(self, menu):
        self.change_style_to(BarChart.StdBarChart())
        Gtk.main_quit()

    def popup_style_candlestick(self, menu):
        self.change_style_to(BarChart.CandleStickChart())
        Gtk.main_quit()

    def popup_style_truerange(self, menu):
        self.change_style_to(BarChart.TrueRangeChart())
        Gtk.main_quit()

    def popup_style_equivolume(self, menu):
        self.change_style_to(BarChart.EquiVolumeChart())
        Gtk.main_quit()

    def popup_assisted_trendline(self, menu):
        pass

    def change_properties_popup(self, menu=None):
        popup = Gtk.Menu()
        style = Gtk.MenuItem(label="Style")
        style.show()
        popup.append(style)
        style_menu = Gtk.Menu()
        style.set_submenu(style_menu)
        style_menu.show()

        barchart = Gtk.MenuItem(label="Bar Chart")
        barchart.show()
        barchart.connect("activate", self.popup_style_barchart)
        style_menu.add(barchart)

        candlestick = Gtk.MenuItem(label="Candle Stick")
        candlestick.show()
        candlestick.connect("activate", self.popup_style_candlestick)
        style_menu.add(candlestick)

        truerange = Gtk.MenuItem(label="True Range")
        truerange.show()
        truerange.connect("activate", self.popup_style_truerange)
        style_menu.add(truerange)

        equivolume = Gtk.MenuItem(label="Equivolume Chart")
        equivolume.show()
        equivolume.connect("activate", self.popup_style_equivolume)
        style_menu.add(equivolume)

        assistedtrendline = Gtk.MenuItem(label="Assisted Trendline")
        assistedtrendline.show()
        assistedtrendline.connect("activate", self.popup_assisted_trendline)
        popup.append(assistedtrendline)

        popup.show()
        return popup


def mkTrendLine(**args):
    return TrendLine(args['fs'], args['container'], args['xstart'],
                     args['ystart'], args['yend'], args['xend'])


class TrendLine(base_drawable, ObjState.State):
    def __init__(self, fs, container, xstart, ystart, yend, xend):
        base_drawable.__init__(self, fs, container)
        ObjState.State.__init__(self)
        if xstart == xend:
            raise ValueError("xstart and xend the same value")
        if xend < xstart:
            xend, xstart = xstart, xend
            yend, ystart = ystart, yend

        self.xstart = xstart
        self.xend = xend
        self.ystart = ystart
        self.yend = yend

        self.continue_right = 0
        self.continue_left = 0

        self.gradient = -1.0
        self.values = []

        self.colour = 'yellow'
        self._set_trendline_title()
        self.need_recalc = -1
        self.set_not_in_scale()
        self.execute = ''

    def recalc(self):
        self.values = []
        self._flag_need_recalc()

    def execute_charttools(self):
        if self.execute == "parrallel":
            return ChartTools.ParrallelTrendlineFromExisting(
                self.get_gradient(), self.get_yscale(), self.get_xscale())
        else:
            return ChartTools.NullBaseUI()

    def get_gradient(self):
        return self.gradient

    def reload(infile):
        return ObjState.State._load({'gradient': -1.0, 'values': []}, infile)
    reload = staticmethod(reload)

    def _flag_need_recalc(self):
        self.need_recalc = 1

    def get_delete_this(self):
        return self.delete_this

    def _set_gradient(self, m):
        self.gradient = m

    def _calc_gradient(self, x1, y1, x2, y2, dataset):
        date_hash = dataset.get('date-hash')
        x1_index = date_hash[str(x1)]
        x2_index = date_hash[str(x2)]
        m = (y2 - y1) / (x2_index - x1_index)
        self._set_gradient(m)

    def _recalc_ifneeded(self, start_bar, numbars, dataset):
        if len(self.values) == 0 or self.need_recalc == 1:
            self.calc(start_bar, numbars, dataset)

    def calc(self, start_bar, numbars, dataset):
        self._calc_values(dataset, start_bar, numbars)

    def _fill_in_values(self, date_hash, xstart, ystart, xend, trendline_values):
        m = self.gradient
        xbar = date_hash[str(xstart)]
        for i in range(xbar, date_hash[str(xend)] + 1):
            if i is None:
                break
            trendline_values[i] = ((i - xbar) * m) + ystart
        self.need_recalc = 0

    def _calc_values(self, dataset, start, end=-1):
        self.values = dataset.get(self.get_title())
        dates = dataset.get('date')
        date_hash = dataset.get('date-hash')
        trendline = self.values
        if self.need_recalc == -1:
            xstart = self.xstart
            xend = self.xend
            ystart = self.ystart
            if end == -1:
                len(dates)
            self._calc_gradient(self.xstart, self.ystart, self.xend,
                                 self.yend, dataset)
            for i in range(0, len(dates)):
                trendline.append(None)
            self._fill_in_values(date_hash, xstart, ystart, xend, trendline)
        if self.need_recalc == 1:
            if str(self.xstart) not in date_hash:
                for i in range(0, len(dates)):
                    try:
                        trendline[i] = None
                    except Exception:
                        trendline.append(None)
            else:
                if str(self.xend) not in date_hash:
                    self.xend = dates[-1]
                for i in range(0, len(dates)):
                    try:
                        trendline[i] = None
                    except Exception:
                        trendline.append(None)
                self._fill_in_values(date_hash, self.xstart, self.ystart,
                                     self.xend, trendline)
        if self.get_continue_right():
            m = self.gradient
            xend = self.xend
            xbar = date_hash[str(xend)]
            yend = self.yend
            for i in range(xbar, len(dates)):
                v = ((i - xbar) * m) + yend
                if v < 0:
                    break
                trendline[i] = v
            self.xend = dates[-1]
            self.set_continue_right(0)
        if self.get_continue_left():
            m = self.gradient
            xstart = self.xstart
            ystart = self.ystart
            xbar = date_hash[str(xstart)]
            for i in range(0, xbar):
                v = ((i - xbar) * m) + ystart
                if v > 0:
                    trendline[i] = v
            self.xstart = dates[0]
            self.set_continue_left(0)

        self.need_recalc = 0

    def get_title(self):
        return self.title

    def set_colour(self, colour):
        self.colour = colour
    def get_colour(self):
        return self.colour

    def change_properties(self):
        pass

    def highest(self, dataset, start=0, end=-1):
        end = set_end(dataset, end)
        self._recalc_ifneeded(start, start + end, dataset)
        if not self.get_in_scale():
            return None
        date_hash = dataset.get('date-hash')
        xstart = date_hash[str(self.xstart)]
        xend = date_hash[str(self.xend)]
        if start < xstart and end < xstart:
            return None
        if start > xend:
            return None
        if self.gradient > 0:
            if end < xstart:
                return None
            else:
                return self.values[end - 1]
        else:
            if end < xstart:
                return None
            elif start < xstart:
                return self.values[start]
            else:
                return self.values[xstart]

    def lowest(self, dataset, start=0, end=-1):
        end = set_end(dataset, end)
        self._recalc_ifneeded(start, start + end, dataset)
        if not self.get_in_scale():
            return None
        date_hash = dataset.get('date-hash')
        xstart = date_hash[str(self.xstart)]
        xend = date_hash[str(self.xend)]
        if self.gradient > 0:
            if end < xstart:
                return None
            elif end <= xend:
                return self.values[end]
            elif start >= xstart and end <= xend:
                return self.values[end]
            elif start >= xstart and end > xend:
                return xend
            else:
                return None
        else:
            if end < xstart:
                return None
            elif start < xstart and end <= xend:
                return self.ystart
            elif start >= xstart:
                return self.values[start]
            else:
                return None

    def draw(self, start_bar, numbars, xscale, ds, yscale,
             lowest, x1, y1, height, width):
        self._recalc_ifneeded(start_bar, numbars, ds)
        values = ds.get(self.get_title())
        linecolour = drawing.colour(self.get_colour())
        highest = (height + (yscale * lowest)) / yscale

        for i in range(start_bar, start_bar + numbars):
            if values[i] is not None:
                break
        else:
            return
        first_bar = i

        for i in range(first_bar, start_bar + numbars):
            if values[i] is None:
                break
            if values[i] < lowest or values[i] > highest:
                continue
            else:
                break

        first_bar = i
        for i in range(first_bar, start_bar + numbars):
            if values[i] is None:
                break
            if values[i] > highest or values[i] < lowest:
                break
        if values[i] is None:
            last_bar = i - 1
        else:
            last_bar = i
        if first_bar >= last_bar:
            return
        xlinestart = ((first_bar - start_bar) * xscale) + x1
        ylinestart = y1 + height - ((values[first_bar] - lowest) * yscale)
        xlineend = ((last_bar - start_bar) * xscale) + x1
        ylineend = y1 + height - ((values[last_bar] - lowest) * yscale)
        drawing.drawline(linecolour, xlinestart, ylinestart, xlineend, ylineend)

    def _set_trendline_title(self):
        global trendline_title_suffix
        title = 'tl' + str(trendline_title_suffix)
        trendline_title_suffix += 1
        self._set_title(title)
        return title

    def get_continue_left(self):
        return self.continue_left

    def set_continue_left(self, v):
        self.need_recalc = 1
        self.continue_left = v

    def get_continue_right(self):
        return self.continue_right

    def set_continue_right(self, v):
        self.continue_right = v

    def popup_delete(self, menu):
        self.set_delete_this()
        Gtk.main_quit()

    def popup_colour_red(self, menu):
        self.set_colour('red')
        Gtk.main_quit()

    def popup_colour_blue(self, menu):
        self.set_colour('blue')
        Gtk.main_quit()

    def popup_colour_green(self, menu):
        self.set_colour('green')
        Gtk.main_quit()

    def popup_colour_yellow(self, menu):
        self.set_colour('yellow')
        Gtk.main_quit()

    def popup_colour_white(self, menu):
        self.set_colour('white')
        Gtk.main_quit()

    def popup_left(self, menu):
        self.set_continue_left(1)
        Gtk.main_quit()

    def popup_right(self, menu):
        self.set_continue_right(1)
        self.need_recalc = 1
        Gtk.main_quit()

    def popup_both(self, menu):
        self.set_continue_left(1)
        self.set_continue_right(1)
        Gtk.main_quit()

    def popup_parrallel_line(self, menu):
        self.execute = "parrallel"
        Gtk.main_quit()

    def popup_scale(self, menu):
        if self.get_in_scale():
            self.set_in_scale(0)
        else:
            self.set_in_scale(1)
        Gtk.main_quit()

    def change_properties_popup(self):
        popup = Gtk.Menu()

        delete = Gtk.MenuItem(label="Delete")
        delete.connect("activate", self.popup_delete)
        delete.show()
        popup.add(delete)

        scale = Gtk.MenuItem(label="Scale")
        scale.connect("activate", self.popup_scale)
        scale.show()
        popup.add(scale)

        colours = Gtk.MenuItem(label="Colours")
        colours.show()
        popup.append(colours)
        colours_menu = Gtk.Menu()
        colours.set_submenu(colours_menu)
        colours_menu.show()

        for col in ['red', 'blue', 'green', 'yellow', 'white']:
            item = Gtk.MenuItem(label=col)
            item.show()
            item.connect("activate", getattr(self, 'popup_colour_' + col))
            colours_menu.append(item)

        extend = Gtk.MenuItem(label="Extend")
        extend.show()
        popup.append(extend)
        extend_menu = Gtk.Menu()
        extend.set_submenu(extend_menu)
        extend_menu.show()

        left = Gtk.MenuItem(label="left")
        left.show()
        left.connect("activate", self.popup_left)
        extend_menu.add(left)

        right = Gtk.MenuItem(label="right")
        right.show()
        right.connect("activate", self.popup_right)
        extend_menu.append(right)

        both = Gtk.MenuItem(label="both")
        both.show()
        both.connect("activate", self.popup_both)
        extend_menu.append(both)

        parrallel = Gtk.MenuItem(label="Parrallel Line")
        parrallel.show()
        parrallel.connect("activate", self.popup_parrallel_line)
        popup.append(parrallel)

        popup.show()
        return popup

    def get_value_at_index(self, index, cc):
        tl = cc.dsget(self.title)
        return (tl[index], None)

    def get_value_at_x(self, x, dataset, date):
        date_hash = dataset.get('date-hash')
        i = date_hash[str(date)]
        if self.values[i] is None:
            return None
        else:
            return [(self._get_title(), self.values[i])]

    def scale_translate(self, dailyds, newds, oldscale, newscale):
        if newscale == self.get_first_scale():
            self.set_not_hidden()
        else:
            self.set_hidden()


class FixedLines(base_drawable):
    def __init__(self, container):
        self.colour = 'blue'
        self.need_recalc = 0
        base_drawable.__init__(self, 0.0, container)
        self.set_not_in_scale()

    def calc(self, start_bar, numbars, dataset):
        pass

    def set_colour(self, colour):
        self.colour = colour
    def get_colour(self):
        return self.colour


class VerticalLine(FixedLines):
    def __init__(self, xpos, container):
        self.xpos = xpos
        FixedLines.__init__(self, container)

    def highest(self, dataset, start=0, end=-1):
        return None

    def lowest(self, dataset, start=0, end=-1):
        return None

    def draw(self, start_bar, numbars, xscale, ds, yscale, lowest, x1, y1,
             height, width):
        pass

    def change_properties_popup(self):
        pass

    def get_value_at_index(self, index, cc):
        pass

    def get_value_at_x(self, x, dataset, date):
        pass

    def scale_translate(self, dailyds, newds, oldscale, newscale):
        pass


def mkHorizontalLine(**args):
    return HorizontalLine(args['ypos'], args['container'])


class HorizontalLine(FixedLines):
    def __init__(self, ypos, container):
        self.ypos = ypos
        FixedLines.__init__(self, container)
        self.colour = 'red'

    def highest(self, dataset, start=0, end=-1):
        end = set_end(dataset, end)
        if not self.get_in_scale():
            return None
        else:
            return self.ypos

    def lowest(self, dataset, start=0, end=-1):
        return self.highest(dataset, start, end)

    def draw(self, start_bar, numbars, xscale, ds, yscale, lowest, x1, y1,
             height, width):
        colour = drawing.colour(self.colour)
        x2 = (numbars * xscale)
        y = y1 + height - ((self.ypos - lowest) * yscale)
        drawing.drawline(colour, x1, y, x2, y)

    def popup_colour_red(self, _menu):
        self.colour = 'red'
        Gtk.main_quit()

    def popup_colour_blue(self, _menu):
        self.colour = 'blue'
        Gtk.main_quit()

    def popup_colour_green(self, _menu):
        self.colour = 'green'
        Gtk.main_quit()

    def popup_colour_yellow(self, _menu):
        self.colour = 'yellow'
        Gtk.main_quit()

    def popup_colour_white(self, _menu):
        self.colour = 'white'
        Gtk.main_quit()

    def popup_delete(self, _menu):
        self.set_delete_this()
        Gtk.main_quit()

    def change_properties_popup(self):
        popup = Gtk.Menu()

        delete = Gtk.MenuItem(label="Delete")
        delete.show()
        popup.append(delete)
        delete.connect("activate", self.popup_delete)

        colours = Gtk.MenuItem(label="Colours")
        colours.show()
        popup.append(colours)
        colours_menu = Gtk.Menu()
        colours.set_submenu(colours_menu)
        colours_menu.show()

        GtkUtils.build_popup_menu(self, "popup_colour",
                                  GtkUtils.build_sub_popup_menu,
                                  colours_menu,
                                  ['red', 'blue', 'green', 'yellow', 'white'])
        return popup

    def get_value_at_index(self, index, cc):
        return (self.ypos, self.ypos)

    def get_value_at_x(self, x, dataset, date):
        return [(self.title, self.ypos)]

    def scale_translate(self, dailyds, newds, oldscale, newscale):
        pass

    def get_title(self):
        return str(self.ypos)
