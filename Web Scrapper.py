import requests
from bs4 import BeautifulSoup
import csv
import time
import re

base_url = "https://www.mubawab.tn/fr/sc/appartements-a-louer:tw:70027,70486,70763,72978,74021,74311,74324,74407,74564,74574,74575,74585,74589,74595,74598,74615,74618,74621,74622,74630,74631,74633,74639,74646,74648,74650,74653,74676,74686,74777,74779,74825,74885,74939,74940,74941,74942,75063,75145,75179,75438,75440,75748,75791,76000,76002,76008,76009,76010,76011,76049,76055,95322,95364,95365"
total_pages = 47 

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
}

listing_container_class = "listingBox"  # verify in dev tools


def clean_text(value):
    """Collapse newlines/tabs/multiple spaces into a single space, or return None."""
    if value is None:
        return None
    value = re.sub(r"\s+", " ", value).strip()
    return value if value else None


all_results = []

for page in range(1, total_pages + 1):
    # Page 1 has no ":p:1" suffix, page 2+ does
    if page == 1:
        url = base_url
    else:
        url = f"{base_url}:p:{page}"

    print(f"Scraping page {page}/{total_pages}: {url}")

    try:
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"  Failed to fetch page {page}: {e}")
        continue

    soup = BeautifulSoup(response.text, "html.parser")
    listings = soup.find_all("div", class_=listing_container_class)

    if not listings:
        print(f"  No listings found on page {page} — stopping early.")
        break

    for listing in listings:
        data = {}

        # --- Name / Title ---
        title_tag = listing.find("h2", class_="listingTit")
        if title_tag and title_tag.find("a"):
            data["name"] = clean_text(title_tag.find("a").get_text())
        else:
            data["name"] = None

        # --- Price ---
        price_tag = listing.find("span", class_="priceTag")
        data["price"] = clean_text(price_tag.get_text()) if price_tag else None

        # --- Location ---
        location_span = listing.find("span", class_="listingH3")
        data["location"] = clean_text(location_span.get_text()) if location_span else None

        # --- Features: size, pieces, bedrooms, bathrooms ---
        feature_divs = listing.find_all("div", class_="adDetailFeature")

        data["size"] = None
        data["pieces"] = None
        data["bedrooms"] = None
        data["bathrooms"] = None

        for feature in feature_divs:
            icon = feature.find("i")
            span = feature.find("span")
            if not icon or not span:
                continue

            icon_classes = icon.get("class", [])
            value = clean_text(span.get_text())

            if "icon-triangle" in icon_classes:
                data["size"] = value
            elif "icon-bed" in icon_classes:
                data["bedrooms"] = value
            elif "icon-bath" in icon_classes:
                data["bathrooms"] = value
            else:
                data["pieces"] = value

        all_results.append(data)

    time.sleep(0.5)

# --- Save to CSV ---
with open("Mubawab.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["name", "price", "location", "size", "pieces", "bedrooms", "bathrooms"],
        quoting=csv.QUOTE_MINIMAL,
    )
    writer.writeheader()
    writer.writerows(all_results)

print(f"\nDone. Extracted {len(all_results)} listings total across {page} page(s).")