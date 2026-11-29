"""
ISM2411 Lab 14 - Clean a Messy Sales CSV

Reads data/messy_sales.csv, cleans it in 7 steps, and saves
data/clean_sales.csv (the input for Lab 15).

Run from this folder with:  python clean.py
"""

import pandas as pd

RAW_PATH = "data/messy_sales.csv"
CLEAN_PATH = "data/clean_sales.csv"


def section(title):
    """Print a header so each exercise is easy to find in the output."""
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


# ---------------------------------------------------------------------------
# Exercise 1 - Inspect the raw data
# ---------------------------------------------------------------------------
section("Exercise 1: Inspect")

df = pd.read_csv(RAW_PATH)
print("Shape:", df.shape)
df.info()
print("\nMissing values per column:")
print(df.isnull().sum())
print("\nMissing values per column (%):")
print((df.isnull().mean() * 100).round(2))

# Data-quality issues found in the output above (4,800 rows, 7 columns):
#   1. "Customer ID" has 362 missing values (7.54%), the most of any column.
#      "Region" has 111 missing (2.31%), "Quantity Sold" has 94 (1.96%),
#      "Order ID" has 31 (0.65%) and "Order Date" has 25 (0.52%).
#   2. "Unit Price" is dtype str (pandas 3 calls text "str"; older pandas
#      shows "object") but it should be float. The values are text like
#      "$38.99" and "$1,299.00", so we can't do math on them until we strip
#      the "$" and ",".
#   3. "Order Date" is dtype str but should be datetime64. Most dates are
#      2025-01-01 style, but some use other formats ("01/11/2025",
#      "March 20 2025") and some are junk ("TBD", "unknown", "00/00/0000",
#      the impossible "2025-02-30").
#   4. "Quantity Sold" is float64 but should be an integer count. pandas
#      made it float only because of the 94 NaNs (NaN is a float).
#   5. The column names have capitals and spaces ("Order ID"), which is
#      awkward to type as df["Order ID"] and can't be used as df.order_id.


# ---------------------------------------------------------------------------
# Exercise 2 - Standardize column names
# ---------------------------------------------------------------------------
section("Exercise 2: Clean column names")

# One line: lowercase everything and swap spaces for underscores.
df.columns = df.columns.str.lower().str.replace(" ", "_")
print(list(df.columns))


# ---------------------------------------------------------------------------
# Exercise 3 - Handle missing values
# ---------------------------------------------------------------------------
section("Exercise 3: Missing values")

print("Shape before:", df.shape)

# NUMERIC COLUMN: quantity_sold is the only numeric column right now
# (unit_price is still text until Exercise 4, and it has no missing values).
# It is missing only 94 of 4,800 values (1.96%). That's few enough that
# filling with the mean won't distort the data, and it lets us keep those
# rows' price, region and category information.
#
# Decision: the plain mean is 11.42, but that's inflated by three 9999
# placeholder rows (see Exercise 6). Without them the mean is about 5.05.
# Filling with 11 would invent orders twice the typical size. So we take
# the mean while ignoring 9999 and round it to a whole number (5), because
# you can't sell 5.05 units and the column must become int in Exercise 4.
qty_mean = df.loc[df["quantity_sold"] != 9999, "quantity_sold"].mean()
qty_fill = round(qty_mean)
print(f"quantity_sold mean (ignoring 9999 placeholders): {qty_mean:.2f} -> fill with {qty_fill}")
df["quantity_sold"] = df["quantity_sold"].fillna(qty_fill)

# KEY COLUMNS: order_id and order_date can't be filled with a mean or guess.
# order_id identifies the transaction (a made-up ID would be fake data, and
# we couldn't detect duplicates), and order_date is needed for any analysis
# over time in Lab 15. A row without them can't be trusted, so drop it.
# This removes 56 rows (4,800 -> 4,744).
df = df.dropna(subset=["order_id", "order_date"])

# Decision: region (111 missing) and customer_id (362 missing) are text, so
# a mean doesn't apply, and dropping 7.5% of sales just for a missing
# customer ID would throw away real revenue. We leave them as NaN.

print("Shape after: ", df.shape)
print("\nMissing values left:")
print(df.isnull().sum())


# ---------------------------------------------------------------------------
# Exercise 4 - Fix data types
# ---------------------------------------------------------------------------
section("Exercise 4: Fix types")

# --- order_date -> datetime ---
raw_dates = df["order_date"].copy()
df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
nat_count = df["order_date"].isna().sum()
print(f"order_date values that became NaT: {nat_count}")

# errors="coerce" turns anything it can't parse into NaT. pandas picks ONE
# format from the data (YYYY-MM-DD here), so REAL dates written another way,
# like "03/14/2025" or "March 20 2025", also become NaT, not just junk.
# 65 values became NaT: 20 are MM/DD/YYYY, 24 are "Month D YYYY", and only
# 21 are actually invalid ("TBD" x6, "2025-02-30" x6, "00/00/0000" x6,
# "unknown" x3).
#
# Decision: recover the 44 real dates by trying each other format on just the
# NaT rows, then drop the 21 that are still NaT. A sale with no usable date
# can't be placed on a timeline, the same reason we dropped missing dates.
for fmt in ["%m/%d/%Y", "%B %d %Y"]:
    still_nat = df["order_date"].isna()
    df.loc[still_nat, "order_date"] = pd.to_datetime(
        raw_dates[still_nat], format=fmt, errors="coerce"
    )
