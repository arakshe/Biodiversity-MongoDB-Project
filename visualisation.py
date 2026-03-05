import matplotlib.pyplot as plt
from mongo_api import get_localized_species_partners

raw = get_localized_species_partners(
    primary_filter={},
    partner_filter={},
    limit=20000
)

desired_points = 30
seen_coords = set()
data = []

for d in raw:
    if d["primaryCommonName"] == d["partnerCommonName"]:
        continue

    coord = (d["latBin"], d["lonBin"])

    if coord in seen_coords:
        continue

    seen_coords.add(coord)
    data.append(d)

    if len(data) == desired_points:
        break

print(f"Plotted {len(data)} unique coordinates.")


plt.figure(figsize=(12, 7))

xmin, xmax = -125, -66
ymin, ymax = 24, 50

plt.xlim(xmin, xmax)
plt.ylim(ymin, ymax)

plt.gca().set_facecolor("#eef5f9")

plt.plot([xmin, xmax], [ymin, ymin])
plt.plot([xmin, xmax], [ymax, ymax])
plt.plot([xmin, xmin], [ymin, ymax])
plt.plot([xmax, xmax], [ymin, ymax])


for i, d in enumerate(data):
    x = d["lonBin"]
    y = d["latBin"]
    label = f"{d['primaryCommonName']} ↔ {d['partnerCommonName']}"

    plt.scatter(x, y)

    dx = 0.3 + 0.1 * (i % 3)  #ChatGPT used for this part
    dy = 0.3 + 0.1 * ((i // 3) % 3)

    plt.text(x + dx, y + dy, label, fontsize=8)

plt.title("Localized Species Partner Pairs Across the US")
plt.xlabel("Longitude")
plt.ylabel("Latitude")
plt.grid(True)

plt.tight_layout()
plt.show()