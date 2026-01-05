#!/usr/bin/env python3
"""
Tests for Recipe Remixer

Runs through the main features to make sure nothing's broken:
- Parser can handle real recipe text
- Flavor database returns actual data
- Compatibility scores make sense
- Fusion doesn't crash and produces usable output

Run with: python test_recipe_remixer.py
"""

import sys
from typing import Optional

from models.recipe import Recipe, Ingredient
from services.parser import RecipeParser
from services.compatibility import CompatibilityAnalyzer
from services.fusion import RecipeFusion
from utils.flavor_db import get_flavor_profile, find_similar_ingredients

# Test recipe texts
CHOCOLATE_CAKE_RECIPE = """
Classic Chocolate Cake

Ingredients:
2 cups all-purpose flour
2 cups granulated sugar
3/4 cup unsweetened cocoa powder
2 tsp baking soda
1 tsp baking powder
1 tsp salt
2 large eggs
1 cup buttermilk
1 cup hot water
1/2 cup vegetable oil
2 tsp vanilla extract

Instructions:
1. Preheat oven to 350°F (175°C). Grease and flour two 9-inch round cake pans.
2. In a large bowl, whisk together flour, sugar, cocoa powder, baking soda, baking powder, and salt.
3. Add eggs, buttermilk, oil, and vanilla extract. Beat with an electric mixer on medium speed for 2 minutes.
4. Stir in hot water (batter will be thin). Pour batter evenly into prepared pans.
5. Bake for 30 to 35 minutes, or until a toothpick inserted in center comes out clean.
6. Cool in pans for 10 minutes, then remove to wire racks to cool completely.
7. Frost with your favorite chocolate frosting and serve.
"""

CHILI_RECIPE = """
Hearty Beef Chili

Ingredients:
2 lbs ground beef
1 large onion, diced
4 cloves garlic, minced
2 cans diced tomatoes (14.5 oz each)
2 cans kidney beans, drained
1 can tomato paste (6 oz)
2 tbsp chili powder
1 tbsp cumin
1 tsp paprika
1/2 tsp cayenne pepper
1 tsp salt
1/2 tsp black pepper
1 cup beef broth

Instructions:
1. In a large pot, brown the ground beef over medium-high heat, breaking it into crumbles.
2. Add diced onion and cook until softened, about 5 minutes.
3. Add garlic and sauté for 1 minute until fragrant.
4. Stir in chili powder, cumin, paprika, cayenne, salt, and pepper. Cook for 1 minute.
5. Add diced tomatoes, tomato paste, kidney beans, and beef broth.
6. Bring to a boil, then reduce heat and simmer for 45 minutes to 1 hour.
7. Stir occasionally. Adjust seasoning to taste.
8. Serve hot with shredded cheese, sour cream, and chopped green onions.
"""

THAI_CURRY_RECIPE = """
Thai Green Curry

Ingredients:
1 lb chicken breast, sliced
2 tbsp green curry paste
1 can coconut milk (14 oz)
1 tbsp fish sauce
1 tsp palm sugar
1 red bell pepper, sliced
1 cup bamboo shoots
1 cup Thai basil leaves
2 kaffir lime leaves
1 tbsp vegetable oil

Instructions:
1. Heat oil in a wok over high heat.
2. Add curry paste and stir-fry for 30 seconds until fragrant.
3. Add chicken and cook until no longer pink, about 4 minutes.
4. Pour in coconut milk and bring to a simmer.
5. Add fish sauce, palm sugar, and kaffir lime leaves.
6. Add bell pepper and bamboo shoots, cook for 3 minutes.
7. Remove from heat and stir in Thai basil.
8. Serve over jasmine rice.
"""


def print_header(title: str):
    """Print a formatted section header."""
    print("\n" + "=" * 70)
    print(f"  🧪 {title}")
    print("=" * 70 + "\n")


def print_subheader(title: str):
    """Print a formatted subsection header."""
    print(f"\n  📋 {title}")
    print("  " + "-" * 40)


def print_success(message: str):
    """Print a success message."""
    print(f"\n  ✅ {message}\n")


