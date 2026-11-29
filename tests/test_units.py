"""Unit tests for unit and quantity parsing (src/catalogiq/standardize/units.py).

Verifies all must-have cases specified in docs/05_TEST_AND_EVAL_PLAN.md.
"""

from catalogiq.standardize.units import parse_quantity


def test_standard_grams_variations():
    """Verify 500g, 0.5 kg, 1/2 kg, ½kg, 500 GMS all resolve to 500.0 g."""
    inputs = [
        "Tata Tea Gold 500g",
        "Tata Tea Gold 0.5 kg",
        "Tata Tea Gold 1/2 kg",
        "Tata Tea Gold ½kg",
        "Tata Tea Gold ½ kg",
        "Tata Tea Gold 500 GMS",
        "Tata Tea Gold 500 gm",
        "Tata Tea Gold 500 grams",
    ]
    for inp in inputs:
        res = parse_quantity(inp)
        assert res.total_qty_base == 500.0, f"Failed for '{inp}': got {res.total_qty_base}"
        assert res.base_unit == "g", f"Failed for '{inp}': got base_unit {res.base_unit}"


def test_composite_multipack_notations():
    """Verify 6 x 200 ml, 2*500g, and pack of 6."""
    # 6 x 200 ml -> 1200 ml
    res_6x200 = parse_quantity("Frooti Mango Drink 6 x 200 ml")
    assert res_6x200.pack_count == 6
    assert res_6x200.qty_value == 200.0
    assert res_6x200.total_qty_base == 1200.0
    assert res_6x200.base_unit == "ml"

    # 2*500g -> 1000 g
    res_2x500 = parse_quantity("Aashirvaad Atta 2*500g")
    assert res_2x500.pack_count == 2
    assert res_2x500.qty_value == 500.0
    assert res_2x500.total_qty_base == 1000.0
    assert res_2x500.base_unit == "g"

    # Pack of 6 standalone
    res_pack6 = parse_quantity("Coke Cans (Pack of 6)")
    assert res_pack6.pack_count == 6
    assert res_pack6.total_qty_base == 6.0
    assert res_pack6.base_unit == "pc"


def test_volume_units():
    """Verify 1.5L and 750 ml."""
    res_1_5l = parse_quantity("Philips Electric Kettle 1.5L")
    assert res_1_5l.total_qty_base == 1500.0
    assert res_1_5l.base_unit == "ml"

    res_1_5l_hyphen = parse_quantity("Electric Kettle 1.5-Litre")
    assert res_1_5l_hyphen.total_qty_base == 1500.0
    assert res_1_5l_hyphen.base_unit == "ml"

    res_750ml = parse_quantity("Head & Shoulders Shampoo 750 ml")
    assert res_750ml.total_qty_base == 750.0
    assert res_750ml.base_unit == "ml"


def test_no_unit_title_returns_none():
    """Verify titles with no physical quantity return None."""
    no_unit_titles = [
        "Samsung Galaxy M14 5G 128GB",
        "Apple iPhone 15 Blue",
        "Puma Smash V2 Leather Sneakers UK 8",
        "boAt Rockerz 450 Pro",
        "Bata Oxford Formal Shoes",
    ]
    for title in no_unit_titles:
        res = parse_quantity(title)
        assert res.total_qty_base is None, f"Expected None for '{title}', got {res.total_qty_base}"
        assert res.qty_unit is None


def test_network_and_storage_not_confused_with_grams():
    """Verify 5G cellular and 128GB storage are NOT parsed as grams."""
    res_phone = parse_quantity("Samsung Galaxy M14 5G 128GB")
    assert res_phone.total_qty_base is None
    assert res_phone.qty_unit != "g"


def test_equivalent_forms_base_equality():
    """Verify equality of equivalent forms in base units."""
    q_kg = parse_quantity("Sugar 1 kg")
    q_g = parse_quantity("Sugar 1000g")
    assert q_kg.total_qty_base == q_g.total_qty_base == 1000.0

    q_l = parse_quantity("Milk 1 L")
    q_ml = parse_quantity("Milk 1000 ml")
    assert q_l.total_qty_base == q_ml.total_qty_base == 1000.0
