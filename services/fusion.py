"""
Recipe Fusion

The fun part - mashes two recipes together into something new.

Takes care of:
- Combining ingredient lists (doesn't duplicate shared items like garlic)
- Creating a fusion name ("Pad Thai meets Carbonara" type stuff)
- Blending the flavor profiles
- Ordering cooking steps sensibly
"""

import random
from models.recipe import Recipe, Ingredient
from typing import Optional


class RecipeFusion:
    """
    Combines two recipes into one fusion dish.
    
    The tricky bits:
    - Merging ingredients without doubling shared items
    - Scaling quantities so you don't end up with 10 cloves of garlic
    - Generating instructions that actually make sense to cook
    """
    
    # Creative fusion name templates
    FUSION_NAME_TEMPLATES = [
        "{name1} meets {name2}",
        "{cuisine1}-{cuisine2} {dish_type}",
        "Fusion {dish_type}: {short1} × {short2}",
        "{short1}-Inspired {short2}",
        "East-West {dish_type}" if "{cuisine1}" in ["Asian", "Thai", "Korean", "Japanese", "Chinese"] else "{short1} à la {short2}",
        "The {adjective} Fusion",
        "{short2} with a {cuisine1} Twist",
    ]
    
    # Adjectives for creative names
    FUSION_ADJECTIVES = [
        "Ultimate", "Golden", "Spicy", "Savory", "Umami", "Crispy",
        "Silky", "Bold", "Vibrant", "Aromatic", "Zesty", "Rich",
        "Fiery", "Tangy", "Sublime", "Divine", "Legendary"
    ]
    
    # Dish type detection keywords
    DISH_TYPES = {
        "pasta": ["pasta", "spaghetti", "noodle", "fettuccine", "penne", "linguine"],
        "stir fry": ["stir-fry", "stir fry", "wok"],
        "curry": ["curry", "masala"],
        "soup": ["soup", "broth", "stew"],
        "salad": ["salad", "slaw"],
        "bowl": ["bowl", "rice bowl", "grain bowl"],
        "sandwich": ["sandwich", "burger", "wrap"],
        "tacos": ["taco", "tortilla"],
        "roast": ["roast", "roasted"],
        "bake": ["bake", "baked", "casserole"],
    }
    
    # Instruction templates for fusion steps
    FUSION_INSTRUCTION_TEMPLATES = {
        "intro": [
            "This fusion brings together the best of {cuisine1} and {cuisine2} cuisines.",
            "Prepare for a flavor journey combining {cuisine1} techniques with {cuisine2} ingredients.",
        ],
        "prep": [
            "Begin by preparing all ingredients from both recipes.",
            "Mise en place: organize {cuisine1} ingredients on one side, {cuisine2} on the other.",
        ],
        "combine": [
            "The magic happens when {ingredient1} meets {ingredient2}.",
            "Layer the flavors by adding {ingredient1} before {ingredient2}.",
        ],
        "finish": [
            "Finish with a fusion touch: combine garnishes from both traditions.",
            "Taste and adjust seasoning, balancing {flavor1} with {flavor2}.",
        ],
    }
    
    # Cooking method ordering priority (earlier = do first)
    METHOD_PRIORITY = {
        "prep": 0,
        "chop": 1, "dice": 1, "mince": 1, "slice": 1,
        "marinate": 2, "brine": 2,
        "boil": 3, "blanch": 3,
        "sauté": 4, "fry": 4, "stir-fry": 4,
        "bake": 5, "roast": 5,
        "simmer": 6, "braise": 6,
        "reduce": 7,
        "garnish": 8,
    }
    
    def __init__(self):
        """Initialize the recipe fusion engine."""
        pass
    
    def _get_short_name(self, full_name: str) -> str:
        """Extract a short, catchy name from a full recipe name."""
        # Remove common words
        skip_words = {"classic", "traditional", "homemade", "easy", "simple", "best", "the", "a", "an"}
        words = full_name.lower().split()
        key_words = [w.capitalize() for w in words if w.lower() not in skip_words]
        
        if len(key_words) >= 2:
            return " ".join(key_words[:2])
        elif key_words:
            return key_words[0]
        return full_name.split()[0].capitalize() if full_name.split() else "Fusion"
    
    def _detect_dish_type(self, recipe: Recipe) -> str:
        """Detect the type of dish from recipe name and ingredients."""
        name_lower = recipe.name.lower()
        ingredient_names = " ".join(ing.name.lower() for ing in recipe.ingredients)
        combined = f"{name_lower} {ingredient_names}"
        
        for dish_type, keywords in self.DISH_TYPES.items():
            if any(kw in combined for kw in keywords):
                return dish_type.title()
        
        # Default based on cooking methods
        if "bake" in recipe.cooking_methods:
            return "Bake"
        elif "stir-fry" in recipe.cooking_methods or "fry" in recipe.cooking_methods:
            return "Stir Fry"
        elif "simmer" in recipe.cooking_methods or "braise" in recipe.cooking_methods:
            return "Braise"
        
        return "Dish"
    
    def _generate_fusion_name(self, recipe1: Recipe, recipe2: Recipe) -> str:
        """Generate a creative fusion recipe name."""
        short1 = self._get_short_name(recipe1.name)
        short2 = self._get_short_name(recipe2.name)
        dish_type = self._detect_dish_type(recipe1) or self._detect_dish_type(recipe2)
        adjective = random.choice(self.FUSION_ADJECTIVES)
        
        # Pick a template style based on cuisines
        cuisines = {recipe1.cuisine, recipe2.cuisine}
        
        # Prefer certain templates for certain cuisine combos
        if "Asian" in cuisines or "Thai" in cuisines or "Korean" in cuisines:
            if "Italian" in cuisines or "French" in cuisines:
                template = "East Meets West: {short1} × {short2}"
            else:
                template = "{cuisine1}-{cuisine2} Fusion {dish_type}"
        elif recipe1.cuisine == recipe2.cuisine:
            template = "{adjective} {short1}-{short2}"
        else:
            template = random.choice([
                "{short1} meets {short2}",
                "{cuisine1}-{cuisine2} {dish_type}",
                "The {adjective} {short1} {short2}",
                "{short2} with {cuisine1} Flair",
            ])
        
        return template.format(
            name1=recipe1.name,
            name2=recipe2.name,
            short1=short1,
            short2=short2,
            cuisine1=recipe1.cuisine,
            cuisine2=recipe2.cuisine,
            dish_type=dish_type,
            adjective=adjective
        )
    
    def _merge_ingredients(
        self, 
        ingredients1: list[Ingredient], 
        ingredients2: list[Ingredient]
    ) -> list[Ingredient]:
        """
        Intelligently merge ingredients from two recipes.
        
        - Combines duplicate ingredients (averaging quantities)
        - Keeps unique ingredients from both
        - Adjusts quantities for balance
        """
        merged = {}
        
        def normalize_name(name: str) -> str:
            """Normalize ingredient name for matching."""
            return name.lower().strip().replace('_', ' ').replace('-', ' ')
        
        def ingredient_key(ing: Ingredient) -> str:
            """Create a key for ingredient matching."""
            name = normalize_name(ing.name)
            # Handle variations like "garlic" matching "garlic cloves"
            base_words = name.split()
            return base_words[0] if base_words else name
        
        # Process first recipe's ingredients
        for ing in ingredients1:
            key = ingredient_key(ing)
            merged[key] = Ingredient(
                name=ing.name,
                quantity=ing.quantity,
                unit=ing.unit,
                category=ing.category,
                flavor_profile=ing.flavor_profile.copy() if ing.flavor_profile else {}
            )
        
        # Merge second recipe's ingredients
        for ing in ingredients2:
            key = ingredient_key(ing)
            
            if key in merged:
                existing = merged[key]
                
                # If same unit, combine quantities
                if existing.unit == ing.unit:
                    # Average the quantities (with slight boost for fusion)
                    combined_qty = (existing.quantity + ing.quantity) * 0.75
                    existing.quantity = round(combined_qty, 2)
                else:
                    # Different units - keep the larger quantity version
                    if ing.quantity > existing.quantity:
                        existing.quantity = ing.quantity
                        existing.unit = ing.unit
                
                # Merge flavor profiles
                if ing.flavor_profile:
                    for flavor, value in ing.flavor_profile.items():
                        if flavor in existing.flavor_profile:
                            existing.flavor_profile[flavor] = max(
                                existing.flavor_profile[flavor], value
                            )
                        else:
                            existing.flavor_profile[flavor] = value
            else:
                # New ingredient - add with slightly reduced quantity for balance
                merged[key] = Ingredient(
                    name=ing.name,
                    quantity=round(ing.quantity * 0.75, 2),  # Reduce for balance
                    unit=ing.unit,
                    category=ing.category,
                    flavor_profile=ing.flavor_profile.copy() if ing.flavor_profile else {}
                )
        
        # Sort by category for organized shopping list
        category_order = ["protein", "vegetable", "grain", "dairy", "spice", "herb", "condiment", "other"]
        
        def sort_key(ing):
            cat = ing.category.lower() if ing.category else "other"
            try:
                return (category_order.index(cat), ing.name)
            except ValueError:
                return (len(category_order), ing.name)
        
        return sorted(merged.values(), key=sort_key)
    
    def _blend_flavor_profiles(
        self, 
        profile1: dict, 
        profile2: dict,
        weight1: float = 0.5,
        weight2: float = 0.5
    ) -> dict:
        """
        Blend two flavor profiles with optional weighting.
        
        Args:
            profile1: First flavor profile
            profile2: Second flavor profile
            weight1: Weight for first profile (default 0.5)
            weight2: Weight for second profile (default 0.5)
            
        Returns:
            Blended flavor profile
        """
        flavor_keys = ["sweet", "salty", "sour", "bitter", "umami", "spicy"]
        blended = {}
        
        for key in flavor_keys:
            val1 = profile1.get(key, 0)
            val2 = profile2.get(key, 0)
            
            # Weighted average with slight boost for interesting flavors
            blended_val = (val1 * weight1 + val2 * weight2)
            
            # Boost extreme values slightly for more interesting profile
            if max(val1, val2) >= 7:
                blended_val = min(10, blended_val * 1.1)
            
            blended[key] = round(blended_val)
        
        return blended
    
    def _merge_cooking_methods(
        self, 
        methods1: list[str], 
        methods2: list[str]
    ) -> list[str]:
        """
        Merge and order cooking methods logically.
        
        Returns methods in a sensible cooking order.
        """
        all_methods = set(methods1) | set(methods2)
        
        def method_priority(method: str) -> int:
            """Get priority for sorting (lower = earlier in cooking)."""
            method_lower = method.lower()
            return self.METHOD_PRIORITY.get(method_lower, 5)
        
        # Sort by cooking order
        ordered = sorted(all_methods, key=method_priority)
        
        return ordered
    
    def _generate_fusion_instructions(
        self, 
        recipe1: Recipe, 
        recipe2: Recipe,
        merged_ingredients: list[Ingredient]
    ) -> list[str]:
        """
        Generate sensible fusion instructions combining both recipes.
        
        Creates a logical flow that respects cooking order and
        highlights the fusion aspects.
        """
        instructions = []
        
        # Opening fusion note
        instructions.append(
            f"Welcome to this {recipe1.cuisine}-{recipe2.cuisine} fusion! "
            f"This recipe combines elements of {recipe1.name} with {recipe2.name} "
            "for a unique culinary experience."
        )
        
        # Prep instruction
        protein_ings = [i for i in merged_ingredients if i.category == "protein"]
        veg_ings = [i for i in merged_ingredients if i.category == "vegetable"]
        
        if protein_ings or veg_ings:
            prep_items = []
            if protein_ings:
                prep_items.append(f"prepare the {protein_ings[0].name}")
            if veg_ings:
                prep_items.append(f"prep vegetables ({', '.join(v.name for v in veg_ings[:3])})")
            
            instructions.append(f"Begin by gathering ingredients and {' and '.join(prep_items)}.")
        
        # Merge and interleave original instructions
        instructions1 = recipe1.instructions.copy()
        instructions2 = recipe2.instructions.copy()
        
        # Categorize instructions by cooking phase
        def categorize_instruction(inst: str) -> str:
            inst_lower = inst.lower()
            if any(w in inst_lower for w in ["prep", "chop", "dice", "mince", "gather", "combine", "mix"]):
                return "prep"
            elif any(w in inst_lower for w in ["heat", "preheat", "boil water"]):
                return "heat"
            elif any(w in inst_lower for w in ["cook", "fry", "sauté", "bake", "roast", "stir"]):
                return "cook"
            elif any(w in inst_lower for w in ["serve", "garnish", "plate", "enjoy"]):
                return "finish"
            return "cook"
        
        # Group instructions by phase
        phases = {"prep": [], "heat": [], "cook": [], "finish": []}
        
        for inst in instructions1:
            phase = categorize_instruction(inst)
            phases[phase].append(f"[From {recipe1.name}] {inst}")
        
        for inst in instructions2:
            phase = categorize_instruction(inst)
            phases[phase].append(f"[From {recipe2.name}] {inst}")
        
        # Build instruction flow
        if phases["heat"]:
            instructions.append(phases["heat"][0].replace("[From ", "(").replace("] ", ") "))
        
        # Add prep instructions
        for prep in phases["prep"][:2]:
            instructions.append(prep.replace("[From ", "(").replace("] ", ") "))
        
        # Add main cooking instructions with fusion notes
        cook_insts = phases["cook"]
        for i, inst in enumerate(cook_insts):
            cleaned = inst.replace("[From ", "(").replace("] ", ") ")
            instructions.append(cleaned)
            
            # Add fusion tips between main cooking steps
            if i == len(cook_insts) // 2 and len(cook_insts) > 2:
                instructions.append(
                    f"🔥 FUSION TIP: This is where {recipe1.cuisine} meets {recipe2.cuisine}! "
                    "Feel free to adjust seasoning to balance the flavors."
                )
        
        # Add finishing instructions
        for finish in phases["finish"][:2]:
            instructions.append(finish.replace("[From ", "(").replace("] ", ") "))
        
        # Final fusion note
        dominant_flavors = []
        for flavor in ["umami", "spicy", "sweet"]:
            if recipe1.flavor_profile.get(flavor, 0) >= 5 or recipe2.flavor_profile.get(flavor, 0) >= 5:
                dominant_flavors.append(flavor)
        
        if dominant_flavors:
            instructions.append(
                f"Taste and adjust! This fusion should highlight {', '.join(dominant_flavors)} notes. "
                f"Serve immediately and enjoy your {recipe1.cuisine}-{recipe2.cuisine} creation!"
            )
        else:
            instructions.append(
                f"Plate beautifully and serve immediately. "
                f"Enjoy your unique {recipe1.cuisine}-{recipe2.cuisine} fusion!"
            )
        
        return instructions
    
    def _determine_fusion_cuisine(self, cuisine1: str, cuisine2: str) -> str:
        """Determine the cuisine label for the fusion."""
        if cuisine1 == cuisine2:
            return cuisine1
        
        # Create fusion cuisine name
        return f"{cuisine1}-{cuisine2} Fusion"
    
    def fuse(self, recipe1: Recipe, recipe2: Recipe) -> Recipe:
        """
        Create a fused recipe from two source recipes.
        
        Args:
            recipe1: First Recipe object
            recipe2: Second Recipe object
            
        Returns:
            New fused Recipe object with:
                - Creative fusion name
                - Merged ingredients (duplicates combined)
                - Blended flavor profile
                - Combined cooking methods
                - New fusion instructions
                
        Example:
            >>> fusion = RecipeFusion()
            >>> fused = fusion.fuse(italian_pasta, thai_stir_fry)
            >>> print(fused.name)
            'East Meets West: Pasta × Thai Basil'
            >>> print(fused.cuisine)
            'Italian-Asian Fusion'
        """
        # Generate creative name
        fusion_name = self._generate_fusion_name(recipe1, recipe2)
        
        # Merge ingredients
        merged_ingredients = self._merge_ingredients(
            recipe1.ingredients, 
            recipe2.ingredients
        )
        
        # Blend flavor profiles
        blended_flavor = self._blend_flavor_profiles(
            recipe1.flavor_profile or {},
            recipe2.flavor_profile or {}
        )
        
        # Merge cooking methods
        merged_methods = self._merge_cooking_methods(
            recipe1.cooking_methods,
            recipe2.cooking_methods
        )
        
        # Generate fusion instructions
        fusion_instructions = self._generate_fusion_instructions(
            recipe1, recipe2, merged_ingredients
        )
        
        # Determine fusion cuisine
        fusion_cuisine = self._determine_fusion_cuisine(
            recipe1.cuisine, 
            recipe2.cuisine
        )
        
        return Recipe(
            name=fusion_name,
            ingredients=merged_ingredients,
            instructions=fusion_instructions,
            cuisine=fusion_cuisine,
            cooking_methods=merged_methods,
            flavor_profile=blended_flavor
        )


