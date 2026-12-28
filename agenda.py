"""Generate the agenda inlay for the FREITAG F26.

Usage:   python agenda.py 2028                      a full year
         python agenda.py 2027-08-01 2028-07-31     any range of dates
         python agenda.py 2028 --tasks 10           more Tasks pages
         python agenda.py 2028 --thoughts 10        more Thoughts pages
         python agenda.py 2028 --logo black         logo on a black background

Output:  Agenda_2028.pdf        all pages in reading order, at page size
         Agenda_2028_print.pdf  booklet on A4 landscape, in printing order

Order:   cover, calendar, Tasks pages, Thoughts pages

The range is extended to whole weeks (Monday to Sunday). A leaf holds four weeks
(two on each side), so up to three more weeks are added to fill the last leaf.

Every section starts on a new leaf (a right page), so that its pages can be torn
out without losing pages of another section. The back of the cover is blank. An
A4 sheet holds 4 pages. The number of Tasks pages is rounded up to whole leaves,
and the number of Thoughts pages is adjusted to fill the last sheet (from one
page less than asked for to two more).

Print the second file at 100 % (actual size), double-sided, flipped on the
SHORT edge. Keep the sheets stacked, fold them in the middle, cut along the line.

Needs:   pip install reportlab
"""
import argparse
import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

HERE = Path(__file__).resolve().parent
LOGO = "white"          # background of the logo: "white" or "black"
LOGO_FILES = {
    "white": HERE / "Cover" / "freitag-logo-white.png",
    "black": HERE / "Cover" / "freitag-logo.png",
}
FONTS = {
    "Date": HERE / "fonts" / "SourceSerif4-Bold.ttf",
    "Year": HERE / "fonts" / "SourceSerif4Display-Bold.ttf",
    "Bold": HERE / "fonts" / "SourceSans3-Bold.ttf",
    "Light": HERE / "fonts" / "SourceSans3-Light.ttf",
}

# Layout, all in mm
PAGE_W, PAGE_H = 116, 182
MARGIN_INNER = 10       # side of the fold
MARGIN_OUTER = 5
MARGIN_TOP = 7
COLUMN_GAP = 3
COLUMN_W = (PAGE_W - MARGIN_INNER - MARGIN_OUTER - COLUMN_GAP) / 2
LINE_H = 4
LINES_PER_DAY = 6
DATE_W = 9.3            # width of the date area, writing lines start after it
DATE_INDENT = 0         # left edge of a day within its column
TASK_INDENT = 4
CIRCLE_R = 0.93
COVER_TOP = 55          # top of the year on the cover

# Lines: width in pt, grey from 0 (black) to 1 (white)
LINE_WIDTH = 0.25
LINE_GREY = 0.65
CIRCLE_WIDTH = 0.4
CUT_WIDTH = 0.25
CUT_GREY = 0.8

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
WEEKS_PER_PAGE = 2
WEEKS_PER_LEAF = 2 * WEEKS_PER_PAGE     # front and back
PAGES_PER_LEAF = 2
PAGES_PER_SHEET = 4
TASK_PAGES = 5          # wanted number, rounded up to whole leaves
THOUGHT_PAGES = 5       # wanted number, adjusted to fill the last sheet
A4_W, A4_H = 297, 210


class Page:
    """Draws on one page, measured in mm from its top left corner."""

    def __init__(self, pdf, x, y, is_left):
        self.pdf, self.x, self.y = pdf, x, y
        first = MARGIN_OUTER if is_left else MARGIN_INNER
        self.columns = (first, first + COLUMN_W + COLUMN_GAP)

    def pos(self, x, y):
        return (self.x + x) * mm, (self.y + PAGE_H - y) * mm

    def line(self, x1, x2, y):
        self.pdf.setLineWidth(LINE_WIDTH)
        self.pdf.setStrokeGray(LINE_GREY)
        self.pdf.line(*self.pos(x1, y), *self.pos(x2, y))

    def circle(self, x, y):
        """Circle with its left edge at x, centred on y."""
        self.pdf.setLineWidth(CIRCLE_WIDTH)
        self.pdf.setStrokeGray(LINE_GREY)
        self.pdf.circle(*self.pos(x + CIRCLE_R + 0.09, y), CIRCLE_R * mm)

    def text(self, x, y, text, font, size):
        self.pdf.setFillGray(0)
        self.pdf.setFont(font, size)
        self.pdf.drawString(*self.pos(x, y), text)