def print_error(message: str):
    """Print an error message."""
    print(f"\n  ❌ {message}\n")


def print_info(message: str):
    """Print an info message."""
    print(f"  ℹ️  {message}")


def print_result(label: str, value):
    """Print a labeled result."""
    print(f"     {label}: {value}")


def test_parser():
    """Test the RecipeParser with sample recipes."""
    print_header("TEST 1: Recipe Parser")
    
    parser = RecipeParser()
    
    # Test chocolate cake recipe
    print_subheader("Parsing Chocolate Cake Recipe")
    cake_recipe = parser.parse_recipe(CHOCOLATE_CAKE_RECIPE)
    
    print_result("Recipe Name", cake_recipe.name)
    print_result("Cuisine", cake_recipe.cuisine)
    print_result("Ingredients Count", len(cake_recipe.ingredients))
    print_result("Instructions Count", len(cake_recipe.instructions))
    print_result("Cooking Methods", cake_recipe.cooking_methods)
    print_result("Flavor Profile", cake_recipe.flavor_profile)
    
    print("\n     Ingredients:")
    for ing in cake_recipe.ingredients[:5]:
        print(f"       • {ing.quantity} {ing.unit} {ing.name} [{ing.category}]")
    if len(cake_recipe.ingredients) > 5:
        print(f"       ... and {len(cake_recipe.ingredients) - 5} more")
    
    # Assertions for chocolate cake
    assert cake_recipe.name, "Recipe name should not be empty"
    assert len(cake_recipe.ingredients) > 0, "Ingredients list should not be empty"
    assert len(cake_recipe.instructions) > 0, "Instructions list should not be empty"
    
    # Test chili recipe
    print_subheader("Parsing Chili Recipe")
    chili_recipe = parser.parse_recipe(CHILI_RECIPE)
    
    print_result("Recipe Name", chili_recipe.name)
    print_result("Cuisine", chili_recipe.cuisine)
    print_result("Ingredients Count", len(chili_recipe.ingredients))
    print_result("Instructions Count", len(chili_recipe.instructions))
    print_result("Cooking Methods", chili_recipe.cooking_methods)
    print_result("Flavor Profile", chili_recipe.flavor_profile)
    
    print("\n     Ingredients:")
    for ing in chili_recipe.ingredients[:5]:
        print(f"       • {ing.quantity} {ing.unit} {ing.name} [{ing.category}]")
    if len(chili_recipe.ingredients) > 5:
        print(f"       ... and {len(chili_recipe.ingredients) - 5} more")
    
    # Assertions for chili
    assert chili_recipe.name, "Recipe name should not be empty"
    assert len(chili_recipe.ingredients) > 0, "Ingredients list should not be empty"
    assert len(chili_recipe.instructions) > 0, "Instructions list should not be empty"
    
    # Test Thai curry recipe
    print_subheader("Parsing Thai Green Curry Recipe")
    curry_recipe = parser.parse_recipe(THAI_CURRY_RECIPE)
    
    print_result("Recipe Name", curry_recipe.name)
    print_result("Cuisine", curry_recipe.cuisine)
    print_result("Ingredients Count", len(curry_recipe.ingredients))
    print_result("Cooking Methods", curry_recipe.cooking_methods)
    
    assert curry_recipe.cuisine in ["Thai", "Asian"], f"Expected Thai/Asian cuisine, got {curry_recipe.cuisine}"
    
    print_success("Parser test passed")
    return cake_recipe, chili_recipe, curry_recipe


