# Functions

All function names begin with a verb, and that verb carries significance. 

They're grouped into 7 major categories. 3-5 take and return dfs, so they can be `.pipe()`d.

## [1] Flow (who calls whom)

- `run_`: top-level driver ony. Runs many stages and has no single output.
- `build_`: a public stage function that produces one named artifact, typically a DataFrame for main.py, returns it, and usually saves it.

## [2] I/O (touches something outside Python)

- `save_`: produces a file on disk
- `write_`: puts content into an already-open writer or sheet without creating the file
- `load_`: reads from disk
- `scrape_`: reads from the web

## [3] Semantic transforms (same data in and out, values change)

Takes DataFrame, returns DataFrame

- `parse_`: raw Speechwire layout to structured data
- `standardize_`: maps variant values to a canonical form using a lookup or rules
- `clean_`: strips junk without changing meaning (whitespace, speaker points, suffixes)
- `convert_`: changes shape or representation of data that is already clean (wide to long, per-judge to per-room, dtypes)
- `format_`: presentation only (rounding, display renames, header rows) prior to a `save_`

## [4] Structural edits (shape changes, values don't)

Takes DataFrame, returns DataFrame

- `add_`: new columns or rows derived from the df itself or a constant, requires no logic (IDs, blanks, index)
    - If a new column did not require any logic to create, use `add_`.
- `append_`: horizontal, stacks rows (concat on axis=0, or a list append)
- `attach_`: vertical, new columns brought in from outside the df, via another df or a lookup dict (merges and maps)
- `drop_`: names what is removed
- `filter_`: names what is kept
- `move_`: reorders columns
- `sort_`: reorders rows
- `rename_`: changes labels
- `split_`: divides one column into several
- `combine_`: combines several columns into one

## [5] Derivation (creates information that wasn't there)

Takes DataFrame, returns Series

- `calculate_` / `count_` / `sum_`: one value per row, or a scalar, from existing data.
    - If a new *number* was computed for the resulting column (count, ratio, total, running value), use `calculate_`.
- `summarize_`: aggregates many rows into one row per group
- `classify_`: turns a value into a label, often as a category or flag (tiers, break types, bid levels)
    - If a *category* or *yes/no flag* decided by a rule was computed for the column, use `classify_`.

## [6] Queries (no mutation, no heavy work)

- `get_`: cheaply returns something that already exists; does not compute stats
- `find_`: searches for a position or an item
- `is_` / `has_`: boolean predicates

## [7] State objects (in-place mutation of dicts or objects, not DataFrames)

Take object and mutates in-place, return None or the object

- `init_`: creates empty starting containers from nothing
- `set_`: replaces an attribute outright, regardless of old value
- `update_`: changes state based on its current value (incrementing counts, adjusting Elo ratings, appending to histories).
- `correct_`: overwrites known-wrong data with known-right data, such as manual overrides and tournament quirks
    - A `correct_` is inherently a `set_` or an `update_`, but the term is used to specify that it is *fixing* something

# Git commit system:

- `feat:` - used when new features are added
- `fix:` - used when bugs are fixed
- `refactor:` - used when code is restructured, cleaned, or reformatted without changing behavior  
- `docs:` - used when documentation (README, TODO, comments, timings) is updated
- `{name}!:` - involves deletion/removal of features, not backwards-compatible
- Alternatives: `chore:`, `clean:`, 