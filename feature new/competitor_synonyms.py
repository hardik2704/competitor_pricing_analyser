"""
competitor_synonyms.py
======================
Maps every RentBasket product (by id) to the EXACT search terms, URL slugs,
and category paths that each competitor uses on their own website.

This is the "Rosetta Stone" between RentBasket's catalogue and how the four
competitors label the same physical product. browser-use / Playwright uses
these to navigate directly to the correct product listing page.

Structure per product_id:
    {
        "rentomojo": {
            "search_query": str,        # typed into competitor search bar
            "url_slug": str | None,     # direct URL fragment if known
            "category_path": list[str], # nav breadcrumb to reach listing
            "filters": dict,            # size/type filter values to apply
            "min_match_score": float,   # 0-1, below this score reject match
        },
        "furlenco": { ... },
        "rentickle": { ... },
        "cityfurnish": { ... },
    }

Add `None` for any key that is not applicable to a competitor.
"""

from typing import Optional

# ─────────────────────────────────────────────────────────────
# COMPETITOR BASE URLS
# ─────────────────────────────────────────────────────────────
COMPETITOR_BASES = {
    "rentomojo": "https://www.rentomojo.com",
    "furlenco":  "https://www.furlenco.com",
    "rentickle": "https://www.rentickle.com",
    "cityfurnish": "https://www.cityfurnish.com",
}

# ─────────────────────────────────────────────────────────────
# DURATION MAP  (RentBasket duration int → each competitor's label)
# ─────────────────────────────────────────────────────────────
# RentBasket durations: 3, 6, 9, 12 months (plus short-term day modes)
DURATION_LABEL_MAP = {
    "rentomojo": {3: "3 months", 6: "6 months", 9: "9 months", 12: "12 months"},
    "furlenco":  {3: "3m",       6: "6m",       9: "9m",       12: "12m"},
    "rentickle": {3: "3",        6: "6",         9: "9",        12: "12"},
    "cityfurnish":{3: "3",       6: "6",         9: "9",        12: "12"},
}

