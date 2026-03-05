from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017/")
db = client["biodiversity"]
collection = db["observations"]


#first function
def get_top_groups_by_observations(group_field, n=5):
    """
    Returns top n values of a given field by observation count.

    """

    pipeline = [
        {
            "$match": {
                group_field: {"$exists": True, "$ne": None}
            }
        },
        {
            "$group": {
                "_id": f"${group_field}",
                "count": {"$sum": 1}
            }
        },
        {"$sort": {"count": -1}},
        {"$limit": n}
    ]

    results = list(collection.aggregate(pipeline))

    return [
        {group_field: r["_id"], "count": r["count"]}
        for r in results
    ]

#testing
'''
if __name__ == "__main__":

    print("\nTop States:")
    print(get_top_groups_by_observations("stateProvince", 5))

    print("\nTop Species:")
    print(get_top_groups_by_observations("species", 10))

    print("\nTop Classes:")
    print(get_top_groups_by_observations("class", 5))
'''

#second function
def get_localized_species_partners(primary_filter=None,
                                   partner_filter=None,
                                   limit=20):
    """
    Returns localized species partner pairs using COMMON NAMES.

    If fallback_to_scientific=False (default):
      - ONLY uses vernacularName / acceptedVernacularName
      - Drops observations with no common name available

    Output:
    [
      { primaryCommonName, partnerCommonName, latBin, lonBin, count }
    ]
    """

    primary_filter = primary_filter or {}
    partner_filter = partner_filter or {}

    def build_filter(alias, filt):
        if not filt:
            return True
        return {
            "$and": [
                {"$eq": [f"$${alias}.{k}", v]}
                for k, v in filt.items()
            ]
        }

    pipeline = [

        # usable records
        {
            "$match": {
                "decimalLatitude": {"$ne": None},
                "decimalLongitude": {"$ne": None},
                "species": {"$ne": None}
            }
        },

        # coordinate binning
        {
            "$project": {
                "latBin": {
                    "$round": [{"$toDouble": "$decimalLatitude"}, 1]
                },
                "lonBin": {
                    "$round": [{"$toDouble": "$decimalLongitude"}, 1]
                },
                "fullDoc": "$$ROOT"
            }
        },

        {
            "$group": {
                "_id": {"lat": "$latBin", "lon": "$lonBin"},
                "records": {"$push": "$fullDoc"}
            }
        },

        {
            "$project": {
                "latBin": "$_id.lat",
                "lonBin": "$_id.lon",

                # PRIMARY species
                "primarySpecies": {
                    "$setUnion": [{
                        "$map": {
                            "input": {
                                "$filter": {
                                    "input": "$records",
                                    "as": "r",
                                    "cond": build_filter("r",
                                                         primary_filter)
                                }
                            },
                            "as": "p",
                            "in": {
                                "$ifNull": [
                                    {
                                        "$ifNull": [
                                            "$$p.vernacularName",
                                            "$$p.acceptedVernacularName"
                                        ]
                                    },
                                    "$$p.species"
                                ]
                            }
                        }
                    }, []]
                },

                # PARTNER species
                "partnerSpecies": {
                    "$setUnion": [{
                        "$map": {
                            "input": {
                                "$filter": {
                                    "input": "$records",
                                    "as": "r",
                                    "cond": build_filter("r",
                                                         partner_filter)
                                }
                            },
                            "as": "q",
                            "in": {
                                "$ifNull": [
                                    {
                                        "$ifNull": [
                                            "$$q.vernacularName",
                                            "$$q.acceptedVernacularName"
                                        ]
                                    },
                                    "$$q.species"
                                ]
                            }
                        }
                    }, []]
                }
            }
        },

        {"$match": {
            "primarySpecies": {"$ne": []},
            "partnerSpecies": {"$ne": []}
        }},

        {"$unwind": "$primarySpecies"},
        {"$unwind": "$partnerSpecies"},

        # prevent identical pairing
        {
            "$match": {
                "$expr": {
                    "$ne": ["$primarySpecies",
                            "$partnerSpecies"]
                }
            }
        },

        {
            "$group": {
                "_id": {
                    "primary": "$primarySpecies",
                    "partner": "$partnerSpecies",
                    "lat": "$latBin",
                    "lon": "$lonBin"
                },
                "count": {"$sum": 1}
            }
        },

        {"$sort": {"count": -1}},
        {"$limit": limit},

        {
            "$project": {
                "_id": 0,
                "primaryCommonName": "$_id.primary",
                "partnerCommonName": "$_id.partner",
                "latBin": "$_id.lat",
                "lonBin": "$_id.lon",
                "count": 1
            }
        }
    ]
    return list(collection.aggregate(pipeline))


