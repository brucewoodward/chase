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

from datafuncs import *
import os
import os.path
import sys
import re
import tempfile
import Chart
import Subchart
import drawable
import dialogues
import drawing
from CurrentChart import *
from DataSet import *
import custfuncs

import getopt
import ChartTools

chase_glade_class = ''

Gtk_values = {}
chase_options = {}
current_chart = CurrentChart()
current_user_input = ChartTools.NullBaseUI()

RC_FILE_PAT = r'rc_file(\s+)?=(\s+)?(.*)'
BASE_PAT    = r'chase_base(\s+)?=(\s+)?(.*)'
STOCK_DIR_PAT = r'stockdir(\s+)?=(\s+)?(.*)'
AUTOLOAD_PAT = r'autoload(\s+)?=(\s+)?(.*)'
REALTIME_PAT = r'realtime(\s+)?=(\s+)?([^,]+,.*)'
RC_FILE     = 'RC_FILE'
CHASE_BASE  = 'CHASE_BASE'
RC_FILE_NAME = '.chase_rc'
STOCK_DIR   = 'STOCK_DIR'
AUTOLOAD_LIST = 'AUTOLOAD_LIST'
REALTIME = 'REALTIME'

real_time_entries = {}


def set_current_user_input(i):
    global current_user_input
    if i is not None:
        current_user_input = i


def draw_current_chart(win, event, set_pixmap, del_pixmap):
    chart = current_chart.get_current()
    if chart:
        chart.draw(win, event, set_pixmap, del_pixmap)


def schedule_redraw():
    Gtk_values['redraw'] = 1
    Gtk_values['da'].queue_draw()


def delete_cb(win, event):
    sys.exit(1)


def configure_cb(win, event):
    cc = current_chart.get_current()
    if cc is not None:
        cc.can_draw(1)
        draw_current_chart(win, event, set_pixmap, del_pixmap)
    return False


def draw_cb(win, cr):
    """GTK3 draw signal replaces expose_event."""
    cc = current_chart.get_current()
    if cc is not None:
        if cc.can_draw():
            if Gtk_values.get('redraw') == 1:
                Gtk_values['redraw'] = 0
                draw_current_chart(win, None, set_pixmap, del_pixmap)
            pm = Gtk_values.get('primary_pixmap')
            if pm is not None:
                cr.set_source_surface(pm, 0, 0)
                cr.paint()


def motion_notify_cb(win, event):
    global current_user_input
    set_current_user_input(current_user_input.motion_notify(
        current_chart.get_current(), win, event, Gtk_values))


def button_press_cb(win, event):
    global current_user_input
    set_current_user_input(current_user_input.button_press(
        current_chart.get_current(), win, event, Gtk_values))


def button_release_cb(win, event):
    global current_user_input
    set_current_user_input(current_user_input.button_release(
        current_chart.get_current(), win, event, Gtk_values))


def set_pixmap(p, s):
    Gtk_values['primary_pixmap'] = p
    Gtk_values['secondary_pixmap'] = s


def del_pixmap():
    Gtk_values.pop('primary_pixmap', None)
    Gtk_values.pop('secondary_pixmap', None)


def get_secondary_pixmap():
    return Gtk_values.get('secondary_pixmap')


def draw_blank_screen():
    pass


def set_event_mask_for_trendline_drawing():
    da = Gtk_values['da']
    da.add_events(Gdk.EventMask.POINTER_MOTION_MASK)
    da.add_events(Gdk.EventMask.KEY_PRESS_MASK)
    da.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
    da.add_events(Gdk.EventMask.BUTTON_RELEASE_MASK)


def restore_event_mask_after_trendline_drawing():
    pass


def set_scroller_values(length, nbars):
    scroller = Gtk_values['scroller']
    scroller.configure(length - nbars, 0, length + 1, 1, nbars, nbars)
    Gtk_values['hscroll_bar'].show()


def create_standard_chart(name, dataset):
    chart = Chart.Chart(name=name, dataset=dataset)
    chart.set_start_bar(-100)
    chart.set_numbars(100)
    sc = Subchart.Subchart(name, chart)
    sc.set_vertical_grid_lines_on()
    sc.set_horizontal_grid_lines_on()
    barchart = sc.create_drawable("BarChart", title='OHLC',
                                  fs=chart.get_current_scale())
    chart.add_subchart('OHLC', sc)
    if 'volume' in dataset.get_headers():
        scv = Subchart.Subchart('volume', chart)
        scv.set_vertical_grid_lines_on()
        scv.set_horizontal_grid_lines_on()
        volumehisto = scv.create_drawable("SingleSeries", title='volume',
                                          fs=chart.get_current_scale())
        chart.add_subchart('volume', scv)
    set_scroller_values(chart.get_total_bars(), chart.get_numbars())
    return chart


