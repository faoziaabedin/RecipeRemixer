"""
Compatibility Analyzer

Figures out if two recipes will play nice together.
Sweet + spicy = usually great. Bitter + bitter = probably too much.

Scores from 0-100:
- 70+ = go for it, this will be good
- 40-70 = might work with some tweaking  
- <40 = risky but could be interesting if you're adventurous
"""

from models.recipe import Recipe, Ingredient
from typing import Optional


class CompatibilityAnalyzer:
    """
    Scores how well two recipes can be combined.
    
    Looks at flavors, cooking methods, cuisines, and ingredient overlap.
    Higher score = easier fusion. Low score doesn't mean impossible,
    just means you need to be more careful.
    """
    
    # Flavor pairing rules - which flavors complement each other
    FLAVOR_SYNERGIES = {
        ("sweet", "salty"): {"bonus": 15, "reason": "Sweet + Salty is a classic winning combo!"},
        ("sweet", "spicy"): {"bonus": 12, "reason": "Sweet + Spicy creates exciting contrast!"},
        ("sweet", "sour"): {"bonus": 10, "reason": "Sweet + Sour brings perfect balance!"},
        ("umami", "salty"): {"bonus": 12, "reason": "Umami + Salty amplifies savory depth!"},
        ("umami", "sweet"): {"bonus": 8, "reason": "Umami + Sweet creates rich complexity!"},
        ("sour", "umami"): {"bonus": 10, "reason": "Sour + Umami brightens deep flavors!"},
        ("bitter", "sweet"): {"bonus": 8, "reason": "Bitter + Sweet creates sophisticated balance!"},
        ("spicy", "umami"): {"bonus": 10, "reason": "Spicy + Umami is a flavor explosion!"},
        ("sour", "spicy"): {"bonus": 8, "reason": "Sour + Spicy brings vibrant heat!"},
    }
    
    # Flavor conflicts - combinations that can be tricky
    FLAVOR_CONFLICTS = {
        ("bitter", "bitter"): {"penalty": -10, "reason": "Double bitter can be overwhelming"},
        ("sour", "sour"): {"penalty": -8, "reason": "Too much acid can clash"},
        ("spicy", "spicy"): {"penalty": -5, "reason": "Combined heat might be intense"},
    }
    
    # Cuisine fusion compatibility matrix (0-10 scale)
    CUISINE_COMPATIBILITY = {
        ("Italian", "Asian"): 8,
        ("Italian", "Mediterranean"): 9,
        ("Italian", "French"): 9,
        ("Italian", "Mexican"): 6,
        ("Asian", "Thai"): 9,
        ("Asian", "Korean"): 9,
        ("Asian", "Indian"): 7,
        ("Asian", "Mexican"): 7,
        ("Thai", "Indian"): 8,
        ("Thai", "Vietnamese"): 9,
        ("Mexican", "American"): 8,
        ("Mexican", "Mediterranean"): 6,
        ("French", "Mediterranean"): 9,
        ("French", "Asian"): 7,
        ("Indian", "Mediterranean"): 7,
        ("Korean", "Mexican"): 8,  # Korean-Mexican is trendy!
        ("Japanese", "French"): 8,
        ("Japanese", "Korean"): 9,
        ("American", "Asian"): 7,
        ("International", "Italian"): 7,
        ("International", "Asian"): 7,
        ("International", "Mexican"): 7,
        ("International", "French"): 7,
        ("International", "Mediterranean"): 7,
        ("International", "International"): 8,
    }
    
    # Cooking method compatibility
    COMPATIBLE_METHODS = {
        "bake": {"roast", "toast", "broil"},
        "roast": {"bake", "broil", "sear"},
        "fry": {"sauté", "stir-fry", "pan-fry", "sear"},
        "sauté": {"fry", "stir-fry", "pan-fry"},
        "stir-fry": {"fry", "sauté", "wok"},
        "boil": {"simmer", "poach", "blanch"},
        "simmer": {"boil", "braise", "stew", "poach"},
        "steam": {"boil", "poach"},
        "grill": {"broil", "char", "sear"},
        "braise": {"stew", "simmer", "roast"},
    }
    
    # Methods that don't mix well
    INCOMPATIBLE_METHODS = {
        ("deep-fry", "steam"): "Deep frying and steaming have opposite moisture goals",
        ("bake", "stir-fry"): "Oven baking and wok cooking need different equipment",
        ("smoke", "boil"): "Smoking and boiling achieve different textures",
    }
    
    def __init__(self):
        """Initialize the compatibility analyzer."""
        pass
    
    def _get_dominant_flavors(self, profile: dict, threshold: int = 5) -> list[str]:
        """Get the dominant flavors (above threshold) from a profile."""
        return [
            flavor for flavor, value in profile.items()
            if isinstance(value, (int, float)) and value >= threshold
        ]
    
    def _analyze_flavor_compatibility(
        self, 
        profile1: dict, 
        profile2: dict
    ) -> tuple[int, list[str], list[str]]:
        """
        Analyze flavor profile compatibility.
        
        Returns:
            Tuple of (score_adjustment, synergies_found, conflicts_found)
        """
        score_adj = 0
        synergies = []
        conflicts = []
        
        dominant1 = self._get_dominant_flavors(profile1, threshold=5)
        dominant2 = self._get_dominant_flavors(profile2, threshold=5)
        
        # Check for synergies
        for flavor1 in dominant1:
            for flavor2 in dominant2:
                pair = tuple(sorted([flavor1, flavor2]))
                
                if pair in self.FLAVOR_SYNERGIES:
                    info = self.FLAVOR_SYNERGIES[pair]
                    score_adj += info["bonus"]
                    synergies.append(f"{info['reason']} (+{info['bonus']} pts)")
                
                if pair in self.FLAVOR_CONFLICTS:
                    info = self.FLAVOR_CONFLICTS[pair]
                    score_adj += info["penalty"]
                    conflicts.append(f"{info['reason']} ({info['penalty']} pts)")
        
        # Bonus for complementary intensity
        # High umami in one + high sweet in other = bonus
        if profile1.get("umami", 0) >= 6 and profile2.get("sweet", 0) >= 6:
            score_adj += 5
            synergies.append("Rich umami meets sweetness (+5 pts)")
        
        if profile1.get("spicy", 0) >= 6 and profile2.get("sweet", 0) >= 6:
            score_adj += 5
            synergies.append("Heat balanced by sweetness (+5 pts)")
        
        return score_adj, synergies, conflicts
    
    def _analyze_cooking_methods(
        self, 
        methods1: list[str], 
        methods2: list[str]
    ) -> tuple[int, list[str], list[str]]:
        """
        Analyze cooking method compatibility.
        
        Returns:
            Tuple of (score_adjustment, synergies_found, conflicts_found)
        """
        score_adj = 0
        synergies = []
        conflicts = []
        
        methods1_set = set(m.lower() for m in methods1)
        methods2_set = set(m.lower() for m in methods2)
        
        # Check for shared methods (good!)
        shared = methods1_set & methods2_set
        if shared:
            score_adj += len(shared) * 5
            synergies.append(f"Shared cooking methods: {', '.join(shared)} (+{len(shared) * 5} pts)")
        
        # Check for compatible methods
        compatible_count = 0
        for m1 in methods1_set:
            compatible = self.COMPATIBLE_METHODS.get(m1, set())
            if methods2_set & compatible:
                compatible_count += 1
        
        if compatible_count > 0:
            score_adj += compatible_count * 3
            synergies.append(f"Compatible cooking techniques (+{compatible_count * 3} pts)")
        
        # Check for incompatible methods
        for m1 in methods1_set:
            for m2 in methods2_set:
                pair = tuple(sorted([m1, m2]))
                if pair in self.INCOMPATIBLE_METHODS:
                    score_adj -= 10
                    conflicts.append(f"{self.INCOMPATIBLE_METHODS[pair]} (-10 pts)")
        
        return score_adj, synergies, conflicts
    
    def _get_cuisine_compatibility(self, cuisine1: str, cuisine2: str) -> int:
        """Get compatibility score for two cuisines (0-10 scale)."""
        if cuisine1 == cuisine2:
            return 10  # Same cuisine is always compatible
        
        pair = tuple(sorted([cuisine1, cuisine2]))
        
        # Try both orderings
        if pair in self.CUISINE_COMPATIBILITY:
            return self.CUISINE_COMPATIBILITY[pair]
        
        reverse_pair = (pair[1], pair[0])
        if reverse_pair in self.CUISINE_COMPATIBILITY:
            return self.CUISINE_COMPATIBILITY[reverse_pair]
        
        # Default compatibility for unknown pairs
        return 6
    
    def _analyze_cuisine_fusion(
        self, 
        cuisine1: str, 
        cuisine2: str
    ) -> tuple[int, list[str], list[str]]:
        """
        Analyze cuisine fusion potential.
        
        Returns:
            Tuple of (score_adjustment, synergies_found, conflicts_found)
        """
        synergies = []
        conflicts = []
        
        compat_score = self._get_cuisine_compatibility(cuisine1, cuisine2)
        
        # Convert 0-10 score to point adjustment (-10 to +20)
        score_adj = (compat_score - 5) * 3
        
        if cuisine1 == cuisine2:
            synergies.append(f"Same cuisine ({cuisine1}) - natural harmony (+15 pts)")
            score_adj = 15
        elif compat_score >= 8:
            synergies.append(f"{cuisine1} × {cuisine2} = Trendy fusion! (+{score_adj} pts)")
        elif compat_score >= 6:
            synergies.append(f"{cuisine1} + {cuisine2} has interesting potential (+{score_adj} pts)")
        elif compat_score < 5:
            conflicts.append(f"{cuisine1} and {cuisine2} may clash ({score_adj} pts)")
        
        return score_adj, synergies, conflicts
    
    def _analyze_ingredient_balance(
        self, 
        ingredients1: list[Ingredient], 
        ingredients2: list[Ingredient]
    ) -> tuple[int, list[str], list[str]]:
        """
        Analyze ingredient overlap and balance.
        
        Returns:
            Tuple of (score_adjustment, synergies_found, conflicts_found)
        """
        score_adj = 0
        synergies = []
        conflicts = []
        
        # Get ingredient names (normalized)
        names1 = set(ing.name.lower().replace('_', ' ') for ing in ingredients1)
        names2 = set(ing.name.lower().replace('_', ' ') for ing in ingredients2)
        
        # Check for shared ingredients
        shared = names1 & names2
        if shared:
            score_adj += min(len(shared) * 3, 15)  # Cap at 15
            synergies.append(f"Shared ingredients: {', '.join(list(shared)[:3])}... (+{min(len(shared) * 3, 15)} pts)")
        
        # Get categories
        categories1 = set(ing.category for ing in ingredients1)
        categories2 = set(ing.category for ing in ingredients2)
        
        shared_cats = categories1 & categories2
        if shared_cats:
            score_adj += len(shared_cats) * 2
            synergies.append(f"Shared ingredient types: {', '.join(shared_cats)} (+{len(shared_cats) * 2} pts)")
        
        # Check balance - both should have proteins
        has_protein1 = any(ing.category == "protein" for ing in ingredients1)
        has_protein2 = any(ing.category == "protein" for ing in ingredients2)
        
        if has_protein1 and has_protein2:
            synergies.append("Both recipes have protein - filling fusion! (+5 pts)")
            score_adj += 5
        
        # Check for complementary categories
        if "dairy" in categories1 and "spice" in categories2:
            synergies.append("Dairy can mellow spices (+3 pts)")
            score_adj += 3
        
        if "herb" in categories1 and "protein" in categories2:
            synergies.append("Fresh herbs complement proteins (+3 pts)")
            score_adj += 3
        
        # Total ingredient count check
        total_ingredients = len(ingredients1) + len(ingredients2)
        if total_ingredients > 20:
            conflicts.append(f"Many ingredients ({total_ingredients}) - fusion may be complex (-5 pts)")
            score_adj -= 5
        
        return score_adj, synergies, conflicts
    
    def _generate_explanation(self, score: int, cuisine1: str, cuisine2: str) -> str:
        """Generate a human-readable explanation of the compatibility."""
        if score >= 85:
            return f"🌟 Perfect Match! {cuisine1} and {cuisine2} are destined for fusion greatness!"
        elif score >= 70:
            return f"✨ Excellent compatibility! This {cuisine1}-{cuisine2} fusion will be delicious!"
        elif score >= 55:
            return f"👍 Good potential! With some creativity, this fusion can really shine."
        elif score >= 40:
            return f"🤔 Interesting challenge! This fusion requires careful balance."
        elif score >= 25:
            return f"⚡ Bold experiment! This unconventional fusion could be a wild card."
        else:
            return f"🎲 Culinary adventure! This fusion pushes boundaries - proceed with creativity!"
    
    def analyze(self, recipe1: Recipe, recipe2: Recipe) -> dict:
        """
        Analyze compatibility between two recipes.
        
        Args:
            recipe1: First Recipe object
            recipe2: Second Recipe object
            
        Returns:
            Dictionary with:
                - score: 0-100 compatibility score
                - synergies: List of positive compatibility factors
                - conflicts: List of potential issues
                - explanation: Human-readable summary
                
        Example:
            >>> analyzer = CompatibilityAnalyzer()
            >>> result = analyzer.analyze(italian_pasta, thai_curry)
            >>> print(result['score'])
            72
            >>> print(result['synergies'])
            ['Sweet + Spicy creates exciting contrast! (+12 pts)', ...]
        """
        base_score = 50  # Start at neutral
        all_synergies = []
        all_conflicts = []
        
        # 1. Analyze flavor compatibility
        flavor_adj, flavor_syn, flavor_con = self._analyze_flavor_compatibility(
            recipe1.flavor_profile or {},
            recipe2.flavor_profile or {}
        )
        base_score += flavor_adj
        all_synergies.extend(flavor_syn)
        all_conflicts.extend(flavor_con)
        
        # 2. Analyze cooking method compatibility
        method_adj, method_syn, method_con = self._analyze_cooking_methods(
            recipe1.cooking_methods,
            recipe2.cooking_methods
        )
        base_score += method_adj
        all_synergies.extend(method_syn)
        all_conflicts.extend(method_con)
        
        # 3. Analyze cuisine fusion potential
        cuisine_adj, cuisine_syn, cuisine_con = self._analyze_cuisine_fusion(
            recipe1.cuisine,
            recipe2.cuisine
        )
        base_score += cuisine_adj
        all_synergies.extend(cuisine_syn)
        all_conflicts.extend(cuisine_con)
        
        # 4. Analyze ingredient balance
        ingredient_adj, ingredient_syn, ingredient_con = self._analyze_ingredient_balance(
            recipe1.ingredients,
            recipe2.ingredients
        )
        base_score += ingredient_adj
        all_synergies.extend(ingredient_syn)
        all_conflicts.extend(ingredient_con)
        
        # Clamp score to 0-100
        final_score = max(0, min(100, base_score))
        
        # Generate explanation
        explanation = self._generate_explanation(final_score, recipe1.cuisine, recipe2.cuisine)
        
        return {
            "score": final_score,
            "synergies": all_synergies,
            "conflicts": all_conflicts,
            "explanation": explanation
        }


