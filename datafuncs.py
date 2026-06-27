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

import os, re, array, sys


def _strip_white_space(s):
    r = []
    for x in s:
        x = x.lstrip()
        x = x.rstrip()
        r.append(x)
    return r

def load_data_file(dfile):
    """ Open dfile and parse contents.
    Returns a dict of {header: list_of_values}
    """
    p = open(dfile)
    lines = p.readlines()
    p.close()
    lines = [x[:-1] for x in lines]
    i = 0
    maxlines = len(lines)
    header = ''
    while i < maxlines:
        if lines[i] and lines[i][0] == '#':
            i += 1
            continue
        else:
            header = lines[i]
            break
        i += 1
    title = _strip_white_space(re.split(',', header))
    values = []
    for x in range(len(title)):
        ar = array.array('d')
        values.append(ar)
    i += 1
    while i < maxlines:
        v = lines[i].split(',')
        if len(v) != len(title):
            raise ValueError("Bad data at line %d" % i)
        for x in range(len(title)):
            f = float(v[x])
            try:
                values[x].append(f)
            except Exception:
                print("i is %d and x is %d" % (i, x))
                sys.exit(1)
        i += 1
    dset = {}
    for x in range(len(title)):
        dset[title[x]] = values[x]
    return dset