def create_default_chart(name, dataset):
    Gtk_values['win'].set_title(name)
    return create_standard_chart(name, dataset)


def setup_loaded_chart(d, file_name):
    ds = DataSet()
    for x in d.keys():
        ds.register(x, d[x])
    name = os.path.basename(file_name)
    chart = create_default_chart(name, ds)
    chart.set_file_name(file_name)
    current_chart.add(name, chart)
    current_chart.set_current(name)
    chart.can_draw(1)
    schedule_redraw()


def _show_error(title, message):
    dialog = Gtk.MessageDialog(
        parent=Gtk_values.get('win'),
        flags=Gtk.DialogFlags.MODAL,
        type=Gtk.MessageType.ERROR,
        buttons=Gtk.ButtonsType.OK,
        message_format=message
    )
    dialog.set_title(title)
    dialog.run()
    dialog.destroy()


def load_file(file_name):
    try:
        d = load_data_file(file_name)
    except Exception as msg:
        _show_error("Error Loading File", "Problems Loading File: " + file_name)
        return None
    return d


def load_chart(file_name):
    d = load_file(file_name)
    if d is not None:
        ds = DataSet()
        for x in d.keys():
            ds.register(x, d[x])
        name = os.path.basename(file_name)
        chart = create_standard_chart(name, ds)
        chart.set_file_name(file_name)
        chart.can_draw(1)
        current_chart.add(name, chart)


def file_open(menu):
    dialog = Gtk.FileChooserDialog(
        title="Select Data File to Display",
        parent=Gtk_values.get('win'),
        action=Gtk.FileChooserAction.OPEN,
    )
    dialog.add_buttons(
        Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL,
        Gtk.STOCK_OPEN, Gtk.ResponseType.OK,
    )
    try:
        filename = chase_options[STOCK_DIR]
        dialog.set_current_folder(filename)
    except Exception:
        pass
    response = dialog.run()
    if response == Gtk.ResponseType.OK:
        file_name = dialog.get_filename()
        dialog.destroy()
        d = load_file(file_name)
        if d is not None:
            setup_loaded_chart(d, file_name)
    else:
        dialog.destroy()


def file_close(_menu):
    cc = current_chart.get_current()
    if cc is not None:
        name = current_chart.delete_current()
        if name is not None:
            Gtk_values['win'].set_title(name)
            schedule_redraw()
        else:
            Gtk_values['win'].set_title('Nothing loaded')
            draw_blank_screen()


def file_save():
    pass


def update_data_file(data):
    prefix = ''
    try:
        prefix = chase_options[STOCK_DIR]
    except Exception:
        prefix = '/'
    filename = prefix + '/' + data['stock']
    if os.access(filename, os.R_OK | os.W_OK):
        with open(filename, "r+") as inf:
            lines = inf.readlines()
        lastdate = float(lines[-1].split(',')[0])
        if lastdate < float(data['date']):
            with open(filename, "a+") as inf:
                inf.write("%.0f,%.3f,%.3f,%.3f,%.3f,%d\n" %
                         (float(data['date']), float(data['open']),
                          float(data['high']), float(data['low']),
                          float(data['current']), int(data['volume'])))
        else:
            offset = 0
            for i in lines[:-1]:
                offset += len(i)
            with open(filename, "r+") as out:
                out.seek(offset)
                out.write("%.0f,%.3f,%.3f,%.3f,%.3f,%d\n" %
                         (float(data['date']), float(data['open']),
                          float(data['high']), float(data['low']),
                          float(data['current']), int(data['volume'])))
                out.truncate(out.tell())
        return 1
    else:
        sys.stderr.write("file doesn't exist: %s" % (filename,))
        return 0


