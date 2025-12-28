"""
Compatibility Analyzer Service
Analyzes how well two recipes can be combined based on flavors, methods, and cuisines.

Example usage:
    >>> from services.compatibility import CompatibilityAnalyzer
    >>> from services.parser import RecipeParser
    >>> 
    >>> parser = RecipeParser()
    >>> recipe1 = parser.parse_recipe(chocolate_cake_text)
    >>> recipe2 = parser.parse_recipe(chili_noodles_text)
    >>> 
    >>> analyzer = CompatibilityAnalyzer()
    >>> result = analyzer.analyze(recipe1, recipe2)
    >>> print(f"Compatibility: {result['score']}%")
    >>> for synergy in result['synergies']:
    ...     print(f"  ✓ {synergy}")
"""

from dataclasses import dataclass
from typing import Optional
from models.recipe import Recipe, Ingredient


@dataclass
class CompatibilityResult:
    """Result of compatibility analysis between two recipes."""
    score: int
    synergies: list[str]
    conflicts: list[str]
    explanation: str
    
    def to_dict(self) -> dict:
        return {
            "score": self.score,
            "synergies": self.synergies,
            "conflicts": self.conflicts,
            "explanation": self.explanation
        }


class CompatibilityAnalyzer:
    """
    Analyzes compatibility between two recipes for remixing potential.
    
    Scoring factors:
    - Flavor compatibility (0-40 points)
    - Cooking method compatibility (0-25 points)
    - Cuisine fusion potential (0-20 points)
    - Ingredient balance (0-15 points)
    """
    
    # Flavor pairing rules: (flavor1, flavor2) -> (points, description)
    FLAVOR_SYNERGIES = {
        ("sweet", "spicy"): (15, "Sweet + Spicy is a classic combo that balances heat with sweetness"),
        ("sweet", "salty"): (12, "Sweet + Salty creates an irresistible contrast"),
        ("sweet", "sour"): (10, "Sweet + Sour is a timeless flavor balance"),
        ("sweet", "bitter"): (8, "Sweet + Bitter creates sophisticated depth"),
        ("salty", "umami"): (12, "Salty + Umami amplifies savory richness"),
        ("sour", "umami"): (10, "Sour + Umami brightens deep flavors"),
        ("spicy", "umami"): (12, "Spicy + Umami is bold and satisfying"),
        ("sour", "spicy"): (10, "Sour + Spicy creates vibrant, punchy flavors"),
        ("bitter", "umami"): (8, "Bitter + Umami adds complex earthiness"),
        ("sweet", "umami"): (10, "Sweet + Umami creates unexpected depth"),
        ("salty", "sour"): (8, "Salty + Sour is bright and appetizing"),
        ("bitter", "sweet"): (8, "Bitter + Sweet balances each other beautifully"),
    }
    
    # Flavor conflicts
    FLAVOR_CONFLICTS = {
        ("bitter", "bitter"): (-8, "Double bitter can be overwhelming"),
        ("sour", "sour"): (-5, "Too much sourness may be unbalanced"),
    }
    
    # Cooking method compatibility
    METHOD_SYNERGIES = {
        # Methods that work well together
        ("bake", "mix"): (5, "Baked goods love well-mixed batters"),
        ("roast", "sear"): (8, "Searing before roasting locks in flavor"),
        ("sauté", "simmer"): (8, "Sauté then simmer builds layers of flavor"),
        ("grill", "marinate"): (8, "Marinated and grilled is a perfect match"),
        ("stir-fry", "steam"): (6, "Asian techniques combine beautifully"),
        ("braise", "sear"): (10, "Sear then braise for maximum depth"),
        ("boil", "sauté"): (6, "Boil pasta, sauté sauce - classic technique"),
        ("roast", "caramelize"): (8, "Roasting naturally caramelizes"),
        ("bake", "cream"): (6, "Creaming butter is key to baking"),
        ("fry", "marinate"): (7, "Marinated then fried is crispy perfection"),
    }
    
    METHOD_CONFLICTS = {
        ("deep-fry", "steam"): (-5, "Opposite moisture approaches"),
        ("boil", "fry"): (-3, "Different texture outcomes"),
        ("raw", "bake"): (-4, "Conflicting preparation styles"),
    }
    
    # Cuisine fusion compatibility matrix
    # Higher scores = better fusion potential
    CUISINE_FUSION = {
        ("Italian", "Asian"): (15, "Italian-Asian fusion is trendy and delicious"),
        ("Italian", "Mexican"): (12, "Mediterranean meets Latin - great combo"),
        ("Mexican", "Asian"): (14, "Bold flavors that complement each other"),
        ("French", "Asian"): (12, "French-Asian fusion is refined and popular"),
        ("French", "Italian"): (10, "Classic European harmony"),
        ("Indian", "Mexican"): (13, "Spice lovers' dream fusion"),
        ("Indian", "Asian"): (11, "Spice and umami unite"),
        ("Mediterranean", "Asian"): (12, "Fresh and flavorful combination"),
        ("Mediterranean", "Mexican"): (10, "Bright, fresh flavor profiles"),
        ("American", "Asian"): (10, "Comfort meets umami"),
        ("American", "Mexican"): (12, "Tex-Mex is already a classic"),
        ("Korean", "Mexican"): (15, "Korean-Mexican is a modern classic"),
        ("Japanese", "French"): (13, "Sophisticated fusion cuisine"),
        ("Thai", "Italian"): (11, "Herbs and aromatics blend well"),
        ("Chinese", "American"): (10, "Chinese-American is well established"),
    }
    
    # Default cuisine fusion score for unlisted pairs
    DEFAULT_FUSION_SCORE = 8
    
    # Ingredient category compatibility
    CATEGORY_SYNERGIES = {
        ("protein", "vegetable"): (5, "Balanced protein and vegetables"),
        ("protein", "grain"): (5, "Complete meal foundation"),
        ("dairy", "sweet"): (6, "Cream and sweetness pair perfectly"),
        ("fruit", "dairy"): (5, "Fruit and dairy is refreshing"),
        ("spice", "protein"): (5, "Well-seasoned proteins"),
        ("herb", "vegetable"): (4, "Fresh herbs elevate vegetables"),
        ("nut", "sweet"): (5, "Nuts add crunch to desserts"),
        ("condiment", "protein"): (4, "Sauces enhance proteins"),
    }
    
    def __init__(self):
        """Initialize the compatibility analyzer."""
        self.synergies: list[str] = []
        self.conflicts: list[str] = []
        self.score_breakdown: dict[str, int] = {}
    
    def _reset(self):
        """Reset analysis state for new comparison."""
        self.synergies = []
        self.conflicts = []
        self.score_breakdown = {
            "flavor": 0,
            "method": 0,
            "cuisine": 0,
            "ingredient": 0
        }
    
    def _analyze_flavor_compatibility(self, recipe1: Recipe, recipe2: Recipe) -> int:
        """
        Analyze flavor profile compatibility between two recipes.
        Returns score from 0-40.
        """
        score = 0
        fp1 = recipe1.flavor_profile
        fp2 = recipe2.flavor_profile
        
        if not fp1 or not fp2:
            # If no flavor profiles, give neutral score
            score = 15
            self.synergies.append("🔮 Flavor profiles not fully analyzed - potential for discovery!")
            return score
        
        # Find dominant flavors in each recipe (score >= 5)
        dominant1 = {k for k, v in fp1.items() if v >= 5}
        dominant2 = {k for k, v in fp2.items() if v >= 5}
        
        # Check for flavor synergies
        for (f1, f2), (points, desc) in self.FLAVOR_SYNERGIES.items():
            # Check if recipe1 has f1 and recipe2 has f2 (or vice versa)
            if (f1 in dominant1 and f2 in dominant2) or (f2 in dominant1 and f1 in dominant2):
                score += points
                self.synergies.append(f"🎯 {desc} (+{points} pts)")
        
        # Check for flavor conflicts
        for (f1, f2), (points, desc) in self.FLAVOR_CONFLICTS.items():
            if f1 in dominant1 and f2 in dominant2:
                score += points  # points is negative
                self.conflicts.append(f"⚠️ {desc} ({points} pts)")
        
        # Bonus for complementary intensity
        total_intensity1 = sum(fp1.values())
        total_intensity2 = sum(fp2.values())
        
        # Balanced intensity is good
        intensity_diff = abs(total_intensity1 - total_intensity2)
        if intensity_diff < 10:
            bonus = 8
            score += bonus
            self.synergies.append(f"⚖️ Well-balanced flavor intensities (+{bonus} pts)")
        elif intensity_diff < 20:
            bonus = 4
            score += bonus
        
        # Cap the score
        return min(max(score, 0), 40)
    
    def _analyze_method_compatibility(self, recipe1: Recipe, recipe2: Recipe) -> int:
        """
        Analyze cooking method compatibility.
        Returns score from 0-25.
        """
        score = 10  # Base score
        methods1 = set(m.lower() for m in recipe1.cooking_methods)
        methods2 = set(m.lower() for m in recipe2.cooking_methods)
        
        if not methods1 or not methods2:
            self.synergies.append("🍳 Flexible cooking methods - room for creativity!")
            return 12
        
        # Shared methods are good (can be combined easily)
        shared = methods1 & methods2
        if shared:
            bonus = min(len(shared) * 4, 10)
            score += bonus
            methods_str = ", ".join(shared)
            self.synergies.append(f"🔥 Shared cooking techniques: {methods_str} (+{bonus} pts)")
        
        # Check method synergies
        for (m1, m2), (points, desc) in self.METHOD_SYNERGIES.items():
            if (m1 in methods1 and m2 in methods2) or (m2 in methods1 and m1 in methods2):
                score += points
                self.synergies.append(f"👨‍🍳 {desc} (+{points} pts)")
        
        # Check method conflicts
        for (m1, m2), (points, desc) in self.METHOD_CONFLICTS.items():
            if (m1 in methods1 and m2 in methods2) or (m2 in methods1 and m1 in methods2):
                score += points  # negative
                self.conflicts.append(f"🔧 {desc} ({points} pts)")
        
        # Variety bonus - different methods can create interesting dishes
        unique_methods = (methods1 | methods2) - shared
        if len(unique_methods) >= 3:
            bonus = 5
            score += bonus
            self.synergies.append(f"✨ Diverse technique repertoire (+{bonus} pts)")
        
        return min(max(score, 0), 25)
    
    def _analyze_cuisine_fusion(self, recipe1: Recipe, recipe2: Recipe) -> int:
        """
        Analyze cuisine fusion potential.
        Returns score from 0-20.
        """
        cuisine1 = recipe1.cuisine.strip()
        cuisine2 = recipe2.cuisine.strip()
        
        # Same cuisine - easy to combine
        if cuisine1.lower() == cuisine2.lower():
            score = 15
            self.synergies.append(f"🌍 Same cuisine ({cuisine1}) - natural harmony (+{score} pts)")
            return score
        
        # Check fusion compatibility
        for (c1, c2), (points, desc) in self.CUISINE_FUSION.items():
            if (c1.lower() in cuisine1.lower() and c2.lower() in cuisine2.lower()) or \
               (c2.lower() in cuisine1.lower() and c1.lower() in cuisine2.lower()):
                self.synergies.append(f"🌏 {desc} (+{points} pts)")
                return min(points, 20)
        
        # Check for partial matches
        for (c1, c2), (points, desc) in self.CUISINE_FUSION.items():
            # More lenient matching
            if any(word in cuisine1.lower() for word in c1.lower().split()) and \
               any(word in cuisine2.lower() for word in c2.lower().split()):
                adjusted_points = points - 3
                self.synergies.append(f"🌐 {cuisine1} × {cuisine2} fusion potential (+{adjusted_points} pts)")
                return min(adjusted_points, 20)
        
        # Default fusion score
        score = self.DEFAULT_FUSION_SCORE
        self.synergies.append(f"🧪 {cuisine1} × {cuisine2} - experimental fusion! (+{score} pts)")
        return score
    
    def _analyze_ingredient_balance(self, recipe1: Recipe, recipe2: Recipe) -> int:
        """
        Analyze ingredient overlap and category balance.
        Returns score from 0-15.
        """
        score = 5  # Base score
        
        # Get ingredient categories
        categories1 = set(ing.category for ing in recipe1.ingredients)
        categories2 = set(ing.category for ing in recipe2.ingredients)
        
        # Get ingredient names
        names1 = set(ing.name.lower() for ing in recipe1.ingredients)
        names2 = set(ing.name.lower() for ing in recipe2.ingredients)
        
        # Some overlap is good (shared base ingredients)
        shared_ingredients = names1 & names2
        if shared_ingredients:
            bonus = min(len(shared_ingredients) * 2, 6)
            score += bonus
            shared_str = ", ".join(list(shared_ingredients)[:3])
            if len(shared_ingredients) > 3:
                shared_str += f" +{len(shared_ingredients) - 3} more"
            self.synergies.append(f"🥘 Shared ingredients: {shared_str} (+{bonus} pts)")
        
        # Category synergies
        for (cat1, cat2), (points, desc) in self.CATEGORY_SYNERGIES.items():
            if (cat1 in categories1 and cat2 in categories2) or \
               (cat2 in categories1 and cat1 in categories2):
                score += points
                self.synergies.append(f"📦 {desc} (+{points} pts)")
                break  # Only count one category synergy
        
        # Variety bonus
        all_categories = categories1 | categories2
        if len(all_categories) >= 4:
            bonus = 3
            score += bonus
            self.synergies.append(f"🌈 Great ingredient variety (+{bonus} pts)")
        
        # Penalty for too much overlap (might be too similar)
        overlap_ratio = len(shared_ingredients) / max(len(names1 | names2), 1)
        if overlap_ratio > 0.5:
            penalty = -3
            score += penalty
            self.conflicts.append(f"📋 Recipes may be too similar ({penalty} pts)")
        
        return min(max(score, 0), 15)
    
    def _generate_explanation(self, recipe1: Recipe, recipe2: Recipe, total_score: int) -> str:
        """Generate a human-readable explanation of the compatibility."""
        
        # Determine overall rating
        if total_score >= 85:
            rating = "🌟 PERFECT MATCH"
            intro = "These recipes are destined to be combined!"
        elif total_score >= 70:
            rating = "✨ EXCELLENT"
            intro = "Great fusion potential with complementary elements."
        elif total_score >= 55:
            rating = "👍 GOOD"
            intro = "Solid combination with interesting possibilities."
        elif total_score >= 40:
            rating = "🤔 INTERESTING"
            intro = "An experimental fusion that could surprise you."
        elif total_score >= 25:
            rating = "⚡ CHALLENGING"
            intro = "Bold combination - for adventurous cooks!"
        else:
            rating = "🎲 WILD CARD"
            intro = "Unexpected pairing - creativity required!"
        
        # Build explanation
        lines = [
            f"{rating} - Compatibility Score: {total_score}/100",
            "",
            intro,
            "",
            f"Combining \"{recipe1.name}\" ({recipe1.cuisine}) with \"{recipe2.name}\" ({recipe2.cuisine}).",
            "",
            "Score Breakdown:",
            f"  • Flavor Harmony: {self.score_breakdown['flavor']}/40",
            f"  • Cooking Methods: {self.score_breakdown['method']}/25",
            f"  • Cuisine Fusion: {self.score_breakdown['cuisine']}/20",
            f"  • Ingredient Balance: {self.score_breakdown['ingredient']}/15",
        ]
        
        return "\n".join(lines)
    
    def analyze(self, recipe1: Recipe, recipe2: Recipe) -> dict:
        """
        Analyze compatibility between two recipes.
        
        Args:
            recipe1: First Recipe object
            recipe2: Second Recipe object
            
        Returns:
            Dictionary containing:
            - score: 0-100 compatibility score
            - synergies: List of positive compatibility factors
            - conflicts: List of negative compatibility factors
            - explanation: Human-readable summary
            
        Example:
            >>> result = analyzer.analyze(chocolate_cake, chili_noodles)
            >>> print(result['score'])  # 72
            >>> print(result['synergies'])
            ['🎯 Sweet + Spicy is a classic combo (+15 pts)', ...]
        """
        self._reset()
        
        # Run all analyses
        flavor_score = self._analyze_flavor_compatibility(recipe1, recipe2)
        method_score = self._analyze_method_compatibility(recipe1, recipe2)
        cuisine_score = self._analyze_cuisine_fusion(recipe1, recipe2)
        ingredient_score = self._analyze_ingredient_balance(recipe1, recipe2)
        
        # Store breakdown
        self.score_breakdown["flavor"] = flavor_score
        self.score_breakdown["method"] = method_score
        self.score_breakdown["cuisine"] = cuisine_score
        self.score_breakdown["ingredient"] = ingredient_score
        
        # Calculate total score (max 100)
        total_score = min(flavor_score + method_score + cuisine_score + ingredient_score, 100)
        
        # Generate explanation
        explanation = self._generate_explanation(recipe1, recipe2, total_score)
        
        return {
            "score": total_score,
            "synergies": self.synergies.copy(),
            "conflicts": self.conflicts.copy(),
            "explanation": explanation,
            "breakdown": self.score_breakdown.copy()
        }