def test_flavor_db():
    """Test the flavor database functions."""
    print_header("TEST 2: Flavor Database")
    
    # Test chocolate profile
    print_subheader("Testing get_flavor_profile('chocolate')")
    chocolate_profile = get_flavor_profile("chocolate")
    
    print_result("Chocolate Profile", chocolate_profile)
    
    assert isinstance(chocolate_profile, dict), "Profile should be a dictionary"
    assert "sweet" in chocolate_profile, "Profile should have 'sweet' key"
    assert "bitter" in chocolate_profile, "Profile should have 'bitter' key"
    
    print_info(f"Sweet level: {chocolate_profile.get('sweet', 'N/A')}/10")
    print_info(f"Bitter level: {chocolate_profile.get('bitter', 'N/A')}/10")
    
    # Test chili profile
    print_subheader("Testing get_flavor_profile('chili')")
    chili_profile = get_flavor_profile("chili")
    
    print_result("Chili Profile", chili_profile)
    
    assert isinstance(chili_profile, dict), "Profile should be a dictionary"
    assert "spicy" in chili_profile, "Profile should have 'spicy' key"
    
    print_info(f"Spicy level: {chili_profile.get('spicy', 'N/A')}/10")
    print_info(f"Umami level: {chili_profile.get('umami', 'N/A')}/10")
    
    # Test garlic profile
    print_subheader("Testing get_flavor_profile('garlic')")
    garlic_profile = get_flavor_profile("garlic")
    
    print_result("Garlic Profile", garlic_profile)
    assert isinstance(garlic_profile, dict), "Profile should be a dictionary"
    
    # Test find_similar_ingredients
    print_subheader("Testing find_similar_ingredients('chocolate')")
    similar = find_similar_ingredients("chocolate", top_n=3)
    
    print("     Similar ingredients to chocolate:")
    for item in similar:
        print(f"       • {item['name']}: {item['similarity']:.2f} similarity")
    
    assert isinstance(similar, list), "Should return a list"
    assert len(similar) > 0, "Should find at least one similar ingredient"
    
    # Test non-existent ingredient
    print_subheader("Testing get_flavor_profile('nonexistent_ingredient')")
    empty_profile = get_flavor_profile("nonexistent_ingredient_xyz")
    print_result("Non-existent Profile", empty_profile)
    assert empty_profile == {}, "Non-existent ingredient should return empty dict"
    
    print_success("Flavor DB test passed")


