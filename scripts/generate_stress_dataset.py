"""Generate an out-of-distribution 'stress' test dataset for CatalogIQ.

Stress Dimensions:
1. Unseen Brands (brands not present in config/brands.yaml)
2. Unseen Variant Colors (colors not present in config/rules.yaml variant lexicon)
3. Marketplace Abbreviations (bt, blk, wht, sz, pk, etc.)
4. Heavy Noise Perturbations (OCR typos, float damage, high missingness)
"""

import random
from pathlib import Path

import pandas as pd

from catalogiq.synth.generate import compute_gtin_checksum

UNSEEN_BRANDS = [
    ("Nothing", "Electronics", "Smartphones"),
    ("Sennheiser", "Electronics", "Headphones"),
    ("Anker", "Electronics", "Accessories"),
    ("Skullcandy", "Electronics", "Headphones"),
    ("Skechers", "Fashion", "Footwear"),
    ("Asics", "Fashion", "Footwear"),
    ("Under Armour", "Fashion", "Sportswear"),
    ("Dabur", "Grocery", "Health Foods"),
    ("Patanjali", "Grocery", "Ayurvedic"),
    ("Bikaji", "Grocery", "Snacks"),
    ("Everest", "Grocery", "Spices"),
    ("Mamaearth", "Personal Care", "Skincare"),
    ("mCaffeine", "Personal Care", "Body Care"),
    ("Dot & Key", "Personal Care", "Sunscreen"),
    ("Havells", "Home & Kitchen", "Appliances"),
    ("Crompton", "Home & Kitchen", "Fans"),
    ("Borosil", "Home & Kitchen", "Glassware"),
    ("Tupperware", "Home & Kitchen", "Containers"),
]

UNSEEN_COLORS = [
    "Mauve",
    "Taupe",
    "Periwinkle",
    "Chartreuse",
    "Vermilion",
    "Obsidian",
    "Emerald",
    "Burgundy",
    "Ochre",
    "Cerulean",
    "Lilac",
    "Copper",
    "Graphite",
    "Gunmetal",
    "Espresso",
    "Khaki",
    "Ruby",
    "Sapphire",
    "Onyx",
    "Ivory",
    "Pewter",
    "Mocha",
    "Terracotta",
    "Sand",
]

ABBREVIATIONS = {
    "bluetooth": "bt",
    "wireless": "wl",
    "black": "blk",
    "white": "wht",
    "size": "sz",
    "quantity": "qty",
    "pack": "pk",
    "generation": "gen",
    "speaker": "spk",
    "phone": "ph",
    "headphone": "headph",
    "charger": "chrg",
    "cable": "cbl",
    "silver": "silv",
    "green": "grn",
    "blue": "blu",
}

FLUFF_PHRASES = [
    "[HOT SALE!!]",
    "[50% OFF TODAY]",
    "*ORIGINAL*",
    "[FACTORY SEALED]",
    "[LIMITED EDITION]",
    "[BEST PRICE EVER]",
    "[CLEARANCE STOCK]",
]

SELLERS = [
    ("SLR-S1", "Apex Retail India"),
    ("SLR-S2", "Bharat Cloud Sellers"),
    ("SLR-S3", "QuickCommerce Hub"),
    ("SLR-S4", "Desi Deals Direct"),
    ("SLR-S5", "Metro Mart Express"),
    ("SLR-S6", "Zenith Commerce"),
    ("SLR-S7", "Urban Cart Retail"),
    ("SLR-S8", "Omni Channel Logistics"),
]


def make_heavy_typo(text: str, rng: random.Random) -> str:
    """Inject realistic OCR, phonetic, and keyboard typos."""
    chars = list(text)
    if len(chars) < 4:
        return text
    typo_type = rng.choice(["swap", "drop", "ocr", "duplicate"])
    idx = rng.randint(1, len(chars) - 2)
    if typo_type == "swap":
        chars[idx], chars[idx + 1] = chars[idx + 1], chars[idx]
    elif typo_type == "drop":
        chars.pop(idx)
    elif typo_type == "ocr":
        ocr_map = {"o": "0", "i": "1", "s": "5", "b": "8", "e": "3"}
        c_low = chars[idx].lower()
        if c_low in ocr_map:
            chars[idx] = ocr_map[c_low]
    elif typo_type == "duplicate":
        chars.insert(idx, chars[idx])
    return "".join(chars)


def apply_abbreviations(text: str, rng: random.Random) -> str:
    """Randomly substitute full words with marketplace abbreviations."""
    words = text.split()
    new_words = []
    for w in words:
        w_low = w.lower()
        if w_low in ABBREVIATIONS and rng.random() < 0.65:
            new_words.append(ABBREVIATIONS[w_low])
        else:
            new_words.append(w)
    return " ".join(new_words)


