# 04 — Data Specification & Synthetic Generator

No dataset is provided, so `src/catalogiq/synth/generate.py` creates a realistic Indian-marketplace catalogue
with **known ground truth** (this is what lets us report real precision/recall).
CLI: `python -m catalogiq.synth.generate --products 600 --sellers 10 --seed 42 --out data/raw/`.
Outputs: `listings.csv` (what the system sees) and `ground_truth.csv` (`listing_id, true_product_id`) — the engine must never read ground truth except in `evaluate.py` and tests.

## Scale
~600 true products → ~2,200 listings (1–8 listings each; ~25% singletons) from 10 sellers. Also a `--stress` option for 10k listings to test performance.

## Categories (canonical 2-level taxonomy)
Electronics > Smartphones, Headphones, Smartwatches · Grocery > Snacks, Beverages, Staples, Dairy · Personal Care > Skincare, Haircare, Oral Care ·
Home & Kitchen > Appliances, Cookware · Fashion > Footwear, Apparel. Use real-sounding Indian-market brands (Samsung, Boat, Noise, Maggi, Amul, Tata Tea, Dove, Colgate, Prestige, Puma, etc.) — brand lists go in `config/brands.yaml` with aliases.

## Noise injected per duplicate listing (probabilities configurable)
| Noise | Examples |
|---|---|
| Case/punctuation/spacing | `Boat Rockerz 450` / `BOAT-ROCKERZ  450!!` |
| Word order | `Samsung Galaxy M14 5G 128GB Blue` / `Galaxy M14 5G Blue 128 GB Samsung` |
| Brand variants & typos | `Samsung`/`SAMSUNG`/`Samsng`/missing brand (only in title) |
| Units | `500 g`, `500g`, `500gm`, `0.5 kg`, `1/2 kg`, `500 GMS` |
| Pack notation | `Pack of 6`, `6 x 200ml`, `6pk`, `200 ml (Pack Of 6)`, `1200ml` |
| Category variants | `Mobiles & Tablets`, `Smartphones`, `Mobile Phones`, `Electronics/Phones` |
| Identifier damage | valid GTIN-13; 12-digit UPC; missing leading zero; `8.90E+12` Excel corruption; missing; seller SKU in different formats |
| Marketing fluff | `Best Deal!!`, `100% Original`, `Free Shipping`, `(New Arrival)` |
| Price | ±0–15% seller variance; formats `₹1,299`, `Rs.1299/-`, `1299.00` |
| Description | optional text, sometimes empty |
| Sales | `units_sold_30d` per listing (Poisson-like, heavy-tailed) so the sales split across duplicates |

## Hard negatives (≥ 15% of products) — essential
Same brand/series but genuinely different product, must stay separate:
different storage/RAM (`128GB` vs `256GB`), different colour, different pack size (`Maggi 70g` vs `140g`), different flavour,
different model generation (`Rockerz 450` vs `Rockerz 450 Pro`), same title with different valid GTIN.
Store `hard_negative_group` flag in a separate `ground_truth_meta.csv` so evaluation can report precision on this subset.

## listings.csv columns
`listing_id, seller_id, seller_name, title, brand, category, gtin, sku, price, unit_text, pack_text, description, units_sold_30d, listed_on`
(`unit_text` / `pack_text` often empty — quantity is frequently only inside the title.)
Also ship `data/sample/listings_small.csv` (≈200 rows) for fast tests/Colab smoke runs.

## Upload schema handling
Uploaded CSVs: auto-map columns via fuzzy header matching with a mapping UI (title required; others optional). Missing columns degrade gracefully (rules exclude missing evidence).
