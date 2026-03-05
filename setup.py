import json, time, requests

def fetch_gbif_us(total=1200, limit=300):
    all_results = []
    for offset in range(0, total, limit):
        url = f"https://api.gbif.org/v1/occurrence/search?country=US&limit={limit}&offset={offset}"
        resp = requests.get(url, timeout=30).json()
        all_results.extend(resp.get("results", []))
        time.sleep(0.2)
    return all_results

records = fetch_gbif_us(total=1200)

with open("gbif_us_occurrences.json", "w") as f:
    json.dump(records, f)

print("Downloaded:", len(records))
print("Example keys:", list(records[0].keys())[:15])