def generate_stress_dataset(output_dir: Path, seed: int = 9999):
    """Generate 600 product families with stress vocabulary and heavy noise."""
    output_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)

    # 1. Build product families
    products = []
    prod_id_counter = 1000
    gtin_prefix = 890999000000

    for brand, cat, subcat in UNSEEN_BRANDS:
        # Create 15-20 distinct product lines per brand
        for line_idx in range(1, 16):
            base_model = f"Series-{line_idx}X"
            family_cluster_id = f"HNC-STRESS-{brand[:3].upper()}-{line_idx:02d}"
            base_price = round(rng.uniform(150, 45000), 2)

            # Variants: 2-3 unseen color or size variants
            chosen_colors = rng.sample(UNSEEN_COLORS, k=rng.choice([2, 3]))
            for v_idx, color in enumerate(chosen_colors):
                prod_id = f"STR-P{prod_id_counter:05d}"
                prod_id_counter += 1

                # Valid GTIN
                gtin_base = f"{gtin_prefix + prod_id_counter:012d}"
                valid_gtin = f"{gtin_base}{compute_gtin_checksum(gtin_base)}"

                products.append(
                    {
                        "true_product_id": prod_id,
                        "brand": brand,
                        "category": cat,
                        "sub_category": subcat,
                        "model": base_model,
                        "variant_type": "color",
                        "variant_value": color,
                        "base_price": base_price,
                        "valid_gtin": valid_gtin,
                        "hard_negative_cluster_id": family_cluster_id,
                    }
                )

    # Sample exactly 600 products
    products = products[:600]
    print(
        f"Constructed {len(products)} out-of-distribution product variants across {len(set(p['hard_negative_cluster_id'] for p in products))} families."
    )

    # 2. Simulate 8 merchants listing these products
    listings = []
    ground_truth = []
    metadata = []
    lst_id_counter = 1

    for prod in products:
        # Each product is listed by 3 to 5 sellers (creating duplicates)
        num_copies = rng.randint(3, 5)
        chosen_sellers = rng.sample(SELLERS, k=num_copies)

        for seller_id, seller_name in chosen_sellers:
            lid = f"LST-STR-{lst_id_counter:06d}"
            lst_id_counter += 1

            # Construct title with heavy perturbations
            brand = prod["brand"]
            model = prod["model"]
            color = prod["variant_value"]
            category = prod["sub_category"]

            title_elements = [brand, model, color, category]
            if rng.random() < 0.50:
                # Word order permutation
                rng.shuffle(title_elements)

            raw_title = " ".join(title_elements)
            # Apply marketplace abbreviations
            raw_title = apply_abbreviations(raw_title, rng)

            # Inject heavy typos
            if rng.random() < 0.35:
                raw_title = make_heavy_typo(raw_title, rng)

            # Inject promotional fluff
            if rng.random() < 0.40:
                fluff = rng.choice(FLUFF_PHRASES)
                if rng.random() < 0.5:
                    raw_title = f"{fluff} {raw_title}"
                else:
                    raw_title = f"{raw_title} {fluff}"

            # GTIN damage (45% missing or corrupted)
            gtin = prod["valid_gtin"]
            if rng.random() < 0.45:
                damage_mode = rng.choice(["missing", "scientific_notation", "corrupt_digit"])
                if damage_mode == "missing":
                    gtin = ""
                elif damage_mode == "scientific_notation":
                    gtin = f"{float(gtin):.2E}"
                elif damage_mode == "corrupt_digit":
                    gtin = gtin[:-1] + str((int(gtin[-1]) + 1) % 10)

            # Price variance (+/- 15%)
            price = round(prod["base_price"] * (1.0 + rng.uniform(-0.15, 0.15)), 2)

            listings.append(
                {
                    "listing_id": lid,
                    "seller_id": seller_id,
                    "seller_name": seller_name,
                    "title": raw_title,
                    "brand": brand if rng.random() > 0.15 else "",
                    "category": f"{prod['category']} > {category}",
                    "price": f"₹{int(price):,}" if rng.random() < 0.5 else f"{price:.2f}",
                    "barcode": gtin,
                    "sku": f"{seller_id[:3]}-{rng.randint(10000, 99999)}",
                    "units_sold_30d": rng.randint(5, 120),
                }
            )

            ground_truth.append(
                {
                    "listing_id": lid,
                    "true_product_id": prod["true_product_id"],
                }
            )

            metadata.append(
                {
                    "listing_id": lid,
                    "true_product_id": prod["true_product_id"],
                    "hard_negative_cluster_id": prod["hard_negative_cluster_id"],
                    "is_hard_negative": True,
                }
            )

    df_listings = pd.DataFrame(listings)
    df_gt = pd.DataFrame(ground_truth)
    df_meta = pd.DataFrame(metadata)

    df_listings.to_csv(output_dir / "listings.csv", index=False)
    df_gt.to_csv(output_dir / "ground_truth.csv", index=False)
    df_meta.to_csv(output_dir / "ground_truth_meta.csv", index=False)

    print(f"Generated {len(df_listings):,} listings for stress dataset at {output_dir}")
    return df_listings, df_gt, df_meta


if __name__ == "__main__":
    generate_stress_dataset(Path("data/heldout/stress"), seed=9999)
