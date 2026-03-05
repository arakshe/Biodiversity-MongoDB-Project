from mongo_api import (
    get_top_groups_by_observations,
    get_states_by_biodiversity,
    get_regionally_concentrated_genera,
    get_localized_species_partners
)

# Call API methods
top_states = get_top_groups_by_observations(
    "stateProvince", 5
)

print("Top States:")
print(top_states)


biodiversity = get_states_by_biodiversity(5)
print("\nBiodiversity:")
print(biodiversity)


plants_region = get_regionally_concentrated_genera(
    taxonomic_filter={"kingdom": "Plantae"},
    lat_min=28,
    lat_max=40,
    lon_min=-124,
    lon_max=-103
)

print("\nRegional Plants:")
print(plants_region)

pairs = get_localized_species_partners(
    primary_filter={"kingdom": "Plantae"},
    partner_filter={"class": "Insecta"},
    limit=15
)

print(pairs)