def update_chase_with_realtime_data(name):
    with open(name) as inf:
        files2reload = []
        for line in inf:
            data = line.split(',')
            if len(data) != 7:
                sys.stderr.write("Bad line of data: %s" % (line,))
            else:
                rt = update_data_file({'stock': data[0], 'date': data[1],
                                       'open': data[2], 'high': data[3],
                                       'low': data[4], 'current': data[5],
                                       'volume': data[6]})
                if rt == 1:
                    files2reload.append(data[0])
    prefix = ''
    try:
        prefix = chase_options[STOCK_DIR]
    except Exception:
        prefix = '/'
    for s in files2reload:
        if current_chart.get(s) is None:
            load_chart(prefix + '/' + s)
        else:
            file_reload_c(s)
    schedule_redraw()


def file_realtime_update(_menu, entry_name):
    if entry_name in real_time_entries:
        script = real_time_entries[entry_name]
        if os.access(script, os.R_OK | os.X_OK):
            name = tempfile.mktemp(prefix='chase', dir='/tmp')
            with open(name, 'w+') as f:
                pass
            rt = os.system(script + " -t " + name)
            if rt != 0:
                _show_error("Error loading data from %s" % (entry_name,),
                            "External source failed")
                return None
            update_chase_with_realtime_data(name)
        else:
            sys.stderr.write("Can't find the script: %s" % (script,))
    else:
        sys.stderr.write("realtime update called with invalid name: %s\n" % (entry_name,))


def auto_file_load(filename):
    if filename is not None:
        try:
            d = load_data_file(filename)
        except Exception:
            _show_error("Error Loading File", "Problems Loading File: " + filename)
            return None
        setup_loaded_chart(d, filename)


def file_reload_c(stock):
    cc = current_chart.get(stock)
    if cc is not None:
        d = load_file(cc.get_file_name())
        if d is None:
            return None
        else:
            headers = cc.dsget_headers()
            for x in d.keys():
                if x in headers:
                    cc.dsreplace(x, d[x])
                else:
                    cc.dsregister(x, d[x])
            cc.set_drawables_recalc()


def file_reload(_menu, stock=None):
    if stock is None:
        stock = current_chart.get_current_name()
    if stock is not None:
        file_reload_c(stock)
        schedule_redraw()


def file_exit(arg):
    sys.exit(0)


def tools_cross_hairs(menu):
    set_current_user_input(ChartTools.CrossHairs())


def tools_hline(menu):
    set_current_user_input(ChartTools.HorizontalLine())


def tools_vline(menu):
    set_current_user_input(ChartTools.VerticalLine())


def tools_tline(win):
    set_event_mask_for_trendline_drawing()
    set_current_user_input(ChartTools.TrendLine())


def tools_custfuncs(menu):
    custfuncs.custom_function_dialogue()


def tools_assisted_trendline(menu):
    set_current_user_input(ChartTools.AssistedTrendline())


def tools_andrews_pitch_fork(menu):
    set_current_user_input(ChartTools.AndrewsPitchFork())


def adjust_interval(widget):
    cc = current_chart.get_current()
    if cc:
        v = int(widget.get_value())
        if v > 0:
            v -= 1
        cc.set_start_bar(v)
        schedule_redraw()


def format_drawables():
    pass


def format_indicators():
    pass


def format_dataset():
    pass


def format_chart(_menu):
    scale, extrabars = dialogues.format_chart_dialogue(None)
    if scale == 'Weekly':
        scale_chart_weekly(_menu)
    elif scale == 'Daily':
        scale_chart_daily(_menu)
    elif scale == 'Monthly':
        scale_chart_monthly(_menu)
    else:
        print("Bad scale value in format_chart", scale)


def new_drawable():
    pass

def new_indicator(win):
    indicators = drawable.list_available_indicators()
    selected = dialogues.selection_dialogue(win, 'Select Indicator', indicators)
    if selected is None:
        return
    d = drawable.new_drawable_from_name(selected)
    cc = current_chart.get_current()
    dataseries_list = cc.dsget_headers()
    subchart_list = cc.list_subcharts()
    d.change_properties(dataseries_list, subchart_list)

def new_chart():
    pass

def new_subchart():
    pass


def scale_chart_daily(menu):
    cc = current_chart.get_current()
    if cc is not None:
        cc.set_chart_scale_daily()
        set_scroller_values(cc.get_total_bars(), cc.get_numbars())
        schedule_redraw()


def scale_chart_weekly(menu):
    cc = current_chart.get_current()
    if cc is not None:
        cc.set_chart_scale_weekly()
        set_scroller_values(cc.get_total_bars(), cc.get_numbars())
        schedule_redraw()