def test_compatibility():
    """Test the CompatibilityAnalyzer."""
    print_header("TEST 3: Compatibility Analyzer")
    
    # Create test recipes manually
    print_subheader("Creating Test Recipes")
    
    # Chocolate cake recipe
    cake_ingredients = [
        Ingredient(name="flour", quantity=2, unit="cup", category="grain", 
                   flavor_profile={"sweet": 1, "salty": 0, "sour": 0, "bitter": 0, "umami": 1, "spicy": 0}),
        Ingredient(name="sugar", quantity=2, unit="cup", category="sweet",
                   flavor_profile={"sweet": 10, "salty": 0, "sour": 0, "bitter": 0, "umami": 0, "spicy": 0}),
        Ingredient(name="cocoa powder", quantity=0.75, unit="cup", category="sweet",
                   flavor_profile={"sweet": 1, "salty": 0, "sour": 0, "bitter": 9, "umami": 2, "spicy": 0}),
        Ingredient(name="eggs", quantity=2, unit="whole", category="protein",
                   flavor_profile={"sweet": 0, "salty": 1, "sour": 0, "bitter": 0, "umami": 5, "spicy": 0}),
    ]
    
    cake_recipe = Recipe(
        name="Classic Chocolate Cake",
        ingredients=cake_ingredients,
        instructions=["Mix dry ingredients", "Add wet ingredients", "Bake at 350°F"],
        cuisine="International",
        cooking_methods=["bake", "mix"],
        flavor_profile={"sweet": 8, "salty": 1, "sour": 0, "bitter": 6, "umami": 2, "spicy": 0}
    )
    
    print_result("Recipe 1", cake_recipe.name)
    print_result("Cuisine", cake_recipe.cuisine)
    print_result("Flavor Profile", cake_recipe.flavor_profile)
    
    # Chili recipe
    chili_ingredients = [
        Ingredient(name="ground beef", quantity=2, unit="lb", category="protein",
                   flavor_profile={"sweet": 0, "salty": 1, "sour": 0, "bitter": 0, "umami": 8, "spicy": 0}),
        Ingredient(name="chili powder", quantity=2, unit="tbsp", category="spice",
                   flavor_profile={"sweet": 0, "salty": 0, "sour": 0, "bitter": 1, "umami": 3, "spicy": 9}),
        Ingredient(name="tomatoes", quantity=2, unit="can", category="vegetable",
                   flavor_profile={"sweet": 4, "salty": 0, "sour": 3, "bitter": 1, "umami": 7, "spicy": 0}),
        Ingredient(name="kidney beans", quantity=2, unit="can", category="protein",
                   flavor_profile={"sweet": 1, "salty": 0, "sour": 0, "bitter": 1, "umami": 3, "spicy": 0}),
    ]
    
    chili_recipe = Recipe(
        name="Hearty Beef Chili",
        ingredients=chili_ingredients,
        instructions=["Brown beef", "Add spices", "Simmer with tomatoes"],
        cuisine="Mexican",
        cooking_methods=["fry", "simmer", "sauté"],
        flavor_profile={"sweet": 2, "salty": 4, "sour": 2, "bitter": 1, "umami": 7, "spicy": 8}
    )
    
    print_result("Recipe 2", chili_recipe.name)
    print_result("Cuisine", chili_recipe.cuisine)
    print_result("Flavor Profile", chili_recipe.flavor_profile)
    
    # Run compatibility analysis
    print_subheader("Running Compatibility Analysis")
    analyzer = CompatibilityAnalyzer()
    result = analyzer.analyze(cake_recipe, chili_recipe)
    
    print_result("Compatibility Score", f"{result['score']}%")
    print_result("Explanation", result['explanation'])
    
    print("\n     🌟 Synergies:")
    for synergy in result['synergies']:
        print(f"       + {synergy}")
    
    print("\n     ⚠️ Conflicts:")
    for conflict in result['conflicts']:
        print(f"       - {conflict}")
    
    # Assertions
    assert isinstance(result['score'], (int, float)), "Score should be a number"
    assert 0 <= result['score'] <= 100, f"Score should be 0-100, got {result['score']}"
    assert isinstance(result['synergies'], list), "Synergies should be a list"
    assert isinstance(result['conflicts'], list), "Conflicts should be a list"
    assert isinstance(result['explanation'], str), "Explanation should be a string"
    
    # Test with more compatible recipes
    print_subheader("Testing Compatible Recipes (Italian Pasta + Mediterranean)")
    
    pasta_recipe = Recipe(
        name="Garlic Pasta",
        ingredients=[
            Ingredient(name="pasta", quantity=8, unit="oz", category="grain", flavor_profile={}),
            Ingredient(name="olive oil", quantity=3, unit="tbsp", category="condiment", flavor_profile={}),
            Ingredient(name="garlic", quantity=4, unit="clove", category="vegetable", flavor_profile={}),
        ],
        instructions=["Boil pasta", "Sauté garlic", "Toss together"],
        cuisine="Italian",
        cooking_methods=["boil", "sauté"],
        flavor_profile={"sweet": 1, "salty": 3, "sour": 0, "bitter": 2, "umami": 6, "spicy": 2}
    )
    
    mediterranean_recipe = Recipe(
        name="Mediterranean Salad",
        ingredients=[
            Ingredient(name="olive oil", quantity=2, unit="tbsp", category="condiment", flavor_profile={}),
            Ingredient(name="feta", quantity=0.5, unit="cup", category="dairy", flavor_profile={}),
            Ingredient(name="tomatoes", quantity=2, unit="whole", category="vegetable", flavor_profile={}),
        ],
        instructions=["Chop vegetables", "Add feta", "Drizzle with oil"],
        cuisine="Mediterranean",
        cooking_methods=["chop", "mix"],
        flavor_profile={"sweet": 3, "salty": 5, "sour": 4, "bitter": 1, "umami": 5, "spicy": 0}
    )
    
    result2 = analyzer.analyze(pasta_recipe, mediterranean_recipe)
    print_result("Italian + Mediterranean Score", f"{result2['score']}%")
    print_info("These cuisines should have higher compatibility")
    
    print_success("Compatibility test passed")
    return cake_recipe, chili_recipe