def cover(label, logo_background):
    def draw(page):
        x = page.columns[0]
        # Year(s): the ink is exactly as wide as a column
        font = ImageFont.truetype(str(FONTS["Year"]), 1000)
        glyphs = Image.new("L", (4000, 2000))
        ImageDraw.Draw(glyphs).text((500, 1500), label, 255, font, anchor="ls")
        left, top, right, bottom = glyphs.getbbox()
        left, right, top, bottom = left - 500, right - 500, top - 1500, bottom - 1500
        scale = COLUMN_W / (right - left)
        baseline = COVER_TOP - top * scale
        page.text(x - left * scale, baseline, label, "Year", 1000 * scale * mm)
        # Logo below, as wide as a column
        file = LOGO_FILES[logo_background]
        with Image.open(file) as logo:
            width, height = logo.size
            if logo_background == "white":  # measure the letters, (R) stands outside
                letters = logo.convert("L").crop((0, 0, 810, height))
                box = letters.point(lambda v: 255 if v < 128 else 0).getbbox()
            else:                           # measure the whole black box
                box = (0, 0, width, height)
        scale_logo = COLUMN_W / (box[2] - box[0])
        logo_top = baseline + bottom * scale + 3.2
        px, py = page.pos(x - box[0] * scale_logo,
                          logo_top + (height - box[1]) * scale_logo)
        page.pdf.drawImage(str(file), px, py,
                           width * scale_logo * mm, height * scale_logo * mm)
    return draw


def calendar(first_monday):
    def draw(page):
        day_h = LINES_PER_DAY * LINE_H
        for week, x in enumerate(page.columns):
            for i, weekday in enumerate(WEEKDAYS):
                day = first_monday + datetime.timedelta(weeks=week, days=i)
                y = MARGIN_TOP + i * day_h
                page.line(x + DATE_INDENT, x + COLUMN_W, y)
                for k in range(1, LINES_PER_DAY):
                    page.line(x + DATE_W, x + COLUMN_W, y + k * LINE_H)
                page.text(x + DATE_INDENT, y + 3.4, MONTHS[day.month - 1], "Bold", 8)
                page.text(x + DATE_INDENT, y + 9, f"{day.day:02d}", "Date", 18)
                page.text(x + DATE_INDENT, y + 12.6, weekday, "Light", 8)
                # Below the weekday, on the height of a writing line
                page.circle(x + DATE_INDENT, y + 4 * LINE_H - CIRCLE_R)
            page.line(x + DATE_W, x + COLUMN_W, MARGIN_TOP + 7 * day_h)
    return draw


def draw_tasks(page):
    for x in page.columns:
        for k in range(7 * LINES_PER_DAY):
            y = MARGIN_TOP + k * LINE_H
            page.circle(x, y + LINE_H / 2)
            page.line(x + TASK_INDENT, x + COLUMN_W, y + LINE_H)


def draw_thoughts(page):
    left, right = page.columns[0], page.columns[1] + COLUMN_W
    for k in range(1, 7 * LINES_PER_DAY + 1):
        page.line(left, right, MARGIN_TOP + k * LINE_H)


def draw_blank(page):
    """Back of the cover, stays empty."""


def whole_weeks(start, end):
    """First Monday and number of weeks, so that the range fills whole leaves."""
    monday = start - datetime.timedelta(days=start.weekday())
    weeks = (end - monday).days // 7 + 1
    weeks += -weeks % WEEKS_PER_LEAF
    return monday, weeks


def fitting_thoughts(other_pages, wanted):
    """Number of Thoughts pages that fills the last sheet."""
    thoughts = max(wanted - 1, 0)
    return thoughts + -(other_pages + thoughts) % PAGES_PER_SHEET


def cover_label(start, end):
    if start.year == end.year:
        return str(start.year)
    return f"{start.year}/{end.year % 100:02d}"


def build_pages(start, end, wanted_tasks, wanted_thoughts, logo_background):
    """Page 1 is the cover. Even pages are left pages, odd pages right pages."""
    monday, weeks = whole_weeks(start, end)
    pages = [cover(cover_label(start, end), logo_background), draw_blank]
    pages += [calendar(monday + datetime.timedelta(weeks=w))
              for w in range(0, weeks, WEEKS_PER_PAGE)]
    tasks = wanted_tasks + -wanted_tasks % PAGES_PER_LEAF
    pages += [draw_tasks] * tasks
    thoughts = fitting_thoughts(len(pages), wanted_thoughts)
    last = monday + datetime.timedelta(weeks=weeks, days=-1)
    print(f"Calendar: {monday} to {last} ({weeks} weeks, {weeks // WEEKS_PER_PAGE} pages)")
    print(f"Tasks: {tasks} pages")
    print(f"Thoughts: {thoughts} pages")
    return pages + [draw_thoughts] * thoughts


