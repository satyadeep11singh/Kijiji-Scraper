"""
KIJIJI APARTMENT SCRAPER
========================
Scrapes apartment listings from Kijiji Canada (GTA region) and saves them to CSV.
Uses BeautifulSoup to parse HTML and extract listings directly from search results.

Features:
- Multi-page scraping support (1-561 pages)
- Duplicate prevention using listing IDs
- Respectful rate limiting (2 second delay between pages)
- Realistic browser headers to avoid blocking
- Extracts: title, URL, location, price, bedrooms, sqft, description

Usage:
    python scraper.py
    # Enter number of pages when prompted (1-561)

Output:
    listings.csv - Raw scraped data with columns:
    [title, url, location, listing_id, price, bedrooms, sqft, description]
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
import re
import os
import time

# ============================================================================
# CONFIGURATION
# ============================================================================

# Base URL for Kijiji GTA apartment search
BASE_URL = "https://www.kijiji.ca/b-apartments-condos/gta-greater-toronto-area/c37l1700272?view=list"
# Template for paginated results (page 2, 3, 4, etc.)
PAGE_URL_TEMPLATE = "https://www.kijiji.ca/b-apartments-condos/gta-greater-toronto-area/page-{page_num}/c37l1700272?view=list"

# HTTP headers to mimic a real browser and avoid being blocked
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.5',
    'Accept-Encoding': 'gzip, deflate',
    'Connection': 'keep-alive',
    'Upgrade-Insecure-Requests': '1'
}

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def extract_listings_from_div(soup):
    """
    Extract all listing information from the listing div elements on the page.
    
    Parses the HTML search results page and extracts data from each listing's 
    div element using data-testid attributes for reliable CSS selectors.
    
    Args:
        soup (BeautifulSoup): Parsed HTML document
        
    Returns:
        list: List of dictionaries containing listing info:
            - title: Apartment title
            - url: Full listing URL
            - location: Neighborhood/city
            - listing_id: Unique Kijiji ID
            - price: Rental price (e.g., "$1,650.00")
            - bedrooms: Number of bedrooms (e.g., "1 bed")
            - sqft: Square footage (e.g., "500 sqft")
            - description: First 200 characters of description
    """
    listings_data = []
    
    # Find all listing divs using the price container as anchor point
    # Each listing has a div with data-testid='listing-price-container'
    listing_divs = soup.find_all('div', {'data-testid': 'listing-price-container'})
    
    for listing_div in listing_divs:
        try:
            # Traverse up the DOM tree to find the main listing container
            # This parent div contains all information for one listing
            parent_div = listing_div.find_parent('div', recursive=True)
            while parent_div and not parent_div.get('class'):
                parent_div = parent_div.find_parent('div', recursive=True)
            
            # If simple traversal doesn't work, use intelligent search
            # Go up to 10 levels to find the container with only 1 listing
            current = listing_div
            for _ in range(10):
                current = current.find_parent('div')
                if current and len(current.find_all('div', {'data-testid': 'listing-price-container'})) == 1:
                    parent_div = current
                    break
            
            if not parent_div:
                continue
            
            # Initialize listing data with default values
            listing_info = {
                'title': 'N/A',
                'url': 'N/A',
                'location': 'N/A',
                'listing_id': 'N/A',
                'price': 'N/A',
                'bedrooms': 'N/A',
                'sqft': 'N/A',
                'description': 'N/A'
            }
            
            # ---- EXTRACT PRICE ----
            # Look for the price element with data-testid='listing-price'
            price_elem = parent_div.find('p', {'data-testid': 'listing-price'})
            if price_elem:
                listing_info['price'] = price_elem.get_text().strip()
            
            # ---- EXTRACT TITLE AND URL ----
            # The listing link contains both the title and the listing URL
            title_link = parent_div.find('a', {'data-testid': 'listing-link'})
            if title_link:
                listing_info['title'] = title_link.get_text().strip()
                href = title_link.get('href', '')
                if href:
                    # Ensure full URL (handle relative paths)
                    listing_info['url'] = href if href.startswith('http') else 'https://www.kijiji.ca' + href
                    
                    # Extract unique listing ID from URL (last number)
                    # Example: .../1729865723 -> 1729865723
                    id_match = re.search(r'/(\d+)$', href)
                    if id_match:
                        listing_info['listing_id'] = id_match.group(1)
            
            # ---- EXTRACT LOCATION ----
            # Location is in a paragraph with data-testid='listing-location'
            location_elem = parent_div.find('p', {'data-testid': 'listing-location'})
            if location_elem:
                listing_info['location'] = location_elem.get_text().strip()
            
            # ---- EXTRACT DESCRIPTION ----
            # First 200 characters of the listing description
            desc_elem = parent_div.find('p', {'data-testid': 'listing-description'})
            if desc_elem:
                listing_info['description'] = desc_elem.get_text().strip()[:200]
            
            # ---- EXTRACT BEDROOMS ----
            # Look for list item with aria-label='Bedrooms'
            # Example: "2" which becomes "2 bed"
            bedroom_li = parent_div.find('li', {'aria-label': 'Bedrooms'})
            if bedroom_li:
                bed_text = bedroom_li.get_text().strip()
                listing_info['bedrooms'] = f"{bed_text} bed"
            
            # ---- EXTRACT SQUARE FOOTAGE ----
            # Search through all attribute list items (li tags with aria-label)
            # Looking for sqft/square footage information
            all_lis = parent_div.find_all('li', {'aria-label': True})
            for li_elem in all_lis:
                aria_label = li_elem.get('aria-label', '').lower()
                # Check multiple keywords in case HTML structure varies
                if 'sqft' in aria_label or 'sq' in aria_label or 'square' in aria_label:
                    sqft_text = li_elem.get_text().strip()
                    if sqft_text:
                        listing_info['sqft'] = sqft_text
                        break
            
            # Add this listing to the results
            listings_data.append(listing_info)
            
        except Exception as e:
            # Skip listings that cause parsing errors
            # Silent continue to prevent one bad listing from stopping the whole scrape
            continue
    
    return listings_data


# ============================================================================
# MAIN SCRAPING LOGIC
# ============================================================================

# Get number of pages from user (validate input)
while True:
    try:
        num_pages = int(input("How many pages do you want to scrape? (1-561): "))
        if 1 <= num_pages <= 561:
            break
        print("Please enter a number between 1 and 561")
    except ValueError:
        print("Please enter a valid number")

print(f"\nScraping {num_pages} page(s)...\n")

# Check if CSV file already exists (for append mode)
csv_file = 'listings.csv'
file_exists = os.path.exists(csv_file)

# Collect all listings from all pages before saving
all_listings = []
total_listings = 0

# Scrape each page
for page_num in range(1, num_pages + 1):
    # Construct the URL for this page
    # Page 1 uses the base URL, others use the page template
    if page_num == 1:
        url = BASE_URL
    else:
        url = PAGE_URL_TEMPLATE.format(page_num=page_num)
    
    print(f"[Page {page_num}] Fetching...")
    print(f"   URL: {url}")
    
    try:
        # Make HTTP request with timeout
        response = requests.get(url, headers=headers, timeout=10)
        print(f"   [OK] Status: {response.status_code}")
        print(f"   [INFO] Page size: {len(response.text)} bytes")
    except Exception as e:
        # Log error and skip this page
        print(f"   [ERROR] Failed: {e}")
        continue
    
    # Parse HTML with BeautifulSoup
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # Extract listings from this page
    listings_data = extract_listings_from_div(soup)
    
    print(f"   [OK] Found {len(listings_data)} listings on page {page_num}\n")
    all_listings.extend(listings_data)
    total_listings += len(listings_data)
    
    # Be respectful: add delay between page requests
    # Prevents overwhelming the server and reduces chance of IP blocking
    if page_num < num_pages:
        time.sleep(2)


# ============================================================================
# SAVE TO CSV
# ============================================================================

if all_listings:
    # Convert listings to DataFrame
    df_new = pd.DataFrame(all_listings)
    
    # Check if CSV file already exists and handle duplicates
    if file_exists:
        # Load existing listings
        df_existing = pd.read_csv(csv_file)
        
        # Remove duplicates: only keep new listings not already in CSV
        # Uses listing_id as the unique identifier
        df_new = df_new[~df_new['listing_id'].isin(df_existing['listing_id'])]
        
        if len(df_new) > 0:
            # Append new listings to existing data
            df_combined = pd.concat([df_existing, df_new], ignore_index=True)
            df_combined.to_csv(csv_file, index=False)
            print("=" * 80)
            print(f"[OK] Extracted {len(df_new)} new listings")
            print(f"[INFO] Total listings in CSV: {len(df_combined)}")
            print("=" * 80 + "\n")
            print("NEW LISTINGS ADDED:\n")
            # Show first 10 new listings
            for idx, listing in enumerate(df_new.head(10).itertuples(), 1):
                print(f"{idx}. {listing.title[:60]}...")
                print(f"   Location: {listing.location}")
                print(f"   Price: {listing.price}")
                print(f"   Bedrooms: {listing.bedrooms}")
            if len(df_new) > 10:
                print(f"\n   ... and {len(df_new) - 10} more listings")
        else:
            print("\nNo new listings to add (all listings already in CSV)")
    else:
        # Save new CSV file
        df_new.to_csv(csv_file, index=False)
        print("=" * 80)
        print(f"[OK] Extracted {len(df_new)} listings and saved to listings.csv")
        print("=" * 80 + "\n")
        print("SAMPLE LISTINGS:\n")
        # Show first 10 listings
        for idx, listing in enumerate(df_new.head(10).itertuples(), 1):
            print(f"{idx}. {listing.title[:60]}...")
            print(f"   Location: {listing.location}")
            print(f"   Price: {listing.price}")
            print(f"   Bedrooms: {listing.bedrooms}")
        if len(df_new) > 10:
            print(f"\n   ... and {len(df_new) - 10} more listings")
else:
    print("No listings extracted")

'''
listing element div example:
<div class="sc-eb5dea32-10 dxtRRU"><div data-testid="listing-price-container" class="sc-54de28bc-0 gSiPgX"><p data-testid="listing-price" class="sc-991ea11d-0 hahwcu sc-54de28bc-2 gPSghC">$2,245.00</p></div><h3 data-testid="listing-title" class="sc-991ea11d-0 epsmyv sc-eb5dea32-15 kCxMzv"><a data-testid="listing-link" href="https://www.kijiji.ca/v-apartments-condos/city-of-toronto/split-level-2-bedroom-etobicoke-dundas-st-west-and-islington/1726567165" class="sc-eb5dea32-1 gPyerW">Split-Level 2 Bedroom, Etobicoke!  Dundas St. West and Islington</a></h3><div class="sc-eb45309b-0 iNzWBi"><div data-testid="listing-details" class="sc-51c503e7-0 eiaIVK"><p data-testid="listing-location" class="sc-991ea11d-0 bWPHyX sc-51c503e7-3 bGGrpA">City of Toronto</p><div class="sc-51c503e7-2 gVOnIu"><span role="separator" data-testid="dot-divider" class="sc-991ea11d-0 dAIREp">•</span><p aria-label="Published listing:activation_time.days_short" data-testid="listing-date" class="sc-991ea11d-0 bWPHyX" style="white-space: nowrap;"> 6 d</p></div></div></div><p data-testid="listing-description" class="sc-991ea11d-0 fgtvkm sc-eb5dea32-17 dpZVXe">Realstar's 5062-5078 Dundas Street West Apartments in Etobicoke are located conveniently at the main intersection of Dundas St. W. and Islington Ave. Rent an apartment within walking distance to TTC ...</p><div class="sc-a2c0e46d-0 ckItKZ"><div class="sc-eb45309b-0 bEMmoW"><div class="sc-1f51e79f-0 codKhP"></div><ul data-testid="re-attribute-list-non-mobile" class="sc-e161119b-0 eelERZ"><li aria-label="Bedrooms" class="sc-72525a68-0 fbtxJR sc-e98a2e57-0 lfPCZT"><p class="sc-991ea11d-0 dpSOdn"><svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" focusable="false" height="2.4rem" width="2.4rem"><path fill-rule="evenodd" clip-rule="evenodd" d="M20.365 16.536v-.5h-.873v-2.851h.873v2.851h.001v.5zM5.508 14.062h12.984v-.873H5.508v.873zm-1 2.474v-.5h-.873V7.964h.873v8.072h.001v.5zm16.651-4.148c-.218-.214-.499-.206-.794-.203H19.4c-.1-.003-.22-.006-.34.018-.024-.003-.044-.014-.067-.014H5.508V7.964c0-.552-.449-1-1-1h-.873a1 1 0 00-1 1v8.072a1 1 0 001 1h.873c.551 0 1-.448 1-1v-.974h12.984v.974c0 .552.45 1 1 1h.873c.551 0 1-.448 1-1v-3.12a.708.708 0 00-.206-.528z" fill="currentColor"></path><path fill-rule="evenodd" clip-rule="evenodd" d="M8.143 8.683c.514 0 .933.419.933.934a.935.935 0 01-1.868 0c0-.515.42-.934.934-.934zm0 2.867a1.936 1.936 0 001.933-1.933 1.936 1.936 0 00-1.934-1.934A1.936 1.936 0 006.21 9.617c0 1.066.868 1.933 1.934 1.933zM11.277 11.502a.5.5 0 00.5-.5V8.894c.498-.004.984-.013 1.456-.022 2.57-.045 4.788-.088 5.683.79.323.318.48.772.48 1.388a.5.5 0 001 0c0-.886-.262-1.593-.78-2.102-1.193-1.172-3.49-1.128-6.402-1.076a99.59 99.59 0 01-1.937.024.5.5 0 00-.5.5v2.606a.5.5 0 00.5.5z" fill="currentColor"></path></svg>2</p></li><li aria-label="Bathrooms" class="sc-72525a68-0 fbtxJR sc-e98a2e57-0 lfPCZT"><p class="sc-991ea11d-0 dpSOdn"><svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" focusable="false" height="2.4rem" width="2.4rem"><path fill-rule="evenodd" clip-rule="evenodd" d="M9.607 9.454c0 .26.202.47.45.47.25 0 .451-.21.451-.47a.461.461 0 00-.45-.47.46.46 0 00-.451.47zM11.165 8.579c0 .259.202.47.452.47a.46.46 0 00.45-.47.46.46 0 00-.45-.47.461.461 0 00-.452.47zM13.035 8.109a.46.46 0 00.45-.47.46.46 0 00-.45-.47.46.46 0 00-.451.47c0 .26.202.47.45.47z" fill="currentColor"></path><path fill-rule="evenodd" clip-rule="evenodd" d="M14.435 17.96H8.596c-2.337 0-3.787-1.008-3.787-2.63v-1.892c0-.27.3-.5.654-.5h12.105c.355 0 .654.23.654.5v.69H8.021a.49.49 0 00-.48.5c0 .275.215.5.48.5h10.201v.202c0 1.622-1.45 2.63-3.787 2.63zm-2.94-11.954l-2.01 1.197c-.06-.508.17-1.028.621-1.297a1.213 1.213 0 011.388.1zm6.073 5.932H7.376c0-.01.006-.02.006-.03V5.836c0-.747.33-1.125.98-1.125.298 0 .695.073.884.62a2.378 2.378 0 00-.439 2.852.486.486 0 00.417.252.47.47 0 00.238-.066l3.009-1.792a.515.515 0 00.178-.682c-.524-.955-1.609-1.369-2.578-1.054-.308-.714-.898-1.13-1.708-1.13-1.433 0-1.941 1.144-1.941 2.125v6.072c0 .01.005.02.006.03h-.965c-.89 0-1.614.673-1.614 1.5v1.892c0 1.265.713 2.688 2.573 3.31v1.191c0 .276.215.5.48.5a.49.49 0 00.48-.5v-.96a8 8 0 001.214.088h5.839c.44 0 .843-.03 1.214-.088v.96c0 .276.215.5.48.5a.49.49 0 00.48-.5V18.64c1.86-.62 2.573-2.044 2.573-3.309v-1.892c0-.827-.724-1.5-1.614-1.5z" fill="currentColor"></path></svg>1</p></li><li aria-label="Unit type" class="sc-72525a68-0 fbtxJR sc-e98a2e57-0 lfPCZT"><p class="sc-991ea11d-0 dpSOdn"><svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" focusable="false" height="2.4rem" width="2.4rem"><path fill-rule="evenodd" clip-rule="evenodd" d="M20.322 13.873l-5.38-4.612a.956.956 0 00-1.253 0l-5.38 4.612a.52.52 0 00-.064.715.48.48 0 00.69.068l5.382-4.613 5.38 4.613a.48.48 0 00.69-.068.52.52 0 00-.065-.715z" fill="currentColor"></path><path fill-rule="evenodd" clip-rule="evenodd" d="M13.668 18.082c0-.36.284-.653.632-.653.347 0 .63.294.63.653v1.338h-1.262v-1.338zm5.128-2.92c-.27 0-.49.227-.49.508v3.631a.18.18 0 01-.177.184h-2.218v-1.403c0-.92-.724-1.668-1.611-1.668-.89 0-1.613.748-1.613 1.668v1.403h-2.194a.18.18 0 01-.177-.184v-3.596a.5.5 0 00-.49-.508.5.5 0 00-.49.508V19.3c0 .065.026.121.036.184H4.48V4.515h6.858v3.016a.5.5 0 00.49.508c.272 0 .49-.228.49-.508V4.008a.499.499 0 00-.49-.508H3.99a.499.499 0 00-.49.508v15.984c0 .28.219.508.49.508H18.13c.639 0 1.158-.538 1.158-1.199v-3.63a.498.498 0 00-.49-.508z" fill="currentColor"></path><path fill-rule="evenodd" clip-rule="evenodd" d="M7.18 6.467a.3.3 0 00-.295-.305h-.817a.3.3 0 00-.294.305v.845a.3.3 0 00.294.305h.817a.3.3 0 00.294-.305v-.845zM9.826 6.467a.3.3 0 00-.294-.305h-.817a.3.3 0 00-.295.305v.845a.3.3 0 00.295.305h.817a.3.3 0 00.294-.305v-.845zM7.18 9.439a.3.3 0 00-.295-.305h-.817a.3.3 0 00-.294.305v.845a.3.3 0 00.294.305h.817a.3.3 0 00.294-.305V9.44zM9.532 9.134h-.817a.3.3 0 00-.295.304v.846a.3.3 0 00.295.304h.817a.3.3 0 00.294-.304v-.846a.3.3 0 00-.294-.304zM7.18 12.41a.3.3 0 00-.295-.304h-.817a.3.3 0 00-.294.304v.846a.3.3 0 00.294.304h.817a.3.3 0 00.294-.304v-.846zM6.885 15.077h-.817a.3.3 0 00-.294.305v.845a.3.3 0 00.294.305h.817a.3.3 0 00.294-.305v-.845a.3.3 0 00-.294-.305z" fill="currentColor"></path></svg>Apartment</p></li><li aria-label="Parking included" class="sc-72525a68-0 fbtxJR sc-e98a2e57-0 lfPCZT"><p class="sc-991ea11d-0 dpSOdn"><svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" focusable="false" height="2.4rem" width="2.4rem"><path fill-rule="evenodd" clip-rule="evenodd" d="M13.617 10.677c-.066.521-.549.893-1.128.822h-.869V9.463l.911-.014c.059-.008.12-.01.178-.008.254.01.49.119.662.307.172.187.26.43.25.742a.975.975 0 01-.004.187zm.49-1.605a1.938 1.938 0 00-1.655-.617l-1.337.015a.502.502 0 00-.495.5v3.029a.5.5 0 00.5.5l1.307-.004a1.956 1.956 0 002.183-1.694c.016-.127.019-.255.01-.326a1.937 1.937 0 00-.513-1.403z" fill="currentColor"></path><path fill-rule="evenodd" clip-rule="evenodd" d="M11.175 13.485a.5.5 0 00-.5.51l.06 3.385H9.59L9.48 7.5h3.024c1.03-.039 1.886.26 2.481.832.54.52.83 1.246.84 2.101 0 1.828-1.291 3.026-3.28 3.052h-1.37zm5.65-3.054v-.006c-.012-1.13-.41-2.104-1.147-2.813-.793-.762-1.9-1.152-3.19-1.112h-3.11a.92.92 0 00-.9.93l.116 10.455a.5.5 0 00.5.495h2.15a.502.502 0 00.5-.509l-.06-3.386h.866c2.557-.033 4.275-1.663 4.275-4.054z" fill="currentColor"></path><path fill-rule="evenodd" clip-rule="evenodd" d="M17.848 5.152C14.073 1.93 8.376 2.377 5.15 6.15a8.989 8.989 0 00-2 4.161c-.222 1.163-.197 2.41.071 3.707.203.984.893 2.254.923 2.307a.499.499 0 10.879-.478c-.007-.012-.648-1.192-.821-2.03-.242-1.17-.266-2.287-.07-3.32A8.001 8.001 0 015.912 6.8c2.866-3.353 7.93-3.75 11.286-.886 3.356 2.865 3.754 7.925.886 11.28a7.952 7.952 0 01-5.459 2.777 7.94 7.94 0 01-5.827-1.893.5.5 0 10-.65.761 8.943 8.943 0 006.555 2.13 8.948 8.948 0 006.143-3.127c3.225-3.773 2.778-9.465-.998-12.689z" fill="currentColor"></path></svg>0</p></li><li aria-label="Pets friendly" class="sc-72525a68-0 fbtxJR sc-e98a2e57-0 lfPCZT"><p class="sc-991ea11d-0 dpSOdn"><svg fill="none" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" focusable="false" height="2.4rem" width="2.4rem"><g fill="#3e4153"><path d="M12.52 9.46A.79.79 0 0012 9.3a.83.83 0 00-.6.26L7 14.1A3.55 3.55 0 007 19l.15.15a3.32 3.32 0 002.23.85 3.26 3.26 0 002.39-1l.22-.21.21.2.15.15A3.32 3.32 0 0017 19a3.52 3.52 0 000-4.92zm3.77 8.82a2.32 2.32 0 01-3.26.1l-.34-.33.75-.74a.5.5 0 00-.354-.854.51.51 0 00-.356.144l-1.13 1.14a.1.1 0 000 .05l-.5.49a2.32 2.32 0 01-3.26.1l-.1-.1a2.54 2.54 0 010-3.49L12 10.35l4.28 4.4a2.52 2.52 0 01.01 3.53zM9 9a2.5 2.5 0 100-5 2.5 2.5 0 000 5zm0-4a1.5 1.5 0 110 3 1.5 1.5 0 010-3zM15 9a2.5 2.5 0 100-5 2.5 2.5 0 000 5zm0-4a1.5 1.5 0 110 3 1.5 1.5 0 010-3zM8 11a2.5 2.5 0 10-2.5 2.5A2.51 2.51 0 008 11zm-2.5 1.5a1.5 1.5 0 110-3 1.5 1.5 0 010 3zM18.5 8.5A2.5 2.5 0 1021 11a2.51 2.51 0 00-2.5-2.5zm0 4a1.5 1.5 0 110-3 1.5 1.5 0 010 3z"></path></g></svg>Yes</p></li></ul></div></div></div>
'''

def extract_listings_from_div(soup):
    """Extract all listing information from the listing div elements on the page"""
    listings_data = []
    
    # Find all listing divs (main container divs that have listing-price-container)
    listing_divs = soup.find_all('div', {'data-testid': 'listing-price-container'})
    
    for listing_div in listing_divs:
        try:
            # Get parent div to access all listing info
            parent_div = listing_div.find_parent('div', recursive=True)
            while parent_div and not parent_div.get('class'):
                parent_div = parent_div.find_parent('div', recursive=True)
            
            # If we can't find proper parent, traverse up more intelligently
            current = listing_div
            for _ in range(10):  # Go up to 10 levels
                current = current.find_parent('div')
                if current and len(current.find_all('div', {'data-testid': 'listing-price-container'})) == 1:
                    parent_div = current
                    break
            
            if not parent_div:
                continue
            
            listing_info = {
                'title': 'N/A',
                'url': 'N/A',
                'location': 'N/A',
                'listing_id': 'N/A',
                'price': 'N/A',
                'bedrooms': 'N/A',
                'sqft': 'N/A',
                'description': 'N/A'
            }
            
            # Extract Price
            price_elem = parent_div.find('p', {'data-testid': 'listing-price'})
            if price_elem:
                listing_info['price'] = price_elem.get_text().strip()
            
            # Extract Title and URL
            title_link = parent_div.find('a', {'data-testid': 'listing-link'})
            if title_link:
                listing_info['title'] = title_link.get_text().strip()
                href = title_link.get('href', '')
                if href:
                    listing_info['url'] = href if href.startswith('http') else 'https://www.kijiji.ca' + href
                    # Extract listing ID from URL
                    id_match = re.search(r'/(\d+)$', href)
                    if id_match:
                        listing_info['listing_id'] = id_match.group(1)
            
            # Extract Location
            location_elem = parent_div.find('p', {'data-testid': 'listing-location'})
            if location_elem:
                listing_info['location'] = location_elem.get_text().strip()
            
            # Extract Description
            desc_elem = parent_div.find('p', {'data-testid': 'listing-description'})
            if desc_elem:
                listing_info['description'] = desc_elem.get_text().strip()[:200]
            
            # Extract Bedrooms - look for the attribute list with aria-label="Bedrooms"
            bedroom_li = parent_div.find('li', {'aria-label': 'Bedrooms'})
            if bedroom_li:
                bed_text = bedroom_li.get_text().strip()
                listing_info['bedrooms'] = f"{bed_text} bed"
            
            # Extract Square Footage - look for sqft in the attribute list
            # Search through all list items for square footage data
            all_lis = parent_div.find_all('li', {'aria-label': True})
            for li_elem in all_lis:
                aria_label = li_elem.get('aria-label', '').lower()
                if 'sqft' in aria_label or 'sq' in aria_label or 'square' in aria_label:
                    sqft_text = li_elem.get_text().strip()
                    if sqft_text:
                        listing_info['sqft'] = sqft_text
                        break
            
            listings_data.append(listing_info)
            
        except Exception as e:
            continue
    
    return listings_data

# Get number of pages from user
while True:
    try:
        num_pages = int(input("How many pages do you want to scrape? (1-561): "))
        if 1 <= num_pages <= 561:
            break
        print("Please enter a number between 1 and 561")
    except ValueError:
        print("Please enter a valid number")

print(f"\nScraping {num_pages} page(s)...\n")

# Check if CSV already exists
csv_file = 'listings.csv'
file_exists = os.path.exists(csv_file)

# Collect all listings from all pages
all_listings = []
total_listings = 0

for page_num in range(1, num_pages + 1):
    # Construct URL based on page number
    if page_num == 1:
        url = BASE_URL
    else:
        url = PAGE_URL_TEMPLATE.format(page_num=page_num)
    
    print(f"[Page {page_num}] Fetching...")
    print(f"   URL: {url}")
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        print(f"   [OK] Status: {response.status_code}")
        print(f"   [INFO] Page size: {len(response.text)} bytes")
    except Exception as e:
        print(f"   [ERROR] Failed: {e}")
        continue
    
    # Parse with BeautifulSoup
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # Extract listings directly from div elements
    listings_data = extract_listings_from_div(soup)
    
    print(f"   [OK] Found {len(listings_data)} listings on page {page_num}\n")
    all_listings.extend(listings_data)
    total_listings += len(listings_data)
    
    # Add delay between page requests to be respectful
    if page_num < num_pages:
        time.sleep(2)


# Save to CSV (append mode)
if all_listings:
    df_new = pd.DataFrame(all_listings)
    
    # Check if file exists and load existing data
    if file_exists:
        df_existing = pd.read_csv(csv_file)
        # Remove duplicates based on listing_id
        df_new = df_new[~df_new['listing_id'].isin(df_existing['listing_id'])]
        
        if len(df_new) > 0:
            df_combined = pd.concat([df_existing, df_new], ignore_index=True)
            df_combined.to_csv(csv_file, index=False)
            print("=" * 80)
            print(f"[OK] Extracted {len(df_new)} new listings")
            print(f"[INFO] Total listings in CSV: {len(df_combined)}")
            print("=" * 80 + "\n")
            print("NEW LISTINGS ADDED:\n")
            for idx, listing in enumerate(df_new.head(10).itertuples(), 1):
                print(f"{idx}. {listing.title[:60]}...")
                print(f"   Location: {listing.location}")
                print(f"   Price: {listing.price}")
                print(f"   Bedrooms: {listing.bedrooms}")
            if len(df_new) > 10:
                print(f"\n   ... and {len(df_new) - 10} more listings")
        else:
            print("\nNo new listings to add (all listings already in CSV)")
    else:
        df_new.to_csv(csv_file, index=False)
        print("=" * 80)
        print(f"[OK] Extracted {len(df_new)} listings and saved to listings.csv")
        print("=" * 80 + "\n")
        print("SAMPLE LISTINGS:\n")
        for idx, listing in enumerate(df_new.head(10).itertuples(), 1):
            print(f"{idx}. {listing.title[:60]}...")
            print(f"   Location: {listing.location}")
            print(f"   Price: {listing.price}")
            print(f"   Bedrooms: {listing.bedrooms}")
        if len(df_new) > 10:
            print(f"\n   ... and {len(df_new) - 10} more listings")
else:
    print("No listings extracted")

