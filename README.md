# ISM2411 Lab 14 — Clean a Messy Sales CSV

**Student:** Adrian Soto

## What this does

`clean.py` loads `data/messy_sales.csv` (4,800 rows × 7 columns) and cleans it with pandas:

1. Inspect: `.info()` and `.isnull().sum()`, plus a list of data-quality issues
2. Standardize column names (lowercase, underscores)
3. Missing values: fill `quantity_sold` with the mean, drop rows missing `order_id` or `order_date`
4. Fix types: `order_date` → datetime, `unit_price` → float, `quantity_sold` → int, add `revenue`
5. Remove exact duplicate rows
6. Review outliers: drop `quantity_sold == 9999` placeholders, keep negative revenue (returns)
7. Save `data/clean_sales.csv` and reload it with `parse_dates`

Output: `data/clean_sales.csv`, 4,674 rows × 8 columns. It's the input for Lab 15.

## How to run

Requires Python 3 and pandas (`pip install pandas`).

```
python clean.py
```

(On a Mac, use `python3 clean.py` if `python` isn't found.)