# Test examples
if __name__ == "__main__":
    from services.parser import RecipeParser
    
    parser = RecipeParser()
    analyzer = CompatibilityAnalyzer()
    
    # Test recipes
    italian = """
    Classic Pasta Carbonara
    
    Ingredients:
    8 oz spaghetti
    4 oz pancetta
    3 egg yolks
    1 cup parmesan cheese
    2 cloves garlic
    Black pepper to taste
    
    Instructions:
    1. Boil pasta until al dente.
    2. Fry pancetta until crispy.
    3. Mix egg yolks with parmesan.
    4. Toss hot pasta with pancetta.
    5. Add egg mixture, tossing quickly.
    """
    
    thai = """
    Pad Thai
    
    Ingredients:
    8 oz rice noodles
    2 tbsp fish sauce
    2 tbsp soy sauce
    1 tbsp sugar
    2 eggs
    1 cup bean sprouts
    4 cloves garlic
    1/4 cup peanuts
    2 Thai chilies
    
    Instructions:
    1. Soak rice noodles in warm water.
    2. Heat wok over high heat.
    3. Stir-fry garlic and chilies.
    4. Add eggs, scramble quickly.
    5. Add noodles and sauce.
    6. Toss with bean sprouts and peanuts.
    """
    
    recipe1 = parser.parse_recipe(italian)
    recipe2 = parser.parse_recipe(thai)
    
    result = analyzer.analyze(recipe1, recipe2)
    
    print("=" * 60)
    print(f"COMPATIBILITY ANALYSIS: {recipe1.name} × {recipe2.name}")
    print("=" * 60)
    print(f"\nScore: {result['score']}/100")
    print(f"\n{result['explanation']}")
    print("\n✅ Synergies:")
    for syn in result['synergies']:
        print(f"  • {syn}")
    print("\n⚠️ Conflicts:")
    for con in result['conflicts']:
        print(f"  • {con}")
