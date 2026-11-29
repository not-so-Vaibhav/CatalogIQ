"""Synthetic marketplace dataset generator with known ground truth and hard negatives.

Generates realistic Indian e-commerce catalog listings across 5 categories,
incorporating varied noise patterns (casing, typos, unit syntax, GTIN corruption,
marketing fluff) and explicit hard negatives (variant twins differing by size,
color, model generation, or storage).

Outputs:
  - listings.csv: raw catalogue as received by the marketplace
  - ground_truth.csv: true mapping (listing_id -> true_product_id)
  - ground_truth_meta.csv: diagnostic metadata (hard negatives, noise type)
"""

import argparse
import random
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd


def compute_gtin_checksum(digits_without_check: str) -> int:
    """Compute standard GS1 mod-10 check digit."""
    total = 0
    weight = 3
    for char in reversed(digits_without_check):
        total += int(char) * weight
        weight = 1 if weight == 3 else 3
    return (10 - (total % 10)) % 10


def is_valid_gtin(gtin_str: str) -> bool:
    """Validate GS1 GTIN-8, 12, 13, 14 checksum."""
    if not gtin_str.isdigit() or len(gtin_str) not in (8, 12, 13, 14):
        return False
    body = gtin_str[:-1]
    expected_check = compute_gtin_checksum(body)
    return int(gtin_str[-1]) == expected_check


@dataclass
class ProductTemplate:
    """Base template for generating a true product."""

    category: str
    sub_category: str
    brand: str
    model: str
    unit_value: Optional[float]
    unit_name: Optional[str]
    base_unit: Optional[str]
    total_qty_base: Optional[float]
    base_price: float
    variant_type: Optional[str] = None
    variant_value: Optional[str] = None
    gtin_prefix: str = "890"


@dataclass
class VariantSpec:
    variant_type: Optional[str]
    variant_value: Optional[str]
    unit_value: Optional[float]
    unit_name: Optional[str]
    base_unit: Optional[str]
    total_qty_base: Optional[float]
    price_mult: float = 1.0


@dataclass
class FamilySpec:
    category: str
    sub_category: str
    brand: str
    model: str
    base_price: float
    gtin_prefix: str = "890"
    variants: List[VariantSpec] = field(default_factory=list)


