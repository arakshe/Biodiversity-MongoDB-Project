from pymongo import MongoClient
import json

client = MongoClient("mongodb://localhost:27017/")
db = client["biodiversity"]
col = db["observations"]

col.drop()

with open("gbif_us_occurrences.json") as f:
    records = json.load(f)

col.insert_many(records)
print("Inserted:", col.count_documents({}))

print("Sample doc:")
print(col.find_one({}, {"_id": 0, "species": 1, "scientificName": 1, "stateProvince": 1, "year": 1}))