def test_fusion():
    """Test the RecipeFusion class."""
    print_header("TEST 4: Recipe Fusion")
    
    # Create test recipes
    print_subheader("Creating Test Recipes for Fusion")
    
    cake_recipe = Recipe(
        name="Classic Chocolate Cake",
        ingredients=[
            Ingredient(name="flour", quantity=2, unit="cup", category="grain", flavor_profile={}),
            Ingredient(name="sugar", quantity=2, unit="cup", category="sweet", flavor_profile={}),
            Ingredient(name="cocoa powder", quantity=0.75, unit="cup", category="sweet", flavor_profile={}),
            Ingredient(name="eggs", quantity=2, unit="whole", category="protein", flavor_profile={}),
            Ingredient(name="butter", quantity=0.5, unit="cup", category="dairy", flavor_profile={}),
        ],
        instructions=["Mix dry ingredients", "Add wet ingredients", "Bake at 350°F"],
        cuisine="International",
        cooking_methods=["bake", "mix", "beat"],
        flavor_profile={"sweet": 8, "salty": 1, "sour": 0, "bitter": 6, "umami": 2, "spicy": 0}
    )
    
    chili_recipe = Recipe(
        name="Hearty Beef Chili",
        ingredients=[
            Ingredient(name="ground beef", quantity=2, unit="lb", category="protein", flavor_profile={}),
            Ingredient(name="chili powder", quantity=2, unit="tbsp", category="spice", flavor_profile={}),
            Ingredient(name="tomatoes", quantity=2, unit="can", category="vegetable", flavor_profile={}),
            Ingredient(name="onion", quantity=1, unit="whole", category="vegetable", flavor_profile={}),
            Ingredient(name="garlic", quantity=4, unit="clove", category="vegetable", flavor_profile={}),
        ],
        instructions=["Brown beef", "Add spices", "Simmer with tomatoes"],
        cuisine="Mexican",
        cooking_methods=["fry", "simmer", "sauté"],
        flavor_profile={"sweet": 2, "salty": 4, "sour": 2, "bitter": 1, "umami": 7, "spicy": 8}
    )
    
    print_result("Recipe 1", f"{cake_recipe.name} ({cake_recipe.cuisine})")
    print_result("Recipe 2", f"{chili_recipe.name} ({chili_recipe.cuisine})")
    
    # Run fusion
    print_subheader("Running Recipe Fusion")
    fusion_engine = RecipeFusion()
    fused_recipe = fusion_engine.fuse(cake_recipe, chili_recipe)
    
    print_result("🌟 Fused Recipe Name", fused_recipe.name)
    print_result("Cuisine", fused_recipe.cuisine)
    print_result("Cooking Methods", fused_recipe.cooking_methods)
    print_result("Flavor Profile", fused_recipe.flavor_profile)
    
    print("\n     📝 Fused Ingredients:")
    for ing in fused_recipe.ingredients:
        qty = f"{ing.quantity:.2f}".rstrip('0').rstrip('.')
        print(f"       • {qty} {ing.unit} {ing.name} [{ing.category}]")
    
    print(f"\n     📋 Instructions ({len(fused_recipe.instructions)} steps):")
    for i, inst in enumerate(fused_recipe.instructions[:3], 1):
        print(f"       {i}. {inst[:70]}...")
    if len(fused_recipe.instructions) > 3:
        print(f"       ... and {len(fused_recipe.instructions) - 3} more steps")
    
    # Assertions
    assert fused_recipe.name, "Fused recipe should have a name"
    assert len(fused_recipe.ingredients) > 0, "Fused recipe should have ingredients"
    assert len(fused_recipe.instructions) > 0, "Fused recipe should have instructions"
    assert fused_recipe.cuisine, "Fused recipe should have a cuisine"
    
    # Test fusion with similar cuisines
    print_subheader("Testing Fusion with Similar Cuisines")
    
    thai_recipe = Recipe(
        name="Thai Basil Chicken",
        ingredients=[
            Ingredient(name="chicken", quantity=1, unit="lb", category="protein", flavor_profile={}),
            Ingredient(name="thai basil", quantity=1, unit="cup", category="herb", flavor_profile={}),
            Ingredient(name="fish sauce", quantity=2, unit="tbsp", category="condiment", flavor_profile={}),
        ],
        instructions=["Stir-fry chicken", "Add basil"],
        cuisine="Thai",
        cooking_methods=["stir-fry", "sauté"],
        flavor_profile={"sweet": 3, "salty": 6, "sour": 2, "bitter": 1, "umami": 8, "spicy": 7}
    )
    
    korean_recipe = Recipe(
        name="Korean Fried Chicken",
        ingredients=[
            Ingredient(name="chicken", quantity=2, unit="lb", category="protein", flavor_profile={}),
            Ingredient(name="gochujang", quantity=3, unit="tbsp", category="condiment", flavor_profile={}),
            Ingredient(name="sesame oil", quantity=1, unit="tbsp", category="condiment", flavor_profile={}),
        ],
        instructions=["Fry chicken", "Coat with sauce"],
        cuisine="Korean",
        cooking_methods=["fry", "glaze"],
        flavor_profile={"sweet": 4, "salty": 5, "sour": 1, "bitter": 0, "umami": 7, "spicy": 7}
    )
    
    asian_fusion = fusion_engine.fuse(thai_recipe, korean_recipe)
    print_result("Asian Fusion Name", asian_fusion.name)
    print_result("Asian Fusion Cuisine", asian_fusion.cuisine)
    
    print_success("Fusion test passed")
    return fused_recipe