def build_families() -> List[FamilySpec]:
    families: List[FamilySpec] = []

    # 1. Electronics > Smartphones
    phone_models = [
        (
            "Samsung",
            "Galaxy M14 5G",
            13999.0,
            [("storage", "128GB", 1.0), ("storage", "256GB", 1.2)],
        ),
        (
            "Samsung",
            "Galaxy M34 5G",
            16999.0,
            [("storage", "128GB", 1.0), ("storage", "256GB", 1.2)],
        ),
        (
            "Samsung",
            "Galaxy A14 5G",
            14499.0,
            [("storage", "64GB", 0.9), ("storage", "128GB", 1.0)],
        ),
        (
            "Samsung",
            "Galaxy A34 5G",
            24999.0,
            [("storage", "128GB", 1.0), ("storage", "256GB", 1.15)],
        ),
        (
            "Samsung",
            "Galaxy A54 5G",
            33499.0,
            [("storage", "128GB", 1.0), ("storage", "256GB", 1.15)],
        ),
        (
            "Samsung",
            "Galaxy S23 5G",
            64999.0,
            [("color", "Phantom Black", 1.0), ("color", "Cream", 1.0)],
        ),
        (
            "Samsung",
            "Galaxy S24 5G",
            74999.0,
            [("storage", "128GB", 1.0), ("storage", "256GB", 1.12)],
        ),
        (
            "Apple",
            "iPhone 13",
            52999.0,
            [("color", "Midnight", 1.0), ("color", "Starlight", 1.0), ("color", "Blue", 1.0)],
        ),
        (
            "Apple",
            "iPhone 14",
            61999.0,
            [("color", "Blue", 1.0), ("color", "Midnight", 1.0), ("color", "Purple", 1.0)],
        ),
        (
            "Apple",
            "iPhone 15",
            71999.0,
            [("color", "Black", 1.0), ("color", "Blue", 1.0), ("color", "Green", 1.0)],
        ),
        (
            "Apple",
            "iPhone 15 Pro",
            124999.0,
            [("storage", "128GB", 1.0), ("storage", "256GB", 1.12)],
        ),
        (
            "Xiaomi",
            "Redmi Note 12 5G",
            15999.0,
            [("storage", "64GB", 0.9), ("storage", "128GB", 1.0)],
        ),
        (
            "Xiaomi",
            "Redmi Note 13 5G",
            17999.0,
            [("storage", "128GB", 1.0), ("storage", "256GB", 1.15)],
        ),
        (
            "Xiaomi",
            "Redmi Note 13 Pro 5G",
            24999.0,
            [("storage", "128GB", 1.0), ("storage", "256GB", 1.15)],
        ),
        ("Xiaomi", "Redmi 12C", 8999.0, [("storage", "64GB", 1.0), ("storage", "128GB", 1.15)]),
        ("Realme", "11 Pro 5G", 21999.0, [("storage", "128GB", 1.0), ("storage", "256GB", 1.15)]),
        ("Realme", "12 Pro 5G", 23999.0, [("storage", "128GB", 1.0), ("storage", "256GB", 1.15)]),
        ("Realme", "Narzo 60 5G", 15999.0, [("storage", "128GB", 1.0), ("storage", "256GB", 1.15)]),
        ("Realme", "C55", 10999.0, [("storage", "64GB", 1.0), ("storage", "128GB", 1.15)]),
        (
            "OnePlus",
            "Nord CE 3 Lite 5G",
            19999.0,
            [("storage", "128GB", 1.0), ("storage", "256GB", 1.15)],
        ),
        ("OnePlus", "Nord 3 5G", 28999.0, [("storage", "128GB", 1.0), ("storage", "256GB", 1.15)]),
        (
            "OnePlus",
            "11R 5G",
            37999.0,
            [("color", "Galactic Silver", 1.0), ("color", "Sonic Black", 1.0)],
        ),
        ("Vivo", "T2x 5G", 12999.0, [("storage", "128GB", 1.0), ("storage", "256GB", 1.15)]),
        (
            "Vivo",
            "V29 5G",
            31999.0,
            [("color", "Himalayan Blue", 1.0), ("color", "Space Black", 1.0)],
        ),
        ("Poco", "X6 5G", 19999.0, [("storage", "128GB", 1.0), ("storage", "256GB", 1.15)]),
    ]
    for b, m, p, vars_list in phone_models:
        v_specs = [
            VariantSpec(
                variant_type=vt,
                variant_value=vv,
                unit_value=None,
                unit_name=None,
                base_unit=None,
                total_qty_base=None,
                price_mult=pm,
            )
            for vt, vv, pm in vars_list
        ]
        families.append(FamilySpec("Electronics", "Smartphones", b, m, p, variants=v_specs))

    # 2. Electronics > Headphones
    headphone_models = [
        (
            "boAt",
            "Rockerz 450",
            1499.0,
            [("model_gen", "Standard", 1.0), ("model_gen", "Pro", 1.3)],
        ),
        ("boAt", "Rockerz 550", 1999.0, [("color", "Black", 1.0), ("color", "Army Green", 1.0)]),
        (
            "boAt",
            "Airdopes 141",
            1299.0,
            [("color", "Bold Black", 1.0), ("color", "Pure White", 1.0)],
        ),
        (
            "boAt",
            "Airdopes 131",
            999.0,
            [("color", "Active Black", 1.0), ("color", "Viper Green", 1.0)],
        ),
        (
            "boAt",
            "Rockerz 255 Pro+",
            1299.0,
            [("color", "Teal Green", 1.0), ("color", "Active Black", 1.0)],
        ),
        (
            "Sony",
            "WH-1000XM4 Wireless ANC",
            22990.0,
            [("color", "Black", 1.0), ("color", "Silver", 1.0)],
        ),
        (
            "Sony",
            "WH-1000XM5 Wireless ANC",
            29990.0,
            [("color", "Black", 1.0), ("color", "Silver", 1.0)],
        ),
        (
            "Sony",
            "WF-C500 Truly Wireless",
            4490.0,
            [("color", "Black", 1.0), ("color", "Coral Orange", 1.0)],
        ),
        ("JBL", "Tune 510BT Wireless", 2899.0, [("color", "Black", 1.0), ("color", "Blue", 1.0)]),
        ("JBL", "Tune 760NC ANC", 5499.0, [("color", "Black", 1.0), ("color", "White", 1.0)]),
        ("JBL", "Wave Beam TWS", 2999.0, [("color", "Black", 1.0), ("color", "Beige", 1.0)]),
        (
            "Noise",
            "Two Wireless",
            1699.0,
            [("color", "Bold Black", 1.0), ("color", "Calm Blue", 1.0)],
        ),
        (
            "Noise",
            "Buds VS102",
            1099.0,
            [("color", "Jet Black", 1.0), ("color", "Midnight Cyan", 1.0)],
        ),
        (
            "Boult Audio",
            "Z40 True Wireless",
            1399.0,
            [("color", "Oak", 1.0), ("color", "Blue", 1.0)],
        ),
        (
            "OnePlus",
            "Bullets Wireless Z2",
            1999.0,
            [("color", "Magico Black", 1.0), ("color", "Beam Blue", 1.0)],
        ),
        (
            "OnePlus",
            "Nord Buds 2",
            2499.0,
            [("color", "Lightning White", 1.0), ("color", "Thunder Gray", 1.0)],
        ),
        (
            "Realme",
            "Buds Air 5",
            3499.0,
            [("color", "Deep Sea Blue", 1.0), ("color", "Arctic White", 1.0)],
        ),
        (
            "Zebronics",
            "Zeb-Thunder Wireless",
            699.0,
            [("color", "Black", 1.0), ("color", "Brown", 1.0)],
        ),
    ]
    for b, m, p, vars_list in headphone_models:
        v_specs = [
            VariantSpec(
                variant_type=vt,
                variant_value=vv,
                unit_value=None,
                unit_name=None,
                base_unit=None,
                total_qty_base=None,
                price_mult=pm,
            )
            for vt, vv, pm in vars_list
        ]
        families.append(FamilySpec("Electronics", "Headphones", b, m, p, variants=v_specs))

    # 3. Electronics > Smartwatches
    watch_models = [
        (
            "Noise",
            "ColorFit Pro 4",
            2499.0,
            [("color", "Charcoal Black", 1.0), ("color", "Deep Wine", 1.0)],
        ),
        (
            "Noise",
            "ColorFit Pulse 2",
            1799.0,
            [("color", "Jet Black", 1.0), ("color", "Mist Grey", 1.0)],
        ),
        (
            "Noise",
            "ColorFit Icon Buzz",
            1599.0,
            [("color", "Jet Black", 1.0), ("color", "Forest Green", 1.0)],
        ),
        (
            "Fire-Boltt",
            "Ninja Call Pro Plus",
            1399.0,
            [("color", "Black", 1.0), ("color", "Gold", 1.0)],
        ),
        ("Fire-Boltt", "Phoenix Pro", 1499.0, [("color", "Silver", 1.0), ("color", "Black", 1.0)]),
        (
            "Fire-Boltt",
            "Gladiator",
            1999.0,
            [("color", "Black", 1.0), ("color", "Gold Black", 1.0)],
        ),
        (
            "boAt",
            "Wave Call Bluetooth Calling",
            1699.0,
            [("color", "Active Black", 1.0), ("color", "Deep Blue", 1.0)],
        ),
        (
            "boAt",
            "Storm Call",
            1499.0,
            [("color", "Pitch Black", 1.0), ("color", "Olive Green", 1.0)],
        ),
        ("Fastrack", "Limitless FS1", 1795.0, [("color", "Black", 1.0), ("color", "Blue", 1.0)]),
        (
            "Fastrack",
            "Reflex Play",
            2995.0,
            [("color", "Carbon Black", 1.0), ("color", "Champagne Gold", 1.0)],
        ),
    ]
    for b, m, p, vars_list in watch_models:
        v_specs = [
            VariantSpec(
                variant_type=vt,
                variant_value=vv,
                unit_value=None,
                unit_name=None,
                base_unit=None,
                total_qty_base=None,
                price_mult=pm,
            )
            for vt, vv, pm in vars_list
        ]
        families.append(FamilySpec("Electronics", "Smartwatches", b, m, p, variants=v_specs))

    # 4. Grocery > Snacks
    snack_models = [
        (
            "Maggi",
            "2-Minute Masala Instant Noodles",
            14.0,
            [
                ("size", "70g", 70.0, "g", "g", 70.0, 1.0),
                ("size", "140g", 140.0, "g", "g", 140.0, 2.0),
                ("pack", "Pack of 4", 280.0, "g", "g", 280.0, 4.0),
            ],
        ),
        (
            "Maggi",
            "Special Masala Instant Noodles",
            18.0,
            [
                ("size", "70g", 70.0, "g", "g", 70.0, 1.0),
                ("pack", "Pack of 4", 280.0, "g", "g", 280.0, 4.0),
            ],
        ),
        (
            "Maggi",
            "Nutri-licious Atta Masala Noodles",
            25.0,
            [
                ("size", "72g", 72.0, "g", "g", 72.0, 1.0),
                ("pack", "Pack of 4", 288.0, "g", "g", 288.0, 4.0),
            ],
        ),
        (
            "Yippee",
            "Magic Masala Instant Noodles",
            12.0,
            [
                ("size", "65g", 65.0, "g", "g", 65.0, 1.0),
                ("pack", "Pack of 4", 260.0, "g", "g", 260.0, 4.0),
            ],
        ),
        (
            "Parle-G",
            "Original Gluco Biscuits",
            10.0,
            [
                ("size", "100g", 100.0, "g", "g", 100.0, 1.0),
                ("size", "250g", 250.0, "g", "g", 250.0, 2.5),
                ("size", "800g", 800.0, "g", "g", 800.0, 7.5),
            ],
        ),
        (
            "Parle",
            "Monaco Salted Crackers",
            10.0,
            [
                ("size", "75g", 75.0, "g", "g", 75.0, 1.0),
                ("size", "200g", 200.0, "g", "g", 200.0, 2.5),
            ],
        ),
        (
            "Parle",
            "Krackjack Sweet & Salty",
            10.0,
            [
                ("size", "60g", 60.0, "g", "g", 60.0, 1.0),
                ("size", "200g", 200.0, "g", "g", 200.0, 3.0),
            ],
        ),
        (
            "Britannia",
            "Good Day Cashew Cookies",
            20.0,
            [
                ("size", "100g", 100.0, "g", "g", 100.0, 1.0),
                ("size", "200g", 200.0, "g", "g", 200.0, 2.0),
                ("size", "600g", 600.0, "g", "g", 600.0, 5.5),
            ],
        ),
        (
            "Britannia",
            "Good Day Butter Cookies",
            20.0,
            [
                ("size", "100g", 100.0, "g", "g", 100.0, 1.0),
                ("size", "200g", 200.0, "g", "g", 200.0, 2.0),
            ],
        ),
        (
            "Britannia",
            "Bourbon Chocolate Cream Biscuits",
            25.0,
            [
                ("size", "120g", 120.0, "g", "g", 120.0, 1.0),
                ("size", "300g", 300.0, "g", "g", 300.0, 2.4),
            ],
        ),
        (
            "Britannia",
            "Marie Gold Biscuits",
            25.0,
            [
                ("size", "150g", 150.0, "g", "g", 150.0, 1.0),
                ("size", "300g", 300.0, "g", "g", 300.0, 2.0),
                ("size", "1kg", 1000.0, "g", "g", 1000.0, 5.6),
            ],
        ),
        (
            "Sunfeast",
            "Dark Fantasy Choco Fills",
            30.0,
            [
                ("size", "75g", 75.0, "g", "g", 75.0, 1.0),
                ("size", "300g", 300.0, "g", "g", 300.0, 4.0),
            ],
        ),
        (
            "Sunfeast",
            "Mom's Magic Cashew & Almond",
            20.0,
            [
                ("size", "100g", 100.0, "g", "g", 100.0, 1.0),
                ("size", "200g", 200.0, "g", "g", 200.0, 2.0),
            ],
        ),
        (
            "Haldiram's",
            "Bhujia Sev Spicy Snack",
            45.0,
            [
                ("size", "150g", 150.0, "g", "g", 150.0, 1.0),
                ("size", "400g", 400.0, "g", "g", 400.0, 2.4),
                ("size", "1kg", 1000.0, "g", "g", 1000.0, 5.5),
            ],
        ),
        (
            "Haldiram's",
            "Aloo Bhujia Crispy Snack",
            45.0,
            [
                ("size", "150g", 150.0, "g", "g", 150.0, 1.0),
                ("size", "400g", 400.0, "g", "g", 400.0, 2.4),
                ("size", "1kg", 1000.0, "g", "g", 1000.0, 5.5),
            ],
        ),
        (
            "Haldiram's",
            "Khatta Meetha Sweet & Sour",
            45.0,
            [
                ("size", "150g", 150.0, "g", "g", 150.0, 1.0),
                ("size", "400g", 400.0, "g", "g", 400.0, 2.4),
            ],
        ),
        (
            "Haldiram's",
            "All in One Mixture Snack",
            45.0,
            [
                ("size", "150g", 150.0, "g", "g", 150.0, 1.0),
                ("size", "400g", 400.0, "g", "g", 400.0, 2.4),
            ],
        ),
        (
            "Bikaji",
            "Bhujia No. 1 Bikaneri",
            55.0,
            [
                ("size", "200g", 200.0, "g", "g", 200.0, 1.0),
                ("size", "400g", 400.0, "g", "g", 400.0, 2.0),
                ("size", "1kg", 1000.0, "g", "g", 1000.0, 4.4),
            ],
        ),
        (
            "Lays",
            "India's Magic Masala Potato Chips",
            10.0,
            [
                ("size", "30g", 30.0, "g", "g", 30.0, 1.0),
                ("size", "50g", 50.0, "g", "g", 50.0, 2.0),
                ("size", "90g", 90.0, "g", "g", 90.0, 4.0),
            ],
        ),
        (
            "Lays",
            "American Style Cream & Onion Chips",
            10.0,
            [
                ("size", "30g", 30.0, "g", "g", 30.0, 1.0),
                ("size", "50g", 50.0, "g", "g", 50.0, 2.0),
                ("size", "90g", 90.0, "g", "g", 90.0, 4.0),
            ],
        ),
        (
            "Kurkure",
            "Masala Munch Crispy Snacks",
            10.0,
            [
                ("size", "45g", 45.0, "g", "g", 45.0, 1.0),
                ("size", "85g", 85.0, "g", "g", 85.0, 2.0),
            ],
        ),
        (
            "Doritos",
            "Nacho Cheese Tortilla Chips",
            20.0,
            [
                ("size", "45g", 45.0, "g", "g", 45.0, 1.0),
                ("size", "85g", 85.0, "g", "g", 85.0, 2.0),
            ],
        ),
        (
            "Cadbury",
            "Dairy Milk Chocolate Bar",
            45.0,
            [
                ("size", "50g", 50.0, "g", "g", 50.0, 1.0),
                ("size", "130g", 130.0, "g", "g", 130.0, 2.4),
                ("size", "Silk 150g", 150.0, "g", "g", 150.0, 3.5),
            ],
        ),
    ]
    for b, m, p, vars_list in snack_models:
        v_specs = [
            VariantSpec(
                variant_type=vt,
                variant_value=vv,
                unit_value=uv,
                unit_name=un,
                base_unit=bu,
                total_qty_base=tqb,
                price_mult=pm,
            )
            for vt, vv, uv, un, bu, tqb, pm in vars_list
        ]
        families.append(FamilySpec("Grocery", "Snacks", b, m, p, variants=v_specs))

    # 5. Grocery > Beverages
    beverage_models = [
        (
            "Tata Tea",
            "Premium Desh Ki Chai",
            140.0,
            [
                ("size", "250g", 250.0, "g", "g", 250.0, 1.0),
                ("size", "500g", 500.0, "g", "g", 500.0, 1.85),
                ("size", "1kg", 1000.0, "g", "g", 1000.0, 3.5),
            ],
        ),
        (
            "Tata Tea",
            "Gold Rich Assam Tea",
            165.0,
            [
                ("size", "250g", 250.0, "g", "g", 250.0, 1.0),
                ("size", "500g", 500.0, "g", "g", 500.0, 1.9),
                ("size", "1kg", 1000.0, "g", "g", 1000.0, 3.6),
            ],
        ),
        (
            "Tata Tea",
            "Agni Strong Leaf Tea",
            85.0,
            [
                ("size", "250g", 250.0, "g", "g", 250.0, 1.0),
                ("size", "500g", 500.0, "g", "g", 500.0, 1.9),
            ],
        ),
        (
            "Brooke Bond",
            "Red Label Strong Tea",
            135.0,
            [
                ("size", "250g", 250.0, "g", "g", 250.0, 1.0),
                ("size", "500g", 500.0, "g", "g", 500.0, 1.9),
                ("size", "1kg", 1000.0, "g", "g", 1000.0, 3.7),
            ],
        ),
        (
            "Brooke Bond",
            "Taj Mahal Premium Tea",
            185.0,
            [
                ("size", "250g", 250.0, "g", "g", 250.0, 1.0),
                ("size", "500g", 500.0, "g", "g", 500.0, 1.95),
                ("size", "1kg", 1000.0, "g", "g", 1000.0, 3.7),
            ],
        ),
        (
            "Wagh Bakri",
            "Premium Leaf Tea",
            145.0,
            [
                ("size", "250g", 250.0, "g", "g", 250.0, 1.0),
                ("size", "500g", 500.0, "g", "g", 500.0, 1.9),
                ("size", "1kg", 1000.0, "g", "g", 1000.0, 3.7),
            ],
        ),
        (
            "Nescafe",
            "Classic Instant Coffee Glass Jar",
            180.0,
            [
                ("size", "50g", 50.0, "g", "g", 50.0, 1.0),
                ("size", "100g", 100.0, "g", "g", 100.0, 1.9),
                ("size", "200g", 200.0, "g", "g", 200.0, 3.6),
            ],
        ),
        (
            "Nescafe",
            "Sunrise Instant Coffee Chicory Mix",
            110.0,
            [
                ("size", "50g", 50.0, "g", "g", 50.0, 1.0),
                ("size", "100g", 100.0, "g", "g", 100.0, 1.9),
                ("size", "200g", 200.0, "g", "g", 200.0, 3.7),
            ],
        ),
        (
            "Bru",
            "Instant Coffee Chicory Blend",
            125.0,
            [
                ("size", "50g", 50.0, "g", "g", 50.0, 1.0),
                ("size", "100g", 100.0, "g", "g", 100.0, 1.9),
                ("size", "200g", 200.0, "g", "g", 200.0, 3.7),
            ],
        ),
        (
            "Bournvita",
            "Pro-Health Chocolate Drink",
            235.0,
            [
                ("size", "500g", 500.0, "g", "g", 500.0, 1.0),
                ("size", "1kg", 1000.0, "g", "g", 1000.0, 1.9),
                ("size", "2kg", 2000.0, "g", "g", 2000.0, 3.6),
            ],
        ),
        (
            "Horlicks",
            "Classic Malt Nutrition Drink",
            245.0,
            [
                ("size", "500g", 500.0, "g", "g", 500.0, 1.0),
                ("size", "1kg", 1000.0, "g", "g", 1000.0, 1.9),
            ],
        ),
        (
            "Boost",
            "Health Drink Chocolate Malt",
            255.0,
            [
                ("size", "500g", 500.0, "g", "g", 500.0, 1.0),
                ("size", "1kg", 1000.0, "g", "g", 1000.0, 1.9),
            ],
        ),
        (
            "Complan",
            "Royal Chocolate Nutrition Drink",
            295.0,
            [
                ("size", "500g", 500.0, "g", "g", 500.0, 1.0),
                ("size", "1kg", 1000.0, "g", "g", 1000.0, 1.9),
            ],
        ),
    ]
    for b, m, p, vars_list in beverage_models:
        v_specs = [
            VariantSpec(
                variant_type=vt,
                variant_value=vv,
                unit_value=uv,
                unit_name=un,
                base_unit=bu,
                total_qty_base=tqb,
                price_mult=pm,
            )
            for vt, vv, uv, un, bu, tqb, pm in vars_list
        ]
        families.append(FamilySpec("Grocery", "Beverages", b, m, p, variants=v_specs))

    # 6. Grocery > Staples
    staple_models = [
        (
            "Fortune",
            "Sunlite Refined Sunflower Oil",
            145.0,
            [
                ("size", "1L", 1.0, "L", "ml", 1000.0, 1.0),
                ("size", "2L", 2.0, "L", "ml", 2000.0, 2.0),
                ("size", "5L", 5.0, "L", "ml", 5000.0, 4.75),
            ],
        ),
        (
            "Fortune",
            "Soya Health Refined Soyabean Oil",
            130.0,
            [
                ("size", "1L", 1.0, "L", "ml", 1000.0, 1.0),
                ("size", "5L", 5.0, "L", "ml", 5000.0, 4.85),
            ],
        ),
        (
            "Fortune",
            "Kachi Ghani Pure Mustard Oil",
            155.0,
            [
                ("size", "1L", 1.0, "L", "ml", 1000.0, 1.0),
                ("size", "2L", 2.0, "L", "ml", 2000.0, 2.0),
                ("size", "5L", 5.0, "L", "ml", 5000.0, 4.8),
            ],
        ),
        (
            "Saffola",
            "Gold Pro Healthy Heart Edible Oil",
            175.0,
            [
                ("size", "1L", 1.0, "L", "ml", 1000.0, 1.0),
                ("size", "2L", 2.0, "L", "ml", 2000.0, 1.95),
                ("size", "5L", 5.0, "L", "ml", 5000.0, 4.75),
            ],
        ),
        (
            "Saffola",
            "Total Pro Heart Blended Oil",
            210.0,
            [
                ("size", "1L", 1.0, "L", "ml", 1000.0, 1.0),
                ("size", "5L", 5.0, "L", "ml", 5000.0, 4.7),
            ],
        ),
        (
            "Dhara",
            "Refined Sunflower Oil",
            140.0,
            [
                ("size", "1L", 1.0, "L", "ml", 1000.0, 1.0),
                ("size", "5L", 5.0, "L", "ml", 5000.0, 4.8),
            ],
        ),
        (
            "Aashirvaad",
            "Superior MP Shudh Chakki Atta",
            55.0,
            [
                ("size", "1kg", 1.0, "kg", "g", 1000.0, 1.0),
                ("size", "5kg", 5.0, "kg", "g", 5000.0, 4.7),
                ("size", "10kg", 10.0, "kg", "g", 10000.0, 9.0),
            ],
        ),
        (
            "Aashirvaad",
            "Select 100% MP Sharbati Atta",
            68.0,
            [
                ("size", "1kg", 1.0, "kg", "g", 1000.0, 1.0),
                ("size", "5kg", 5.0, "kg", "g", 5000.0, 4.75),
            ],
        ),
        (
            "Fortune",
            "Chakki Fresh Pure Atta",
            245.0,
            [
                ("size", "5kg", 5.0, "kg", "g", 5000.0, 1.0),
                ("size", "10kg", 10.0, "kg", "g", 10000.0, 1.95),
            ],
        ),
        (
            "Pillsbury",
            "Chakki Fresh Whole Wheat Atta",
            255.0,
            [
                ("size", "5kg", 5.0, "kg", "g", 5000.0, 1.0),
                ("size", "10kg", 10.0, "kg", "g", 10000.0, 1.92),
            ],
        ),
        (
            "India Gate",
            "Basmati Rice Classic Aged",
            190.0,
            [
                ("size", "1kg", 1.0, "kg", "g", 1000.0, 1.0),
                ("size", "5kg", 5.0, "kg", "g", 5000.0, 4.65),
            ],
        ),
        (
            "India Gate",
            "Basmati Rice Feast Rozzana",
            95.0,
            [
                ("size", "1kg", 1.0, "kg", "g", 1000.0, 1.0),
                ("size", "5kg", 5.0, "kg", "g", 5000.0, 4.7),
            ],
        ),
        (
            "Daawat",
            "Rozana Super Basmati Rice",
            85.0,
            [
                ("size", "1kg", 1.0, "kg", "g", 1000.0, 1.0),
                ("size", "5kg", 5.0, "kg", "g", 5000.0, 4.65),
            ],
        ),
        (
            "Daawat",
            "Super Basmati Rice",
            150.0,
            [
                ("size", "1kg", 1.0, "kg", "g", 1000.0, 1.0),
                ("size", "5kg", 5.0, "kg", "g", 5000.0, 4.8),
            ],
        ),
        (
            "Kohinoor",
            "Charminar Everyday Basmati Rice",
            75.0,
            [
                ("size", "1kg", 1.0, "kg", "g", 1000.0, 1.0),
                ("size", "5kg", 5.0, "kg", "g", 5000.0, 4.8),
            ],
        ),
        (
            "Tata",
            "Salt Vacuum Evaporated Iodised",
            28.0,
            [
                ("size", "1kg", 1.0, "kg", "g", 1000.0, 1.0),
                ("size", "2kg", 2.0, "kg", "g", 2000.0, 1.95),
            ],
        ),
        (
            "Tata",
            "Salt Lite Low Sodium",
            42.0,
            [
                ("size", "1kg", 1.0, "kg", "g", 1000.0, 1.0),
                ("size", "2kg", 2.0, "kg", "g", 2000.0, 1.9),
            ],
        ),
        (
            "24 Mantra",
            "Organic Turmeric Haldi Powder",
            35.0,
            [
                ("size", "100g", 100.0, "g", "g", 100.0, 1.0),
                ("size", "200g", 200.0, "g", "g", 200.0, 1.95),
                ("size", "500g", 500.0, "g", "g", 500.0, 4.5),
            ],
        ),
        (
            "Everest",
            "Tikhalal Hot Red Chilli Powder",
            45.0,
            [
                ("size", "100g", 100.0, "g", "g", 100.0, 1.0),
                ("size", "200g", 200.0, "g", "g", 200.0, 1.9),
                ("size", "500g", 500.0, "g", "g", 500.0, 4.5),
            ],
        ),
        (
            "MDH",
            "Deggi Mirch Natural Red Chilli",
            95.0,
            [
                ("size", "100g", 100.0, "g", "g", 100.0, 1.0),
                ("size", "500g", 500.0, "g", "g", 500.0, 4.7),
            ],
        ),
    ]
    for b, m, p, vars_list in staple_models:
        v_specs = [
            VariantSpec(
                variant_type=vt,
                variant_value=vv,
                unit_value=uv,
                unit_name=un,
                base_unit=bu,
                total_qty_base=tqb,
                price_mult=pm,
            )
            for vt, vv, uv, un, bu, tqb, pm in vars_list
        ]
        families.append(FamilySpec("Grocery", "Staples", b, m, p, variants=v_specs))

    # 7. Grocery > Dairy
    dairy_models = [
        (
            "Amul",
            "Pasteurised Salted Butter",
            58.0,
            [
                ("size", "100g", 100.0, "g", "g", 100.0, 1.0),
                ("size", "500g", 500.0, "g", "g", 500.0, 4.75),
            ],
        ),
        (
            "Amul",
            "Pure Ghee Tin",
            320.0,
            [
                ("size", "500ml", 500.0, "ml", "ml", 500.0, 1.0),
                ("size", "1L", 1.0, "L", "ml", 1000.0, 1.95),
                ("size", "5L", 5.0, "L", "ml", 5000.0, 9.6),
            ],
        ),
        (
            "Amul",
            "Taaza Homogenised Toned Milk",
            36.0,
            [
                ("size", "500ml", 500.0, "ml", "ml", 500.0, 1.0),
                ("size", "1L", 1.0, "L", "ml", 1000.0, 2.0),
            ],
        ),
        (
            "Mother Dairy",
            "Pure Ghee Jar",
            330.0,
            [
                ("size", "500ml", 500.0, "ml", "ml", 500.0, 1.0),
                ("size", "1L", 1.0, "L", "ml", 1000.0, 1.95),
            ],
        ),
        (
            "Kellogg's",
            "Corn Flakes Original Power Of 5",
            99.0,
            [
                ("size", "250g", 250.0, "g", "g", 250.0, 1.0),
                ("size", "500g", 500.0, "g", "g", 500.0, 1.95),
                ("size", "1kg", 1000.0, "g", "g", 1000.0, 3.8),
            ],
        ),
        (
            "Kellogg's",
            "Chocos Crunchy Chocolate",
            110.0,
            [
                ("size", "250g", 250.0, "g", "g", 250.0, 1.0),
                ("size", "500g", 500.0, "g", "g", 500.0, 1.95),
            ],
        ),
        (
            "Quaker",
            "Rolled Wholegrain Oats",
            99.0,
            [
                ("size", "400g", 400.0, "g", "g", 400.0, 1.0),
                ("size", "1kg", 1000.0, "g", "g", 1000.0, 2.15),
            ],
        ),
        (
            "Saffola",
            "Masala Oats Classic Masala",
            160.0,
            [
                ("size", "400g", 400.0, "g", "g", 400.0, 1.0),
                ("size", "1kg", 1000.0, "g", "g", 1000.0, 2.3),
            ],
        ),
    ]
    for b, m, p, vars_list in dairy_models:
        v_specs = [
            VariantSpec(
                variant_type=vt,
                variant_value=vv,
                unit_value=uv,
                unit_name=un,
                base_unit=bu,
                total_qty_base=tqb,
                price_mult=pm,
            )
            for vt, vv, uv, un, bu, tqb, pm in vars_list
        ]
        families.append(FamilySpec("Grocery", "Dairy", b, m, p, variants=v_specs))

    # 8. Personal Care > Haircare
    haircare_models = [
        (
            "Head & Shoulders",
            "Anti Dandruff Cool Menthol Shampoo",
            180.0,
            [
                ("size", "180ml", 180.0, "ml", "ml", 180.0, 1.0),
                ("size", "340ml", 340.0, "ml", "ml", 340.0, 1.9),
                ("size", "650ml", 650.0, "ml", "ml", 650.0, 3.6),
            ],
        ),
        (
            "Head & Shoulders",
            "Smooth & Silky Anti Dandruff Shampoo",
            180.0,
            [
                ("size", "180ml", 180.0, "ml", "ml", 180.0, 1.0),
                ("size", "340ml", 340.0, "ml", "ml", 340.0, 1.9),
            ],
        ),
        (
            "Dove",
            "Daily Shine Health Shampoo",
            175.0,
            [
                ("size", "180ml", 180.0, "ml", "ml", 180.0, 1.0),
                ("size", "340ml", 340.0, "ml", "ml", 340.0, 1.9),
                ("size", "650ml", 650.0, "ml", "ml", 650.0, 3.6),
            ],
        ),
        (
            "Dove",
            "Intense Repair Damage Therapy Shampoo",
            185.0,
            [
                ("size", "180ml", 180.0, "ml", "ml", 180.0, 1.0),
                ("size", "340ml", 340.0, "ml", "ml", 340.0, 1.9),
                ("size", "650ml", 650.0, "ml", "ml", 650.0, 3.6),
            ],
        ),
        (
            "Pantene",
            "Advanced Hairfall Solution Shampoo",
            170.0,
            [
                ("size", "180ml", 180.0, "ml", "ml", 180.0, 1.0),
                ("size", "340ml", 340.0, "ml", "ml", 340.0, 1.9),
                ("size", "650ml", 650.0, "ml", "ml", 650.0, 3.6),
            ],
        ),
        (
            "Tresemme",
            "Keratin Smooth Argan Oil Shampoo",
            215.0,
            [
                ("size", "185ml", 185.0, "ml", "ml", 185.0, 1.0),
                ("size", "580ml", 580.0, "ml", "ml", 580.0, 2.7),
                ("size", "1L", 1.0, "L", "ml", 1000.0, 4.5),
            ],
        ),
        (
            "Clinic Plus",
            "Strong & Long Health Shampoo",
            125.0,
            [
                ("size", "175ml", 175.0, "ml", "ml", 175.0, 1.0),
                ("size", "340ml", 340.0, "ml", "ml", 340.0, 1.8),
                ("size", "650ml", 650.0, "ml", "ml", 650.0, 3.4),
            ],
        ),
        (
            "Parachute",
            "100% Pure Coconut Hair Oil",
            75.0,
            [
                ("size", "100ml", 100.0, "ml", "ml", 100.0, 1.0),
                ("size", "200ml", 200.0, "ml", "ml", 200.0, 1.9),
                ("size", "500ml", 500.0, "ml", "ml", 500.0, 4.4),
                ("size", "1L", 1.0, "L", "ml", 1000.0, 8.5),
            ],
        ),
        (
            "Bajaj",
            "Almond Drops Non Sticky Hair Oil",
            85.0,
            [
                ("size", "100ml", 100.0, "ml", "ml", 100.0, 1.0),
                ("size", "200ml", 200.0, "ml", "ml", 200.0, 1.9),
                ("size", "500ml", 500.0, "ml", "ml", 500.0, 4.4),
            ],
        ),
        (
            "Dabur",
            "Amla Natural Ayurvedic Hair Oil",
            65.0,
            [
                ("size", "100ml", 100.0, "ml", "ml", 100.0, 1.0),
                ("size", "275ml", 275.0, "ml", "ml", 275.0, 2.4),
                ("size", "450ml", 450.0, "ml", "ml", 450.0, 3.8),
            ],
        ),
    ]
    for b, m, p, vars_list in haircare_models:
        v_specs = [
            VariantSpec(
                variant_type=vt,
                variant_value=vv,
                unit_value=uv,
                unit_name=un,
                base_unit=bu,
                total_qty_base=tqb,
                price_mult=pm,
            )
            for vt, vv, uv, un, bu, tqb, pm in vars_list
        ]
        families.append(FamilySpec("Personal Care", "Haircare", b, m, p, variants=v_specs))

    # 9. Personal Care > Skincare
    skincare_models = [
        (
            "Dove",
            "Cream Beauty Bathing Bar",
            55.0,
            [
                ("size", "75g", 75.0, "g", "g", 75.0, 1.0),
                ("pack", "Pack of 4", 300.0, "g", "g", 300.0, 3.55),
                ("pack", "Pack of 8", 600.0, "g", "g", 600.0, 6.9),
            ],
        ),
        (
            "Pears",
            "Pure & Gentle Bathing Bar",
            78.0,
            [
                ("size", "125g", 125.0, "g", "g", 125.0, 1.0),
                ("pack", "Pack of 3", 375.0, "g", "g", 375.0, 2.7),
            ],
        ),
        (
            "Dettol",
            "Original Germ Protection Bathing Bar",
            45.0,
            [
                ("size", "75g", 75.0, "g", "g", 75.0, 1.0),
                ("pack", "Pack of 4", 300.0, "g", "g", 300.0, 3.6),
            ],
        ),
        (
            "Dettol",
            "Original Liquid Handwash Refill",
            99.0,
            [
                ("size", "175ml", 175.0, "ml", "ml", 175.0, 1.0),
                ("size", "675ml", 675.0, "ml", "ml", 675.0, 2.2),
                ("size", "1500ml", 1500.0, "ml", "ml", 1500.0, 4.4),
            ],
        ),
        (
            "Lifebuoy",
            "Total 10 Germ Protection Soap",
            40.0,
            [
                ("pack", "Pack of 4", 300.0, "g", "g", 300.0, 3.5),
                ("pack", "Pack of 8", 600.0, "g", "g", 600.0, 6.8),
            ],
        ),
        (
            "Nivea",
            "Soft Light Moisturizer Cream",
            195.0,
            [
                ("size", "100ml", 100.0, "ml", "ml", 100.0, 1.0),
                ("size", "200ml", 200.0, "ml", "ml", 200.0, 1.8),
                ("size", "300ml", 300.0, "ml", "ml", 300.0, 2.5),
            ],
        ),
        (
            "Nivea",
            "Creme All Season Moisturizer",
            145.0,
            [
                ("size", "100ml", 100.0, "ml", "ml", 100.0, 1.0),
                ("size", "200ml", 200.0, "ml", "ml", 200.0, 1.8),
            ],
        ),
        (
            "Vaseline",
            "Intensive Care Deep Moisture Body Lotion",
            160.0,
            [
                ("size", "100ml", 100.0, "ml", "ml", 100.0, 1.0),
                ("size", "200ml", 200.0, "ml", "ml", 200.0, 1.9),
                ("size", "400ml", 400.0, "ml", "ml", 400.0, 3.4),
            ],
        ),
        (
            "Ponds",
            "Super Light Gel Oil Free Moisturizer",
            149.0,
            [
                ("size", "73g", 73.0, "g", "g", 73.0, 1.0),
                ("size", "147g", 147.0, "g", "g", 147.0, 1.8),
            ],
        ),
        (
            "Himalaya",
            "Purifying Neem Face Wash",
            90.0,
            [
                ("size", "100ml", 100.0, "ml", "ml", 100.0, 1.0),
                ("size", "200ml", 200.0, "ml", "ml", 200.0, 1.85),
                ("size", "400ml", 400.0, "ml", "ml", 400.0, 3.4),
            ],
        ),
    ]
    for b, m, p, vars_list in skincare_models:
        v_specs = [
            VariantSpec(
                variant_type=vt,
                variant_value=vv,
                unit_value=uv,
                unit_name=un,
                base_unit=bu,
                total_qty_base=tqb,
                price_mult=pm,
            )
            for vt, vv, uv, un, bu, tqb, pm in vars_list
        ]
        families.append(FamilySpec("Personal Care", "Skincare", b, m, p, variants=v_specs))

    # 10. Personal Care > Oral Care
    oral_models = [
        (
            "Colgate",
            "MaxFresh Spicy Fresh Red Gel Toothpaste",
            80.0,
            [
                ("size", "80g", 80.0, "g", "g", 80.0, 1.0),
                ("size", "150g", 150.0, "g", "g", 150.0, 1.5),
                ("size", "300g", 300.0, "g", "g", 300.0, 2.7),
            ],
        ),
        (
            "Colgate",
            "Strong Teeth Calcium Boost Toothpaste",
            65.0,
            [
                ("size", "100g", 100.0, "g", "g", 100.0, 1.0),
                ("size", "200g", 200.0, "g", "g", 200.0, 1.8),
                ("size", "500g", 500.0, "g", "g", 500.0, 4.0),
            ],
        ),
        (
            "CloseUp",
            "Everfresh Red Hot Gel Toothpaste",
            75.0,
            [
                ("size", "80g", 80.0, "g", "g", 80.0, 1.0),
                ("size", "150g", 150.0, "g", "g", 150.0, 1.6),
                ("size", "300g", 300.0, "g", "g", 300.0, 2.8),
            ],
        ),
        (
            "Sensodyne",
            "Fresh Gel Sensitivity Relief Toothpaste",
            130.0,
            [
                ("size", "75g", 75.0, "g", "g", 75.0, 1.0),
                ("size", "150g", 150.0, "g", "g", 150.0, 1.85),
            ],
        ),
        (
            "Oral-B",
            "Pro-Health Gum Care Manual Toothbrush",
            60.0,
            [
                ("pack", "Pack of 2", None, None, None, None, 1.0),
                ("pack", "Pack of 4", None, None, None, None, 1.9),
            ],
        ),
    ]
    for b, m, p, vars_list in oral_models:
        v_specs = [
            VariantSpec(
                variant_type=vt,
                variant_value=vv,
                unit_value=uv,
                unit_name=un,
                base_unit=bu,
                total_qty_base=tqb,
                price_mult=pm,
            )
            for vt, vv, uv, un, bu, tqb, pm in vars_list
        ]
        families.append(FamilySpec("Personal Care", "Oral Care", b, m, p, variants=v_specs))

    # 11. Home & Kitchen > Appliances
    appliance_models = [
        (
            "Prestige",
            "Iris 750 Watt Mixer Grinder",
            3199.0,
            [
                ("model_gen", "750W", None, None, None, None, 1.0),
                ("model_gen", "Plus", None, None, None, None, 1.1),
            ],
        ),
        (
            "Prestige",
            "Delight Electric Rice Cooker",
            1995.0,
            [
                ("size", "1.8L", 1.8, "L", "ml", 1800.0, 1.0),
                ("size", "2.8L", 2.8, "L", "ml", 2800.0, 1.35),
            ],
        ),
        (
            "Hawkins",
            "Classic Pressure Cooker",
            1475.0,
            [
                ("size", "3L", 3.0, "L", "ml", 3000.0, 1.0),
                ("size", "5L", 5.0, "L", "ml", 5000.0, 1.25),
                ("size", "8L", 8.0, "L", "ml", 8000.0, 1.6),
            ],
        ),
        (
            "Hawkins",
            "Contura Hard Anodised Pressure Cooker",
            1850.0,
            [
                ("size", "3L", 3.0, "L", "ml", 3000.0, 1.0),
                ("size", "5L", 5.0, "L", "ml", 5000.0, 1.3),
            ],
        ),
        (
            "Philips",
            "HD9306 Electric Kettle Stainless Steel",
            2495.0,
            [
                ("size", "1.5L", 1.5, "L", "ml", 1500.0, 1.0),
                ("size", "1.8L", 1.8, "L", "ml", 1800.0, 1.15),
            ],
        ),
        (
            "Philips",
            "Daily Collection Hand Blender",
            1595.0,
            [
                ("model_gen", "250W", None, None, None, None, 1.0),
                ("model_gen", "300W", None, None, None, None, 1.2),
            ],
        ),
        (
            "Bajaj",
            "Majesty DX 6 Dry Iron",
            899.0,
            [
                ("model_gen", "750W", None, None, None, None, 1.0),
                ("model_gen", "1000W", None, None, None, None, 1.2),
            ],
        ),
        (
            "Pigeon",
            "Cruise 1800 Watt Induction Cooktop",
            1795.0,
            [
                ("model_gen", "1800W", None, None, None, None, 1.0),
                ("model_gen", "2100W", None, None, None, None, 1.25),
            ],
        ),
        (
            "Crompton",
            "Ozone Desert Air Cooler",
            9499.0,
            [
                ("size", "55L", 55.0, "L", "ml", 55000.0, 1.0),
                ("size", "75L", 75.0, "L", "ml", 75000.0, 1.15),
            ],
        ),
    ]
    for b, m, p, vars_list in appliance_models:
        v_specs = [
            VariantSpec(
                variant_type=vt,
                variant_value=vv,
                unit_value=uv,
                unit_name=un,
                base_unit=bu,
                total_qty_base=tqb,
                price_mult=pm,
            )
            for vt, vv, uv, un, bu, tqb, pm in vars_list
        ]
        families.append(FamilySpec("Home & Kitchen", "Appliances", b, m, p, variants=v_specs))

    # 12. Home & Kitchen > Cookware
    cookware_models = [
        (
            "Milton",
            "Pro Cook Non-Stick Fry Pan",
            850.0,
            [
                ("size", "20cm", None, None, None, None, 0.85),
                ("size", "24cm", None, None, None, None, 1.0),
                ("size", "28cm", None, None, None, None, 1.2),
            ],
        ),
        (
            "Milton",
            "Thermosteel Flask Insulated Bottle",
            995.0,
            [
                ("size", "500ml", 500.0, "ml", "ml", 500.0, 1.0),
                ("size", "750ml", 750.0, "ml", "ml", 750.0, 1.2),
                ("size", "1000ml", 1.0, "L", "ml", 1000.0, 1.45),
            ],
        ),
        (
            "Prestige",
            "Omega Deluxe Granite Dosa Tawa",
            1150.0,
            [
                ("size", "25cm", None, None, None, None, 0.9),
                ("size", "28cm", None, None, None, None, 1.0),
                ("size", "30cm", None, None, None, None, 1.15),
            ],
        ),
        (
            "Cello",
            "Infini Stainless Steel Water Bottle",
            450.0,
            [
                ("size", "750ml", 750.0, "ml", "ml", 750.0, 1.0),
                ("size", "1000ml", 1.0, "L", "ml", 1000.0, 1.25),
            ],
        ),
        (
            "Borosil",
            "Klip N Store Microwave Safe Glass Container",
            595.0,
            [
                ("size", "400ml", 400.0, "ml", "ml", 400.0, 1.0),
                ("size", "650ml", 650.0, "ml", "ml", 650.0, 1.25),
            ],
        ),
    ]
    for b, m, p, vars_list in cookware_models:
        v_specs = [
            VariantSpec(
                variant_type=vt,
                variant_value=vv,
                unit_value=uv,
                unit_name=un,
                base_unit=bu,
                total_qty_base=tqb,
                price_mult=pm,
            )
            for vt, vv, uv, un, bu, tqb, pm in vars_list
        ]
        families.append(FamilySpec("Home & Kitchen", "Cookware", b, m, p, variants=v_specs))

    # 13. Fashion > Footwear
    footwear_models = [
        ("Puma", "Smash V2 Leather Sneakers", 3499.0, ["UK 7", "UK 8", "UK 9", "UK 10"]),
        ("Puma", "Flyer Runner Mesh Running Shoes", 2999.0, ["UK 7", "UK 8", "UK 9", "UK 10"]),
        ("Sparx", "SM-648 Breathable Running Shoes", 1199.0, ["UK 7", "UK 8", "UK 9", "UK 10"]),
        ("Sparx", "SS-414 Comfortable Casual Sandals", 899.0, ["UK 7", "UK 8", "UK 9", "UK 10"]),
        ("Bata", "Men Formal Lace Up Oxford Shoes", 1899.0, ["UK 7", "UK 8", "UK 9", "UK 10"]),
        ("Bata", "Men Formal Derby Slip On Shoes", 1999.0, ["UK 7", "UK 8", "UK 9", "UK 10"]),
        ("Red Tape", "Men Athleisure Walking Shoes", 1699.0, ["UK 7", "UK 8", "UK 9", "UK 10"]),
        ("Red Tape", "Men Classic Leather Formal Shoes", 2199.0, ["UK 7", "UK 8", "UK 9", "UK 10"]),
        ("Campus", "North Running Shoes For Men", 1499.0, ["UK 7", "UK 8", "UK 9", "UK 10"]),
        ("Campus", "Rodeo Casual Sneakers", 1299.0, ["UK 7", "UK 8", "UK 9", "UK 10"]),
    ]
    for b, m, p, sizes in footwear_models:
        v_specs = [
            VariantSpec(
                variant_type="size",
                variant_value=s,
                unit_value=None,
                unit_name=None,
                base_unit=None,
                total_qty_base=None,
                price_mult=1.0,
            )
            for s in sizes
        ]
        families.append(FamilySpec("Fashion", "Footwear", b, m, p, variants=v_specs))

    # 14. Fashion > Apparel
    apparel_models = [
        ("Red Tape", "Classic Polo Collar Solid T-Shirt", 799.0, ["M", "L", "XL", "XXL"]),
        ("Red Tape", "Round Neck Cotton Casual T-Shirt", 599.0, ["M", "L", "XL", "XXL"]),
        ("Allen Solly", "Regular Fit Solid Polo T-Shirt", 1099.0, ["M", "L", "XL", "XXL"]),
        ("Allen Solly", "Men Slim Fit Casual Cotton Shirt", 1699.0, ["M", "L", "XL", "XXL"]),
        ("Peter England", "Men Slim Fit Formal Solid Shirt", 1299.0, ["M", "L", "XL", "XXL"]),
        ("Peter England", "Men Straight Fit Casual Chinos", 1499.0, ["30", "32", "34", "36"]),
        ("Van Heusen", "Men Slim Fit Formal Trousers", 1799.0, ["30", "32", "34", "36"]),
        ("Levi's", "511 Slim Fit Stretch Denim Jeans", 2799.0, ["30", "32", "34", "36"]),
        ("Levi's", "512 Tapered Fit Denim Jeans", 2999.0, ["30", "32", "34", "36"]),
        ("Pepe Jeans", "Men Slim Fit Indigo Blue Jeans", 2499.0, ["30", "32", "34", "36"]),
    ]
    for b, m, p, sizes in apparel_models:
        v_specs = [
            VariantSpec(
                variant_type="size",
                variant_value=s,
                unit_value=None,
                unit_name=None,
                base_unit=None,
                total_qty_base=None,
                price_mult=1.0,
            )
            for s in sizes
        ]
        families.append(FamilySpec("Fashion", "Apparel", b, m, p, variants=v_specs))

    # 15. Additional Tech & Storage
    tech_more = [
        (
            "Logitech",
            "B170 Wireless Optical Mouse",
            599.0,
            [("color", "Black", 1.0), ("color", "Blue", 1.0)],
        ),
        ("Logitech", "MK215 Wireless Keyboard and Mouse Combo", 1299.0, [("color", "Black", 1.0)]),
        (
            "Logitech",
            "K380 Multi-Device Bluetooth Keyboard",
            2995.0,
            [("color", "Dark Grey", 1.0), ("color", "Rose", 1.0)],
        ),
        ("Logitech", "C270 HD Webcam", 1995.0, [("color", "Black", 1.0)]),
        (
            "SanDisk",
            "Ultra Dual Drive Luxe Type-C",
            799.0,
            [("storage", "64GB", 1.0), ("storage", "128GB", 1.6), ("storage", "256GB", 2.8)],
        ),
        (
            "SanDisk",
            "Cruzer Blade USB Flash Drive",
            349.0,
            [("storage", "32GB", 1.0), ("storage", "64GB", 1.4), ("storage", "128GB", 2.2)],
        ),
        (
            "SanDisk",
            "Extreme Portable External SSD",
            6999.0,
            [("storage", "500GB", 1.0), ("storage", "1TB", 1.6)],
        ),
        (
            "Seagate",
            "One Touch 2TB External Hard Drive",
            5899.0,
            [("color", "Black", 1.0), ("color", "Silver", 1.0)],
        ),
        (
            "TP-Link",
            "Archer C6 AC1200 Dual Band Gigabit Router",
            2199.0,
            [("model_gen", "V3", 1.0), ("model_gen", "V4", 1.05)],
        ),
        ("TP-Link", "TL-WA850RE WiFi Range Extender", 1399.0, [("color", "White", 1.0)]),
        ("Portronics", "Pure Sound 103 100W Wireless Soundbar", 4999.0, [("color", "Black", 1.0)]),
        ("Zebronics", "Zeb-Juke Bar 3800 Pro Dolby Soundbar", 3999.0, [("color", "Black", 1.0)]),
    ]
    for b, m, p, vars_list in tech_more:
        v_specs = [
            VariantSpec(
                variant_type=vt,
                variant_value=vv,
                unit_value=None,
                unit_name=None,
                base_unit=None,
                total_qty_base=None,
                price_mult=pm,
            )
            for vt, vv, pm in vars_list
        ]
        families.append(
            FamilySpec(
                "Electronics",
                "Smartphones" if "Dual" in m else "Headphones",
                b,
                m,
                p,
                variants=v_specs,
            )
        )

    # 16. Additional Grocery Condiments & Spreads
    condiments = [
        (
            "Kissan",
            "Fresh Tomato Ketchup Sauce",
            120.0,
            [
                ("size", "500g", 500.0, "g", "g", 500.0, 1.0),
                ("size", "1kg", 1.0, "kg", "g", 1000.0, 1.85),
            ],
        ),
        (
            "Maggi",
            "Hot & Sweet Tomato Chilli Sauce",
            140.0,
            [
                ("size", "500g", 500.0, "g", "g", 500.0, 1.0),
                ("size", "1kg", 1.0, "kg", "g", 1000.0, 1.85),
            ],
        ),
        (
            "Dabur",
            "100% Pure Natural Squeezy Honey",
            199.0,
            [
                ("size", "250g", 250.0, "g", "g", 250.0, 1.0),
                ("size", "500g", 500.0, "g", "g", 500.0, 1.8),
                ("size", "1kg", 1.0, "kg", "g", 1000.0, 3.2),
            ],
        ),
        (
            "Saffola",
            "Pure Honey Active Natural",
            180.0,
            [
                ("size", "250g", 250.0, "g", "g", 250.0, 1.0),
                ("size", "500g", 500.0, "g", "g", 500.0, 1.8),
            ],
        ),
        (
            "Nutella",
            "Hazelnut Cocoa Spread",
            299.0,
            [
                ("size", "350g", 350.0, "g", "g", 350.0, 1.0),
                ("size", "750g", 750.0, "g", "g", 750.0, 1.95),
            ],
        ),
        (
            "Kissan",
            "Mixed Fruit Jam Sweet Spread",
            145.0,
            [
                ("size", "500g", 500.0, "g", "g", 500.0, 1.0),
                ("size", "1kg", 1.0, "kg", "g", 1000.0, 1.85),
            ],
        ),
        (
            "Happilo",
            "Premium California Roasted Almonds",
            245.0,
            [
                ("size", "200g", 200.0, "g", "g", 200.0, 1.0),
                ("size", "500g", 500.0, "g", "g", 500.0, 2.2),
                ("size", "1kg", 1.0, "kg", "g", 1000.0, 4.0),
            ],
        ),
        (
            "Happilo",
            "Premium Whole Cashews W320",
            265.0,
            [
                ("size", "200g", 200.0, "g", "g", 200.0, 1.0),
                ("size", "500g", 500.0, "g", "g", 500.0, 2.3),
            ],
        ),
        (
            "Tata Sampann",
            "Unpolished Turmeric Powder Haldi",
            42.0,
            [
                ("size", "100g", 100.0, "g", "g", 100.0, 1.0),
                ("size", "200g", 200.0, "g", "g", 200.0, 1.9),
                ("size", "500g", 500.0, "g", "g", 500.0, 4.4),
            ],
        ),
        (
            "Tata Sampann",
            "High Curcumin Chilli Powder",
            52.0,
            [
                ("size", "100g", 100.0, "g", "g", 100.0, 1.0),
                ("size", "200g", 200.0, "g", "g", 200.0, 1.9),
                ("size", "500g", 500.0, "g", "g", 500.0, 4.5),
            ],
        ),
        (
            "Everest",
            "Chhole Masala Authentic Spice Blend",
            48.0,
            [
                ("size", "100g", 100.0, "g", "g", 100.0, 1.0),
                ("size", "200g", 200.0, "g", "g", 200.0, 1.95),
            ],
        ),
        (
            "Everest",
            "Pav Bhaji Masala Aromatic Spice",
            48.0,
            [
                ("size", "100g", 100.0, "g", "g", 100.0, 1.0),
                ("size", "200g", 200.0, "g", "g", 200.0, 1.95),
            ],
        ),
        (
            "MDH",
            "Chunky Chat Masala Tangy Spice",
            55.0,
            [
                ("size", "100g", 100.0, "g", "g", 100.0, 1.0),
                ("size", "500g", 500.0, "g", "g", 500.0, 4.6),
            ],
        ),
    ]
    for b, m, p, vars_list in condiments:
        v_specs = [
            VariantSpec(
                variant_type=vt,
                variant_value=vv,
                unit_value=uv,
                unit_name=un,
                base_unit=bu,
                total_qty_base=tqb,
                price_mult=pm,
            )
            for vt, vv, uv, un, bu, tqb, pm in vars_list
        ]
        families.append(
            FamilySpec(
                "Grocery",
                "Snacks" if "Spread" in m or "Honey" in m else "Staples",
                b,
                m,
                p,
                variants=v_specs,
            )
        )

    # 17. Additional Personal Care & Grooming
    grooming = [
        (
            "Fiama",
            "Blackcurrant & Bearberry Shower Gel",
            199.0,
            [
                ("size", "250ml", 250.0, "ml", "ml", 250.0, 1.0),
                ("size", "500ml", 500.0, "ml", "ml", 500.0, 1.8),
            ],
        ),
        (
            "Dettol",
            "Original Body Wash Shower Gel",
            175.0,
            [
                ("size", "250ml", 250.0, "ml", "ml", 250.0, 1.0),
                ("size", "500ml", 500.0, "ml", "ml", 500.0, 1.8),
            ],
        ),
        (
            "Nivea Men",
            "Deep Impact Shower Gel",
            195.0,
            [
                ("size", "250ml", 250.0, "ml", "ml", 250.0, 1.0),
                ("size", "500ml", 500.0, "ml", "ml", 500.0, 1.8),
            ],
        ),
        (
            "Fogg",
            "Marco No Gas Body Spray Deodorant",
            240.0,
            [("size", "150ml", 150.0, "ml", "ml", 150.0, 1.0)],
        ),
        (
            "Fogg",
            "Dynamic Body Spray For Men",
            240.0,
            [("size", "150ml", 150.0, "ml", "ml", 150.0, 1.0)],
        ),
        (
            "Axe",
            "Dark Temptation Deodorant Bodyspray",
            225.0,
            [("size", "150ml", 150.0, "ml", "ml", 150.0, 1.0)],
        ),
        (
            "Engage",
            "M1 Perfume Spray For Men",
            210.0,
            [("size", "120ml", 120.0, "ml", "ml", 120.0, 1.0)],
        ),
        (
            "Wild Stone",
            "Edge Perfume Body Spray",
            220.0,
            [("size", "150ml", 150.0, "ml", "ml", 150.0, 1.0)],
        ),
        (
            "Gillette",
            "Mach 3 Manual Shaving Razor",
            350.0,
            [
                ("pack", "Single Razor", None, None, None, None, 1.0),
                ("pack", "Razor with 2 Cartridges", None, None, None, None, 1.6),
            ],
        ),
        (
            "Gillette",
            "Series Sensitive Shave Gel",
            245.0,
            [("size", "195g", 195.0, "g", "g", 195.0, 1.0)],
        ),
        (
            "Dabur",
            "Red Ayurvedic Toothpaste Complete",
            70.0,
            [
                ("size", "100g", 100.0, "g", "g", 100.0, 1.0),
                ("size", "200g", 200.0, "g", "g", 200.0, 1.85),
                ("size", "300g", 300.0, "g", "g", 300.0, 2.7),
            ],
        ),
        (
            "Vicco",
            "Vajradanti Ayurvedic Herbal Paste",
            85.0,
            [
                ("size", "100g", 100.0, "g", "g", 100.0, 1.0),
                ("size", "200g", 200.0, "g", "g", 200.0, 1.85),
            ],
        ),
    ]
    for b, m, p, vars_list in grooming:
        v_specs = [
            VariantSpec(
                variant_type=vt,
                variant_value=vv,
                unit_value=uv,
                unit_name=un,
                base_unit=bu,
                total_qty_base=tqb,
                price_mult=pm,
            )
            for vt, vv, uv, un, bu, tqb, pm in vars_list
        ]
        families.append(
            FamilySpec(
                "Personal Care",
                "Skincare"
                if "Gel" in m or "Deodorant" in m or "Spray" in m or "Shave" in m
                else "Oral Care",
                b,
                m,
                p,
                variants=v_specs,
            )
        )

    # 18. Additional Footwear & Apparel
    fashion_more = [
        ("Adidas", "Stan Smith Iconic Tennis Shoes", 5999.0, ["UK 7", "UK 8", "UK 9", "UK 10"]),
        (
            "Nike",
            "Revolution 6 Next Nature Running Shoes",
            3695.0,
            ["UK 7", "UK 8", "UK 9", "UK 10"],
        ),
        ("Asian", "Tarzan-11 Casual Running Shoes", 799.0, ["UK 7", "UK 8", "UK 9", "UK 10"]),
        ("Asian", "Future-01 Sports Running Shoes", 899.0, ["UK 7", "UK 8", "UK 9", "UK 10"]),
        ("US Polo Assn", "Solid Pique Cotton Polo T-Shirt", 1499.0, ["M", "L", "XL", "XXL"]),
        ("Flying Machine", "Men Straight Fit Stretch Jeans", 1799.0, ["30", "32", "34", "36"]),
        ("Fastrack", "Men Casual Quartz Analog Watch", 1495.0, ["Black", "Brown"]),
        ("Titan", "Karishma Analog Dial Formal Watch", 2295.0, ["Silver", "Gold"]),
        ("Wildcraft", "30L Casual Travel Laptop Backpack", 1599.0, ["Black", "Navy Blue"]),
        ("American Tourister", "32L Casual School and College Backpack", 1799.0, ["Black", "Blue"]),
    ]
    for b, m, p, sizes in fashion_more:
        v_specs = [
            VariantSpec(
                variant_type="size" if sizes[0] in ["UK 7", "M", "30"] else "color",
                variant_value=s,
                unit_value=None,
                unit_name=None,
                base_unit=None,
                total_qty_base=None,
                price_mult=1.0,
            )
            for s in sizes
        ]
        families.append(
            FamilySpec(
                "Fashion", "Footwear" if "Shoes" in m else "Apparel", b, m, p, variants=v_specs
            )
        )

    # 19. Kitchen Utensils, Purifiers, Geysers & Fans
    home_appliances = [
        (
            "Kent",
            "Grand Plus RO UV UF Water Purifier",
            16499.0,
            [
                ("model_gen", "Standard", None, None, None, None, 1.0),
                ("model_gen", "Mineral RO", None, None, None, None, 1.05),
            ],
        ),
        (
            "Aquaguard",
            "Aura Active Copper RO Water Purifier",
            14999.0,
            [
                ("model_gen", "Standard", None, None, None, None, 1.0),
                ("model_gen", "UV+UF", None, None, None, None, 1.05),
            ],
        ),
        (
            "Bajaj",
            "Popular Plus Storage Water Heater Geyser",
            5999.0,
            [
                ("size", "15L", 15.0, "L", "ml", 15000.0, 1.0),
                ("size", "25L", 25.0, "L", "ml", 25000.0, 1.25),
            ],
        ),
        (
            "Havells",
            "Monza EC Storage Water Geyser",
            6799.0,
            [
                ("size", "15L", 15.0, "L", "ml", 15000.0, 1.0),
                ("size", "25L", 25.0, "L", "ml", 25000.0, 1.25),
            ],
        ),
        (
            "Crompton",
            "Arno Neo Storage Water Heater Geyser",
            5499.0,
            [
                ("size", "15L", 15.0, "L", "ml", 15000.0, 1.0),
                ("size", "25L", 25.0, "L", "ml", 25000.0, 1.25),
            ],
        ),
        (
            "Usha",
            "Maxx Air High Speed Table Fan",
            1999.0,
            [
                ("color", "White", None, None, None, None, 1.0),
                ("color", "Blue", None, None, None, None, 1.0),
            ],
        ),
        (
            "Havells",
            "Sprint Pedestal High Speed Stand Fan",
            2899.0,
            [
                ("color", "White", None, None, None, None, 1.0),
                ("color", "Black", None, None, None, None, 1.0),
            ],
        ),
        (
            "Orient Electric",
            "Stand-37 Trendz Pedestal Stand Fan",
            2699.0,
            [
                ("color", "White", None, None, None, None, 1.0),
                ("color", "Crystal Blue", None, None, None, None, 1.0),
            ],
        ),
        (
            "Symphony",
            "Diet 12T Personal Tower Air Cooler",
            5799.0,
            [
                ("size", "12L", 12.0, "L", "ml", 12000.0, 1.0),
                ("size", "20L", 20.0, "L", "ml", 20000.0, 1.2),
            ],
        ),
        (
            "Bajaj",
            "PX 97 Torque New Desert Air Cooler",
            6199.0,
            [
                ("size", "24L", 24.0, "L", "ml", 24000.0, 1.0),
                ("size", "36L", 36.0, "L", "ml", 36000.0, 1.2),
            ],
        ),
        (
            "Wonderchef",
            "Nutri-Blend Personal Countertop Blender",
            2799.0,
            [
                ("pack", "2 Jar", None, None, None, None, 1.0),
                ("pack", "3 Jar", None, None, None, None, 1.25),
            ],
        ),
        (
            "Butterfly",
            "Jet Elite Heavy Duty Mixer Grinder",
            2999.0,
            [
                ("pack", "3 Jar", None, None, None, None, 1.0),
                ("pack", "4 Jar", None, None, None, None, 1.2),
            ],
        ),
        (
            "Pigeon",
            "Mio Flat Non-Stick Dosa Tawa Cookware",
            599.0,
            [
                ("size", "25cm", None, None, None, None, 1.0),
                ("size", "28cm", None, None, None, None, 1.2),
            ],
        ),
        (
            "Prestige",
            "Deluxe Alpha Svachh Stainless Steel Cooker",
            2195.0,
            [
                ("size", "2L", 2.0, "L", "ml", 2000.0, 0.9),
                ("size", "3L", 3.0, "L", "ml", 3000.0, 1.0),
                ("size", "5L", 5.0, "L", "ml", 5000.0, 1.3),
            ],
        ),
        (
            "Hawkins",
            "Hevibase Induction Base Pressure Cooker",
            1850.0,
            [
                ("size", "2L", 2.0, "L", "ml", 2000.0, 0.9),
                ("size", "3L", 3.0, "L", "ml", 3000.0, 1.0),
                ("size", "5L", 5.0, "L", "ml", 5000.0, 1.3),
            ],
        ),
        (
            "Milton",
            "Spotless Steel Single Wall Water Bottle",
            495.0,
            [
                ("size", "750ml", 750.0, "ml", "ml", 750.0, 1.0),
                ("size", "1000ml", 1.0, "L", "ml", 1000.0, 1.2),
            ],
        ),
        (
            "Cello",
            "Lifestyle Stainless Steel Vacuum Flask",
            699.0,
            [
                ("size", "500ml", 500.0, "ml", "ml", 500.0, 1.0),
                ("size", "750ml", 750.0, "ml", "ml", 750.0, 1.2),
                ("size", "1000ml", 1.0, "L", "ml", 1000.0, 1.4),
            ],
        ),
        (
            "Borosil",
            "Glass Lunch Box Set of 3 Microwavable",
            995.0,
            [
                ("size", "320ml", 320.0, "ml", "ml", 320.0, 1.0),
                ("size", "400ml", 400.0, "ml", "ml", 400.0, 1.2),
            ],
        ),
        (
            "Wonderchef",
            "Granite Non Stick Induction Dosa Tawa",
            1299.0,
            [
                ("size", "26cm", None, None, None, None, 1.0),
                ("size", "28cm", None, None, None, None, 1.15),
            ],
        ),
        (
            "Pigeon",
            "Sheen Induction Base Tea Sauce Pan",
            499.0,
            [
                ("size", "1.5L", 1.5, "L", "ml", 1500.0, 1.0),
                ("size", "2L", 2.0, "L", "ml", 2000.0, 1.25),
            ],
        ),
    ]
    for b, m, p, vars_list in home_appliances:
        v_specs = [
            VariantSpec(
                variant_type=vt,
                variant_value=vv,
                unit_value=uv,
                unit_name=un,
                base_unit=bu,
                total_qty_base=tqb,
                price_mult=pm,
            )
            for vt, vv, uv, un, bu, tqb, pm in vars_list
        ]
        families.append(
            FamilySpec(
                "Home & Kitchen",
                "Appliances"
                if "Geyser" in m or "Cooler" in m or "Fan" in m or "Purifier" in m
                else "Cookware",
                b,
                m,
                p,
                variants=v_specs,
            )
        )

    # 20. Laptops & Computing
    laptops = [
        ("HP", "15s 12th Gen Intel Core i3 Laptop", 38990.0, ["8GB 512GB SSD", "16GB 512GB SSD"]),
        ("HP", "Victus Gaming AMD Ryzen 5 Laptop", 54990.0, ["8GB 512GB SSD", "16GB 512GB SSD"]),
        (
            "Dell",
            "Inspiron 3520 Intel Core i3 Laptop",
            37990.0,
            ["8GB 512GB SSD", "16GB 512GB SSD"],
        ),
        ("Dell", "Vostro 3520 Intel Core i5 Laptop", 49990.0, ["8GB 512GB SSD", "16GB 512GB SSD"]),
        (
            "Lenovo",
            "IdeaPad Slim 3 Intel Core i3 Laptop",
            35990.0,
            ["8GB 512GB SSD", "16GB 512GB SSD"],
        ),
        (
            "Lenovo",
            "IdeaPad Gaming 3 AMD Ryzen 5 Laptop",
            48990.0,
            ["8GB 512GB SSD", "16GB 512GB SSD"],
        ),
        (
            "ASUS",
            "Vivobook 15 Intel Core i3 Thin Laptop",
            34990.0,
            ["8GB 512GB SSD", "16GB 512GB SSD"],
        ),
        (
            "ASUS",
            "TUF Gaming F15 Intel Core i5 Laptop",
            52990.0,
            ["8GB 512GB SSD", "16GB 512GB SSD"],
        ),
        ("Acer", "Aspire Lite AMD Ryzen 5 Laptop", 36990.0, ["8GB 512GB SSD", "16GB 512GB SSD"]),
        (
            "Acer",
            "Swift Go 14 OLED Intel Core i5 Laptop",
            59990.0,
            ["16GB 512GB SSD", "16GB 1TB SSD"],
        ),
    ]
    for b, m, p, sizes in laptops:
        v_specs = [
            VariantSpec(
                variant_type="storage",
                variant_value=s,
                unit_value=None,
                unit_name=None,
                base_unit=None,
                total_qty_base=None,
                price_mult=1.0 if "8GB" in s or "512GB SSD" in s else 1.15,
            )
            for s in sizes
        ]
        families.append(FamilySpec("Electronics", "Smartphones", b, m, p, variants=v_specs))

    return families


