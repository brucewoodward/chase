#!/usr/bin/env python3

"""
The module defines a class Date and several methods to deal with it,
including conversions.
"""

__version__ = 2.01
__author__ = "G. Rodrigues"

import time


def IsLeapYear(year):
    if year % 4 == 0:
        if year % 100 == 0:
            if year % 400 == 0:
                return 1
            else:
                return 0
        else:
            return 1
    else:
        return 0

def NumberDaysYear(year):
    return 365 + IsLeapYear(year)

def NumberDaysMonth(month=None, year=None):
    if month is None:
        m = time.localtime()[1]
    else:
        m = month
    if year is None:
        y = time.localtime()[0]
    else:
        y = year
    if m == 2:
        if IsLeapYear(y):
            return 29
        else:
            return 28
    elif m in (1, 3, 5, 7, 8, 10, 12):
        return 31
    else:
        return 30


class Date(object):
    Weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday",
                "Friday", "Saturday", "Sunday"]
    Months = ["January", "February", "March", "April", "May", "June",
              "July", "August", "September", "October", "November", "December"]

    __slots__ = ["year", "month", "day"]

    def __init__(self, tm=None):
        if tm is None:
            t = time.localtime()
        else:
            if isinstance(tm, int):
                t = time.localtime(tm)
            else:
                t = tm
        self.year, self.month, self.day = t[:3]

    def weekday(self):
        a = (14 - self.month) // 12
        y = self.year - a
        m = self.month + 12 * a - 2
        d = (self.day + y + y // 4 - y // 100 + y // 400 + (31 * m // 12)) % 7
        return d - 1 if d else 6

    def __str__(self):
        return "%s, %d-%s-%d" % (Date.Weekdays[self.weekday()],
                                 self.day,
                                 Date.Months[self.month - 1],
                                 self.year)

    def copy(self):
        ret = Date()
        ret.year, ret.month, ret.day = self.year, self.month, self.day
        return ret

    def __iter__(self):
        return self

    def next(self):
        if self.day == NumberDaysMonth(self.month, self.year):
            self.day = 1
            if self.month == 12:
                self.month = 1
                self.year += 1
            else:
                self.month += 1
        else:
            self.day += 1

    def previous(self):
        if self.day == 1:
            if self.month == 1:
                self.month = 12
                self.year -= 1
            else:
                self.month -= 1
            self.day = NumberDaysMonth(self.month, self.year)
        else:
            self.day -= 1

    def __eq__(self, date):
        return (self.year == date.year and self.month == date.month and
                self.day == date.day)

    def __lt__(self, date):
        return (self.year <= date.year and self.month <= date.month and
                self.day < date.day)

    def __le__(self, date):
        return (self.year <= date.year and self.month <= date.month and
                self.day <= date.day)

    def __hash__(self):
        return hash((self.year, self.month, self.day))

    def GetYearDay(self):
        ret = self.day
        for month in range(1, self.month):
            ret += NumberDaysMonth(month, self.year)
        return ret

    def DaysToEndYear(self):
        ret = NumberDaysMonth(self.month, self.year) - self.day
        for i in range(self.month + 1, 13):
            ret += NumberDaysMonth(i, self.year)
        return ret

    def GetWeekday(self):
        return Date.Weekdays[self.weekday()]

    def GetMonth(self):
        return Date.Months[self.month - 1]

    def ToJDNumber(self):
        a = (14 - self.month) // 12
        y = self.year + 4800 - a
        m = self.month + 12 * a - 3
        return self.day + ((153 * m + 2) // 5) + 365 * y + y // 4 - y // 100 + y // 400 - 32045

    def __add__(self, n):
        if isinstance(n, int):
            temp = self.ToJDNumber() + n
            return DateFromJDNumber(temp)
        else:
            raise TypeError("%s is not an integer." % str(n))

    def __sub__(self, date):
        if isinstance(date, int):
            return self.__add__(-date)
        elif isinstance(date, Date):
            if self.year == date.year:
                return self.GetYearDay() - date.GetYearDay()
            else:
                if self < date:
                    ret = self.DaysToEndYear() + date.GetYearDay()
                    for year in range(self.year + 1, date.year):
                        ret += NumberDaysYear(year)
                    return -ret
                else:
                    ret = date.DaysToEndYear() + self.GetYearDay()
                    for year in range(date.year + 1, self.year):
                        ret += NumberDaysYear(year)
                    return ret
        else:
            raise TypeError("%s is neither an integer nor a Date." % str(date))

    def __radd__(self, n):
        return self.__add__(n)

    def ToTimeTuple(self):
        ret = [self.year, self.month, self.day]
        ret.extend([0, 0, 0])
        ret.append(self.weekday())
        ret.extend([self.GetYearDay(), 0])
        return tuple(ret)

    def ToUnixTime(self):
        return time.mktime(self.ToTimeTuple())


def DateFromJDNumber(n):
    if not isinstance(n, int):
        raise TypeError("%s is not an integer." % str(n))
    a = n + 32044
    b = (4 * a + 3) // 146097
    c = a - (146097 * b) // 4
    d = (4 * c + 3) // 1461
    e = c - (1461 * d) // 4
    m = (5 * e + 2) // 153
    ret = Date()
    ret.day = e + 1 - (153 * m + 2) // 5
    ret.month = m + 3 - 12 * (m // 10)
    ret.year = 100 * b + d - 4800 + m // 10
    return ret

def DateFromCOM(t):
    return Date(int(t))

def strpdate(s):
    ret = Date()
    temp = s.split(", ")
    temp = temp[1].split("-")
    ret.year, ret.month, ret.day = (int(temp[2]),
                                    Date.Months.index(temp[1]) + 1,
                                    int(temp[0]))
    return ret
