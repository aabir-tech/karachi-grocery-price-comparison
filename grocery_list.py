"""
The canonical 63-item family-of-4 Karachi grocery list this project was
built around. Swap this list (or pass your own) to reproduce the same
pipeline for a different shopping list - that reusability was one of the
original goals of this project.

Each entry is (search_query, category) - search_query is what actually
gets sent to each outlet, which is sometimes NOT the display name (e.g.
Naheed needed "chana daal" not "daal chana" - see README's Known Quirks
section). Where an outlet needs different phrasing than the others, that's
handled in compare.py's OUTLET_QUERY_OVERRIDES, not here.
"""

GROCERY_LIST = [
    # Staples
    ("atta 10kg", "Staples"),
    ("basmati rice 5kg", "Staples"),
    ("daal chana 1kg", "Staples"),
    ("daal masoor 1kg", "Staples"),
    ("daal mash 1kg", "Staples"),
    ("sugar 5kg", "Staples"),
    ("cooking oil 5l", "Staples"),
    ("banaspati ghee 2.5kg", "Staples"),
    ("salt 800g", "Staples"),
    ("vermicelli seviyan 200g", "Staples"),
    # Dairy & Eggs
    ("milk 1l", "Dairy"),
    ("yogurt 1kg", "Dairy"),
    ("butter 200g", "Dairy"),
    ("cheddar cheese slices 200g", "Dairy"),
    ("cooking cream 200ml", "Dairy"),
    ("eggs tray 30", "Dairy"),
    # Vegetables
    ("onion 1kg", "Vegetables"),
    ("tomato 1kg", "Vegetables"),
    ("potato 1kg", "Vegetables"),
    ("garlic 250g", "Vegetables"),
    ("ginger 250g", "Vegetables"),
    ("green chilli 250g", "Vegetables"),
    ("capsicum 250g", "Vegetables"),
    ("cucumber", "Vegetables"),
    ("spinach", "Vegetables"),
    ("coriander", "Vegetables"),
    ("mint pudina", "Vegetables"),
    ("bhindi okra 500g", "Vegetables"),
    ("karela", "Vegetables"),
    ("lemon", "Vegetables"),
    # Fruits
    ("banana dozen", "Fruits"),
    ("apple 1kg", "Fruits"),
    ("orange 1kg", "Fruits"),
    ("mango 1kg", "Fruits"),
    ("watermelon", "Fruits"),
    # Meat / Poultry / Seafood
    ("chicken boneless", "Meat"),
    ("whole chicken", "Meat"),
    ("beef", "Meat"),
    ("rahu fish", "Meat"),
    # Spices
    ("red chilli powder 200g", "Spices"),
    ("turmeric powder 200g", "Spices"),
    ("coriander powder 200g", "Spices"),
    ("zeera cumin 100g", "Spices"),
    ("garam masala 100g", "Spices"),
    ("biryani masala", "Spices"),
    ("black pepper 50g", "Spices"),
    # Bakery
    ("bread large", "Bakery"),
    ("rusk", "Bakery"),
    ("nan khatai", "Bakery"),
    # Snacks & Beverages
    ("tea 900g", "Snacks"),
    ("biscuits", "Snacks"),
    ("chips", "Snacks"),
    ("juice 1l", "Snacks"),
    ("soft drink 1.5l", "Snacks"),
    ("mineral water", "Snacks"),
    # Frozen
    ("frozen peas 500g", "Frozen"),
    ("frozen paratha", "Frozen"),
    ("ice cream 1l", "Frozen"),
    # Household
    ("dish wash liquid", "Household"),
    ("detergent powder 1kg", "Household"),
    ("toilet cleaner", "Household"),
    ("tissue paper box", "Household"),
    ("garbage bags", "Household"),
]

assert len(GROCERY_LIST) == 63, f"expected 63 items, got {len(GROCERY_LIST)}"