#function 3
def get_regionally_concentrated_genera(
    taxonomic_filter,
    lat_min,
    lat_max,
    lon_min=None,
    lon_max=None,
    min_observations=3,
    limit=10
):
    """
    Identifies genera within a selected taxonomic group that show
    high proportional occurrence within a specified geographic band.

    This function is not climate-specific.
    """

    match_stage = {
        "$match": {
            **taxonomic_filter,
            "genus": {"$ne": None},
            "decimalLatitude": {"$ne": None}
        }
    }

    if lon_min is not None and lon_max is not None:
        match_stage["$match"]["decimalLongitude"] = {"$ne": None}

    region_conditions = [
        {"$gte": ["$decimalLatitude", lat_min]},
        {"$lte": ["$decimalLatitude", lat_max]}
    ]

    if lon_min is not None and lon_max is not None:
        region_conditions.extend([
            {"$gte": ["$decimalLongitude", lon_min]},
            {"$lte": ["$decimalLongitude", lon_max]}
        ])

    pipeline = [
        match_stage,
        {
            "$group": {
                "_id": "$genus",
                "totalObs": {"$sum": 1},
                "regionObs": {
                    "$sum": {
                        "$cond": [
                            {"$and": region_conditions},
                            1,
                            0
                        ]
                    }
                }
            }
        },
        {
            "$match": {"totalObs": {"$gte": min_observations}}
        },
        {
            "$project": {
                "genus": "$_id",
                "totalObs": 1,
                "regionObs": 1,
                "regionConcentrationRatio": {
                    "$divide": ["$regionObs", "$totalObs"]
                }
            }
        },
        {"$sort": {"regionConcentrationRatio": -1}},
        {"$limit": limit}
    ]

    return list(collection.aggregate(pipeline))

results = get_regionally_concentrated_genera(
    taxonomic_filter={"kingdom": "Plantae"},
    lat_min=28,
    lat_max=40,
    lon_min=-124,
    lon_max=-103,
    min_observations=3,
    limit=10
)
'''
print(results)
'''

#4th function
def get_states_by_biodiversity(n=5, kingdom=None):
    """
    Returns states with highest biodiversity
    based on number of unique species.

    """

    match_stage = {
        "stateProvince": {"$exists": True, "$ne": None},
        "species": {"$exists": True, "$ne": None}
    }

    if kingdom:
        match_stage["kingdom"] = kingdom

    pipeline = [
        {
            "$match": match_stage
        },
        {
            "$group": {
                "_id": "$stateProvince",
                "uniqueSpecies": {"$addToSet": "$species"}
            }
        },
        {
            "$project": {
                "biodiversityCount": {"$size": "$uniqueSpecies"}
            }
        },
        {
            "$sort": {"biodiversityCount": -1}
        },
        {
            "$limit": n
        }
    ]

    results = list(collection.aggregate(pipeline))

    return [
        {
            "state": r["_id"],
            "biodiversityCount": r["biodiversityCount"]
        }
        for r in results
    ]
'''
print("\nTop Biodiverse States:")
print(get_states_by_biodiversity(5))

print("\nPlant Biodiversity:")
print(get_states_by_biodiversity(5, kingdom="Plantae"))
'''

#ChatGPT used for help with troubleshooting