# Backward compatible master template list
PRODUCT_TEMPLATES: List[ProductTemplate] = []
for _fam in build_families():
    for _v in _fam.variants:
        PRODUCT_TEMPLATES.append(
            ProductTemplate(
                category=_fam.category,
                sub_category=_fam.sub_category,
                brand=_fam.brand,
                model=_fam.model,
                unit_value=_v.unit_value,
                unit_name=_v.unit_name,
                base_unit=_v.base_unit,
                total_qty_base=_v.total_qty_base,
                base_price=round(_fam.base_price * _v.price_mult, 2),
                variant_type=_v.variant_type,
                variant_value=_v.variant_value,
                gtin_prefix=_fam.gtin_prefix,
            )
        )


SELLERS = [
    ("SLR-01", "RetailNet India"),
    ("SLR-02", "Appario Retail"),
    ("SLR-03", "SuperComNet"),
    ("SLR-04", "OmniTech Goods"),
    ("SLR-05", "TrueMart Electronics"),
    ("SLR-06", "PrimeDeals Online"),
    ("SLR-07", "CloudBazaar"),
    ("SLR-08", "IndiaDirect Retail"),
    ("SLR-09", "MetroConsumer Hub"),
    ("SLR-10", "Apex Commerce Pvt Ltd"),
]

