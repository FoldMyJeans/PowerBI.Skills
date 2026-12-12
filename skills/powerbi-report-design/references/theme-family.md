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
  number, a blue accent bar on cards. For pages read in a few seconds by someone deciding.
- `theme-family-security.overlay.json`: more density and a dark slate accent. 8 pixel padding,
  tighter table rows with slate column headers, a smaller headline number, slate on the selected
  page tab and buttons. For pages scanned by the people who act on the detail.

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
themes will still not match. Moving a report to Fluent 2 is a redesign of that report, not a theme
swap, so plan it as its own change.

## Rolling a family out

- One report per change. Swap the theme and change nothing else, so a visual that moves can only
  have moved because of the theme.
- Start with one report from each member, check it in Desktop and the Service, then the rest.
- A visual that hardcodes a title style or a color in its own `visual.json` will not follow the
  theme. Find those first (the decoration anti-pattern in `color-and-theme.md`) or the swap looks
  half done.
- A hand tuned layout keeps its positions. The theme changes style, not geometry.

## Choosing the member for a report

Pick by who reads it and what they do next, not by the subject.

- Executive: a rollup a leader reads to decide or to report upward. Few visuals, a headline row,
  a comparison beside every number.
- Security operations: a control or queue a team works through. More rows, status first, filters
  that narrow to the item to fix.

A security subject can still be executive. A security rollup for leadership is an executive
report, and a training completion list worked by an admin is an operations one.