def scale_chart_monthly(menu):
    cc = current_chart.get_current()
    if cc is not None:
        cc.set_chart_scale_monthly()
        set_scroller_values(cc.get_total_bars(), cc.get_numbars())
        schedule_redraw()


def create_menu_bar(win):
    menubar = Gtk.MenuBar()
    accel_group = Gtk.AccelGroup()
    win.add_accel_group(accel_group)

    top_menus = {}       # top_name -> Gtk.Menu
    sub_menus = {}       # "Top/Sub" -> Gtk.Menu
    top_items_order = []

    for entry in menu_bar_array:
        if len(entry) == 3:
            path, accel, callback = entry
            extra_arg = None
        else:
            path, accel, callback, extra_arg = entry

        parts = path.split('/')
        top_name = parts[0]

        if top_name not in top_menus:
            top_menus[top_name] = Gtk.Menu()
            top_items_order.append(top_name)

        if len(parts) == 2:
            item = Gtk.MenuItem(label=parts[1])
            if extra_arg is not None:
                item.connect('activate', callback, extra_arg)
            else:
                item.connect('activate', callback)
            top_menus[top_name].append(item)
        elif len(parts) >= 3:
            sub_key = top_name + '/' + parts[1]
            if sub_key not in sub_menus:
                sub_item = Gtk.MenuItem(label=parts[1])
                sub_menu = Gtk.Menu()
                sub_item.set_submenu(sub_menu)
                top_menus[top_name].append(sub_item)
                sub_menus[sub_key] = sub_menu
            item = Gtk.MenuItem(label=parts[2])
            if extra_arg is not None:
                item.connect('activate', callback, extra_arg)
            else:
                item.connect('activate', callback)
            sub_menus[sub_key].append(item)

    for top_name in top_items_order:
        top_item = Gtk.MenuItem(label=top_name)
        top_item.set_submenu(top_menus[top_name])
        menubar.append(top_item)

    menubar.show_all()
    return menubar


def do_autoload():
    if AUTOLOAD_LIST not in chase_options:
        return None
    stock_list = []
    stock_list = parse_autoload_options(chase_options[AUTOLOAD_LIST])
    directory = ""
    try:
        directory = chase_options[STOCK_DIR]
    except Exception:
        directory = ""
    for s in stock_list:
        filename = directory + s
        auto_file_load(filename)
    make_chart_current(stock_list[0])


def parse_autoload_options(s):
    return s.split(',')


def set_option(name, value):
    name.lower()
    chase_options[name] = value


def get_option(name):
    name.lower()
    if name in chase_options:
        return chase_options[name]
    else:
        return None


def load_rc_file():
    if RC_FILE in os.environ:
        loc = os.environ[RC_FILE]
    else:
        loc = get_option(RC_FILE)
        if loc is None:
            if 'HOME' in os.environ:
                loc = os.environ['HOME']
                loc += '/' + RC_FILE_NAME
    try:
        rcfile = open(loc)
    except Exception as e:
        sys.stderr.write("Couldn't read .chase_rc file: %s\n" % (e,))
        return None

    rcfile_patt = re.compile(RC_FILE_PAT)
    base_patt = re.compile(BASE_PAT)
    stockdir_patt = re.compile(STOCK_DIR_PAT)
    autoload_patt = re.compile(AUTOLOAD_PAT)
    realtime_patt = re.compile(REALTIME_PAT)
    line_num = 0
    for line in rcfile.readlines():
        line_num += 1
        m = rcfile_patt.match(line)
        if m is not None:
            if m.group(3) is None:
                sys.stderr.write("Bad formed line at %d\n" % (line_num,))
            else:
                set_option(RC_FILE, m.group(3))
            continue
        m = base_patt.match(line)
        if m is not None:
            if m.group(3) is None:
                sys.stderr.write("Bad formed line at %d\n" % (line_num,))
            else:
                set_option(CHASE_BASE, m.group(3))
        m = stockdir_patt.match(line)
        if m is not None:
            if m.group(3) is None:
                sys.stderr.write("Bad formed line at %d\n" % (line_num,))
            else:
                set_option(STOCK_DIR, m.group(3))
        m = autoload_patt.match(line)
        if m is not None:
            if m.group(3) is None:
                sys.stderr.write("Bad formed line at %d\n" % (line_num,))
            else:
                set_option(AUTOLOAD_LIST, m.group(3))
        m = realtime_patt.match(line)
        if m is not None:
            if m.group(3) is None:
                sys.stderr.write("Bad formed line at %d\n" % (line_num,))
            else:
                add_realtime_entry(m.group(3))
        if line == "\n":
            continue
    rcfile.close()