print(f"Still NaT after trying MM/DD/YYYY and 'Month D YYYY': {df['order_date'].isna().sum()}")
print("Unrecoverable values:", sorted(raw_dates[df["order_date"].isna()].unique()))
df = df.dropna(subset=["order_date"])
print("Shape after dropping invalid dates:", df.shape)

# --- unit_price -> float ---
# Strip "$" and "," then convert: "$1,299.00" -> 1299.0, "-$45.00" -> -45.0.
# regex=False makes "$" a plain character instead of a regex symbol.
df["unit_price"] = (
    df["unit_price"]
    .str.replace("$", "", regex=False)
    .str.replace(",", "", regex=False)
    .astype(float)
)
print("\nunit_price check:",
      pd.Series(["$1,299.00", "-$45.00"]).str.replace("$", "", regex=False)
      .str.replace(",", "", regex=False).astype(float).tolist())

# --- quantity_sold -> int ---
# This works now because Exercise 3 filled all the NaNs (astype(int) fails
# on NaN), and every remaining value is a whole number.
df["quantity_sold"] = df["quantity_sold"].astype(int)

# --- new revenue column ---
df["revenue"] = (df["unit_price"] * df["quantity_sold"]).round(2)

print("\ndtypes:")
print(df.dtypes)


# ---------------------------------------------------------------------------
# Exercise 5 - Duplicates
# ---------------------------------------------------------------------------
section("Exercise 5: Duplicates")

dup_count = df.duplicated().sum()
print("Exact duplicate rows:", dup_count)

# 46 rows are exact copies of another row (same order ID, date, product,
# price, quantity and customer), probably from the same order being exported
# twice. Keeping them would double-count that revenue, so drop them and keep
# the first copy.
if dup_count > 0:
    df = df.drop_duplicates()
    print("Shape after drop_duplicates():", df.shape)


# ---------------------------------------------------------------------------
# Exercise 6 - Outliers / suspicious values
# ---------------------------------------------------------------------------
section("Exercise 6: Describe and outliers")

print(df.describe())
print("\nRows with quantity_sold == 9999:", (df["quantity_sold"] == 9999).sum())
print("Rows with negative unit_price (returns):", (df["unit_price"] < 0).sum())
print("Rows with quantity_sold == 0:", (df["quantity_sold"] == 0).sum())

# Suspicious statistics in describe():
#   1. quantity_sold max = 9999, while the median is 3 and the 75th
#      percentile is 6. Nobody orders 9,999 staplers. 9999 is a classic
#      "I don't know" placeholder someone typed into a required field. It
#      also pulls the quantity_sold mean up to 11.47 (it's 5.06 without
#      them) and the revenue max up to $59,994. -> DROP these 3 rows (below).
#   2. unit_price and revenue minimums are negative (unit_price min is
#      -1774.99, revenue min is -3268.00, and 85 rows have a negative
#      price). In sales data a
#      negative price is a refund/return: the money went back to the
#      customer. That's a real transaction and Lab 15 needs it for NET
#      revenue. -> KEEP negative revenues.
#   3. quantity_sold min = 0 (21 rows). A sale of zero units is odd. It
#      could be a cancelled order or an order that was never filled. These
#      rows have revenue 0, so they don't change totals. We keep them and
#      flag them for the business to check.
#   4. unit_price ranges from a few dollars to about $1,898. That spread
#      makes sense for a store that sells both paper and furniture or
#      electronics, so it isn't an error.

# Drop the 9999 placeholder rows: they're data-entry placeholders, not real
# quantities. Negative revenues (returns) are intentionally kept.
df = df[df["quantity_sold"] != 9999]
print("\nShape after dropping quantity_sold == 9999:", df.shape)
print("Negative-revenue rows kept (returns):", (df["revenue"] < 0).sum())
print("\ndescribe() after removing placeholders:")
print(df.describe())


# ---------------------------------------------------------------------------
# Exercise 7 - Save and reload
# ---------------------------------------------------------------------------
section("Exercise 7: Save and reload")

# index=False so pandas doesn't write the row numbers as an extra column.
df.to_csv(CLEAN_PATH, index=False)
print(f"Saved {CLEAN_PATH} with shape {df.shape}")

# Reload without parse_dates: CSV is plain text, so order_date comes back
# as a string (str/object), not datetime64.
reloaded = pd.read_csv(CLEAN_PATH)
print("\nReloaded WITHOUT parse_dates:")
reloaded.info()
print("order_date dtype:", reloaded["order_date"].dtype)

# Reload with parse_dates so order_date is datetime64 again. Lab 15 should
# load the file this way.
reloaded = pd.read_csv(CLEAN_PATH, parse_dates=["order_date"])
print("\nReloaded WITH parse_dates=['order_date']:")
reloaded.info()
print("order_date dtype:", reloaded["order_date"].dtype)
print("Final shape:", reloaded.shape)
