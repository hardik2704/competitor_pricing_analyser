"""
RentBasket Product Catalogue
=============================
Static data layer providing product names, base prices, and rent calculation.
Sourced from the pc_schema.sql seed data.
"""

from __future__ import annotations

# PRODUCT ID → NAME
id_to_name: dict[int, str] = {
    10: "Geyser 20Ltr", 11: "Fridge 190 Ltr", 12: 'SMART LED 32"',
    13: "Fully Automatic Washing M/c", 14: "Window AC", 15: "Water Purifier",
    16: "Microwave Solo 20Ltr", 17: "Double Bed King Non-Storage Basic",
    18: "5 Seater Fabric Sofa with Center table", 21: "Mattress Pair 4 Inches",
    24: "Inverter, Single Battery", 28: "Wooden Single Bed 6x3 Basic",
    29: "Center Table", 34: "Gas Stove 2 Burner", 36: "Double Door Fridge",
    37: "Semi Automatic Washing M/c", 40: "Study Table", 41: "Study Chair Premium",
    42: "Book Shelf", 44: "Mattress Pair 5 Inches", 45: "Inverter Double Battery",
    49: "Gas Stove 3 Burner", 50: "SMART LED 40", 51: "Side Table Glass Top",
    53: "Coffee Table", 56: "Inverter Battery", 60: "Split AC 1.5 Ton",
    1005: "Upholstered Double Bed King Storage", 1008: 'SMART LED 43"',
    1010: "Geyser 6 Ltr", 1011: 'SMART LED 48"', 1015: "Chimney",
    1017: "Double Bed Queen Non-Storage Basic", 1018: "QS Mattress Pair 6X5X6",
    1019: "Mattress Pair 6 Inches ( 6X6X6 )", 1020: "4 Seater Canwood Sofa",
    1023: "Std Double Bed  Kings 6X6 Storage",
    1024: "Upholstered Double Bed King Non-Storage",
    1025: "Upholstered Double Bed Queen Storage",
    1026: "Upholstered Double Bed Queen Non Storage",
    1027: "Std Queens Double Bed 6X5 storage",
    1031: "Upholstered Single Bed Non-Storage 6X3",
    1033: "6 Seater Dining Table Sheesham Wood",
    1034: "4 Seater Dining Table Sheesham Wood",
    1035: "6 Seater Dining Table Glass Top",
    1036: "6 Seater Dining Table Sheesham Wood Cushion",
    1037: "4 Seater Dining Table Sheesham Wood Cushion",
    1039: "3+1+1 Fabric Sofa",
    1041: "Fabric Green Sofa Set with 2 Puffies & CT",
    1042: "3 Seater Fabric Sofa", 1043: "2 Seater Fabric Sofa",
    1044: "Std Dressing Table", 1046: "Water Purifier UTC", 1047: "Sofa Chair P",
    1048: "Fabric Grey Sofa Set with 2 Puffies & CT",
    1049: "Fabric Beige Sofa Set with 2 Puffies & CT",
    1050: "QS Mattress One Piece 6 Inches ( 6X5X6 )",
    1051: "QS Mattress One Piece 5 Inches ( 6X5X5 )",
    1052: "QS Mattress Pair 6 Inches ( 6X5X6 )",
    1053: "Premium Upholstered Double Bed King Storage",
    1054: "Premium Upholstered Double Bed Queen Storage",
    1055: "Side Table", 1057: "Mattress Single 4 Inches", 1058: "Study Chair",
}

# BASE MONTHLY PRICE (12-month plan, INR)
id_to_price: dict[int, int] = {
    10: 599, 11: 699, 12: 599, 13: 799, 14: 999, 15: 549, 16: 399,
    17: 899, 18: 1599, 21: 299, 24: 1299, 28: 499, 29: 299, 34: 249,
    36: 999, 37: 599, 40: 349, 41: 449, 42: 399, 44: 349, 45: 1999,
    49: 299, 50: 699, 51: 199, 53: 249, 56: 799, 60: 1499,
    1005: 1299, 1008: 799, 1010: 449, 1011: 999, 1015: 699, 1017: 799,
    1018: 399, 1019: 399, 1020: 1199, 1023: 1099, 1024: 1099, 1025: 1199,
    1026: 999, 1027: 999, 1031: 699, 1033: 1499, 1034: 1099, 1035: 1399,
    1036: 1699, 1037: 1299, 1039: 1399, 1041: 1699, 1042: 1259, 1043: 899,
    1044: 599, 1046: 699, 1047: 599, 1048: 1699, 1049: 1699, 1050: 349,
    1051: 299, 1052: 399, 1053: 1499, 1054: 1399, 1055: 199, 1057: 199,
    1058: 349,
}

# Shorter durations have higher per-month rates
duration_dict: dict[int, float] = {
    3: 1.40, 6: 1.20, 9: 1.10, 12: 1.00,
}


def calculate_rent(product_id: int, duration: int, unit: str = "months") -> int:
    """Calculate monthly rent for a product at a given duration."""
    base_price = id_to_price.get(product_id)
    if base_price is None:
        raise ValueError(f"Unknown product_id: {product_id}")
    multiplier = duration_dict.get(duration, 1.0)
    return round(base_price * multiplier)