def parse_command_line():
    if len(sys.argv) == 1:
        return 1
    try:
        args = getopt.getopt(sys.argv[1:], 'b:')
    except Exception:
        pass


def left_end_button_click(button):
    cc = current_chart.get_current()
    if cc:
        if cc.get_start_bar() != 0:
            adjust = Gtk_values['scroller']
            adjust.set_value(0)
            schedule_redraw()


def left_one_bar_button_click(button):
    cc = current_chart.get_current()
    if cc:
        cstart_bar = cc.get_start_bar() - 1
        if cstart_bar > 0:
            adjust = Gtk_values['scroller']
            adjust.set_value(cstart_bar)
            schedule_redraw()


def right_one_bar_button_click(button):
    cc = current_chart.get_current()
    if cc:
        startbar = cc.get_start_bar()
        if startbar + cc.get_numbars() < cc.get_total_bars():
            newstartbar = startbar + 1
            cc.set_start_bar(newstartbar)
            adjust = Gtk_values['scroller']
            adjust.set_value(newstartbar)
            schedule_redraw()


def right_end_button_click(button):
    cc = current_chart.get_current()
    if cc:
        nb = cc.get_numbars()
        tb = cc.get_total_bars()
        adjust = Gtk_values['scroller']
        adjust.set_value(tb - nb + 1)
        schedule_redraw()


def set_anchor_button_click(button):
    schedule_redraw()


def anchor_plus_one_button_click(button):
    schedule_redraw()


def less_bars_button_click(button):
    cc = current_chart.get_current()
    if cc:
        nb_pre = cc.get_numbars()
        sb_pre = cc.get_start_bar()
        if nb_pre > 50:
            nb = nb_pre - 50
            sb = sb_pre + 50
            cc.set_numbars(nb)
            cc.set_start_bar(sb)
            set_scroller_values(cc.get_total_bars(), nb)
            adjust = Gtk_values['scroller']
            adjust.set_value(sb)
            schedule_redraw()


def more_bars_button_click(button):
    cc = current_chart.get_current()
    if cc:
        adjust = Gtk_values['scroller']
        sb_pre = cc.get_start_bar()
        nb_pre = cc.get_numbars()
        tb = cc.get_total_bars()
        nb = nb_pre + 50
        if nb > tb:
            nb = tb
            sb = 0
        else:
            if sb_pre < 50:
                sb = sb_pre
            else:
                sb = sb_pre - 50
        cc.set_start_bar(sb)
        cc.set_numbars(nb)
        set_scroller_values(cc.get_total_bars(), nb)
        adjust = Gtk_values['scroller']
        adjust.set_value(sb)
        schedule_redraw()


def make_chart_current(chart_name):
    if chart_name != current_chart.get_current_name():
        current_chart.set_current(chart_name)
        cc = current_chart.get_current()
        nb = cc.get_numbars()
        tb = cc.get_total_bars()
        sb = cc.get_start_bar()
        set_scroller_values(tb, nb)
        adjust = Gtk_values['scroller']
        adjust.set_value(sb)
        Gtk_values['win'].set_title(chart_name)
        schedule_redraw()


def charts_selection(_menu, chart_name):
    make_chart_current(chart_name)


def charts_button_click(button):
    popup = Gtk.Menu()
    c = current_chart.get_all()
    c.sort()
    for i in c:
        p = Gtk.MenuItem(label=i)
        p.show()
        p.connect("activate", charts_selection, i)
        popup.append(p)
    popup.show_all()
    popup.popup(None, None, None, None, 0, Gtk.get_current_event_time())