FLUFF_PHRASES = [
    "Best Deal!!",
    "100% Genuine",
    "Free Shipping",
    "Special Offer",
    "New Arrival",
    "Limited Edition",
    "Top Rated",
    "Original Quality",
]

CATEGORY_SYNONYMS = {
    "Smartphones": ["Smartphones", "Mobile Phones", "Mobiles & Tablets", "Electronics/Phones"],
    "Headphones": ["Headphones", "Audio & Sound", "Bluetooth Headphones", "Wireless Earbuds"],
    "Smartwatches": ["Smartwatches", "Smart Watches", "Wearables", "Fitness Band"],
    "Snacks": ["Snacks", "Snacks & Packaged Food", "Instant Food", "Biscuits & Snacks"],
    "Beverages": ["Beverages", "Tea & Coffee", "Drinks", "Hot Beverages"],
    "Staples": ["Staples", "Grains & Flour", "Kitchen Staples", "Atta & Cooking Oils"],
    "Dairy": ["Dairy", "Dairy & Eggs", "Milk Products", "Ghee & Butter"],
    "Skincare": ["Skincare", "Skin Care", "Personal Care/Skin", "Body Care"],
    "Haircare": ["Haircare", "Hair Care", "Shampoos & Conditioners"],
    "Oral Care": ["Oral Care", "Dental Care", "Toothpastes & Brushes"],
    "Appliances": ["Appliances", "Kitchen Appliances", "Small Home Appliances"],
    "Cookware": ["Cookware", "Pots & Pans", "Kitchen Cookware Sets"],
    "Footwear": ["Footwear", "Shoes", "Men's Footwear", "Casual Shoes"],
    "Apparel": ["Apparel", "Clothing", "Men's Clothing", "T-Shirts & Tops"],
}


