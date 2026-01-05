"""
Flavor Chemistry

The nerdy flavor science stuff. Handles:
- Which flavors go together (sweet+salty = yes, bitter+bitter = careful)
- Ingredient conflicts (citrus curdles cream, etc.)
- Bridge ingredients that help connect different cuisines

Based on actual food science research + traditional cooking wisdom.
Not perfect but usually gives decent recommendations.
"""

import math
from typing import Optional
from models.recipe import Recipe, Ingredient


class FlavorChemistry:
    """
    Flavor pairing and conflict detection.
    
    Uses a "flavor wheel" approach where certain combos are known
    to work well (sweet+salty, umami+sour) and others need care
    (too much of any single flavor, acid+dairy timing, etc.)
    """
    
    # Flavor wheel compatibility matrix
    # Positive values = complementary, negative = clashing
    FLAVOR_WHEEL = {
        ("sweet", "salty"): 0.9,    # Classic combo
        ("sweet", "sour"): 0.8,     # Balance
        ("sweet", "spicy"): 0.85,   # Heat + sweet
        ("sweet", "umami"): 0.7,    # Depth
        ("sweet", "bitter"): 0.6,   # Sophisticated
        ("salty", "sour"): 0.75,    # Bright + savory
        ("salty", "umami"): 0.9,    # Amplifies savory
        ("salty", "bitter"): 0.5,   # Can work
        ("salty", "spicy"): 0.7,    # Heat balance
        ("sour", "umami"): 0.8,     # Brightens depth
        ("sour", "bitter"): 0.4,    # Challenging
        ("sour", "spicy"): 0.75,    # Thai-style
        ("umami", "bitter"): 0.6,   # Coffee + meat
        ("umami", "spicy"): 0.85,   # Bold + hot
        ("bitter", "spicy"): 0.5,   # Challenging
        # Same flavor combinations (generally bad)
        ("sweet", "sweet"): 0.3,    # Cloying
        ("salty", "salty"): 0.2,    # Overwhelming
        ("sour", "sour"): 0.3,      # Too acidic
        ("bitter", "bitter"): 0.1,  # Harsh
        ("umami", "umami"): 0.6,    # Can be deep
        ("spicy", "spicy"): 0.4,    # Too much heat
    }
    
    # Ingredient conflict rules
    # (ingredient_category/name, ingredient_category/name): warning message
    INGREDIENT_CONFLICTS = {
        # Acid + Dairy conflicts
        ("citrus", "milk"): "Citrus can curdle milk - add dairy at the end off heat",
        ("citrus", "cream"): "High acid can break cream sauces - be careful with timing",
        ("vinegar", "milk"): "Vinegar curdles milk - use intentionally for buttermilk effect",
        ("tomato", "cream"): "Tomatoes can split cream - temper carefully",
        ("wine", "cream"): "Wine's acid may curdle cream - reduce wine first",
        
        # Herb conflicts
        ("cilantro", "basil"): "Cilantro and basil compete - choose one as dominant",
        ("dill", "oregano"): "Strong flavors that may clash - use sparingly together",
        ("tarragon", "rosemary"): "Both have strong personalities - one may overpower",
        
        # Spice conflicts
        ("cinnamon", "cumin"): "Very different flavor profiles - bridge with warmth",
        ("star_anise", "oregano"): "Anise doesn't pair well with Mediterranean herbs",
        ("fennel", "cumin"): "Fennel's sweetness clashes with cumin's earthiness",
        
        # Protein conflicts
        ("fish", "cheese"): "Traditional Italian rule - fish and cheese rarely mix",
        ("shellfish", "cheese"): "Strong seafood flavor overwhelmed by cheese",
        
        # Strong flavor conflicts
        ("truffle", "chili"): "Truffle's delicate aroma lost to chili heat",
        ("saffron", "smoke"): "Saffron's subtlety masked by smoke",
        ("vanilla", "fish_sauce"): "Sweet vanilla clashes with pungent fish sauce",
        
        # Texture/Temperature
        ("chocolate", "fish"): "Very rarely work together",
        ("banana", "tomato"): "Unusual combination that rarely works",
    }
    
    # Bridge ingredients - ingredients that help connect disparate flavors
    BRIDGE_INGREDIENTS = {
        # Sweet bridges
        ("sweet", "spicy"): [
            ("honey", "Honey mellows heat while adding sweetness"),
            ("brown_sugar", "Caramelized sweetness balances spice"),
            ("mango", "Tropical sweetness bridges sweet and spicy"),
            ("pineapple", "Enzyme-rich fruit that tenderizes and sweetens"),
        ],
        ("sweet", "salty"): [
            ("miso", "Fermented depth bridges sweet and salty"),
            ("soy_sauce", "Umami-rich bridge between sweet and salty"),
            ("maple_syrup", "Complex sweetness with mineral notes"),
        ],
        ("sweet", "bitter"): [
            ("coffee", "Roasted notes bridge chocolate/bitter and sweet"),
            ("dark_chocolate", "Bittersweet bridge ingredient"),
            ("orange_zest", "Citrus oils bridge bitter and sweet"),
        ],
        
        # Savory bridges
        ("umami", "spicy"): [
            ("gochujang", "Korean paste bridges umami and heat"),
            ("chipotle", "Smoky heat with depth"),
            ("miso", "Fermented umami handles spice well"),
        ],
        ("umami", "sour"): [
            ("fish_sauce", "Funky umami with fermented sourness"),
            ("tamarind", "Sour fruit with umami depth"),
            ("tomato", "Natural glutamates with acid"),
        ],
        
        # Heat bridges
        ("spicy", "sour"): [
            ("lime", "Classic Thai bridge"),
            ("rice_vinegar", "Mild acid that complements heat"),
            ("tamarind", "Sour-sweet that cools heat"),
        ],
        
        # Complex bridges
        ("bitter", "umami"): [
            ("miso", "Fermented depth reduces bitter perception"),
            ("parmesan", "Aged cheese umami balances bitter greens"),
            ("anchovy", "Intense umami masks bitterness"),
        ],
        
        # Cuisine bridges
        ("Italian", "Asian"): [
            ("garlic", "Universal aromatic"),
            ("ginger", "Bridges Mediterranean and Asian"),
            ("sesame_oil", "Adds Asian depth to Italian bases"),
            ("basil", "Thai basil bridges both cuisines"),
        ],
        ("Mexican", "Asian"): [
            ("lime", "Common to both cuisines"),
            ("cilantro", "Used in Mexican and Asian dishes"),
            ("chili", "Heat profile shared by both"),
            ("peanut", "Bridges mole and Asian sauces"),
        ],
        ("Italian", "Indian"): [
            ("tomato", "Base for both cuisines"),
            ("garlic", "Aromatic foundation"),
            ("cream", "Richness element in both"),
            ("cumin", "Adds warmth to Italian bases"),
        ],
        ("French", "Asian"): [
            ("ginger", "Bridges butter sauces with Asian flavors"),
            ("lemongrass", "Citrus aromatics work with French technique"),
            ("coconut_milk", "Cream-like richness"),
            ("shallot", "Refined allium common to both"),
        ],
    }
    
    # Random recipe database for "surprise me" feature
    SAMPLE_RECIPES = [
        {
            "name": "Classic Beef Tacos",
            "cuisine": "Mexican",
            "ingredients": ["beef", "cumin", "chili", "onion", "tomato", "cilantro", "lime"],
            "methods": ["fry", "sauté"],
            "profile": {"sweet": 2, "salty": 5, "sour": 4, "bitter": 1, "umami": 7, "spicy": 6}
        },
        {
            "name": "Pad Thai",
            "cuisine": "Thai",
            "ingredients": ["rice noodles", "shrimp", "peanut", "egg", "bean sprouts", "lime", "fish sauce"],
            "methods": ["stir-fry"],
            "profile": {"sweet": 5, "salty": 6, "sour": 5, "bitter": 0, "umami": 8, "spicy": 4}
        },
        {
            "name": "Carbonara",
            "cuisine": "Italian",
            "ingredients": ["pasta", "egg", "parmesan", "pancetta", "black pepper"],
            "methods": ["boil", "fry"],
            "profile": {"sweet": 1, "salty": 7, "sour": 0, "bitter": 1, "umami": 9, "spicy": 2}
        },
        {
            "name": "Butter Chicken",
            "cuisine": "Indian",
            "ingredients": ["chicken", "tomato", "cream", "garam masala", "ginger", "garlic"],
            "methods": ["simmer", "sauté"],
            "profile": {"sweet": 4, "salty": 4, "sour": 2, "bitter": 1, "umami": 6, "spicy": 5}
        },
        {
            "name": "Korean Fried Chicken",
            "cuisine": "Korean",
            "ingredients": ["chicken", "gochujang", "soy sauce", "garlic", "ginger", "sesame"],
            "methods": ["fry", "glaze"],
            "profile": {"sweet": 5, "salty": 5, "sour": 1, "bitter": 0, "umami": 7, "spicy": 7}
        },
        {
            "name": "Miso Ramen",
            "cuisine": "Japanese",
            "ingredients": ["noodles", "miso", "pork", "egg", "scallion", "garlic", "sesame"],
            "methods": ["boil", "simmer"],
            "profile": {"sweet": 2, "salty": 7, "sour": 1, "bitter": 1, "umami": 10, "spicy": 2}
        },
        {
            "name": "Shakshuka",
            "cuisine": "Mediterranean",
            "ingredients": ["egg", "tomato", "bell pepper", "onion", "cumin", "paprika", "feta"],
            "methods": ["simmer", "poach"],
            "profile": {"sweet": 4, "salty": 4, "sour": 3, "bitter": 1, "umami": 6, "spicy": 4}
        },
        {
            "name": "French Onion Soup",
            "cuisine": "French",
            "ingredients": ["onion", "beef broth", "gruyere", "bread", "butter", "thyme", "wine"],
            "methods": ["caramelize", "broil", "simmer"],
            "profile": {"sweet": 6, "salty": 5, "sour": 1, "bitter": 2, "umami": 9, "spicy": 0}
        },
        {
            "name": "Green Curry",
            "cuisine": "Thai",
            "ingredients": ["chicken", "coconut milk", "green curry paste", "basil", "bamboo", "fish sauce"],
            "methods": ["simmer", "sauté"],
            "profile": {"sweet": 3, "salty": 5, "sour": 2, "bitter": 2, "umami": 7, "spicy": 8}
        },
        {
            "name": "Sichuan Mapo Tofu",
            "cuisine": "Chinese",
            "ingredients": ["tofu", "pork", "chili", "sichuan pepper", "fermented black beans", "garlic"],
            "methods": ["stir-fry", "simmer"],
            "profile": {"sweet": 1, "salty": 6, "sour": 1, "bitter": 1, "umami": 9, "spicy": 9}
        },
    ]
    
    def __init__(self):
        """Initialize the flavor chemistry analyzer."""
        pass
    
    def flavor_compatibility(self, profile1: dict, profile2: dict) -> float:
        """
        Calculate flavor compatibility using flavor wheel logic.
        
        Args:
            profile1: First flavor profile dict
            profile2: Second flavor profile dict
            
        Returns:
            Compatibility score from 0.0 (clash) to 1.0 (perfect harmony)
        """
        if not profile1 or not profile2:
            return 0.5  # Neutral if no data
        
        flavor_keys = ["sweet", "salty", "sour", "bitter", "umami", "spicy"]
        
        # Get dominant flavors (above threshold)
        threshold = 4
        dominant1 = [(k, v) for k, v in profile1.items() if k in flavor_keys and v >= threshold]
        dominant2 = [(k, v) for k, v in profile2.items() if k in flavor_keys and v >= threshold]
        
        if not dominant1 or not dominant2:
            return 0.5  # Neutral if no dominant flavors
        
        # Calculate compatibility based on flavor wheel
        total_score = 0.0
        pair_count = 0
        
        for flavor1, intensity1 in dominant1:
            for flavor2, intensity2 in dominant2:
                # Get wheel score for this pair
                pair = tuple(sorted([flavor1, flavor2]))
                wheel_score = self.FLAVOR_WHEEL.get(pair, 0.5)
                
                # Weight by intensity (stronger flavors matter more)
                weight = (intensity1 + intensity2) / 20.0
                total_score += wheel_score * weight
                pair_count += weight
        
        if pair_count == 0:
            return 0.5
        
        base_score = total_score / pair_count
        
        # Bonus for complementary dominant flavors
        dom1_flavors = set(f for f, _ in dominant1)
        dom2_flavors = set(f for f, _ in dominant2)
        
        # Ideal: one recipe's strength complements other's
        if "sweet" in dom1_flavors and "spicy" in dom2_flavors:
            base_score += 0.1
        if "salty" in dom1_flavors and "umami" in dom2_flavors:
            base_score += 0.1
        if "sour" in dom1_flavors and "umami" in dom2_flavors:
            base_score += 0.08
        
        # Penalty for too similar
        overlap = dom1_flavors & dom2_flavors
        if len(overlap) >= 3:
            base_score -= 0.1  # Too similar
        
        return max(0.0, min(1.0, base_score))
    
    def detect_conflicts(self, ingredients: list[Ingredient]) -> list[dict]:
        """
        Detect potential ingredient conflicts.
        
        Args:
            ingredients: List of Ingredient objects
            
        Returns:
            List of conflict dicts with 'ingredients' and 'warning' keys
        """
        conflicts = []
        
        # Get ingredient names and categories
        ing_data = []
        for ing in ingredients:
            name_lower = ing.name.lower().replace('_', ' ').replace('-', ' ')
            category = ing.category.lower() if ing.category else "other"
            ing_data.append({
                "name": ing.name,
                "name_lower": name_lower,
                "category": category,
                "keywords": set(name_lower.split())
            })
        
        # Check each pair
        for i, ing1 in enumerate(ing_data):
            for ing2 in ing_data[i+1:]:
                conflict = self._check_conflict(ing1, ing2)
                if conflict:
                    conflicts.append(conflict)
        
        return conflicts
    
    def _check_conflict(self, ing1: dict, ing2: dict) -> Optional[dict]:
        """Check if two ingredients conflict."""
        # Direct name matches
        for (key1, key2), warning in self.INGREDIENT_CONFLICTS.items():
            # Check if keys match ingredient names or keywords
            match1 = key1 in ing1["name_lower"] or key1 in ing1["keywords"]
            match2 = key2 in ing2["name_lower"] or key2 in ing2["keywords"]
            
            if match1 and match2:
                return {
                    "ingredients": [ing1["name"], ing2["name"]],
                    "warning": warning
                }
            
            # Try reverse
            match1_r = key2 in ing1["name_lower"] or key2 in ing1["keywords"]
            match2_r = key1 in ing2["name_lower"] or key1 in ing2["keywords"]
            
            if match1_r and match2_r:
                return {
                    "ingredients": [ing1["name"], ing2["name"]],
                    "warning": warning
                }
        
        # Category-based conflicts
        if ing1["category"] == "dairy" and ing2["category"] == "fruit":
            # Check for citrus
            citrus_words = {"lemon", "lime", "orange", "grapefruit", "citrus"}
            if ing2["keywords"] & citrus_words:
                return {
                    "ingredients": [ing1["name"], ing2["name"]],
                    "warning": "Citrus acid may curdle dairy - add dairy off heat"
                }
        
        return None
    
    def suggest_bridges(
        self, 
        recipe1: Recipe, 
        recipe2: Recipe,
        max_suggestions: int = 5
    ) -> list[dict]:
        """
        Suggest bridge ingredients that connect two recipes.
        
        Args:
            recipe1: First Recipe
            recipe2: Second Recipe
            max_suggestions: Maximum number of suggestions
            
        Returns:
            List of dicts with 'ingredient' and 'reason' keys
        """
        suggestions = []
        
        # Get dominant flavors from each profile
        profile1 = recipe1.flavor_profile or {}
        profile2 = recipe2.flavor_profile or {}
        
        dom1 = self._get_dominant_flavor(profile1)
        dom2 = self._get_dominant_flavor(profile2)
        
        # Look up flavor-based bridges
        if dom1 and dom2:
            pair = tuple(sorted([dom1, dom2]))
            if pair in self.BRIDGE_INGREDIENTS:
                for ing, reason in self.BRIDGE_INGREDIENTS[pair][:2]:
                    suggestions.append({
                        "ingredient": ing.replace('_', ' ').title(),
                        "reason": reason
                    })
        
        # Look up cuisine-based bridges
        cuisine1 = recipe1.cuisine
        cuisine2 = recipe2.cuisine
        
        if cuisine1 != cuisine2:
            # Try both orderings
            for pair in [(cuisine1, cuisine2), (cuisine2, cuisine1)]:
                if pair in self.BRIDGE_INGREDIENTS:
                    for ing, reason in self.BRIDGE_INGREDIENTS[pair][:2]:
                        if not any(s["ingredient"].lower() == ing.replace('_', ' ').lower() for s in suggestions):
                            suggestions.append({
                                "ingredient": ing.replace('_', ' ').title(),
                                "reason": reason
                            })
        
        # Check for missing complementary flavors
        if profile1.get("spicy", 0) >= 5 and profile2.get("sweet", 0) < 3:
            suggestions.append({
                "ingredient": "Honey or Brown Sugar",
                "reason": "Adding sweetness balances the spice"
            })
        
        if profile1.get("umami", 0) >= 6 and profile2.get("sour", 0) < 3:
            suggestions.append({
                "ingredient": "Rice Vinegar or Lime",
                "reason": "Acid brightens heavy umami flavors"
            })
        
        if profile1.get("bitter", 0) >= 4 or profile2.get("bitter", 0) >= 4:
            suggestions.append({
                "ingredient": "Honey or Maple Syrup",
                "reason": "Sweetness counteracts bitterness"
            })
        
        # Deduplicate and limit
        seen = set()
        unique_suggestions = []
        for s in suggestions:
            key = s["ingredient"].lower()
            if key not in seen:
                seen.add(key)
                unique_suggestions.append(s)
        
        return unique_suggestions[:max_suggestions]
    
    def _get_dominant_flavor(self, profile: dict, threshold: int = 5) -> Optional[str]:
        """Get the most dominant flavor from a profile."""
        flavor_keys = ["sweet", "salty", "sour", "bitter", "umami", "spicy"]
        
        max_flavor = None
        max_value = threshold
        
        for flavor in flavor_keys:
            value = profile.get(flavor, 0)
            if value >= max_value:
                max_value = value
                max_flavor = flavor
        
        return max_flavor
    
    def get_random_recipe_pair(self) -> tuple[dict, dict]:
        """
        Get a random pair of recipes for the 'surprise me' feature.
        
        Returns:
            Tuple of two recipe dicts
        """
        import random
        
        # Pick two different recipes
        recipes = random.sample(self.SAMPLE_RECIPES, 2)
        return recipes[0], recipes[1]
    
    def recipe_dict_to_text(self, recipe_dict: dict) -> str:
        """Convert a sample recipe dict to text format."""
        lines = [recipe_dict["name"], "", "Ingredients:"]
        
        for ing in recipe_dict["ingredients"]:
            lines.append(f"- {ing}")
        
        lines.extend(["", "Instructions:"])
        lines.append("1. Prepare all ingredients.")
        lines.append("2. Cook using the indicated methods.")
        lines.append("3. Season to taste and serve.")
        
        return "\n".join(lines)
    
    def analyze_fusion_potential(
        self, 
        recipe1: Recipe, 
        recipe2: Recipe
    ) -> dict:
        """
        Comprehensive fusion potential analysis.
        
        Returns dict with:
            - compatibility: float (0-1)
            - conflicts: list of conflict warnings
            - bridges: list of bridge suggestions
            - verdict: str (enthusiastic/cautious/challenging)
        """
        # Calculate flavor compatibility
        compatibility = self.flavor_compatibility(
            recipe1.flavor_profile or {},
            recipe2.flavor_profile or {}
        )
        
        # Detect conflicts from combined ingredients
        all_ingredients = recipe1.ingredients + recipe2.ingredients
        conflicts = self.detect_conflicts(all_ingredients)
        
        # Get bridge suggestions
        bridges = self.suggest_bridges(recipe1, recipe2)
        
        # Generate verdict
        if compatibility >= 0.75 and len(conflicts) == 0:
            verdict = "🌟 Excellent fusion potential! These recipes are destined to be together."
        elif compatibility >= 0.6:
            verdict = "✨ Good potential! With some attention to the details, this fusion can shine."
        elif compatibility >= 0.4:
            verdict = "🤔 Interesting challenge. Consider the bridge ingredients to harmonize flavors."
        else:
            verdict = "⚡ Bold experiment! This unconventional fusion requires culinary creativity."
        
        return {
            "compatibility": compatibility,
            "conflicts": conflicts,
            "bridges": bridges,
            "verdict": verdict
        }