# Test examples
if __name__ == "__main__":
    from services.parser import RecipeParser
    
    parser = RecipeParser()
    fusion_engine = RecipeFusion()
    
    # Test recipes
    italian = """
    Classic Pasta Aglio e Olio
    
    Ingredients:
    1 lb spaghetti
    6 cloves garlic, sliced thin
    1/2 cup olive oil
    1/4 tsp red pepper flakes
    1/2 cup parmesan cheese
    1/4 cup fresh parsley
    Salt to taste
    
    Instructions:
    1. Boil pasta in salted water until al dente.
    2. Meanwhile, heat olive oil in a large pan.
    3. Sauté garlic until golden, about 2 minutes.
    4. Add red pepper flakes.
    5. Toss drained pasta with garlic oil.
    6. Add parmesan and parsley.
    7. Season with salt and serve immediately.
    """
    
    asian = """
    Spicy Garlic Noodles
    
    Ingredients:
    8 oz rice noodles
    4 cloves garlic, minced
    2 tbsp soy sauce
    1 tbsp oyster sauce
    1 tbsp sesame oil
    1 tsp chili oil
    2 green onions, sliced
    1 tbsp sugar
    
    Instructions:
    1. Soak rice noodles in hot water until soft.
    2. Heat sesame oil in a wok over high heat.
    3. Stir-fry garlic for 30 seconds.
    4. Add noodles and sauces.
    5. Toss until well coated.
    6. Finish with chili oil and green onions.
    """
    
    recipe1 = parser.parse_recipe(italian)
    recipe2 = parser.parse_recipe(asian)
    
    fused = fusion_engine.fuse(recipe1, recipe2)
    
    print("=" * 60)
    print(f"FUSION RESULT: {fused.name}")
    print("=" * 60)
    print(f"\nCuisine: {fused.cuisine}")
    print(f"Cooking Methods: {' → '.join(fused.cooking_methods)}")
    print(f"\nFlavor Profile:")
    for flavor, value in fused.flavor_profile.items():
        bar = "█" * value + "░" * (10 - value)
        print(f"  {flavor:8} [{bar}] {value}/10")
    
    print(f"\n🥗 INGREDIENTS ({len(fused.ingredients)}):")
    for ing in fused.ingredients:
        qty = f"{ing.quantity:.2f}".rstrip('0').rstrip('.')
        print(f"  • {qty} {ing.unit} {ing.name}")
    
    print(f"\n📝 INSTRUCTIONS:")
    for i, inst in enumerate(fused.instructions, 1):
        print(f"  {i}. {inst}")