def _format_unit_text(val: Optional[float], unit: Optional[str], rng: random.Random) -> str:
    """Format unit representation with realistic Indian e-commerce variations."""
    if val is None or unit is None:
        return ""

    style = rng.choice(["standard", "spaced", "abbreviated", "fractional", "composite"])

    # Mass variations (g, kg)
    if unit.lower() in ("g", "gm", "grams"):
        if val >= 1000 and style == "composite":
            kg_val = val / 1000.0
            kg_str = f"{kg_val:g}"
            return rng.choice([f"{kg_str}kg", f"{kg_str} kg", f"{kg_str} Kgs", f"{kg_str} Kilo"])
        if val == 500 and style == "fractional":
            return rng.choice(["1/2 kg", "½ kg", "0.5 kg", "0.5kg", "½kg"])
        if val == 250 and style == "fractional":
            return rng.choice(["1/4 kg", "¼ kg", "0.25 kg"])
        if style == "abbreviated":
            return rng.choice(
                [
                    f"{int(val)}g",
                    f"{int(val)} g",
                    f"{int(val)}gm",
                    f"{int(val)} gm",
                    f"{int(val)} GMS",
                ]
            )
        return f"{int(val)} {unit}"

    # Volume variations (ml, L)
    if unit.lower() in ("ml", "l", "ltr"):
        if unit.lower() in ("l", "ltr"):
            # val is in Litres (e.g. 1.5, 3.0, 5.0)
            if style == "abbreviated":
                return rng.choice([f"{val:g}L", f"{val:g} L", f"{val:g} ltr", f"{val:g} Litre"])
            if style == "composite":
                ml_val = int(val * 1000)
                return f"{ml_val} ml"
            if val == 0.5 and style == "fractional":
                return rng.choice(["1/2 L", "½ L", "500ml", "500 ml"])
            return f"{val:g} L"
        else:
            # val is in ml (e.g. 100, 200, 500, 1000)
            if val >= 1000 and style == "composite":
                l_val = val / 1000.0
                l_str = f"{l_val:g}"
                return rng.choice([f"{l_str}L", f"{l_str} L", f"{l_str} ltr", f"{l_str} Litre"])
            if val == 500 and style == "fractional":
                return rng.choice(["1/2 L", "½ L", "500ml", "500 ml"])
            if style == "abbreviated":
                return rng.choice([f"{int(val)}ml", f"{int(val)} ml", f"{int(val)}ML"])
            return f"{int(val)} ml"

    # Count / piece variations
    if unit.lower() in ("pc", "pcs", "piece"):
        if val > 1:
            return rng.choice([f"Pack of {int(val)}", f"{int(val)} pk", f"{int(val)} pcs"])
        return rng.choice(["1 pc", "1 piece", "1 unit"])

    return f"{val:g} {unit}"


