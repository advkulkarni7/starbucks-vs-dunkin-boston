"""Task 9 [D53]: the coffee-first mapping on synthetic categories, and own-brand exclusion."""

from coffee import competitors as c


def test_overture_mapping():
    assert c.classify_overture("coffee_shop", [], "Render Coffee")[0] == "coffee_first"
    assert c.classify_overture("coffee_shop", [], "Argo Tea")[0] == "comparison"  # tea-first
    assert c.classify_overture("cafe", [], "Cafe Fleuri")[0] == "comparison"
    assert c.classify_overture("cafe", ["coffee_shop"], "Ashburton Cafe")[0] == "coffee_first"
    assert c.classify_overture("cafe", [], "Corner Cafe", osm_coffee=True)[0] == "coffee_first"
    assert c.classify_overture("cafe", [], "Rebecca's Cafe")[0] == "comparison"  # chain list
    assert c.classify_overture("bakery", ["coffee_shop"], "Flour Bakery")[0] == "coffee_first"
    assert c.classify_overture("bakery", [], "A & L Bakery")[0] == "comparison"
    assert c.classify_overture("bubble_tea_shop", [], "Chatime")[0] == "excluded"
    assert c.classify_overture("restaurant", [], "Gloria's Cafe")[0] == "lead"  # name only
    assert c.classify_overture("bank", [], "Branch 12")[0] == "excluded"


def test_osm_mapping():
    assert c.classify_osm("coffee_shop", "Anything")[0] == "coffee_first"
    assert c.classify_osm(None, "Boston Common Coffee Co.")[0] == "coffee_first"
    assert c.classify_osm(None, "Lil Italy")[0] == "comparison"  # coffee not shown to lead
    assert c.classify_osm("bubble_tea", "Tea By The Sea")[0] == "excluded"
    assert c.classify_osm(None, "Madame Tea")[0] == "comparison"


def test_own_brands_are_not_competitors():
    assert c.own_brand("Dunkin'", None) and c.own_brand("Starbucks Reserve", None)
    assert c.own_brand("Anything", "Q37158")
    assert not c.own_brand("Pavement Coffeehouse", None)
    aliases = [{"key": "caffe_nero", "name_patterns": ["caffe nero"], "wikidata": "Q675808"}]
    assert c.chain_of("Caffè Nero", None, aliases) == "caffe_nero"
    assert c.chain_of("Corner Cafe", None, aliases) is None  # unbranded, not "independent"
