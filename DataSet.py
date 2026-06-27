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


class DataSet:
    def __init__(self, Header=None, Series=None):
        self.vals = {}
        if Header:
            self.register(Header, Series)

    def register(self, Header, Series):
        self.vals[Header] = Series
        if Header == 'date':
            self.__hash_date(Series)
        return self

    def __hash_date(self, Series):
        hash_ = self.vals['date-hash'] = {}
        for i in range(0, len(Series)):
            hash_[str(Series[i])] = i

    def get(self, Header):
        if Header in self.vals:
            return self.vals[Header]
        else:
            raise KeyError("Header doesn't exist: %s" % Header)

    def delete(self, Header):
        if Header in self.vals:
            del self.vals[Header]
        else:
            raise KeyError("Header doesn't exist: %s" % Header)

    def get_headers(self):
        return self.vals.keys()

    def replace(self, header, array):
        if header in self.vals:
            del self.vals[header]
            self.register(header, array)