def generate_dataset(
    num_products: int = 600,
    num_sellers: int = 10,
    seed: int = 42,
    output_dir: Optional[Path] = None,
    is_stress: bool = False,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Generate synthetic marketplace listings with known ground truth and hard negatives."""
    py_rng = random.Random(seed)
    np_rng = np.random.default_rng(seed)

    sellers = SELLERS[:num_sellers]
    out_dir = output_dir or (Path(__file__).resolve().parent.parent.parent.parent / "data" / "raw")
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Expand product templates into target number of true products
    families = build_families()
    true_products: List[Dict] = []
    cluster_counter = 1
    prod_counter = 1

    for fam in families:
        if len(true_products) >= num_products:
            break
        cluster_id = f"HNC-{cluster_counter:04d}" if len(fam.variants) > 1 else None
        if cluster_id:
            cluster_counter += 1

        for v in fam.variants:
            if len(true_products) >= num_products:
                break
            gtin_body = f"{fam.gtin_prefix}{prod_counter:09d}"
            gtin_check = compute_gtin_checksum(gtin_body)
            valid_gtin13 = f"{gtin_body}{gtin_check}"

            true_products.append(
                {
                    "true_product_id": f"PROD-{prod_counter:05d}",
                    "category": fam.category,
                    "sub_category": fam.sub_category,
                    "brand": fam.brand,
                    "model": fam.model,
                    "unit_value": v.unit_value,
                    "unit_name": v.unit_name,
                    "base_unit": v.base_unit,
                    "total_qty_base": v.total_qty_base,
                    "base_price": round(fam.base_price * v.price_mult, 2),
                    "variant_type": v.variant_type,
                    "variant_value": v.variant_value,
                    "valid_gtin": valid_gtin13,
                    "hard_negative_cluster_id": cluster_id,
                    "is_hard_negative": cluster_id is not None,
                }
            )
            prod_counter += 1

    loop_idx = 2
    while len(true_products) < num_products:
        for fam in families:
            if len(true_products) >= num_products:
                break
            cluster_id = f"HNC-{cluster_counter:04d}" if len(fam.variants) > 1 else None
            if cluster_id:
                cluster_counter += 1
            for v in fam.variants:
                if len(true_products) >= num_products:
                    break
                gtin_body = f"{fam.gtin_prefix}{prod_counter:09d}"
                gtin_check = compute_gtin_checksum(gtin_body)
                valid_gtin13 = f"{gtin_body}{gtin_check}"
                model_name = f"{fam.model} Series {loop_idx}"
                true_products.append(
                    {
                        "true_product_id": f"PROD-{prod_counter:05d}",
                        "category": fam.category,
                        "sub_category": fam.sub_category,
                        "brand": fam.brand,
                        "model": model_name,
                        "unit_value": v.unit_value,
                        "unit_name": v.unit_name,
                        "base_unit": v.base_unit,
                        "total_qty_base": v.total_qty_base,
                        "base_price": round(fam.base_price * v.price_mult, 2),
                        "variant_type": v.variant_type,
                        "variant_value": v.variant_value,
                        "valid_gtin": valid_gtin13,
                        "hard_negative_cluster_id": cluster_id,
                        "is_hard_negative": cluster_id is not None,
                    }
                )
                prod_counter += 1
        loop_idx += 1

    # 2. Generate listings for each true product
    listings_rows = []
    ground_truth_rows = []
    ground_truth_meta_rows = []

    listing_counter = 1
    base_date = datetime(2026, 6, 1)

    for prod in true_products:
        # Determine number of duplicate listings for this product
        if is_stress:
            # Under stress mode, expand to reach ~10,000 listings
            num_listings = py_rng.randint(8, 25)
        else:
            # ~25% singletons, rest 2-8 listings
            if py_rng.random() < 0.25:
                num_listings = 1
            else:
                num_listings = py_rng.randint(2, 8)

        # Distribute sales volume across listings (Poisson / log-normal)
        total_sales_30d = int(np_rng.lognormal(mean=4.0, sigma=1.2))
        sales_splits = np_rng.multinomial(total_sales_30d, [1 / num_listings] * num_listings)

        # Pick sellers for listings
        assigned_sellers = py_rng.sample(sellers, k=min(num_listings, len(sellers)))
        if num_listings > len(sellers):
            assigned_sellers += py_rng.choices(sellers, k=num_listings - len(sellers))

        for idx in range(num_listings):
            listing_id = f"LST-{listing_counter:07d}"
            seller_id, seller_name = assigned_sellers[idx]
            sales = int(sales_splits[idx])

            # Determine noise injection strategy
            noise_type = py_rng.choice(
                [
                    "clean",
                    "casing_punct",
                    "word_order",
                    "unit_variant",
                    "identifier_damage",
                    "brand_typo",
                    "fluff_promo",
                    "combined_noise",
                ]
            )

            # Build listing title components
            brand_str = prod["brand"]
            model_str = prod["model"]
            var_str = prod["variant_value"] if prod["variant_value"] else ""
            unit_disp = _format_unit_text(prod["unit_value"], prod["unit_name"], py_rng)

            # Title construction variations
            title_parts = [brand_str, model_str]
            if var_str:
                title_parts.append(var_str)
            title_parts.append(unit_disp)

            if noise_type in ("word_order", "combined_noise"):
                # Shuffle word tokens (e.g. Galaxy M14 5G Blue 128GB Samsung)
                if py_rng.random() < 0.6:
                    title = f"{model_str} {var_str} {unit_disp} {brand_str}".strip()
                else:
                    title = f"{brand_str} {var_str} {model_str} ({unit_disp})".strip()
            else:
                title = " ".join([p for p in title_parts if p])

            # Add marketing fluff
            if noise_type in ("fluff_promo", "combined_noise") or py_rng.random() < 0.25:
                fluff = py_rng.choice(FLUFF_PHRASES)
                if py_rng.random() < 0.5:
                    title = f"{title} - {fluff}"
                else:
                    title = f"[{fluff}] {title}"

            # Casing & punctuation noise
            if noise_type in ("casing_punct", "combined_noise"):
                case_choice = py_rng.choice(["upper", "lower", "extra_spaces", "hyphens"])
                if case_choice == "upper":
                    title = title.upper()
                elif case_choice == "lower":
                    title = title.lower()
                elif case_choice == "extra_spaces":
                    title = title.replace(" ", "   ")
                elif case_choice == "hyphens":
                    title = title.replace(" ", "-")

            # Brand field variations
            listing_brand = prod["brand"]
            if noise_type in ("brand_typo", "combined_noise"):
                typo_mode = py_rng.choice(["omit", "typo", "alias"])
                if typo_mode == "omit":
                    listing_brand = ""  # Missing from brand field, present only in title
                elif typo_mode == "typo":
                    if "Samsung" in listing_brand:
                        listing_brand = "Samsng"
                    elif "boAt" in listing_brand:
                        listing_brand = "boat"
                    elif "Noise" in listing_brand:
                        listing_brand = "Noyse"
                    elif "Colgate" in listing_brand:
                        listing_brand = "Colgat"
                elif typo_mode == "alias":
                    listing_brand = listing_brand.lower()

            # Category field variation
            category_options = CATEGORY_SYNONYMS.get(
                prod["sub_category"], [f"{prod['category']} > {prod['sub_category']}"]
            )
            listing_category = py_rng.choice(category_options)

            # Identifier (GTIN) damage
            raw_gtin = prod["valid_gtin"]
            if noise_type in ("identifier_damage", "combined_noise") or py_rng.random() < 0.20:
                id_damage = py_rng.choice(
                    [
                        "missing",
                        "scientific_notation",
                        "drop_leading_zero",
                        "bad_checksum",
                        "as_upc",
                    ]
                )
                if id_damage == "missing":
                    raw_gtin = ""
                elif id_damage == "scientific_notation":
                    raw_gtin = f"{float(raw_gtin):.2E}"  # e.g. 8.90E+12 Excel corruption
                elif id_damage == "drop_leading_zero":
                    # Dropped character
                    raw_gtin = raw_gtin[1:]
                elif id_damage == "bad_checksum":
                    # Corrupt last check digit
                    last_digit = int(raw_gtin[-1])
                    bad_digit = (last_digit + 1) % 10
                    raw_gtin = f"{raw_gtin[:-1]}{bad_digit}"
                elif id_damage == "as_upc":
                    # Seller SKU placed into GTIN field
                    raw_gtin = f"{seller_id[:3]}-{py_rng.randint(10000, 99999)}"

            # SKU generation (seller-local)
            sku = f"{seller_id[:3]}-{py_rng.randint(10000, 99999)}"

            # Price variation (+/- 0% to 15%)
            price_variance = py_rng.uniform(-0.10, 0.15)
            calc_price = round(prod["base_price"] * (1.0 + price_variance), 2)

            # Price format representation
            price_fmt = py_rng.choice(["float", "inr_symbol", "rs_prefix", "rs_suffix"])
            if price_fmt == "float":
                listing_price = f"{calc_price:.2f}"
            elif price_fmt == "inr_symbol":
                listing_price = f"₹{int(calc_price):,}"
            elif price_fmt == "rs_prefix":
                listing_price = f"Rs. {int(calc_price)}"
            else:
                listing_price = f"Rs.{int(calc_price)}/-"

            # Optional unit_text and pack_text columns (often empty in real feeds)
            if py_rng.random() < 0.40:
                unit_text = unit_disp
            else:
                unit_text = ""

            if prod["variant_type"] == "pack" and py_rng.random() < 0.5:
                pack_text = prod["variant_value"]
            else:
                pack_text = ""

            # Description (sometimes empty)
            if py_rng.random() < 0.65:
                description = (
                    f"Authentic {prod['brand']} {prod['model']}. Category: {prod['category']}. "
                    f"Offered with standard manufacturer warranty."
                )
            else:
                description = ""

            # Listed on date (within past 180 days)
            days_ago = py_rng.randint(0, 180)
            listed_on = (base_date - timedelta(days=days_ago)).strftime("%Y-%m-%d")

            listings_rows.append(
                {
                    "listing_id": listing_id,
                    "seller_id": seller_id,
                    "seller_name": seller_name,
                    "title": title,
                    "brand": listing_brand,
                    "category": listing_category,
                    "gtin": raw_gtin,
                    "sku": sku,
                    "price": listing_price,
                    "unit_text": unit_text,
                    "pack_text": pack_text,
                    "description": description,
                    "units_sold_30d": sales,
                    "listed_on": listed_on,
                }
            )

            ground_truth_rows.append(
                {
                    "listing_id": listing_id,
                    "true_product_id": prod["true_product_id"],
                }
            )

            ground_truth_meta_rows.append(
                {
                    "listing_id": listing_id,
                    "true_product_id": prod["true_product_id"],
                    "is_hard_negative": prod["is_hard_negative"],
                    "hard_negative_cluster_id": prod["hard_negative_cluster_id"] or "",
                    "noise_type": noise_type,
                    "true_brand": prod["brand"],
                    "true_category": f"{prod['category']} > {prod['sub_category']}",
                    "true_qty_base": prod["total_qty_base"],
                    "true_unit": prod["base_unit"],
                }
            )

            listing_counter += 1

    df_listings = pd.DataFrame(listings_rows)
    df_gt = pd.DataFrame(ground_truth_rows)
    df_gt_meta = pd.DataFrame(ground_truth_meta_rows)

    # Save CSV files
    df_listings.to_csv(out_dir / "listings.csv", index=False)
    df_gt.to_csv(out_dir / "ground_truth.csv", index=False)
    df_gt_meta.to_csv(out_dir / "ground_truth_meta.csv", index=False)

    return df_listings, df_gt, df_gt_meta


def generate_sample_listings(output_path: Optional[Path] = None, seed: int = 42) -> pd.DataFrame:
    """Generate small fixture dataset (~200 listings) for fast tests and Colab."""
    out_dir = (
        output_path.parent
        if output_path
        else (Path(__file__).resolve().parent.parent.parent.parent / "data" / "sample")
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    df_listings, _, _ = generate_dataset(
        num_products=60, num_sellers=5, seed=seed, output_dir=out_dir
    )
    dest = output_path or (out_dir / "listings_small.csv")
    df_listings.to_csv(dest, index=False)
    return df_listings


def generate_all_evaluation_datasets(base_data_dir: Path):
    """Generate dev set (seed 42) and held-out sets (seeds 7 and 99)."""
    # 1. Dev set (seed 42)
    dev_dir = base_data_dir / "raw"
    generate_dataset(num_products=600, num_sellers=10, seed=42, output_dir=dev_dir)

    # 2. Held-out test sets (seeds 7 and 99)
    heldout_7_dir = base_data_dir / "heldout" / "seed_7"
    generate_dataset(num_products=600, num_sellers=10, seed=7, output_dir=heldout_7_dir)

    heldout_99_dir = base_data_dir / "heldout" / "seed_99"
    generate_dataset(num_products=600, num_sellers=10, seed=99, output_dir=heldout_99_dir)

    # 3. Sample fixture
    sample_path = base_data_dir / "sample" / "listings_small.csv"
    generate_sample_listings(sample_path, seed=42)


def main():
    parser = argparse.ArgumentParser(
        description="Generate synthetic marketplace data with ground truth."
    )
    parser.add_argument(
        "--products", type=int, default=600, help="Number of true products (default 600)"
    )
    parser.add_argument("--sellers", type=int, default=10, help="Number of sellers (default 10)")
    parser.add_argument(
        "--seed", type=int, default=42, help="Random seed for reproducibility (default 42)"
    )
    parser.add_argument("--out", type=str, default="data/raw", help="Output directory path")
    parser.add_argument(
        "--stress", action="store_true", help="Generate 10,000 listings for stress testing"
    )
    parser.add_argument(
        "--generate-heldout", action="store_true", help="Generate held-out sets (seeds 7 and 99)"
    )

    args = parser.parse_args()
    out_dir = Path(args.out)

    if args.generate_heldout:
        base_dir = out_dir.parent if out_dir.name in ("raw", "heldout") else out_dir
        print(
            f"Generating dev set (seed 42) and held-out evaluation sets (seeds 7, 99) in {base_dir}..."
        )
        generate_all_evaluation_datasets(base_dir)
        print("All dev and held-out datasets successfully generated.")
        return

    target_products = 2000 if args.stress else args.products
    print(
        f"Generating synthetic catalog: products={target_products}, sellers={args.sellers}, seed={args.seed}, stress={args.stress}"
    )
    df_listings, df_gt, df_meta = generate_dataset(
        num_products=target_products,
        num_sellers=args.sellers,
        seed=args.seed,
        output_dir=out_dir,
        is_stress=args.stress,
    )
    print(
        f"Generated {len(df_listings)} listings across {df_gt['true_product_id'].nunique()} products."
    )
    hard_neg_pct = df_meta["is_hard_negative"].mean() * 100
    print(f"Hard-negative listings: {df_meta['is_hard_negative'].sum()} ({hard_neg_pct:.1f}%)")
    print(
        f"Saved: {out_dir / 'listings.csv'}, {out_dir / 'ground_truth.csv'}, {out_dir / 'ground_truth_meta.csv'}"
    )


if __name__ == "__main__":
    main()