def write_reading_order(pages, path, title):
    pdf = canvas.Canvas(str(path), pagesize=(PAGE_W * mm, PAGE_H * mm))
    pdf.setTitle(title)
    for number, draw in enumerate(pages, 1):
        draw(Page(pdf, 0, 0, number % 2 == 0))
        pdf.showPage()
    pdf.save()


def booklet_order(count):
    """(left, right) page numbers for every side: front, back, front, ..."""
    sides = []
    for s in range(count // 4):
        sides.append((count - 2 * s, 1 + 2 * s))
        sides.append((2 + 2 * s, count - 1 - 2 * s))
    return sides


def write_booklet(pages, path, title):
    pdf = canvas.Canvas(str(path), pagesize=(A4_W * mm, A4_H * mm))
    pdf.setTitle(title)
    pdf.setViewerPreference("PrintScaling", "None")
    pdf.setViewerPreference("Duplex", "DuplexFlipShortEdge")
    x0, y0 = A4_W / 2 - PAGE_W, (A4_H - PAGE_H) / 2
    for side, (left, right) in enumerate(booklet_order(len(pages))):
        pages[left - 1](Page(pdf, x0, y0, True))
        pages[right - 1](Page(pdf, x0 + PAGE_W, y0, False))
        if side % 2 == 0:   # cutting line and fold marks on the front only
            pdf.setLineWidth(CUT_WIDTH)
            pdf.setStrokeGray(CUT_GREY)
            pdf.rect(x0 * mm, y0 * mm, 2 * PAGE_W * mm, PAGE_H * mm)
            for y in (y0 - 5, y0 + PAGE_H + 1):
                pdf.line(A4_W / 2 * mm, y * mm, A4_W / 2 * mm, (y + 4) * mm)
        pdf.showPage()
    pdf.save()


def parse_range(parser, values):
    """Start date, end date and file name part from the command line."""
    try:
        if len(values) == 1:
            year = int(values[0])
            return datetime.date(year, 1, 1), datetime.date(year, 12, 31), str(year)
        if len(values) == 2:
            start, end = (datetime.date.fromisoformat(v) for v in values)
            if start <= end:
                return start, end, f"{start}_{end}"
            parser.error("the start date must not be after the end date")
    except ValueError:
        pass
    parser.error("give a year (2028) or two dates (2027-08-01 2028-07-31)")


def main():
    parser = argparse.ArgumentParser(description="Generate the F26 agenda.")
    parser.add_argument("range", nargs="+", metavar="YEAR | START END",
                        help="a year, or a start and an end date as YYYY-MM-DD")
    parser.add_argument("--tasks", type=int, default=TASK_PAGES,
                        help=f"wanted number of Tasks pages (default {TASK_PAGES})")
    parser.add_argument("--thoughts", type=int, default=THOUGHT_PAGES,
                        help=f"wanted number of Thoughts pages (default {THOUGHT_PAGES})")
    parser.add_argument("--logo", choices=LOGO_FILES, default=LOGO,
                        help=f"background of the logo (default {LOGO})")
    args = parser.parse_args()
    if args.tasks < 0:
        parser.error("--tasks cannot be negative")
    if args.thoughts < 0:
        parser.error("--thoughts cannot be negative")
    start, end, name = parse_range(parser, args.range)

    for font, file in FONTS.items():
        pdfmetrics.registerFont(TTFont(font, str(file)))
    pages = build_pages(start, end, args.tasks, args.thoughts, args.logo)
    title = f"Agenda {cover_label(start, end)}"
    reading = HERE / f"Agenda_{name}.pdf"
    booklet = HERE / f"Agenda_{name}_print.pdf"
    write_reading_order(pages, reading, title)
    write_booklet(pages, booklet, title)
    print(f"{reading.name}: {len(pages)} pages")
    print(f"{booklet.name}: {len(pages) // PAGES_PER_SHEET} A4 sheets, "
          "double-sided, flip on short edge")


if __name__ == "__main__":
    main()
