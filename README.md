# Agenda-F26

A Python script generates an inlay for the FREITAG F26 AGENDA. It includes a cover, the calendar, task pages and lined pages for thoughts.

## Setup

You need Python 3 and ReportLab:

```
pip install reportlab
```

The fonts and logos are included.

## Generate an agenda

Run the script in this folder, for a full year:

```
python agenda.py 2028
```

or for any range of dates (year-month-day):

```
python agenda.py 2027-08-01 2028-07-31
```

This creates two files:

| File | Use |
|---|---|
| `Agenda_2028.pdf` | All pages in reading order |
| `Agenda_2028_print.pdf` | Booklet on A4, in printing order |

The calendar always starts on a Monday and ends on a Sunday. Up to three more
weeks are added after the end date, so that it fills the front and back of its
last leaf.

The cover, the calendar, the Tasks pages and the Thoughts pages each start on a new leaf, so you can
tear out old pages of one section without losing pages of another. For this, the
back of the cover is blank.

### Number of Tasks and Thoughts pages

```
python agenda.py 2028 --tasks 10 --thoughts 10
```

The default is 5 for each. Tasks pages are rounded up to an even number. For
Thoughts, the script uses between one page less and two pages more than you ask
for, so that the last sheet is full. A full year with the default settings has 6
Tasks pages and 4 Thoughts pages, and needs 10 A4 sheets.

## Print

1. Open the `_print.pdf` file and print it at **100 %** (actual size).
2. Choose double-sided, **flip on short edge**.
3. Keep the sheets in order and fold the stack at the fold marks.
4. Cut along the thin line.

Try the first two sheets before you print everything.

## Change the logo background

The cover can show the logo in two versions, named after their background:

| Setting | Result | File |
|---|---|---|
| `white` (default) | Black letters on a white background | `Cover/freitag-logo-white.png` |
| `black` | White letters on a black background (original logo) | `Cover/freitag-logo.png` |

For a single agenda with the black background, add `--logo black`:

```
python agenda.py 2028 --logo black
```

Without this option, the logo has a white background. To make black the default,
open `agenda.py` and change this line near the top:

```python
LOGO = "black"
```

With black as the default, `--logo white` gives you the white background.

## Change the layout

Page size, margins, line height, line width and grey are listed at the top of
`agenda.py`. Lengths are in mm and line widths in pt.

## Licenses

The code is licensed under the terms in `LICENSE`. The fonts Source Sans 3 and
Source Serif 4 are licensed under the SIL Open Font License, see `fonts`. The
FREITAG logo is a trademark of its owner and is not covered by these licenses.
