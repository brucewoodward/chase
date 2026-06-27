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


class CurrentChart:
    def __init__(self):
        self.charts = {}
        self.current = None

    def get(self, name):
        return self.charts.get(name, None)

    def get_current(self):
        if self.current:
            return self.charts[self.current]
        else:
            return None

    def add(self, name, chart):
        self.charts[name] = chart

    def set_current(self, name):
        if name in self.charts:
            self.current = name
        else:
            raise KeyError("No such chart: %s" % name)

    def delete_current(self):
        c = self.get_current()
        if c is not None:
            del self.charts[self.current]
            charts = sorted(self.charts.keys())
            if len(charts) != 0:
                self.set_current(charts[0])
                return charts[0]
            else:
                self.current = None

    def get_all(self):
        return list(self.charts.keys())

    def get_current_name(self):
        return self.current