# Test
if __name__ == "__main__":
    from services.parser import RecipeParser
    
    parser = RecipeParser()
    chemistry = FlavorChemistry()
    
    italian = """
    Spaghetti Carbonara
    
    Ingredients:
    8 oz spaghetti
    4 oz pancetta
    3 egg yolks
    1 cup parmesan cheese
    Black pepper
    
    Instructions:
    1. Boil pasta. 2. Fry pancetta. 3. Mix eggs with cheese. 4. Combine.
    """
    
    thai = """
    Pad Thai
    
    Ingredients:
    8 oz rice noodles
    1 lb shrimp
    2 tbsp fish sauce
    2 tbsp lime juice
    2 tbsp sugar
    Thai chilies
    Peanuts
    
    Instructions:
    1. Soak noodles. 2. Stir-fry shrimp. 3. Add sauce. 4. Toss with peanuts.
    """
    
    recipe1 = parser.parse_recipe(italian)
    recipe2 = parser.parse_recipe(thai)
    
    print("=" * 60)
    print("FLAVOR CHEMISTRY ANALYSIS")
    print("=" * 60)
    
    result = chemistry.analyze_fusion_potential(recipe1, recipe2)
    
    print(f"\nCompatibility: {result['compatibility']:.2f}")
    print(f"\nVerdict: {result['verdict']}")
    
    print("\n⚠️ Conflicts:")
    for c in result['conflicts']:
        print(f"  • {c['ingredients'][0]} + {c['ingredients'][1]}: {c['warning']}")
    
    print("\n🌉 Bridge Suggestions:")
    for b in result['bridges']:
        print(f"  • {b['ingredient']}: {b['reason']}")