def test_full_pipeline():
    """Test the full recipe remixing pipeline."""
    print_header("TEST 5: Full Pipeline Integration")
    
    # Initialize all components
    print_subheader("Initializing Components")
    parser = RecipeParser()
    analyzer = CompatibilityAnalyzer()
    fusion_engine = RecipeFusion()
    
    print_info("Parser initialized")
    print_info("Compatibility Analyzer initialized")
    print_info("Fusion Engine initialized")
    
    # Step 1: Parse recipes
    print_subheader("Step 1: Parsing Recipes")
    
    recipe1 = parser.parse_recipe(CHOCOLATE_CAKE_RECIPE)
    recipe2 = parser.parse_recipe(CHILI_RECIPE)
    
    print(f"\n     Recipe 1: {recipe1.name}")
    print(f"       • Cuisine: {recipe1.cuisine}")
    print(f"       • Ingredients: {len(recipe1.ingredients)}")
    print(f"       • Methods: {recipe1.cooking_methods}")
    
    print(f"\n     Recipe 2: {recipe2.name}")
    print(f"       • Cuisine: {recipe2.cuisine}")
    print(f"       • Ingredients: {len(recipe2.ingredients)}")
    print(f"       • Methods: {recipe2.cooking_methods}")
    
    # Step 2: Analyze compatibility
    print_subheader("Step 2: Analyzing Compatibility")
    
    compatibility = analyzer.analyze(recipe1, recipe2)
    
    print(f"\n     🎯 Compatibility Score: {compatibility['score']}%")
    print(f"     💬 {compatibility['explanation']}")
    
    # Step 3: Fuse recipes
    print_subheader("Step 3: Creating Fusion")
    
    fused = fusion_engine.fuse(recipe1, recipe2)
    
    print(f"\n     ✨ FUSION RESULT ✨")
    print(f"     {'='*50}")
    print(f"     Name: {fused.name}")
    print(f"     Cuisine: {fused.cuisine}")
    print(f"     Total Ingredients: {len(fused.ingredients)}")
    print(f"     Total Instructions: {len(fused.instructions)}")
    print(f"     Cooking Methods: {' → '.join(fused.cooking_methods)}")
    
    print(f"\n     Flavor Profile:")
    for flavor, value in fused.flavor_profile.items():
        bar = "█" * value + "░" * (10 - value)
        emoji = {"sweet": "🍯", "salty": "🧂", "sour": "🍋", "bitter": "🥬", "umami": "🍖", "spicy": "🌶️"}.get(flavor, "")
        print(f"       {emoji} {flavor:8} [{bar}] {value}/10")
    
    # Test with Thai curry
    print_subheader("Bonus: Thai Curry + Chili Pipeline")
    
    curry = parser.parse_recipe(THAI_CURRY_RECIPE)
    chili = parser.parse_recipe(CHILI_RECIPE)
    
    compat2 = analyzer.analyze(curry, chili)
    print(f"\n     Thai Curry × Chili Score: {compat2['score']}%")
    
    fusion2 = fusion_engine.fuse(curry, chili)
    print(f"     Fusion Name: {fusion2.name}")
    print(f"     Fusion Cuisine: {fusion2.cuisine}")
    
    # Assertions
    assert fused.name, "Fused recipe must have a name"
    assert len(fused.ingredients) >= min(len(recipe1.ingredients), len(recipe2.ingredients)), \
        "Fused recipe should have combined ingredients"
    
    print_success("Full pipeline test passed")


