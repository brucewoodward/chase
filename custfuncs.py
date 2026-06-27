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

import os
import sys
import glob

function_list = {}
Window = None
List = None  # Gtk.ListBox


def _make_path():
    if 'HOME' in os.environ:
        return os.environ['HOME'] + '/.chase_functions'
    return None


def _show_error(title, message):
    dialog = Gtk.MessageDialog(
        parent=Window,
        flags=Gtk.DialogFlags.MODAL,
        type=Gtk.MessageType.ERROR,
        buttons=Gtk.ButtonsType.OK,
        message_format=message
    )
    dialog.set_title(title)
    dialog.run()
    dialog.destroy()


def _input_box(title, message):
    dialog = Gtk.Dialog(title=title, parent=Window, flags=Gtk.DialogFlags.MODAL)
    dialog.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL,
                       Gtk.STOCK_OK, Gtk.ResponseType.OK)
    label = Gtk.Label(label=message)
    label.show()
    entry = Gtk.Entry()
    entry.show()
    dialog.vbox.pack_start(label, False, False, 5)
    dialog.vbox.pack_start(entry, False, False, 5)
    response = dialog.run()
    text = entry.get_text() if response == Gtk.ResponseType.OK else None
    dialog.destroy()
    return text


def run_editor_on(file):
    pass


def load_functions():
    global List
    if 'HOME' in os.environ:
        path = _make_path()
        if path and os.access(path, os.F_OK):
            old_dir = os.getcwd()
            os.chdir(path)
            for f in glob.glob('*'):
                with open(f) as fh:
                    lines = fh.readlines()
                function_list[f] = lines
            os.chdir(old_dir)
            return 1
        else:
            _show_error('Loading Error', 'Could not read the functions directory')
            return 0
    else:
        _show_error('Loading Error',
                    "Environment is not configured. Can't find HOME environment variable.")
    return 0


def _get_selected_name():
    global List
    if List is None:
        return None
    row = List.get_selected_row()
    if row is None:
        return None
    label = row.get_child()
    return label.get_text() if label else None


def new_button(_b):
    name = _input_box(title="Enter Function Name",
                      message="Name of the new function is? ")
    if name is None:
        return
    if name in function_list:
        _show_error("Duplicate Function Name", "Function name already exists")
    else:
        run_editor_on(_make_path() + '/' + name)


def run_button(_b):
    name = _get_selected_name()
    return 0


def delete_button(_b):
    _get_selected_name()


def edit_button(_b):
    pass


def close_button(_b):
    global Window
    if Window:
        Window.destroy()
        Window = None


def custom_function_dialogue():
    global Window, List

    win = Gtk.Window(type=Gtk.WindowType.TOPLEVEL)
    win.set_title('Custom Functions')
    win.set_default_size(300, 300)
    win.set_modal(True)
    Window = win

    # Main horizontal layout: left=content, right=buttons
    hbox_main = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
    hbox_main.show()
    win.add(hbox_main)

    vbox_left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
    vbox_left.show()
    hbox_main.pack_start(vbox_left, True, True, 0)

    # Function list frame
    frame3 = Gtk.Frame(label="Custom Functions")
    frame3.show()
    frame3.set_border_width(5)
    vbox_left.pack_start(frame3, True, True, 0)

    scrolledwindow3 = Gtk.ScrolledWindow()
    scrolledwindow3.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
    frame3.add(scrolledwindow3)
    scrolledwindow3.show()

    listbox = Gtk.ListBox()
    listbox.set_selection_mode(Gtk.SelectionMode.SINGLE)
    listbox.show()
    scrolledwindow3.add(listbox)
    List = listbox

    if load_functions():
        for x in function_list.keys():
            row = Gtk.ListBoxRow()
            label = Gtk.Label(label=x)
            label.show()
            row.add(label)
            row.show()
            listbox.add(row)
    else:
        win.destroy()
        Window = None
        return 0

    # Function details frame
    frame4 = Gtk.Frame(label="Function Details")
    frame4.show()
    frame4.set_border_width(5)
    vbox_left.pack_start(frame4, True, True, 0)

    scrolledwindow4 = Gtk.ScrolledWindow()
    scrolledwindow4.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
    scrolledwindow4.show()
    frame4.add(scrolledwindow4)

    textview = Gtk.TextView()
    textview.set_wrap_mode(Gtk.WrapMode.WORD)
    textview.show()
    scrolledwindow4.add(textview)

    # Close button row
    hbox3 = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
    hbox3.show()
    vbox_left.pack_start(hbox3, False, False, 0)

    button8 = Gtk.Button(label='Close')
    button8.show()
    button8.set_border_width(5)
    hbox3.add(button8)
    button8.connect('clicked', close_button)

    # Right-side action buttons
    vbox3 = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
    vbox3.show()
    hbox_main.pack_start(vbox3, False, False, 0)

    for label, handler in [('New', new_button), ('Run', run_button),
                            ('Delete', delete_button), ('Edit', edit_button)]:
        btn = Gtk.Button(label=label)
        vbox3.add(btn)
        btn.show()
        btn.set_border_width(5)
        btn.connect('clicked', handler)

    win.show()
