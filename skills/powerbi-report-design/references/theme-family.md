# Theme family

One look for a portfolio of reports that serve different audiences. Use it when an owner has
several reports, some read by executives and some by the people who run the work, and wants them
to look like one designer made all of them. A single report with no look of its own takes
`house-default-theme.json` instead.

## The idea

What makes reports feel like one product is the part a reader does not consciously notice:
the font and type scale, the neutral greys, the card and container style, the status colors, the
filter pane. What tells two audiences apart is density and one accent. So the family is:

- `theme-family-base.json`: everything shared. Okabe-Ito data colors, `good` green and `bad`
  vermillion with no true red, Segoe UI, the neutral greys, rounded 8 pixel containers with a
  1 pixel border and no shadow, the filter pane, tables, slicers, page navigator and buttons.
- `theme-family-executive.overlay.json`: more air. 16 pixel padding, a larger title and headline
  number, plain white cards with a thin grey outline. For pages read in a few seconds by someone
  deciding.
- `theme-family-security.overlay.json`: more density and a dark slate accent. 8 pixel padding,
  tighter table rows with slate column headers, dark slate cards with a white number, slate on the
  selected page tab and buttons. For pages scanned by the people who act on the detail.

No accent stripe down the side of a card in either member. The owner rejected it as a generic,
machine made look, and chose a plain frame for executive and a dark tile for security.

An overlay holds only what differs from the base. Add a third member by adding a third overlay.

Change a shared fact (a font, the bad color) in the base only, and both members move together.
That is the whole point. A tweak written into one generated file is lost on the next build.

## Build the themes

Power BI themes cannot inherit from each other. Desktop imports one complete JSON. So the
members are generated:

```powershell
python scripts/build_theme_family.py build
```

This writes `theme-family-executive.json` and `theme-family-security.json` next to the overlays.
Import the generated file in Desktop (View, Themes, Browse for themes), never the base or an
overlay. Commit the generated files with the overlay change that produced them.

Merge rules: objects merge key by key. A visual style property array merges item by item on
`$id`, so an overlay can change only the `selected` state of the page navigator text. Strings,
numbers and `dataColors` are replaced whole.

## Keep reports in sync

```powershell
python scripts/build_theme_family.py check "<folder holding the PBIP projects>"
```

For every `*.Report` folder it prints which member the report's custom theme matches, or DRIFT.
It reads `definition/report.json`, `themeCollection.customTheme.name`, and compares that file in
`StaticResources/RegisteredResources` to each member by parsed content, so whitespace does not
matter. It also flags a generated file that no longer matches its base plus overlay. Exit code 1
means something drifted.

It prints each report's base theme too. The same custom theme draws differently on Fluent 2 and
on a Classic base (see `color-and-theme.md`), so two reports on the same member but different base
themes will still not match. To move a report to Fluent 2, copy the base theme file and the
`baseTheme` entry from a report already on it, then strip and apply as usual. Expect chart and card
defaults to shift, so open every page before publishing: on a report with mostly tables and
charts this was a clean swap, on one with hand-tuned visuals it can turn into a redesign.

Both members style the new card (`cardVisual`) and the older `card` visual. The strip script
removes per-card label sizes from the older card, so the member sets them (value 20, label 10 in
security) or the number comes out tiny and the label huge.

## Rolling a family out

A theme only reaches what a `visual.json` does not set itself. A report built before the family
usually sets its own borders, title bands and font sizes on most visuals (the decoration
anti-pattern in `color-and-theme.md`). Swapping the theme alone then changes almost nothing, so
each report goes through three steps with Desktop closed:

```powershell
python scripts/strip_visual_styles.py "<path>\Report.Report"            # dry run, read the list
python scripts/strip_visual_styles.py "<path>\Report.Report" --write
python scripts/build_theme_family.py apply security "<path>\Report.Report" "Your theme name"
```

The strip removes literal fonts, sizes, colors, borders, backgrounds and padding. It keeps title
text, series colors, anything bound to a measure, anything scoped to one series or column, and a
card's value font size. That last one is sized to its box (a 40 point hero number, a 9 point
caption card), and stripping it shrank a hero number to the theme's 20 and blew a caption card up
until its text was cut off.

- One report per change, nothing else in it, so a visual that moves can only have moved because
  of the theme.
- Copy the report folder somewhere outside the project first, then diff positions, queries and
  title text against the copy after the strip. They must be identical.
- Open every page in Desktop before publishing. A page the script reads fine can still draw wrong.
- A hand tuned layout keeps its positions. The theme changes style, not geometry.

## Choosing the member for a report

Pick by who reads it and what they do next, not by the subject.

- Executive: a rollup a leader reads to decide or to report upward. Few visuals, a headline row,
  a comparison beside every number.
- Security operations: a control or queue a team works through. More rows, status first, filters
  that narrow to the item to fix.

A security subject can still be executive. A security rollup for leadership is an executive
report, and a training completion list worked by an admin is an operations one.

## Readability comes first

A restyle must never make a report harder to read or use. If a page gets worse, fix it or leave
that report on its old look.

- Strip with `--keep-sizes` by default. It keeps every font size, row padding and container
  padding, so only colors, font families, borders and backgrounds change. Removing sizes that a
  report tuned to small boxes squashes button slicers and cuts off card labels.
- Leave a visual type whole with `--keep-types` when its own look already matches the member, for
  example `--keep-types cardVisual` on a report whose cards already have a plain grey frame.
- Textboxes, images, shapes and buttons are never stripped: a framed text box is drawn on
  purpose.
- Compare every page before and after at full size, on a scratch copy first. Look for wrapped
  column headers, labels ending in "...", clipped slicer buttons, new scrollbars, and controls
  that appeared or vanished (a date slicer's slider, for one).
- Moving a report to Fluent 2 changes defaults the old theme never set: tables went from 8 to
  9 point and small top-N tables cut off their last column. Set those tables back to the old
  size on the report itself rather than in the family theme.
- The base hides automatic subtitles ("Total Inbound by MonthYear"). A visual that sets its own
  subtitle text keeps it, as long as it also sets show.

## When to leave a report on the base

The executive member adds air: 16 pixel padding and larger titles and card numbers. That suits a
page with a few large visuals. On a dense page tuned to its boxes (small top-N tables, 9 point
rows, list slicers about 100 by 56 pixels, 22 pixel nav buttons) the extra padding wraps column
headers and pushes rows behind scrollbars. Such a report is better left on the base theme. The
base is already the family's colors, fonts and plain card frame, so the report still matches.

Check first: if `check` shows the report's theme equals the base, compare one dense page before
and after on a scratch copy before rolling the member out. If the page gets worse, keep the base.

When a report does take a member but some visuals are tuned to a small box, leave those types
untouched with `--keep-types`, for example `--keep-types listSlicer,textSlicer,card`. The script
then skips those visuals entirely, container settings included.
