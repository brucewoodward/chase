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

parent_window = None


def show_message_box(title, message):
    dialog = Gtk.MessageDialog(
        parent=parent_window,
        flags=Gtk.DialogFlags.MODAL,
        type=Gtk.MessageType.INFO,
        buttons=Gtk.ButtonsType.OK,
        message_format=message
    )
    dialog.set_title(title)
    dialog.run()
    dialog.destroy()


def set_our_parent_window(our_window):
    global parent_window
    if parent_window is not None:
        our_window.set_transient_for(parent_window)


class _selection_dialogue(Gtk.Dialog):
    def __init__(self, title, items):
        Gtk.Dialog.__init__(self)
        self.connect("destroy", self.quit)
        self.connect("delete-event", self.quit)
        self.set_modal(True)
        self.items = list(items)
        self.selection = ''
        set_our_parent_window(self)

        scrolled_win = Gtk.ScrolledWindow()
        scrolled_win.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        self.vbox.pack_start(scrolled_win, True, True, 0)
        scrolled_win.show()

        store = Gtk.ListStore(str)
        for x in self.items:
            store.append([x])

        sellist = Gtk.TreeView(model=store)
        renderer = Gtk.CellRendererText()
        column = Gtk.TreeViewColumn("Item", renderer, text=0)
        sellist.append_column(column)
        sellist.set_headers_visible(False)
        sel = sellist.get_selection()
        sel.set_mode(Gtk.SelectionMode.BROWSE)
        sel.connect("changed", self.on_selection_changed)
        scrolled_win.add(sellist)
        sellist.show()

        button_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.vbox.pack_start(button_box, False, False, 0)
        button_box.show()

        select_button = Gtk.Button(label="Select")
        select_button.connect("clicked", self.select_button)
        button_box.pack_start(select_button, True, True, 0)
        select_button.show()

        cancel_button = Gtk.Button(label="Cancel")
        cancel_button.connect("clicked", self.cancel_button)
        button_box.pack_start(cancel_button, True, True, 0)
        cancel_button.show()

    def quit(self, *args):
        self.hide()
        self.destroy()
        Gtk.main_quit()
        return False

    def on_selection_changed(self, sel):
        model, treeiter = sel.get_selected()
        if treeiter is not None:
            self.selection = model[treeiter][0]

    def select_button(self, _button):
        self.quit()

    def cancel_button(self, _button):
        self.selection = ''
        self.quit()

    def get_selected_value(self):
        return self.selection


def selection_dialogue(win, title, items):
    s = _selection_dialogue(title, items)
    s.show()
    Gtk.main()
    return s.selection


VALID_COMBO_ITEMS = ['Daily', 'Weekly', 'Monthly']


class _chart_format(Gtk.Dialog):
    def __init__(self):
        self.selection = {'scale': None, 'extrabars': None}
        Gtk.Dialog.__init__(self)
        set_our_parent_window(self)
        self.set_default_size(235, 150)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_resizable(False)
        self.set_title('Chart Properties')
        self.connect("destroy", self.quit)
        self.connect("delete-event", self.quit)
        self.set_modal(True)

        hbox1 = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        hbox1.show()
        self.vbox.pack_start(hbox1, False, False, 5)

        label1 = Gtk.Label(label="Scale")
        label1.show()
        hbox1.pack_start(label1, True, True, 0)

        self.combo1 = Gtk.ComboBoxText()
        for item in VALID_COMBO_ITEMS:
            self.combo1.append_text(item)
        self.combo1.set_active(1)  # Weekly default
        self.combo1.show()
        hbox1.pack_start(self.combo1, True, True, 0)

        hbox2 = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        hbox2.show()
        self.vbox.pack_start(hbox2, False, False, 3)

        label2 = Gtk.Label(label="Extra Bars")
        label2.show()
        hbox2.pack_start(label2, True, True, 0)

        spinbutton1_adj = Gtk.Adjustment(value=0, lower=0, upper=100,
                                         step_increment=1, page_increment=10,
                                         page_size=0)
        self.spinbutton1 = Gtk.SpinButton(adjustment=spinbutton1_adj)
        self.spinbutton1.show()
        hbox2.pack_start(self.spinbutton1, True, True, 0)

        hbox3 = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        hbox3.show()
        self.action_area.pack_start(hbox3, False, False, 10)

        ok_button = Gtk.Button(label="OK")
        ok_button.show()
        hbox3.pack_start(ok_button, True, True, 5)
        ok_button.connect("clicked", self.ok_button)

        cancel_button = Gtk.Button(label="Cancel")
        cancel_button.show()
        hbox3.pack_start(cancel_button, True, True, 5)
        cancel_button.connect("clicked", self.cancel_button)

    def quit(self, *args):
        self.hide()
        Gtk.main_quit()
        return False

    def cancel_button(self, _button):
        self.quit()

    def ok_button(self, _button):
        entry = self.combo1.get_active_text()
        bars = int(self.spinbutton1.get_value())
        if bars < 0:
            bars = 0
        if entry not in VALID_COMBO_ITEMS:
            show_message_box(title='Bad Value', message='Scale is invalid')
            self.selection['extrabars'] = None
            self.selection['scale'] = None
        else:
            self.selection['extrabars'] = bars
            self.selection['scale'] = entry
        self.quit()


def format_chart_dialogue(win):
    s = _chart_format()
    s.show()
    Gtk.main()
    return (s.selection['scale'], s.selection['extrabars'])


class _assisted_trendline_chose_point(Gtk.Dialog):
    def __init__(self, drawables_names):
        Gtk.Dialog.__init__(self)
        self.set_title("Select Point")
        self.set_modal(True)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_resizable(False)
        self.connect("destroy", self.quit)
        self.connect("delete-event", self.quit)
        set_our_parent_window(self)

        self.checkboxes = {}
        self.cancelled = 0
        self.selection = drawables_names[0] if drawables_names else ''

        previous_button = None
        for d in drawables_names:
            if previous_button is None:
                btn = Gtk.RadioButton.new_with_label(None, d)
            else:
                btn = Gtk.RadioButton.new_with_label_from_widget(previous_button, d)
            self.checkboxes[d] = btn
            previous_button = btn
            btn.show()
            btn.set_border_width(1)
            self.vbox.pack_start(btn, False, False, 0)
        if drawables_names:
            self.checkboxes[drawables_names[0]].set_active(True)

        butHBox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        butHBox.show()
        self.action_area.pack_start(butHBox, False, False, 10)

        ok_button = Gtk.Button(label="OK")
        ok_button.show()
        butHBox.pack_start(ok_button, True, True, 0)
        ok_button.connect('clicked', self.ok_button)

        cancel_button = Gtk.Button(label="Cancel")
        cancel_button.show()
        butHBox.pack_start(cancel_button, True, True, 0)
        cancel_button.connect('clicked', self.cancel_button)

    def quit(self, *args):
        self.hide()
        Gtk.main_quit()
        return False

    def ok_button(self, _button):
        for i in self.checkboxes.keys():
            if self.checkboxes[i].get_active():
                self.selection = i
        self.quit()

    def cancel_button(self, _button):
        self.cancelled = 1
        self.quit()


def chose_point(drawables):
    c = _assisted_trendline_chose_point(drawables)
    c.show()
    Gtk.main()
    if c.cancelled == 1:
        return "cancelled"
    else:
        return c.selection
