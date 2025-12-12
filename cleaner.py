"""
DATA CLEANING PIPELINE
======================
Cleans raw apartment listing data scraped from Kijiji.
Converts string fields to numeric values and handles missing data.

Process:
1. Load raw CSV data from scraper
2. Remove duplicate listings
3. Extract numeric values from formatted strings:
   - Bedrooms: "2 bed" -> 2
   - Price: "$1,650.00" -> 1650.00
   - Square footage: "500 sqft" -> 500
4. Impute missing values using mean imputation
5. Save cleaned data to CSV

Output:
    listings_cleaned.csv - Clean data with numeric columns:
    [title, url, location, listing_id, price, bedrooms, sqft, description,
     bed_number, price_number, sqft_number]
"""

import pandas as pd
import numpy as np
import re  # For regular expressions
from datetime import datetime
from feature_engine.imputation import MeanMedianImputer

# ============================================================================
# LOAD AND PREPARE DATA
# ============================================================================

# Load raw scraped data from scraper.py output
df = pd.read_csv('listings.csv')

# Remove duplicate listings and create a proper copy to avoid pandas warnings
# drop_duplicates() identifies rows that are completely identical
df_cleaned = df.drop_duplicates().copy()


# Extract numeric bedroom count from strings like "1 bed", "2.5 bed"
# Uses regex to find first number in the string, returns 0 if not found
df_cleaned['bed_number'] = df_cleaned['bedrooms'].apply(
    lambda x: int(re.findall(r'\d+', x)[0]) if pd.notnull(x) and re.findall(r'\d+', x) else 0
)

# Extract numeric price from strings like "$1,650.00" or "Please Contact"
# Steps: Replace 'N/A' with None -> strip '$' -> remove ',' -> convert to numeric -> fill NaN with 0.0
df_cleaned['price_number'] = pd.to_numeric(
    df_cleaned['price'].replace('N/A', None).str.strip('$').str.replace(',', ''),
    errors='coerce'
).fillna(0.0)

# Extract numeric sqft from strings like "500 sqft" or handle NaN
# Steps: Convert to string -> remove 'sqft' text -> strip whitespace -> convert to numeric -> fill NaN with 0.0
df_cleaned['sqft_number'] = pd.to_numeric(
    df_cleaned['sqft'].astype(str).str.replace('sqft', '', regex=False).str.strip(),
    errors='coerce'
).fillna(0.0)

# ============================================================================
# MISSING VALUE IMPUTATION
# ============================================================================

# Use MeanMedianImputer to fill missing values with the mean
# This is better than fillna(0) because it preserves statistical properties
# and works better with machine learning models

mmi = MeanMedianImputer(
    imputation_method='mean',
    variables=['sqft_number', 'price_number', 'bed_number']
)
mmi.fit(df_cleaned)  # Calculate mean values from the data
df_cleaned = mmi.transform(df_cleaned)  # Apply imputation

# ============================================================================
# SAVE AND REPORT
# ============================================================================

# Export cleaned data to CSV for downstream processing
df_cleaned.to_csv('listings_cleaned.csv', index=False)

# Print summary statistics
print("=" * 80)
print("DATA CLEANING COMPLETE")
print("=" * 80)
print(f"\nTotal listings cleaned: {len(df_cleaned)}")
print(f"\nNumeric columns created:")
print(f"  - bed_number: {df_cleaned['bed_number'].min():.0f} to {df_cleaned['bed_number'].max():.0f}")
print(f"  - price_number: ${df_cleaned[df_cleaned['price_number'] > 0]['price_number'].min():.2f} to ${df_cleaned['price_number'].max():.2f}")
print(f"  - sqft_number: {df_cleaned['sqft_number'].min():.0f} to {df_cleaned['sqft_number'].max():.0f}")
print(f"\nCleaned data saved to: listings_cleaned.csv")
print("=" * 80)