def setup():
    parse_command_line()
    load_rc_file()
    win = Gtk.Window(type=Gtk.WindowType.TOPLEVEL)
    Gtk_values['win'] = win
    win.connect("delete-event", delete_cb)
    win.set_title("Chase")
    win.set_default_size(500, 600)
    win.add_events(Gdk.EventMask.ALL_EVENTS_MASK)

    dialogues.parent_window = win

    vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
    win.add(vbox)
    vbox.show()

    menu_bar = create_menu_bar(win)
    vbox.pack_start(menu_bar, False, False, 0)
    menu_bar.show()

    tool_bar_hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
    tool_bar_hbox.show()
    vbox.pack_start(tool_bar_hbox, False, False, 0)

    left_end = Gtk.Button(label='Far Left')
    left_end.show()
    left_end.connect('clicked', left_end_button_click)
    tool_bar_hbox.pack_start(left_end, False, False, 0)

    right_end_button = Gtk.Button(label='Far Right')
    right_end_button.show()
    right_end_button.connect('clicked', right_end_button_click)
    tool_bar_hbox.pack_start(right_end_button, False, False, 0)

    more_bars = Gtk.Button(label='More Bars')
    more_bars.connect('clicked', more_bars_button_click)
    more_bars.show()
    tool_bar_hbox.pack_start(more_bars, False, False, 0)

    less_bars = Gtk.Button(label='Less Bars')
    less_bars.connect('clicked', less_bars_button_click)
    less_bars.show()
    tool_bar_hbox.pack_start(less_bars, False, False, 0)

    charts = Gtk.Button(label="Charts")
    charts.connect('clicked', charts_button_click)
    charts.show()
    tool_bar_hbox.pack_start(charts, False, False, 0)

    drawing_area = Gtk.DrawingArea()
    vbox.pack_start(drawing_area, True, True, 0)
    Gtk_values['da'] = drawing_area
    drawing_area.connect("draw", draw_cb)
    drawing_area.connect("configure-event", configure_cb)
    drawing_area.connect("motion-notify-event", motion_notify_cb)
    drawing_area.connect("button-press-event", button_press_cb)
    drawing_area.connect("button-release-event", button_release_cb)
    drawing_area.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
    drawing_area.add_events(Gdk.EventMask.BUTTON_RELEASE_MASK)
    drawing_area.add_events(Gdk.EventMask.POINTER_MOTION_MASK)
    drawing_area.show()

    scroller_adjust = Gtk.Adjustment(value=0, lower=0, upper=0,
                                     step_increment=0, page_increment=0,
                                     page_size=0)
    hscroll_bar = Gtk.Scrollbar(orientation=Gtk.Orientation.HORIZONTAL,
                                 adjustment=scroller_adjust)
    scroller_adjust.connect("value-changed", adjust_interval)
    vbox.pack_start(hscroll_bar, False, False, 0)
    Gtk_values['scroller'] = scroller_adjust
    Gtk_values['hscroll_bar'] = hscroll_bar
    Gtk_values['redraw'] = 0

    win.show()
    do_autoload()


def debug_redraw_screen_black(menu):
    schedule_redraw()
    Gtk_values['da'].queue_draw()


def debug_dump_drawables(menu):
    print()
    cc = current_chart.get_current()
    for i in cc.subchart.keys():
        for x in cc.subchart[i].drawables.keys():
            print(x)


def debug_dump_charts(menu):
    for i in current_chart.get_all():
        print(i)


menu_bar_array = [
        ('File/Open', '<control>O', file_open),
        ('File/Close', '<control>C', file_close),
        ('File/Reload', '<control>R', file_reload),
        ('File/Exit', '<control>X', file_exit),
        ('Tools/Cross Hairs', None, tools_cross_hairs),
        ('Tools/Horizontal Line', None, tools_hline),
        ('Tools/Vertical Line', None, tools_vline),
        ('Tools/Trend Line', None, tools_tline),
        ('Tools/Custom Function', None, tools_custfuncs),
        ('Tools/Assisted Trendline', None, tools_assisted_trendline),
        ("Tools/Andrew's PitchFork", None, tools_andrews_pitch_fork),
        ('Format/Chart', None, format_chart),
        ('Debug/Re-draw screen black', None, debug_redraw_screen_black),
        ('Debug/Dump drawables', None, debug_dump_drawables),
        ('Debug/Dump charts', None, debug_dump_charts)
        ]


def add_realtime_entry(l):
    global menu_bar_array
    entry_name, entry_script = l.split(',')
    if os.access(entry_script, os.R_OK | os.X_OK):
        real_time_entries[entry_name] = entry_script
        menu_bar_array.append(('File/Real Time/' + entry_name, None,
                               file_realtime_update, entry_name))
    else:
        sys.stderr.write("Bad values given as realtime entry: %s" % (entry_name,))


if __name__ == '__main__':
    setup()
    try:
        Gtk.main()
    except Exception:
        sys.stderr.write("Uncaught exception\n")
        sys.exit(1)