# Test examples (run with: python -m services.compatibility)
if __name__ == "__main__":
    from services.parser import RecipeParser
    
    parser = RecipeParser()
    analyzer = CompatibilityAnalyzer()
    
    # Test 1: Chocolate Cake + Chili Noodles (Sweet + Spicy)
    chocolate_cake = """
    Chocolate Lava Cake
    
    Ingredients:
    4 oz dark chocolate
    1/2 cup butter
    1 cup powdered sugar
    2 eggs
    6 tbsp flour
    1 tsp vanilla extract
    
    Instructions:
    1. Melt chocolate and butter.
    2. Whisk in sugar, eggs, flour.
    3. Bake at 425°F for 12 minutes.
    """
    
    chili_noodles = """
    Spicy Chili Oil Noodles
    
    Ingredients:
    8 oz noodles
    3 tbsp chili oil
    2 tbsp soy sauce
    2 cloves garlic
    1 tsp sesame oil
    
    Instructions:
    1. Boil noodles until done.
    2. Sauté garlic in sesame oil.
    3. Toss with chili oil and soy sauce.
    """
    
    recipe1 = parser.parse_recipe(chocolate_cake)
    recipe2 = parser.parse_recipe(chili_noodles)
    
    print("=" * 60)
    print("TEST 1: Chocolate Cake + Chili Noodles")
    print("=" * 60)
    
    result = analyzer.analyze(recipe1, recipe2)
    
    print(result["explanation"])
    print("\n✅ SYNERGIES:")
    for s in result["synergies"]:
        print(f"  {s}")
    print("\n❌ CONFLICTS:")
    for c in result["conflicts"]:
        print(f"  {c}")
    
    # Test 2: Italian + Mexican fusion
    pasta = """
    Creamy Tomato Pasta
    
    Ingredients:
    1 lb pasta
    2 cups tomato sauce
    1 cup cream
    1/2 cup parmesan
    3 cloves garlic
    Fresh basil
    
    Instructions:
    1. Boil pasta al dente.
    2. Sauté garlic, add tomato sauce.
    3. Stir in cream and parmesan.
    4. Toss with pasta and basil.
    """
    
    tacos = """
    Street Tacos
    
    Ingredients:
    1 lb beef
    8 corn tortillas
    1 onion, diced
    Fresh cilantro
    2 limes
    Salsa verde
    
    Instructions:
    1. Sear beef until browned.
    2. Chop into small pieces.
    3. Warm tortillas on grill.
    4. Top with beef, onion, cilantro, lime.
    """
    
    recipe3 = parser.parse_recipe(pasta)
    recipe4 = parser.parse_recipe(tacos)
    
    print("\n" + "=" * 60)
    print("TEST 2: Italian Pasta + Mexican Tacos")
    print("=" * 60)
    
    result2 = analyzer.analyze(recipe3, recipe4)
    
    print(result2["explanation"])
    print("\n✅ SYNERGIES:")
    for s in result2["synergies"]:
        print(f"  {s}")
    print("\n❌ CONFLICTS:")
    for c in result2["conflicts"]:
        print(f"  {c}")