# ─────────────────────────────────────────────────────────────
# PRODUCT SYNONYM MAP   product_id → competitor search configs
# ─────────────────────────────────────────────────────────────
COMPETITOR_SYNONYMS: dict[int, dict] = {

    # ── GEYSERS ──────────────────────────────────────────────
    10: {  # Geyser 20 Ltr
        "rentomojo":   {"search_query": "geyser 20 litre", "url_slug": "/appliances/geyser", "category_path": ["Appliances", "Geyser"], "filters": {"capacity": "20L"}, "min_match_score": 0.80},
        "furlenco":    {"search_query": "water heater 20 litre", "url_slug": None, "category_path": ["Appliances", "Geyser"], "filters": {}, "min_match_score": 0.75},
        "rentickle":   {"search_query": "geyser 20l", "url_slug": "/products/geyser", "category_path": ["Electronics", "Geyser"], "filters": {}, "min_match_score": 0.75},
        "cityfurnish": {"search_query": "geyser 20 liter", "url_slug": "/geyser", "category_path": ["Appliances", "Geyser"], "filters": {}, "min_match_score": 0.75},
    },
    1010: {  # Geyser 6 Ltr
        "rentomojo":   {"search_query": "geyser 6 litre instant", "url_slug": "/appliances/geyser", "category_path": ["Appliances", "Geyser"], "filters": {"capacity": "6L"}, "min_match_score": 0.80},
        "furlenco":    {"search_query": "instant water heater 6 litre", "url_slug": None, "category_path": ["Appliances", "Geyser"], "filters": {}, "min_match_score": 0.75},
        "rentickle":   {"search_query": "geyser 6l instant", "url_slug": "/products/geyser", "category_path": ["Electronics", "Geyser"], "filters": {}, "min_match_score": 0.75},
        "cityfurnish": {"search_query": "geyser 6 liter", "url_slug": "/geyser", "category_path": ["Appliances", "Geyser"], "filters": {}, "min_match_score": 0.75},
    },

    # ── FRIDGES ──────────────────────────────────────────────
    11: {  # Fridge 190 Ltr (single door)
        "rentomojo":   {"search_query": "refrigerator 190 litre single door", "url_slug": "/appliances/refrigerator", "category_path": ["Appliances", "Refrigerator"], "filters": {"type": "single door", "capacity": "190L"}, "min_match_score": 0.80},
        "furlenco":    {"search_query": "fridge single door 190", "url_slug": None, "category_path": ["Appliances", "Refrigerator"], "filters": {"door": "single"}, "min_match_score": 0.78},
        "rentickle":   {"search_query": "fridge 190 litre", "url_slug": "/products/fridge", "category_path": ["Electronics", "Refrigerator"], "filters": {}, "min_match_score": 0.75},
        "cityfurnish": {"search_query": "single door refrigerator 190", "url_slug": "/refrigerator", "category_path": ["Appliances", "Refrigerator"], "filters": {}, "min_match_score": 0.75},
    },
    36: {  # Double Door Fridge
        "rentomojo":   {"search_query": "refrigerator double door", "url_slug": "/appliances/refrigerator", "category_path": ["Appliances", "Refrigerator"], "filters": {"type": "double door"}, "min_match_score": 0.80},
        "furlenco":    {"search_query": "fridge double door", "url_slug": None, "category_path": ["Appliances", "Refrigerator"], "filters": {"door": "double"}, "min_match_score": 0.78},
        "rentickle":   {"search_query": "double door fridge", "url_slug": "/products/fridge", "category_path": ["Electronics", "Refrigerator"], "filters": {}, "min_match_score": 0.75},
        "cityfurnish": {"search_query": "double door refrigerator", "url_slug": "/refrigerator", "category_path": ["Appliances", "Refrigerator"], "filters": {}, "min_match_score": 0.75},
    },

    # ── TELEVISIONS ──────────────────────────────────────────
    12: {  # SMART LED 32"
        "rentomojo":   {"search_query": "smart tv 32 inch led", "url_slug": "/electronics/tv", "category_path": ["Electronics", "TV"], "filters": {"size": "32"}, "min_match_score": 0.85},
        "furlenco":    {"search_query": "smart tv 32 inch", "url_slug": None, "category_path": ["Electronics", "TV & Entertainment"], "filters": {"size": "32"}, "min_match_score": 0.82},
        "rentickle":   {"search_query": "32 inch smart tv", "url_slug": "/products/tv", "category_path": ["Electronics", "Television"], "filters": {}, "min_match_score": 0.80},
        "cityfurnish": {"search_query": "led tv 32 inch smart", "url_slug": "/tv", "category_path": ["Electronics", "TV"], "filters": {}, "min_match_score": 0.80},
    },
    50: {  # SMART LED 40
        "rentomojo":   {"search_query": "smart tv 40 inch led", "url_slug": "/electronics/tv", "category_path": ["Electronics", "TV"], "filters": {"size": "40"}, "min_match_score": 0.85},
        "furlenco":    {"search_query": "smart tv 40 inch", "url_slug": None, "category_path": ["Electronics", "TV & Entertainment"], "filters": {"size": "40"}, "min_match_score": 0.82},
        "rentickle":   {"search_query": "40 inch smart tv", "url_slug": "/products/tv", "category_path": ["Electronics", "Television"], "filters": {}, "min_match_score": 0.80},
        "cityfurnish": {"search_query": "led tv 40 inch smart", "url_slug": "/tv", "category_path": ["Electronics", "TV"], "filters": {}, "min_match_score": 0.80},
    },
    1008: {  # SMART LED 43"
        "rentomojo":   {"search_query": "smart tv 43 inch led", "url_slug": "/electronics/tv", "category_path": ["Electronics", "TV"], "filters": {"size": "43"}, "min_match_score": 0.85},
        "furlenco":    {"search_query": "smart tv 43 inch", "url_slug": None, "category_path": ["Electronics", "TV & Entertainment"], "filters": {"size": "43"}, "min_match_score": 0.82},
        "rentickle":   {"search_query": "43 inch smart tv", "url_slug": "/products/tv", "category_path": ["Electronics", "Television"], "filters": {}, "min_match_score": 0.80},
        "cityfurnish": {"search_query": "led tv 43 inch smart", "url_slug": "/tv", "category_path": ["Electronics", "TV"], "filters": {}, "min_match_score": 0.80},
    },
    1011: {  # SMART LED 48"
        "rentomojo":   {"search_query": "smart tv 48 inch led", "url_slug": "/electronics/tv", "category_path": ["Electronics", "TV"], "filters": {"size": "48"}, "min_match_score": 0.83},
        "furlenco":    {"search_query": "smart tv 50 inch", "url_slug": None, "category_path": ["Electronics", "TV & Entertainment"], "filters": {"size": "50"}, "min_match_score": 0.75},  # competitors often skip 48, go to 50
        "rentickle":   {"search_query": "48 inch smart tv", "url_slug": "/products/tv", "category_path": ["Electronics", "Television"], "filters": {}, "min_match_score": 0.78},
        "cityfurnish": {"search_query": "led tv 48 inch smart", "url_slug": "/tv", "category_path": ["Electronics", "TV"], "filters": {}, "min_match_score": 0.78},
    },

    # ── WASHING MACHINES ─────────────────────────────────────
    13: {  # Fully Automatic Washing Machine
        "rentomojo":   {"search_query": "washing machine fully automatic top load", "url_slug": "/appliances/washing-machine", "category_path": ["Appliances", "Washing Machine"], "filters": {"type": "fully automatic"}, "min_match_score": 0.82},
        "furlenco":    {"search_query": "fully automatic washing machine", "url_slug": None, "category_path": ["Appliances", "Washing Machine"], "filters": {"type": "fully automatic"}, "min_match_score": 0.82},
        "rentickle":   {"search_query": "fully automatic washing machine", "url_slug": "/products/washing-machine", "category_path": ["Electronics", "Washing Machine"], "filters": {}, "min_match_score": 0.80},
        "cityfurnish": {"search_query": "automatic washing machine top load", "url_slug": "/washing-machine", "category_path": ["Appliances", "Washing Machine"], "filters": {}, "min_match_score": 0.80},
    },
    37: {  # Semi Automatic Washing Machine
        "rentomojo":   {"search_query": "washing machine semi automatic", "url_slug": "/appliances/washing-machine", "category_path": ["Appliances", "Washing Machine"], "filters": {"type": "semi automatic"}, "min_match_score": 0.82},
        "furlenco":    {"search_query": "semi automatic washing machine", "url_slug": None, "category_path": ["Appliances", "Washing Machine"], "filters": {"type": "semi automatic"}, "min_match_score": 0.80},
        "rentickle":   {"search_query": "semi automatic washing machine", "url_slug": "/products/washing-machine", "category_path": ["Electronics", "Washing Machine"], "filters": {}, "min_match_score": 0.80},
        "cityfurnish": {"search_query": "semi automatic washing machine twin tub", "url_slug": "/washing-machine", "category_path": ["Appliances", "Washing Machine"], "filters": {}, "min_match_score": 0.78},
    },

    # ── AIR CONDITIONERS ─────────────────────────────────────
    14: {  # Window AC
        "rentomojo":   {"search_query": "window ac air conditioner", "url_slug": "/appliances/air-conditioner", "category_path": ["Appliances", "Air Conditioner"], "filters": {"type": "window"}, "min_match_score": 0.85},
        "furlenco":    {"search_query": "window air conditioner", "url_slug": None, "category_path": ["Appliances", "AC"], "filters": {"type": "window"}, "min_match_score": 0.82},
        "rentickle":   {"search_query": "window ac", "url_slug": "/products/ac", "category_path": ["Electronics", "AC"], "filters": {}, "min_match_score": 0.82},
        "cityfurnish": {"search_query": "window air conditioner", "url_slug": "/ac", "category_path": ["Appliances", "AC"], "filters": {}, "min_match_score": 0.82},
    },
    60: {  # Split AC 1.5 Ton
        "rentomojo":   {"search_query": "split ac 1.5 ton inverter", "url_slug": "/appliances/air-conditioner", "category_path": ["Appliances", "Air Conditioner"], "filters": {"type": "split", "ton": "1.5"}, "min_match_score": 0.87},
        "furlenco":    {"search_query": "split ac 1.5 ton", "url_slug": None, "category_path": ["Appliances", "AC"], "filters": {"type": "split", "ton": "1.5"}, "min_match_score": 0.85},
        "rentickle":   {"search_query": "split ac 1.5 ton", "url_slug": "/products/ac", "category_path": ["Electronics", "AC"], "filters": {}, "min_match_score": 0.85},
        "cityfurnish": {"search_query": "1.5 ton split air conditioner", "url_slug": "/ac", "category_path": ["Appliances", "AC"], "filters": {}, "min_match_score": 0.85},
    },

    # ── WATER PURIFIERS ──────────────────────────────────────
    15: {  # Water Purifier
        "rentomojo":   {"search_query": "water purifier ro uv", "url_slug": "/appliances/water-purifier", "category_path": ["Appliances", "Water Purifier"], "filters": {}, "min_match_score": 0.80},
        "furlenco":    {"search_query": "water purifier ro", "url_slug": None, "category_path": ["Appliances", "Water Purifier"], "filters": {}, "min_match_score": 0.78},
        "rentickle":   {"search_query": "water purifier", "url_slug": "/products/water-purifier", "category_path": ["Electronics", "Water Purifier"], "filters": {}, "min_match_score": 0.78},
        "cityfurnish": {"search_query": "ro water purifier", "url_slug": "/water-purifier", "category_path": ["Appliances", "Water Purifier"], "filters": {}, "min_match_score": 0.78},
    },
    1046: {  # Water Purifier UTC
        "rentomojo":   {"search_query": "water purifier under counter utc", "url_slug": "/appliances/water-purifier", "category_path": ["Appliances", "Water Purifier"], "filters": {}, "min_match_score": 0.75},
        "furlenco":    {"search_query": "premium water purifier", "url_slug": None, "category_path": ["Appliances", "Water Purifier"], "filters": {}, "min_match_score": 0.70},
        "rentickle":   {"search_query": "water purifier utc", "url_slug": "/products/water-purifier", "category_path": ["Electronics", "Water Purifier"], "filters": {}, "min_match_score": 0.72},
        "cityfurnish": {"search_query": "water purifier premium", "url_slug": "/water-purifier", "category_path": ["Appliances", "Water Purifier"], "filters": {}, "min_match_score": 0.70},
    },

    # ── MICROWAVE ────────────────────────────────────────────
    16: {  # Microwave Solo 20Ltr
        "rentomojo":   {"search_query": "microwave solo 20 litre", "url_slug": "/appliances/microwave", "category_path": ["Appliances", "Microwave"], "filters": {"type": "solo", "capacity": "20L"}, "min_match_score": 0.80},
        "furlenco":    {"search_query": "solo microwave 20 litre", "url_slug": None, "category_path": ["Appliances", "Microwave"], "filters": {}, "min_match_score": 0.78},
        "rentickle":   {"search_query": "microwave oven 20 litre", "url_slug": "/products/microwave", "category_path": ["Electronics", "Microwave"], "filters": {}, "min_match_score": 0.78},
        "cityfurnish": {"search_query": "microwave solo 20l", "url_slug": "/microwave", "category_path": ["Appliances", "Microwave"], "filters": {}, "min_match_score": 0.78},
    },

    # ── BEDS ─────────────────────────────────────────────────
    17: {  # Double Bed King Non-Storage Basic
        "rentomojo":   {"search_query": "double bed king size without storage", "url_slug": "/furniture/bed", "category_path": ["Furniture", "Beds"], "filters": {"size": "king", "storage": "no"}, "min_match_score": 0.78},
        "furlenco":    {"search_query": "king bed no storage", "url_slug": None, "category_path": ["Furniture", "Beds"], "filters": {"size": "king", "storage": "without storage"}, "min_match_score": 0.75},
        "rentickle":   {"search_query": "king size double bed non storage", "url_slug": "/products/bed", "category_path": ["Furniture", "Bed"], "filters": {}, "min_match_score": 0.75},
        "cityfurnish": {"search_query": "double bed king without storage", "url_slug": "/bed", "category_path": ["Furniture", "Bed"], "filters": {}, "min_match_score": 0.75},
    },
    1017: {  # Double Bed Queen Non-Storage Basic
        "rentomojo":   {"search_query": "double bed queen size without storage", "url_slug": "/furniture/bed", "category_path": ["Furniture", "Beds"], "filters": {"size": "queen", "storage": "no"}, "min_match_score": 0.78},
        "furlenco":    {"search_query": "queen bed no storage", "url_slug": None, "category_path": ["Furniture", "Beds"], "filters": {"size": "queen", "storage": "without storage"}, "min_match_score": 0.75},
        "rentickle":   {"search_query": "queen size double bed non storage", "url_slug": "/products/bed", "category_path": ["Furniture", "Bed"], "filters": {}, "min_match_score": 0.75},
        "cityfurnish": {"search_query": "double bed queen without storage", "url_slug": "/bed", "category_path": ["Furniture", "Bed"], "filters": {}, "min_match_score": 0.75},
    },
    1005: {  # Upholstered Double Bed King Storage
        "rentomojo":   {"search_query": "upholstered king bed with storage hydraulic", "url_slug": "/furniture/bed", "category_path": ["Furniture", "Beds"], "filters": {"size": "king", "storage": "hydraulic", "type": "upholstered"}, "min_match_score": 0.78},
        "furlenco":    {"search_query": "king bed storage upholstered", "url_slug": None, "category_path": ["Furniture", "Beds"], "filters": {"size": "king", "storage": "with storage"}, "min_match_score": 0.75},
        "rentickle":   {"search_query": "king upholstered bed with storage", "url_slug": "/products/bed", "category_path": ["Furniture", "Bed"], "filters": {}, "min_match_score": 0.75},
        "cityfurnish": {"search_query": "king bed upholstered hydraulic storage", "url_slug": "/bed", "category_path": ["Furniture", "Bed"], "filters": {}, "min_match_score": 0.75},
    },
    1023: {  # Std Double Bed Kings 6X6 Storage
        "rentomojo":   {"search_query": "king bed 6x6 with storage wooden", "url_slug": "/furniture/bed", "category_path": ["Furniture", "Beds"], "filters": {"size": "king", "storage": "yes"}, "min_match_score": 0.75},
        "furlenco":    {"search_query": "king bed with storage", "url_slug": None, "category_path": ["Furniture", "Beds"], "filters": {"size": "king", "storage": "with storage"}, "min_match_score": 0.73},
        "rentickle":   {"search_query": "king size bed storage standard", "url_slug": "/products/bed", "category_path": ["Furniture", "Bed"], "filters": {}, "min_match_score": 0.73},
        "cityfurnish": {"search_query": "double bed king storage 6x6", "url_slug": "/bed", "category_path": ["Furniture", "Bed"], "filters": {}, "min_match_score": 0.73},
    },
    28: {  # Wooden Single Bed 6x3 Basic
        "rentomojo":   {"search_query": "single bed wooden 3x6 basic", "url_slug": "/furniture/bed", "category_path": ["Furniture", "Beds"], "filters": {"size": "single"}, "min_match_score": 0.80},
        "furlenco":    {"search_query": "single bed wooden", "url_slug": None, "category_path": ["Furniture", "Beds"], "filters": {"size": "single"}, "min_match_score": 0.78},
        "rentickle":   {"search_query": "single bed 6x3", "url_slug": "/products/bed", "category_path": ["Furniture", "Bed"], "filters": {}, "min_match_score": 0.78},
        "cityfurnish": {"search_query": "single bed wooden basic", "url_slug": "/bed", "category_path": ["Furniture", "Bed"], "filters": {}, "min_match_score": 0.78},
    },
    1031: {  # Upholstered Single Bed Non-Storage 6X3
        "rentomojo":   {"search_query": "single bed upholstered 3x6 no storage", "url_slug": "/furniture/bed", "category_path": ["Furniture", "Beds"], "filters": {"size": "single", "type": "upholstered"}, "min_match_score": 0.78},
        "furlenco":    {"search_query": "single bed upholstered", "url_slug": None, "category_path": ["Furniture", "Beds"], "filters": {"size": "single"}, "min_match_score": 0.75},
        "rentickle":   {"search_query": "upholstered single bed", "url_slug": "/products/bed", "category_path": ["Furniture", "Bed"], "filters": {}, "min_match_score": 0.75},
        "cityfurnish": {"search_query": "single upholstered bed no storage", "url_slug": "/bed", "category_path": ["Furniture", "Bed"], "filters": {}, "min_match_score": 0.75},
    },
    1024: {  # Upholstered Double Bed King Non-Storage
        "rentomojo":   {"search_query": "upholstered king bed without storage", "url_slug": "/furniture/bed", "category_path": ["Furniture", "Beds"], "filters": {"size": "king", "type": "upholstered", "storage": "no"}, "min_match_score": 0.78},
        "furlenco":    {"search_query": "king upholstered bed no storage", "url_slug": None, "category_path": ["Furniture", "Beds"], "filters": {"size": "king"}, "min_match_score": 0.75},
        "rentickle":   {"search_query": "king upholstered bed non storage", "url_slug": "/products/bed", "category_path": ["Furniture", "Bed"], "filters": {}, "min_match_score": 0.75},
        "cityfurnish": {"search_query": "upholstered king bed without storage", "url_slug": "/bed", "category_path": ["Furniture", "Bed"], "filters": {}, "min_match_score": 0.75},
    },
    1025: {  # Upholstered Double Bed Queen Storage
        "rentomojo":   {"search_query": "upholstered queen bed with storage hydraulic", "url_slug": "/furniture/bed", "category_path": ["Furniture", "Beds"], "filters": {"size": "queen", "type": "upholstered", "storage": "yes"}, "min_match_score": 0.78},
        "furlenco":    {"search_query": "queen upholstered bed storage", "url_slug": None, "category_path": ["Furniture", "Beds"], "filters": {"size": "queen"}, "min_match_score": 0.75},
        "rentickle":   {"search_query": "queen upholstered bed with storage", "url_slug": "/products/bed", "category_path": ["Furniture", "Bed"], "filters": {}, "min_match_score": 0.75},
        "cityfurnish": {"search_query": "upholstered queen bed storage hydraulic", "url_slug": "/bed", "category_path": ["Furniture", "Bed"], "filters": {}, "min_match_score": 0.75},
    },
    1026: {  # Upholstered Double Bed Queen Non Storage
        "rentomojo":   {"search_query": "upholstered queen bed without storage", "url_slug": "/furniture/bed", "category_path": ["Furniture", "Beds"], "filters": {"size": "queen", "type": "upholstered", "storage": "no"}, "min_match_score": 0.78},
        "furlenco":    {"search_query": "queen upholstered bed no storage", "url_slug": None, "category_path": ["Furniture", "Beds"], "filters": {"size": "queen"}, "min_match_score": 0.75},
        "rentickle":   {"search_query": "queen upholstered bed non storage", "url_slug": "/products/bed", "category_path": ["Furniture", "Bed"], "filters": {}, "min_match_score": 0.75},
        "cityfurnish": {"search_query": "upholstered queen bed without storage", "url_slug": "/bed", "category_path": ["Furniture", "Bed"], "filters": {}, "min_match_score": 0.75},
    },
    1027: {  # Std Queens Double Bed 6X5 storage
        "rentomojo":   {"search_query": "queen bed 6x5 with storage standard", "url_slug": "/furniture/bed", "category_path": ["Furniture", "Beds"], "filters": {"size": "queen", "storage": "yes"}, "min_match_score": 0.75},
        "furlenco":    {"search_query": "queen bed storage", "url_slug": None, "category_path": ["Furniture", "Beds"], "filters": {"size": "queen", "storage": "with storage"}, "min_match_score": 0.73},
        "rentickle":   {"search_query": "queen size bed with storage", "url_slug": "/products/bed", "category_path": ["Furniture", "Bed"], "filters": {}, "min_match_score": 0.73},
        "cityfurnish": {"search_query": "queen double bed storage", "url_slug": "/bed", "category_path": ["Furniture", "Bed"], "filters": {}, "min_match_score": 0.73},
    },
    1053: {  # Premium Upholstered Double Bed King Storage
        "rentomojo":   {"search_query": "premium upholstered king bed storage", "url_slug": "/furniture/bed", "category_path": ["Furniture", "Beds"], "filters": {"size": "king", "type": "premium upholstered", "storage": "yes"}, "min_match_score": 0.75},
        "furlenco":    {"search_query": "premium king bed storage upholstered", "url_slug": None, "category_path": ["Furniture", "Beds"], "filters": {"size": "king"}, "min_match_score": 0.72},
        "rentickle":   {"search_query": "premium king upholstered bed storage", "url_slug": "/products/bed", "category_path": ["Furniture", "Bed"], "filters": {}, "min_match_score": 0.72},
        "cityfurnish": {"search_query": "premium king bed upholstered storage", "url_slug": "/bed", "category_path": ["Furniture", "Bed"], "filters": {}, "min_match_score": 0.72},
    },
    1054: {  # Premium Upholstered Double Bed Queen Storage
        "rentomojo":   {"search_query": "premium upholstered queen bed storage", "url_slug": "/furniture/bed", "category_path": ["Furniture", "Beds"], "filters": {"size": "queen", "type": "premium upholstered", "storage": "yes"}, "min_match_score": 0.75},
        "furlenco":    {"search_query": "premium queen bed storage upholstered", "url_slug": None, "category_path": ["Furniture", "Beds"], "filters": {"size": "queen"}, "min_match_score": 0.72},
        "rentickle":   {"search_query": "premium queen upholstered bed storage", "url_slug": "/products/bed", "category_path": ["Furniture", "Bed"], "filters": {}, "min_match_score": 0.72},
        "cityfurnish": {"search_query": "premium queen bed upholstered storage", "url_slug": "/bed", "category_path": ["Furniture", "Bed"], "filters": {}, "min_match_score": 0.72},
    },

    # ── SOFAS ────────────────────────────────────────────────
    18: {  # 5 Seater Fabric Sofa with Center table
        "rentomojo":   {"search_query": "5 seater sofa fabric with center table set", "url_slug": "/furniture/sofa", "category_path": ["Furniture", "Sofa"], "filters": {"seater": "5", "type": "fabric"}, "min_match_score": 0.78},
        "furlenco":    {"search_query": "5 seater sofa set center table", "url_slug": None, "category_path": ["Furniture", "Sofa"], "filters": {"seater": "5"}, "min_match_score": 0.75},
        "rentickle":   {"search_query": "5 seater sofa with center table", "url_slug": "/products/sofa", "category_path": ["Furniture", "Sofa"], "filters": {}, "min_match_score": 0.75},
        "cityfurnish": {"search_query": "5 seater fabric sofa center table", "url_slug": "/sofa", "category_path": ["Furniture", "Sofa"], "filters": {}, "min_match_score": 0.75},
    },
    1020: {  # 4 Seater Canwood Sofa
        "rentomojo":   {"search_query": "4 seater sofa fabric", "url_slug": "/furniture/sofa", "category_path": ["Furniture", "Sofa"], "filters": {"seater": "4"}, "min_match_score": 0.75},
        "furlenco":    {"search_query": "4 seater sofa", "url_slug": None, "category_path": ["Furniture", "Sofa"], "filters": {"seater": "4"}, "min_match_score": 0.73},
        "rentickle":   {"search_query": "4 seater sofa", "url_slug": "/products/sofa", "category_path": ["Furniture", "Sofa"], "filters": {}, "min_match_score": 0.73},
        "cityfurnish": {"search_query": "4 seater sofa set", "url_slug": "/sofa", "category_path": ["Furniture", "Sofa"], "filters": {}, "min_match_score": 0.73},
    },
    1039: {  # 3+1+1 Fabric Sofa
        "rentomojo":   {"search_query": "3+1+1 sofa set fabric 5 seater", "url_slug": "/furniture/sofa", "category_path": ["Furniture", "Sofa"], "filters": {"seater": "5", "config": "3+1+1"}, "min_match_score": 0.78},
        "furlenco":    {"search_query": "sofa set 3 1 1 fabric", "url_slug": None, "category_path": ["Furniture", "Sofa"], "filters": {}, "min_match_score": 0.75},
        "rentickle":   {"search_query": "3 1 1 sofa set", "url_slug": "/products/sofa", "category_path": ["Furniture", "Sofa"], "filters": {}, "min_match_score": 0.75},
        "cityfurnish": {"search_query": "5 seater sofa set 3+1+1", "url_slug": "/sofa", "category_path": ["Furniture", "Sofa"], "filters": {}, "min_match_score": 0.75},
    },
    1042: {  # 3 Seater Fabric Sofa
        "rentomojo":   {"search_query": "3 seater sofa fabric", "url_slug": "/furniture/sofa", "category_path": ["Furniture", "Sofa"], "filters": {"seater": "3", "type": "fabric"}, "min_match_score": 0.82},
        "furlenco":    {"search_query": "3 seater sofa fabric", "url_slug": None, "category_path": ["Furniture", "Sofa"], "filters": {"seater": "3"}, "min_match_score": 0.80},
        "rentickle":   {"search_query": "3 seater sofa", "url_slug": "/products/sofa", "category_path": ["Furniture", "Sofa"], "filters": {}, "min_match_score": 0.80},
        "cityfurnish": {"search_query": "3 seater fabric sofa", "url_slug": "/sofa", "category_path": ["Furniture", "Sofa"], "filters": {}, "min_match_score": 0.80},
    },
    1043: {  # 2 Seater Fabric Sofa
        "rentomojo":   {"search_query": "2 seater sofa fabric loveseat", "url_slug": "/furniture/sofa", "category_path": ["Furniture", "Sofa"], "filters": {"seater": "2", "type": "fabric"}, "min_match_score": 0.82},
        "furlenco":    {"search_query": "2 seater sofa", "url_slug": None, "category_path": ["Furniture", "Sofa"], "filters": {"seater": "2"}, "min_match_score": 0.80},
        "rentickle":   {"search_query": "2 seater sofa fabric", "url_slug": "/products/sofa", "category_path": ["Furniture", "Sofa"], "filters": {}, "min_match_score": 0.80},
        "cityfurnish": {"search_query": "2 seater fabric sofa", "url_slug": "/sofa", "category_path": ["Furniture", "Sofa"], "filters": {}, "min_match_score": 0.80},
    },
    1041: {  # Fabric Green Sofa Set with 2 Puffies & CT
        "rentomojo":   {"search_query": "sofa set with puffy ottoman center table fabric", "url_slug": "/furniture/sofa", "category_path": ["Furniture", "Sofa"], "filters": {}, "min_match_score": 0.72},
        "furlenco":    {"search_query": "sofa set with ottomans center table", "url_slug": None, "category_path": ["Furniture", "Sofa"], "filters": {}, "min_match_score": 0.70},
        "rentickle":   {"search_query": "sofa set with puffy and center table", "url_slug": "/products/sofa", "category_path": ["Furniture", "Sofa"], "filters": {}, "min_match_score": 0.70},
        "cityfurnish": {"search_query": "3 seater sofa set with puffy center table", "url_slug": "/sofa", "category_path": ["Furniture", "Sofa"], "filters": {}, "min_match_score": 0.70},
    },
    1048: {  # Fabric Grey Sofa Set with 2 Puffies & CT
        "rentomojo":   {"search_query": "grey sofa set with puffy ottoman center table", "url_slug": "/furniture/sofa", "category_path": ["Furniture", "Sofa"], "filters": {"color": "grey"}, "min_match_score": 0.72},
        "furlenco":    {"search_query": "grey sofa set with ottomans", "url_slug": None, "category_path": ["Furniture", "Sofa"], "filters": {}, "min_match_score": 0.70},
        "rentickle":   {"search_query": "sofa set grey with puffy and center table", "url_slug": "/products/sofa", "category_path": ["Furniture", "Sofa"], "filters": {}, "min_match_score": 0.70},
        "cityfurnish": {"search_query": "grey sofa set with puffy center table", "url_slug": "/sofa", "category_path": ["Furniture", "Sofa"], "filters": {}, "min_match_score": 0.70},
    },
    1049: {  # Fabric Beige Sofa Set with 2 Puffies & CT
        "rentomojo":   {"search_query": "beige sofa set with puffy ottoman center table", "url_slug": "/furniture/sofa", "category_path": ["Furniture", "Sofa"], "filters": {"color": "beige"}, "min_match_score": 0.72},
        "furlenco":    {"search_query": "beige sofa set with ottomans", "url_slug": None, "category_path": ["Furniture", "Sofa"], "filters": {}, "min_match_score": 0.70},
        "rentickle":   {"search_query": "sofa set beige with puffy", "url_slug": "/products/sofa", "category_path": ["Furniture", "Sofa"], "filters": {}, "min_match_score": 0.70},
        "cityfurnish": {"search_query": "beige sofa set with puffy center table", "url_slug": "/sofa", "category_path": ["Furniture", "Sofa"], "filters": {}, "min_match_score": 0.70},
    },
    1047: {  # Sofa Chair P
        "rentomojo":   {"search_query": "sofa chair accent armchair", "url_slug": "/furniture/sofa", "category_path": ["Furniture", "Sofa", "Sofa Chair"], "filters": {}, "min_match_score": 0.75},
        "furlenco":    {"search_query": "accent chair armchair", "url_slug": None, "category_path": ["Furniture", "Sofa"], "filters": {}, "min_match_score": 0.73},
        "rentickle":   {"search_query": "sofa chair single", "url_slug": "/products/sofa", "category_path": ["Furniture", "Sofa"], "filters": {}, "min_match_score": 0.73},
        "cityfurnish": {"search_query": "single sofa chair", "url_slug": "/sofa", "category_path": ["Furniture", "Sofa"], "filters": {}, "min_match_score": 0.73},
    },

    # ── MATTRESSES ───────────────────────────────────────────
    21: {  # Mattress Pair 4 Inches
        "rentomojo":   {"search_query": "mattress 4 inch pair king 6x6", "url_slug": "/furniture/mattress", "category_path": ["Furniture", "Mattress"], "filters": {"thickness": "4 inch"}, "min_match_score": 0.80},
        "furlenco":    {"search_query": "mattress 4 inch double", "url_slug": None, "category_path": ["Furniture", "Mattress"], "filters": {"thickness": "4"}, "min_match_score": 0.78},
        "rentickle":   {"search_query": "mattress 4 inch pair", "url_slug": "/products/mattress", "category_path": ["Furniture", "Mattress"], "filters": {}, "min_match_score": 0.78},
        "cityfurnish": {"search_query": "4 inch mattress double bed", "url_slug": "/mattress", "category_path": ["Furniture", "Mattress"], "filters": {}, "min_match_score": 0.78},
    },
    44: {  # Mattress Pair 5 Inches
        "rentomojo":   {"search_query": "mattress 5 inch pair king", "url_slug": "/furniture/mattress", "category_path": ["Furniture", "Mattress"], "filters": {"thickness": "5 inch"}, "min_match_score": 0.80},
        "furlenco":    {"search_query": "mattress 5 inch double", "url_slug": None, "category_path": ["Furniture", "Mattress"], "filters": {"thickness": "5"}, "min_match_score": 0.78},
        "rentickle":   {"search_query": "mattress 5 inch pair", "url_slug": "/products/mattress", "category_path": ["Furniture", "Mattress"], "filters": {}, "min_match_score": 0.78},
        "cityfurnish": {"search_query": "5 inch mattress double bed", "url_slug": "/mattress", "category_path": ["Furniture", "Mattress"], "filters": {}, "min_match_score": 0.78},
    },
    1019: {  # Mattress Pair 6 Inches (6X6X6)
        "rentomojo":   {"search_query": "mattress 6 inch pair king 6x6", "url_slug": "/furniture/mattress", "category_path": ["Furniture", "Mattress"], "filters": {"thickness": "6 inch"}, "min_match_score": 0.80},
        "furlenco":    {"search_query": "mattress 6 inch double king", "url_slug": None, "category_path": ["Furniture", "Mattress"], "filters": {"thickness": "6"}, "min_match_score": 0.78},
        "rentickle":   {"search_query": "mattress 6 inch pair", "url_slug": "/products/mattress", "category_path": ["Furniture", "Mattress"], "filters": {}, "min_match_score": 0.78},
        "cityfurnish": {"search_query": "6 inch mattress king bed", "url_slug": "/mattress", "category_path": ["Furniture", "Mattress"], "filters": {}, "min_match_score": 0.78},
    },
    1057: {  # Mattress Single 4 Inches
        "rentomojo":   {"search_query": "single mattress 4 inch 6x3", "url_slug": "/furniture/mattress", "category_path": ["Furniture", "Mattress"], "filters": {"thickness": "4 inch", "size": "single"}, "min_match_score": 0.80},
        "furlenco":    {"search_query": "single mattress 4 inch", "url_slug": None, "category_path": ["Furniture", "Mattress"], "filters": {"size": "single"}, "min_match_score": 0.78},
        "rentickle":   {"search_query": "single mattress 4 inch", "url_slug": "/products/mattress", "category_path": ["Furniture", "Mattress"], "filters": {}, "min_match_score": 0.78},
        "cityfurnish": {"search_query": "4 inch single bed mattress", "url_slug": "/mattress", "category_path": ["Furniture", "Mattress"], "filters": {}, "min_match_score": 0.78},
    },

    # ── INVERTERS ────────────────────────────────────────────
    24: {  # Inverter, Single Battery
        "rentomojo":   {"search_query": "inverter with single battery 150ah", "url_slug": "/appliances/inverter", "category_path": ["Appliances", "Inverter"], "filters": {"battery": "single"}, "min_match_score": 0.80},
        "furlenco":    {"search_query": "inverter single battery", "url_slug": None, "category_path": ["Appliances", "Inverter"], "filters": {}, "min_match_score": 0.78},
        "rentickle":   {"search_query": "inverter 1 battery", "url_slug": "/products/inverter", "category_path": ["Electronics", "Inverter"], "filters": {}, "min_match_score": 0.78},
        "cityfurnish": {"search_query": "inverter single battery 150ah", "url_slug": "/inverter", "category_path": ["Appliances", "Inverter"], "filters": {}, "min_match_score": 0.78},
    },
    45: {  # Inverter Double Battery
        "rentomojo":   {"search_query": "inverter with double battery 150ah x2", "url_slug": "/appliances/inverter", "category_path": ["Appliances", "Inverter"], "filters": {"battery": "double"}, "min_match_score": 0.80},
        "furlenco":    {"search_query": "inverter double battery", "url_slug": None, "category_path": ["Appliances", "Inverter"], "filters": {}, "min_match_score": 0.78},
        "rentickle":   {"search_query": "inverter 2 battery", "url_slug": "/products/inverter", "category_path": ["Electronics", "Inverter"], "filters": {}, "min_match_score": 0.78},
        "cityfurnish": {"search_query": "inverter double battery 150ah", "url_slug": "/inverter", "category_path": ["Appliances", "Inverter"], "filters": {}, "min_match_score": 0.78},
    },
    56: {  # Inverter Battery (standalone)
        "rentomojo":   {"search_query": "inverter battery 150ah standalone", "url_slug": "/appliances/inverter", "category_path": ["Appliances", "Inverter"], "filters": {"type": "battery only"}, "min_match_score": 0.75},
        "furlenco":    {"search_query": "inverter battery", "url_slug": None, "category_path": ["Appliances", "Inverter"], "filters": {}, "min_match_score": 0.72},
        "rentickle":   {"search_query": "battery for inverter", "url_slug": "/products/inverter", "category_path": ["Electronics", "Inverter"], "filters": {}, "min_match_score": 0.72},
        "cityfurnish": {"search_query": "inverter battery standalone", "url_slug": "/inverter", "category_path": ["Appliances", "Inverter"], "filters": {}, "min_match_score": 0.72},
    },

    # ── TABLES ───────────────────────────────────────────────
    29: {  # Center Table
        "rentomojo":   {"search_query": "center table coffee table living room", "url_slug": "/furniture/center-table", "category_path": ["Furniture", "Tables", "Center Table"], "filters": {}, "min_match_score": 0.78},
        "furlenco":    {"search_query": "center table", "url_slug": None, "category_path": ["Furniture", "Tables"], "filters": {}, "min_match_score": 0.75},
        "rentickle":   {"search_query": "center table living room", "url_slug": "/products/table", "category_path": ["Furniture", "Table"], "filters": {}, "min_match_score": 0.75},
        "cityfurnish": {"search_query": "center table", "url_slug": "/table", "category_path": ["Furniture", "Table"], "filters": {}, "min_match_score": 0.75},
    },
    53: {  # Coffee Table
        "rentomojo":   {"search_query": "coffee table wooden", "url_slug": "/furniture/center-table", "category_path": ["Furniture", "Tables", "Coffee Table"], "filters": {}, "min_match_score": 0.78},
        "furlenco":    {"search_query": "coffee table", "url_slug": None, "category_path": ["Furniture", "Tables"], "filters": {}, "min_match_score": 0.75},
        "rentickle":   {"search_query": "coffee table", "url_slug": "/products/table", "category_path": ["Furniture", "Table"], "filters": {}, "min_match_score": 0.75},
        "cityfurnish": {"search_query": "coffee table", "url_slug": "/table", "category_path": ["Furniture", "Table"], "filters": {}, "min_match_score": 0.75},
    },
    51: {  # Side Table Glass Top
        "rentomojo":   {"search_query": "side table glass top", "url_slug": "/furniture/side-table", "category_path": ["Furniture", "Tables", "Side Table"], "filters": {"material": "glass"}, "min_match_score": 0.78},
        "furlenco":    {"search_query": "side table glass", "url_slug": None, "category_path": ["Furniture", "Tables"], "filters": {}, "min_match_score": 0.75},
        "rentickle":   {"search_query": "side table glass top", "url_slug": "/products/table", "category_path": ["Furniture", "Table"], "filters": {}, "min_match_score": 0.75},
        "cityfurnish": {"search_query": "glass top side table", "url_slug": "/table", "category_path": ["Furniture", "Table"], "filters": {}, "min_match_score": 0.75},
    },
    1055: {  # Side Table
        "rentomojo":   {"search_query": "side table bedside wooden", "url_slug": "/furniture/side-table", "category_path": ["Furniture", "Tables", "Side Table"], "filters": {}, "min_match_score": 0.78},
        "furlenco":    {"search_query": "side table", "url_slug": None, "category_path": ["Furniture", "Tables"], "filters": {}, "min_match_score": 0.75},
        "rentickle":   {"search_query": "side table bedside", "url_slug": "/products/table", "category_path": ["Furniture", "Table"], "filters": {}, "min_match_score": 0.75},
        "cityfurnish": {"search_query": "bedside side table", "url_slug": "/table", "category_path": ["Furniture", "Table"], "filters": {}, "min_match_score": 0.75},
    },
    40: {  # Study Table
        "rentomojo":   {"search_query": "study table computer desk", "url_slug": "/furniture/study-table", "category_path": ["Furniture", "Study", "Study Table"], "filters": {}, "min_match_score": 0.82},
        "furlenco":    {"search_query": "study table work desk", "url_slug": None, "category_path": ["Furniture", "Study"], "filters": {}, "min_match_score": 0.80},
        "rentickle":   {"search_query": "study table", "url_slug": "/products/study-table", "category_path": ["Furniture", "Study Table"], "filters": {}, "min_match_score": 0.80},
        "cityfurnish": {"search_query": "study table computer table", "url_slug": "/study-table", "category_path": ["Furniture", "Study Table"], "filters": {}, "min_match_score": 0.80},
    },

    # ── DINING TABLES ────────────────────────────────────────
    1033: {  # 6 Seater Dining Table Sheesham Wood
        "rentomojo":   {"search_query": "6 seater dining table sheesham wood", "url_slug": "/furniture/dining-table", "category_path": ["Furniture", "Dining", "Dining Table"], "filters": {"seater": "6", "material": "sheesham"}, "min_match_score": 0.80},
        "furlenco":    {"search_query": "6 seater dining set solid wood", "url_slug": None, "category_path": ["Furniture", "Dining"], "filters": {"seater": "6"}, "min_match_score": 0.77},
        "rentickle":   {"search_query": "6 seater dining table wood", "url_slug": "/products/dining-table", "category_path": ["Furniture", "Dining Table"], "filters": {}, "min_match_score": 0.77},
        "cityfurnish": {"search_query": "sheesham wood dining table 6 seater", "url_slug": "/dining-table", "category_path": ["Furniture", "Dining Table"], "filters": {}, "min_match_score": 0.77},
    },
    1034: {  # 4 Seater Dining Table Sheesham Wood
        "rentomojo":   {"search_query": "4 seater dining table sheesham wood", "url_slug": "/furniture/dining-table", "category_path": ["Furniture", "Dining", "Dining Table"], "filters": {"seater": "4", "material": "sheesham"}, "min_match_score": 0.80},
        "furlenco":    {"search_query": "4 seater dining set solid wood", "url_slug": None, "category_path": ["Furniture", "Dining"], "filters": {"seater": "4"}, "min_match_score": 0.77},
        "rentickle":   {"search_query": "4 seater dining table wood", "url_slug": "/products/dining-table", "category_path": ["Furniture", "Dining Table"], "filters": {}, "min_match_score": 0.77},
        "cityfurnish": {"search_query": "sheesham wood dining table 4 seater", "url_slug": "/dining-table", "category_path": ["Furniture", "Dining Table"], "filters": {}, "min_match_score": 0.77},
    },
    1035: {  # 6 Seater Dining Table Glass Top
        "rentomojo":   {"search_query": "6 seater dining table glass top", "url_slug": "/furniture/dining-table", "category_path": ["Furniture", "Dining", "Dining Table"], "filters": {"seater": "6", "material": "glass"}, "min_match_score": 0.80},
        "furlenco":    {"search_query": "6 seater glass dining table", "url_slug": None, "category_path": ["Furniture", "Dining"], "filters": {"seater": "6"}, "min_match_score": 0.77},
        "rentickle":   {"search_query": "6 seater glass top dining table", "url_slug": "/products/dining-table", "category_path": ["Furniture", "Dining Table"], "filters": {}, "min_match_score": 0.77},
        "cityfurnish": {"search_query": "glass top dining table 6 seater", "url_slug": "/dining-table", "category_path": ["Furniture", "Dining Table"], "filters": {}, "min_match_score": 0.77},
    },
    1036: {  # 6 Seater Dining Table Sheesham Wood Cushion
        "rentomojo":   {"search_query": "6 seater dining table sheesham cushion chairs", "url_slug": "/furniture/dining-table", "category_path": ["Furniture", "Dining", "Dining Table"], "filters": {"seater": "6", "material": "sheesham", "chairs": "cushion"}, "min_match_score": 0.78},
        "furlenco":    {"search_query": "6 seater dining set padded chairs wood", "url_slug": None, "category_path": ["Furniture", "Dining"], "filters": {"seater": "6"}, "min_match_score": 0.75},
        "rentickle":   {"search_query": "6 seater wood dining table cushion chair", "url_slug": "/products/dining-table", "category_path": ["Furniture", "Dining Table"], "filters": {}, "min_match_score": 0.75},
        "cityfurnish": {"search_query": "sheesham dining table 6 seater cushion chairs", "url_slug": "/dining-table", "category_path": ["Furniture", "Dining Table"], "filters": {}, "min_match_score": 0.75},
    },
    1037: {  # 4 Seater Dining Table Sheesham Wood Cushion
        "rentomojo":   {"search_query": "4 seater dining table sheesham cushion chairs", "url_slug": "/furniture/dining-table", "category_path": ["Furniture", "Dining", "Dining Table"], "filters": {"seater": "4", "material": "sheesham", "chairs": "cushion"}, "min_match_score": 0.78},
        "furlenco":    {"search_query": "4 seater dining set padded chairs wood", "url_slug": None, "category_path": ["Furniture", "Dining"], "filters": {"seater": "4"}, "min_match_score": 0.75},
        "rentickle":   {"search_query": "4 seater wood dining table cushion chair", "url_slug": "/products/dining-table", "category_path": ["Furniture", "Dining Table"], "filters": {}, "min_match_score": 0.75},
        "cityfurnish": {"search_query": "sheesham dining table 4 seater cushion chairs", "url_slug": "/dining-table", "category_path": ["Furniture", "Dining Table"], "filters": {}, "min_match_score": 0.75},
    },

    # ── STUDY CHAIRS ─────────────────────────────────────────
    41: {  # Study Chair Premium
        "rentomojo":   {"search_query": "premium office study chair ergonomic", "url_slug": "/furniture/study-chair", "category_path": ["Furniture", "Study", "Chair"], "filters": {"type": "premium"}, "min_match_score": 0.80},
        "furlenco":    {"search_query": "premium study chair office", "url_slug": None, "category_path": ["Furniture", "Study"], "filters": {}, "min_match_score": 0.78},
        "rentickle":   {"search_query": "premium study chair", "url_slug": "/products/chair", "category_path": ["Furniture", "Chair"], "filters": {}, "min_match_score": 0.78},
        "cityfurnish": {"search_query": "premium office chair study", "url_slug": "/chair", "category_path": ["Furniture", "Chair"], "filters": {}, "min_match_score": 0.78},
    },
    1058: {  # Study Chair
        "rentomojo":   {"search_query": "study chair office desk chair", "url_slug": "/furniture/study-chair", "category_path": ["Furniture", "Study", "Chair"], "filters": {}, "min_match_score": 0.80},
        "furlenco":    {"search_query": "study chair", "url_slug": None, "category_path": ["Furniture", "Study"], "filters": {}, "min_match_score": 0.78},
        "rentickle":   {"search_query": "study chair", "url_slug": "/products/chair", "category_path": ["Furniture", "Chair"], "filters": {}, "min_match_score": 0.78},
        "cityfurnish": {"search_query": "office chair study", "url_slug": "/chair", "category_path": ["Furniture", "Chair"], "filters": {}, "min_match_score": 0.78},
    },

    # ── GAS STOVES ───────────────────────────────────────────
    34: {  # Gas Stove 2 Burner
        "rentomojo":   {"search_query": "gas stove 2 burner", "url_slug": "/appliances/gas-stove", "category_path": ["Appliances", "Gas Stove"], "filters": {"burners": "2"}, "min_match_score": 0.85},
        "furlenco":    {"search_query": "2 burner gas stove", "url_slug": None, "category_path": ["Appliances", "Gas Stove"], "filters": {}, "min_match_score": 0.82},
        "rentickle":   {"search_query": "gas stove 2 burner", "url_slug": "/products/gas-stove", "category_path": ["Electronics", "Gas Stove"], "filters": {}, "min_match_score": 0.82},
        "cityfurnish": {"search_query": "2 burner gas stove cooktop", "url_slug": "/gas-stove", "category_path": ["Appliances", "Gas Stove"], "filters": {}, "min_match_score": 0.82},
    },
    49: {  # Gas Stove 3 Burner
        "rentomojo":   {"search_query": "gas stove 3 burner", "url_slug": "/appliances/gas-stove", "category_path": ["Appliances", "Gas Stove"], "filters": {"burners": "3"}, "min_match_score": 0.85},
        "furlenco":    {"search_query": "3 burner gas stove", "url_slug": None, "category_path": ["Appliances", "Gas Stove"], "filters": {}, "min_match_score": 0.82},
        "rentickle":   {"search_query": "gas stove 3 burner", "url_slug": "/products/gas-stove", "category_path": ["Electronics", "Gas Stove"], "filters": {}, "min_match_score": 0.82},
        "cityfurnish": {"search_query": "3 burner gas stove cooktop", "url_slug": "/gas-stove", "category_path": ["Appliances", "Gas Stove"], "filters": {}, "min_match_score": 0.82},
    },

    # ── MISC FURNITURE ───────────────────────────────────────
    42: {  # Book Shelf
        "rentomojo":   {"search_query": "bookshelf book rack wooden", "url_slug": "/furniture/bookshelf", "category_path": ["Furniture", "Storage", "Bookshelf"], "filters": {}, "min_match_score": 0.80},
        "furlenco":    {"search_query": "bookshelf shelf unit", "url_slug": None, "category_path": ["Furniture", "Storage"], "filters": {}, "min_match_score": 0.78},
        "rentickle":   {"search_query": "book shelf rack", "url_slug": "/products/storage", "category_path": ["Furniture", "Storage"], "filters": {}, "min_match_score": 0.78},
        "cityfurnish": {"search_query": "bookshelf", "url_slug": "/bookshelf", "category_path": ["Furniture", "Bookshelf"], "filters": {}, "min_match_score": 0.78},
    },
    1044: {  # Std Dressing Table
        "rentomojo":   {"search_query": "dressing table with mirror", "url_slug": "/furniture/dressing-table", "category_path": ["Furniture", "Dressing Table"], "filters": {}, "min_match_score": 0.82},
        "furlenco":    {"search_query": "dressing table mirror", "url_slug": None, "category_path": ["Furniture", "Dressing Table"], "filters": {}, "min_match_score": 0.80},
        "rentickle":   {"search_query": "dressing table with mirror", "url_slug": "/products/dressing-table", "category_path": ["Furniture", "Dressing Table"], "filters": {}, "min_match_score": 0.80},
        "cityfurnish": {"search_query": "dressing table standard", "url_slug": "/dressing-table", "category_path": ["Furniture", "Dressing Table"], "filters": {}, "min_match_score": 0.80},
    },
    1015: {  # Chimney
        "rentomojo":   {"search_query": "kitchen chimney exhaust", "url_slug": "/appliances/chimney", "category_path": ["Appliances", "Chimney"], "filters": {}, "min_match_score": 0.85},
        "furlenco":    {"search_query": "kitchen chimney", "url_slug": None, "category_path": ["Appliances", "Chimney"], "filters": {}, "min_match_score": 0.82},
        "rentickle":   {"search_query": "chimney kitchen", "url_slug": "/products/chimney", "category_path": ["Electronics", "Chimney"], "filters": {}, "min_match_score": 0.82},
        "cityfurnish": {"search_query": "kitchen chimney hood", "url_slug": "/chimney", "category_path": ["Appliances", "Chimney"], "filters": {}, "min_match_score": 0.82},
    },

    # QS Mattresses (queen size)
    1018: {  # QS Mattress Pair 6X5X6
        "rentomojo":   {"search_query": "queen size mattress 6 inch pair 6x5", "url_slug": "/furniture/mattress", "category_path": ["Furniture", "Mattress"], "filters": {"size": "queen", "thickness": "6 inch"}, "min_match_score": 0.80},
        "furlenco":    {"search_query": "queen mattress 6 inch", "url_slug": None, "category_path": ["Furniture", "Mattress"], "filters": {"size": "queen"}, "min_match_score": 0.78},
        "rentickle":   {"search_query": "queen size mattress 6 inch", "url_slug": "/products/mattress", "category_path": ["Furniture", "Mattress"], "filters": {}, "min_match_score": 0.78},
        "cityfurnish": {"search_query": "6 inch queen mattress pair", "url_slug": "/mattress", "category_path": ["Furniture", "Mattress"], "filters": {}, "min_match_score": 0.78},
    },
    1050: {  # QS Mattress One Piece 6 Inches (6X5X6)
        "rentomojo":   {"search_query": "queen size mattress 6 inch single piece", "url_slug": "/furniture/mattress", "category_path": ["Furniture", "Mattress"], "filters": {"size": "queen", "thickness": "6 inch"}, "min_match_score": 0.80},
        "furlenco":    {"search_query": "queen mattress 6 inch one piece", "url_slug": None, "category_path": ["Furniture", "Mattress"], "filters": {"size": "queen"}, "min_match_score": 0.78},
        "rentickle":   {"search_query": "queen size mattress 6 inch", "url_slug": "/products/mattress", "category_path": ["Furniture", "Mattress"], "filters": {}, "min_match_score": 0.78},
        "cityfurnish": {"search_query": "6 inch queen mattress single", "url_slug": "/mattress", "category_path": ["Furniture", "Mattress"], "filters": {}, "min_match_score": 0.78},
    },
    1051: {  # QS Mattress One Piece 5 Inches (6X5X5)
        "rentomojo":   {"search_query": "queen size mattress 5 inch single piece", "url_slug": "/furniture/mattress", "category_path": ["Furniture", "Mattress"], "filters": {"size": "queen", "thickness": "5 inch"}, "min_match_score": 0.80},
        "furlenco":    {"search_query": "queen mattress 5 inch", "url_slug": None, "category_path": ["Furniture", "Mattress"], "filters": {"size": "queen"}, "min_match_score": 0.78},
        "rentickle":   {"search_query": "queen size mattress 5 inch", "url_slug": "/products/mattress", "category_path": ["Furniture", "Mattress"], "filters": {}, "min_match_score": 0.78},
        "cityfurnish": {"search_query": "5 inch queen mattress", "url_slug": "/mattress", "category_path": ["Furniture", "Mattress"], "filters": {}, "min_match_score": 0.78},
    },
    1052: {  # QS Mattress Pair 6 Inches (6X5X6)
        "rentomojo":   {"search_query": "queen size mattress 6 inch pair", "url_slug": "/furniture/mattress", "category_path": ["Furniture", "Mattress"], "filters": {"size": "queen", "thickness": "6 inch"}, "min_match_score": 0.80},
        "furlenco":    {"search_query": "queen mattress pair 6 inch", "url_slug": None, "category_path": ["Furniture", "Mattress"], "filters": {"size": "queen"}, "min_match_score": 0.78},
        "rentickle":   {"search_query": "queen size mattress pair 6 inch", "url_slug": "/products/mattress", "category_path": ["Furniture", "Mattress"], "filters": {}, "min_match_score": 0.78},
        "cityfurnish": {"search_query": "6 inch queen pair mattress", "url_slug": "/mattress", "category_path": ["Furniture", "Mattress"], "filters": {}, "min_match_score": 0.78},
    },
}


def get_competitor_config(product_id: int, competitor: str) -> Optional[dict]:
    """
    Return the search config for a given RentBasket product_id and competitor name.
    Returns None if product not mappable to that competitor.
    """
    entry = COMPETITOR_SYNONYMS.get(product_id)
    if not entry:
        return None
    return entry.get(competitor.lower().replace(" ", ""))


def get_all_competitors() -> list[str]:
    return list(COMPETITOR_BASES.keys())


def get_duration_label(competitor: str, duration_months: int) -> str:
    """Return the duration label string as used on a competitor's site."""
    mapping = DURATION_LABEL_MAP.get(competitor, {})
    return mapping.get(duration_months, str(duration_months))


def is_product_trackable(product_id: int) -> bool:
    """Check whether we have competitor synonym mapping for a product."""
    return product_id in COMPETITOR_SYNONYMS
