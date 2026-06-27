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

import DataSet
import utils
import Date


def day_of_the_week(date):
    ddate = Date.Date()
    year, month, dayofm = utils.split_date_string(date)
    ddate.year = year
    ddate.month = month
    ddate.day = dayofm
    return ddate.weekday()


def find_first_day_of_week(ds):
    date = ds.get('date')
    for i in range(0, len(date)):
        if not are_dates_in_same_week(date[i], date[i - 1]):
            return i
    raise ValueError("Couldn't find the start of the week")


def dates_from_daily_to_weekly(oldds, newds):
    date = []
    olddate = oldds.get('date')
    date.append(olddate[0])
    for i in range(1, len(olddate)):
        if not are_dates_in_same_week(olddate[i - 1], olddate[i]):
            date.append(olddate[i])
    newds.register('date', date)


__date1 = Date.Date()
__date2 = Date.Date()


def are_dates_in_same_week(d1, d2):
    strd1 = str(int(d1))
    strd2 = str(int(d2))
    __date1.year, __date1.month, __date1.day = (int(strd1[:4]),
                                                int(strd1[4:6]),
                                                int(strd1[6:]))
    __date2.year, __date2.month, __date2.day = (int(strd2[:4]),
                                                int(strd2[4:6]),
                                                int(strd2[6:]))
    if __date2.ToJDNumber() - __date1.ToJDNumber() < 6 - day_of_the_week(d1):
        return 1
    else:
        return 0


def dates_from_daily_to_monthly(oldds, newds):
    pass
