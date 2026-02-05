

import json
import re
import time
import tls_client


import os

OUTPUT_DIR = "cars"
os.makedirs(OUTPUT_DIR, exist_ok=True)


# ---------------- CONFIG ----------------

DATA_FILE = "cars_results.json"
COOKIES_FILE = "cookies.json"
DELAY_SECONDS = 1.5
MAX_RETRIES = 3

HEADERS = {
    "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "accept-language": "en-US,en;q=0.9",
    "cache-control": "max-age=0",
    "sec-ch-ua": '"Not:A-Brand";v="8", "Chromium";v="144", "Google Chrome";v="144"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
    "sec-fetch-dest": "document",
    "sec-fetch-mode": "navigate",
    "sec-fetch-site": "none",
    "sec-fetch-user": "?1",
    "upgrade-insecure-requests": "1",
    "user-agent":
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/144.0.0.0 Safari/537.36"
}

SCRIPT_RE = re.compile(
    r'<script[^>]+id="CarsWeb\.VehicleDetailController\.show"[^>]*>\s*(\{.*?\})\s*</script>',
    re.DOTALL
)

# ---------------- HELPERS ----------------

# def load_listing_ids():
#     with open(DATA_FILE, "r", encoding="utf-8") as f:
#         data = json.load(f)

#     return [
#         r["listingId"]
#         for r in data.get("data", {})
#                    .get("srpSearch", {})
#                    .get("results", [])
#         if r.get("listingId")
#     ]

def load_listing_ids():
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    listing_ids = []

    for item in data:
        if not isinstance(item, dict):
            continue
        lid = item.get("listingId")
        if lid:
            listing_ids.append(lid)

    return listing_ids



def load_cookies():
    with open(COOKIES_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def make_session(cookies):
    session = tls_client.Session(
        client_identifier="chrome_144",
        random_tls_extension_order=True
    )

    for c in cookies:
        session.cookies.set(
            name=c["name"],
            value=c["value"],
            domain=c.get("domain", ".cars.com"),
            path="/"
        )

    return session


def fetch_with_retry(url, headers, cookies):
    last_error = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            session = make_session(cookies)
            return session.get(url, headers=headers)
        except Exception as e:
            last_error = e
            if "INTERNAL_ERROR" in str(e) and attempt < MAX_RETRIES:
                time.sleep(1.5 * attempt)
                continue
            break

    raise last_error


# ---------------- MAIN ----------------

def main():
    listing_ids = load_listing_ids()
    cookies = load_cookies()

    print(f"Total listings: {len(listing_ids)}")

    for listing_id in listing_ids:
        url = f"https://www.cars.com/vehicledetail/{listing_id}/"
        print(f"Fetching {listing_id}")

        try:
            res = fetch_with_retry(url, HEADERS, cookies)
            print("status:", res.status_code)

            match = SCRIPT_RE.search(res.text)
            if not match:
                print("JSON not found", listing_id)
                continue

            data = json.loads(match.group(1))
            file_path = os.path.join("cars", f"{listing_id}.json")
            with open(file_path, "w", encoding="utf-8") as f:
                 json.dump(data, f, indent=2)

            print(f"Saved {listing_id}")

        except Exception as e:
            print(f"Error {listing_id}", str(e))

        time.sleep(DELAY_SECONDS)


if __name__ == "__main__":
    main()