def test_edge_cases():
    """Test edge cases and error handling."""
    print_header("TEST 6: Edge Cases")
    
    parser = RecipeParser()
    
    # Test minimal recipe
    print_subheader("Testing Minimal Recipe")
    minimal_recipe = """
    Simple Toast
    
    Ingredients:
    2 slices bread
    1 tbsp butter
    
    Instructions:
    1. Toast bread.
    2. Spread butter.
    """
    
    result = parser.parse_recipe(minimal_recipe)
    print_result("Name", result.name)
    print_result("Ingredients", len(result.ingredients))
    assert result.name == "Simple Toast", f"Expected 'Simple Toast', got '{result.name}'"
    assert len(result.ingredients) >= 2, "Should parse at least 2 ingredients"
    
    # Test recipe with unusual formatting
    print_subheader("Testing Unusual Formatting")
    weird_recipe = """
    ## Weird Recipe ##
    
    *** Ingredients ***
    - 1 1/2 cups flour
    - 3/4 tsp salt
    - 2.5 oz cheese
    
    *** Directions ***
    * First, mix everything.
    * Then, cook it.
    """
    
    result2 = parser.parse_recipe(weird_recipe)
    print_result("Parsed Name", result2.name)
    print_result("Parsed Ingredients", len(result2.ingredients))
    
    # Test empty recipe
    print_subheader("Testing Empty/Invalid Recipe")
    empty_recipe = ""
    result3 = parser.parse_recipe(empty_recipe)
    print_result("Empty Recipe Name", result3.name)
    assert result3.name == "Untitled Recipe", "Empty recipe should have default name"
    
    print_success("Edge cases test passed")


def run_all_tests():
    """Run all test functions with error handling."""
    print("\n" + "🍳" * 35)
    print("       RECIPE REMIXER TEST SUITE")
    print("🍳" * 35)
    
    tests = [
        ("Parser", test_parser),
        ("Flavor Database", test_flavor_db),
        ("Compatibility Analyzer", test_compatibility),
        ("Recipe Fusion", test_fusion),
        ("Full Pipeline", test_full_pipeline),
        ("Edge Cases", test_edge_cases),
    ]
    
    results = []
    
    for name, test_func in tests:
        try:
            test_func()
            results.append((name, True, None))
        except AssertionError as e:
            print_error(f"{name} test failed: {e}")
            results.append((name, False, str(e)))
        except Exception as e:
            print_error(f"{name} test error: {e}")
            results.append((name, False, str(e)))
    
    # Print summary
    print("\n" + "=" * 70)
    print("  📊 TEST SUMMARY")
    print("=" * 70)
    
    passed = sum(1 for _, success, _ in results if success)
    total = len(results)
    
    for name, success, error in results:
        status = "✅ PASSED" if success else "❌ FAILED"
        print(f"     {status} - {name}")
        if error:
            print(f"              Error: {error[:50]}...")
    
    print("\n" + "-" * 70)
    print(f"     Total: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n     🎉 ALL TESTS PASSED! 🎉")
    else:
        print(f"\n     ⚠️ {total - passed} test(s) failed")
    
    print("=" * 70 + "\n")
    
    return passed == total


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)

