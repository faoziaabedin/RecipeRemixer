"""
Recipe Parser Service
Parses raw recipe text to extract ingredients, instructions, and cooking methods.

Example usage:
    >>> parser = RecipeParser()
    >>> recipe_text = '''
    ... Chocolate Chip Cookies
    ... 
    ... Ingredients:
    ... 2 cups all-purpose flour
    ... 1 tsp baking soda
    ... 1/2 tsp salt
    ... 1 cup butter, softened
    ... 3/4 cup sugar
    ... 2 large eggs
    ... 1 cup chocolate chips
    ... 
    ... Instructions:
    ... 1. Preheat oven to 375°F.
    ... 2. Mix flour, baking soda, and salt in a bowl.
    ... 3. Beat butter and sugar until creamy.
    ... 4. Add eggs and mix well.
    ... 5. Gradually blend in flour mixture.
    ... 6. Stir in chocolate chips.
    ... 7. Drop rounded tablespoons onto ungreased baking sheets.
    ... 8. Bake for 9 to 11 minutes or until golden brown.
    ... '''
    >>> recipe = parser.parse_recipe(recipe_text)
    >>> print(recipe.name)
    'Chocolate Chip Cookies'
    >>> print(len(recipe.ingredients))
    7
    >>> print(recipe.cooking_methods)
    ['bake', 'mix', 'beat', 'blend', 'stir']
"""

import re
from typing import Optional
from models.recipe import Recipe, Ingredient
from utils.flavor_db import get_flavor_profile


class RecipeParser:
    """
    Parser for extracting structured recipe data from raw text.
    
    Handles:
    - Ingredient quantities with fractions (1/2, 3/4, etc.)
    - Common units (cups, tbsp, tsp, oz, lb, grams, ml, etc.)
    - Cooking method detection from instructions
    - Recipe name extraction
    """
    
    # Common cooking units with variations
    UNITS = {
        # Volume
        "cup", "cups", "c",
        "tablespoon", "tablespoons", "tbsp", "tbs", "tb",
        "teaspoon", "teaspoons", "tsp", "ts",
        "fluid ounce", "fluid ounces", "fl oz", "fl. oz",
        "pint", "pints", "pt",
        "quart", "quarts", "qt",
        "gallon", "gallons", "gal",
        "milliliter", "milliliters", "ml", "mL",
        "liter", "liters", "l", "L",
        # Weight
        "ounce", "ounces", "oz",
        "pound", "pounds", "lb", "lbs",
        "gram", "grams", "g",
        "kilogram", "kilograms", "kg",
        # Count/Other
        "piece", "pieces", "pc", "pcs",
        "slice", "slices",
        "clove", "cloves",
        "pinch", "pinches",
        "dash", "dashes",
        "bunch", "bunches",
        "sprig", "sprigs",
        "head", "heads",
        "stalk", "stalks",
        "can", "cans",
        "package", "packages", "pkg",
        "jar", "jars",
        "bottle", "bottles",
        "stick", "sticks",
        "large", "medium", "small",
        "whole",
    }
    
    # Cooking methods to detect in instructions
    COOKING_METHODS = {
        # Heat-based
        "bake", "roast", "broil", "grill", "toast",
        "fry", "deep-fry", "pan-fry", "stir-fry", "sauté", "saute",
        "boil", "simmer", "poach", "blanch", "steam",
        "braise", "stew",
        "sear", "brown", "caramelize",
        "smoke", "char", "flambe",
        # Preparation
        "mix", "stir", "whisk", "beat", "blend", "fold",
        "chop", "dice", "mince", "slice", "julienne", "cube",
        "grate", "shred", "zest",
        "knead", "roll", "flatten", "pound",
        "marinate", "brine", "cure",
        "reduce", "deglaze", "emulsify",
        "cream", "whip", "puree", "mash",
        "season", "garnish", "drizzle",
    }
    
    # Regex patterns
    FRACTION_PATTERN = r'(\d+\s+)?(\d+/\d+)'  # Matches "1 1/2" or "1/2"
    NUMBER_PATTERN = r'\d+\.?\d*'  # Matches "2" or "2.5"
    
    # Build unit pattern dynamically
    UNIT_PATTERN = r'(?:' + '|'.join(
        re.escape(u) for u in sorted(UNITS, key=len, reverse=True)
    ) + r')\.?'
    
    # Full ingredient pattern
    INGREDIENT_PATTERN = re.compile(
        rf'^[\s\-\•\*]*'  # Optional bullet/dash prefix
        rf'((?:{FRACTION_PATTERN}|{NUMBER_PATTERN})\s*)?'  # Quantity (optional)
        rf'({UNIT_PATTERN})?\s*'  # Unit (optional)
        rf'(?:of\s+)?'  # Optional "of"
        rf'(.+?)$',  # Ingredient name
        re.IGNORECASE | re.MULTILINE
    )
    
    # Category mappings for common ingredients
    CATEGORY_HINTS = {
        "flour": "grain", "rice": "grain", "pasta": "grain", "bread": "grain",
        "oat": "grain", "quinoa": "grain", "noodle": "grain",
        "chicken": "protein", "beef": "protein", "pork": "protein",
        "fish": "protein", "salmon": "protein", "tuna": "protein",
        "shrimp": "protein", "egg": "protein", "tofu": "protein",
        "lamb": "protein", "turkey": "protein", "bacon": "protein",
        "milk": "dairy", "cream": "dairy", "butter": "dairy",
        "cheese": "dairy", "yogurt": "dairy",
        "tomato": "vegetable", "onion": "vegetable", "garlic": "vegetable",
        "carrot": "vegetable", "celery": "vegetable", "pepper": "vegetable",
        "potato": "vegetable", "mushroom": "vegetable", "spinach": "vegetable",
        "broccoli": "vegetable", "lettuce": "vegetable", "cucumber": "vegetable",
        "apple": "fruit", "orange": "fruit", "lemon": "fruit", "lime": "fruit",
        "banana": "fruit", "berry": "fruit", "mango": "fruit", "peach": "fruit",
        "sugar": "sweet", "honey": "sweet", "chocolate": "sweet", "vanilla": "sweet",
        "salt": "spice", "pepper": "spice", "cumin": "spice", "cinnamon": "spice",
        "basil": "herb", "parsley": "herb", "cilantro": "herb", "thyme": "herb",
        "rosemary": "herb", "oregano": "herb", "mint": "herb", "dill": "herb",
        "oil": "condiment", "vinegar": "condiment", "sauce": "condiment",
        "walnut": "nut", "almond": "nut", "cashew": "nut", "peanut": "nut",
    }
    
    def __init__(self):
        """Initialize the recipe parser."""
        pass
    
    def _parse_fraction(self, fraction_str: str) -> float:
        """
        Convert fraction string to float.
        
        Examples:
            "1/2" -> 0.5
            "1 1/2" -> 1.5
            "3/4" -> 0.75
        """
        if not fraction_str:
            return 0.0
            
        fraction_str = fraction_str.strip()
        
        # Handle mixed fractions like "1 1/2"
        parts = fraction_str.split()
        total = 0.0
        
        for part in parts:
            if '/' in part:
                num, denom = part.split('/')
                total += float(num) / float(denom)
            else:
                total += float(part)
        
        return total
    
    def _parse_quantity(self, qty_str: str) -> float:
        """
        Parse quantity string to float, handling fractions and decimals.
        
        Examples:
            "2" -> 2.0
            "1/2" -> 0.5
            "1 1/2" -> 1.5
            "2.5" -> 2.5
        """
        if not qty_str:
            return 1.0  # Default to 1 if no quantity specified
            
        qty_str = qty_str.strip()
        
        # Check for fractions
        if '/' in qty_str:
            return self._parse_fraction(qty_str)
        
        # Try to parse as float
        try:
            return float(qty_str)
        except ValueError:
            return 1.0
    
    def _normalize_unit(self, unit: str) -> str:
        """Normalize unit to standard form."""
        if not unit:
            return "whole"
            
        unit = unit.lower().strip().rstrip('.')
        
        # Normalize common variations
        unit_map = {
            "c": "cup", "cups": "cup",
            "tbsp": "tbsp", "tbs": "tbsp", "tb": "tbsp",
            "tablespoon": "tbsp", "tablespoons": "tbsp",
            "tsp": "tsp", "ts": "tsp",
            "teaspoon": "tsp", "teaspoons": "tsp",
            "oz": "oz", "ounce": "oz", "ounces": "oz",
            "lb": "lb", "lbs": "lb", "pound": "lb", "pounds": "lb",
            "g": "g", "gram": "g", "grams": "g",
            "kg": "kg", "kilogram": "kg", "kilograms": "kg",
            "ml": "ml", "milliliter": "ml", "milliliters": "ml",
            "l": "L", "liter": "L", "liters": "L",
            "pt": "pint", "pints": "pint",
            "qt": "quart", "quarts": "quart",
            "gal": "gallon", "gallons": "gallon",
            "pc": "piece", "pcs": "piece", "pieces": "piece",
            "pkg": "package", "packages": "package",
        }
        
        return unit_map.get(unit, unit)
    
    def _guess_category(self, ingredient_name: str) -> str:
        """Guess the category of an ingredient based on its name."""
        name_lower = ingredient_name.lower()
        
        for keyword, category in self.CATEGORY_HINTS.items():
            if keyword in name_lower:
                return category
        
        return "other"
    
    def _extract_ingredient_name(self, raw_name: str) -> str:
        """
        Clean and extract the core ingredient name.
        Removes preparation notes like "chopped", "diced", etc.
        """
        # Remove common preparation descriptions
        prep_words = [
            r',.*$',  # Everything after comma
            r'\(.*?\)',  # Parenthetical notes
            r'\bsoftened\b', r'\bmelted\b', r'\bchilled\b', r'\broom temperature\b',
            r'\bchopped\b', r'\bdiced\b', r'\bminced\b', r'\bsliced\b', r'\bcubed\b',
            r'\bfresh\b', r'\bfrozen\b', r'\bdried\b', r'\bcanned\b',
            r'\bfinely\b', r'\bcoarsely\b', r'\broughly\b',
            r'\boptional\b', r'\bto taste\b', r'\bfor garnish\b',
            r'\bpeeled\b', r'\bcored\b', r'\bseeded\b', r'\bpitted\b',
            r'\bboneless\b', r'\bskinless\b',
        ]
        
        cleaned = raw_name.strip()
        for pattern in prep_words:
            cleaned = re.sub(pattern, '', cleaned, flags=re.IGNORECASE)
        
        # Clean up extra whitespace
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()
        
        return cleaned
    
    def parse_ingredients(self, text: str) -> list[Ingredient]:
        """
        Parse ingredient lines from text.
        
        Args:
            text: Raw text containing ingredient lines
            
        Returns:
            List of Ingredient objects
        """
        ingredients = []
        lines = text.strip().split('\n')
        
        for line in lines:
            line = line.strip()
            if not line or line.lower() in ('ingredients:', 'ingredients', '---'):
                continue
            
            ingredient = self._parse_ingredient_line(line)
            if ingredient:
                ingredients.append(ingredient)
        
        return ingredients
    
    def _parse_ingredient_line(self, line: str) -> Optional[Ingredient]:
        """Parse a single ingredient line."""
        # Clean the line
        line = line.strip()
        line = re.sub(r'^[\d\.\)]+\s*', '', line)  # Remove leading numbers
        line = re.sub(r'^[-\•\*]\s*', '', line)  # Remove bullets
        
        if not line:
            return None
        
        # Try to match with regex
        # Pattern: [quantity] [unit] ingredient_name
        pattern = re.compile(
            r'^([\d\s/\.]+)?\s*'  # Quantity (optional)
            r'(' + self.UNIT_PATTERN + r')?\s*'  # Unit (optional)
            r'(?:of\s+)?'  # Optional "of"
            r'(.+)$',  # Ingredient name
            re.IGNORECASE
        )
        
        match = pattern.match(line)
        
        if match:
            qty_str = match.group(1)
            unit_str = match.group(2)
            name_str = match.group(3)
            
            quantity = self._parse_quantity(qty_str) if qty_str else 1.0
            unit = self._normalize_unit(unit_str) if unit_str else "whole"
            name = self._extract_ingredient_name(name_str)
            
            if not name:
                return None
            
            # Try to get flavor profile from database
            flavor_profile = get_flavor_profile(name.replace(' ', '_').replace('-', '_'))
            if not flavor_profile:
                # Try just the first word
                first_word = name.split()[0] if name.split() else name
                flavor_profile = get_flavor_profile(first_word)
            
            category = self._guess_category(name)
            
            # Extract just the flavor scores, not the category
            flavor_scores = {
                k: v for k, v in flavor_profile.items() 
                if k != 'category'
            } if flavor_profile else {}
            
            return Ingredient(
                name=name,
                quantity=quantity,
                unit=unit,
                category=category,
                flavor_profile=flavor_scores
            )
        
        # Fallback: treat entire line as ingredient name
        name = self._extract_ingredient_name(line)
        if name:
            return Ingredient(
                name=name,
                quantity=1.0,
                unit="whole",
                category=self._guess_category(name),
                flavor_profile={}
            )
        
        return None
    
    def parse_instructions(self, text: str) -> list[str]:
        """
        Parse instructions from text.
        
        Args:
            text: Raw text containing instructions
            
        Returns:
            List of instruction strings
        """
        instructions = []
        lines = text.strip().split('\n')
        
        for line in lines:
            line = line.strip()
            if not line or line.lower() in ('instructions:', 'directions:', 'method:', 'steps:'):
                continue
            
            # Remove leading numbers/bullets
            cleaned = re.sub(r'^[\d\.\)\-\•\*]+\s*', '', line)
            if cleaned:
                instructions.append(cleaned)
        
        return instructions
    
    def extract_cooking_methods(self, instructions: list[str]) -> list[str]:
        """
        Extract cooking methods mentioned in instructions.
        
        Args:
            instructions: List of instruction strings
            
        Returns:
            List of unique cooking methods found (in order of appearance)
        """
        found_methods = []
        full_text = ' '.join(instructions).lower()
        
        for method in self.COOKING_METHODS:
            # Look for the method as a word (not part of another word)
            pattern = rf'\b{re.escape(method)}(?:s|d|ed|ing)?\b'
            if re.search(pattern, full_text):
                if method not in found_methods:
                    found_methods.append(method)
        
        return found_methods
    
    def extract_recipe_name(self, text: str) -> str:
        """
        Extract recipe name from text.
        Assumes the name is the first non-empty line.
        """
        lines = text.strip().split('\n')
        
        for line in lines:
            line = line.strip()
            # Skip common headers
            if line and line.lower() not in (
                'ingredients:', 'ingredients', 
                'instructions:', 'directions:', 'method:',
                '---', '***'
            ):
                # Clean up the line
                cleaned = re.sub(r'^#+\s*', '', line)  # Remove markdown headers
                if cleaned and len(cleaned) < 100:  # Reasonable name length
                    return cleaned
        
        return "Untitled Recipe"
    
    def _guess_cuisine(self, ingredients: list[Ingredient], methods: list[str]) -> str:
        """
        Make an educated guess about the cuisine based on ingredients and methods.
        """
        ingredient_names = ' '.join(i.name.lower() for i in ingredients)
        
        # Check for cuisine indicators
        if any(word in ingredient_names for word in ['soy sauce', 'ginger', 'sesame', 'rice vinegar', 'miso']):
            if 'stir-fry' in methods or 'stir fry' in methods:
                return "Chinese"
            return "Asian"
        
        if any(word in ingredient_names for word in ['fish sauce', 'lemongrass', 'coconut milk', 'thai basil']):
            return "Thai"
        
        if any(word in ingredient_names for word in ['gochujang', 'kimchi', 'korean']):
            return "Korean"
        
        if any(word in ingredient_names for word in ['curry', 'turmeric', 'garam masala', 'cumin']):
            return "Indian"
        
        if any(word in ingredient_names for word in ['olive oil', 'basil', 'parmesan', 'mozzarella', 'tomato']):
            return "Italian"
        
        if any(word in ingredient_names for word in ['tortilla', 'jalapeño', 'cilantro', 'cumin', 'lime']):
            return "Mexican"
        
        if any(word in ingredient_names for word in ['feta', 'oregano', 'olive', 'lemon', 'yogurt']):
            return "Mediterranean"
        
        if any(word in ingredient_names for word in ['butter', 'cream', 'wine', 'shallot', 'tarragon']):
            return "French"
        
        return "International"
    
    def _calculate_recipe_flavor_profile(self, ingredients: list[Ingredient]) -> dict[str, int]:
        """
        Calculate overall flavor profile for a recipe based on its ingredients.
        Uses weighted average based on quantity prominence.
        """
        if not ingredients:
            return {}
        
        flavor_keys = ["sweet", "salty", "sour", "bitter", "umami", "spicy"]
        totals = {key: 0.0 for key in flavor_keys}
        weights = {key: 0.0 for key in flavor_keys}
        
        for ingredient in ingredients:
            if not ingredient.flavor_profile:
                continue
            
            # Weight based on quantity (normalized)
            weight = min(ingredient.quantity, 10) / 10 + 0.5
            
            for key in flavor_keys:
                value = ingredient.flavor_profile.get(key, 0)
                if value > 0:
                    totals[key] += value * weight
                    weights[key] += weight
        
        # Calculate weighted averages
        result = {}
        for key in flavor_keys:
            if weights[key] > 0:
                avg = totals[key] / weights[key]
                result[key] = round(avg)
        
        return result
    
    def parse_recipe(self, text: str) -> Recipe:
        """
        Parse complete recipe from raw text.
        
        Args:
            text: Raw recipe text containing name, ingredients, and instructions
            
        Returns:
            Recipe object with all extracted data
            
        Example:
            >>> parser = RecipeParser()
            >>> text = '''
            ... Simple Pasta
            ... 
            ... Ingredients:
            ... 8 oz spaghetti
            ... 2 tbsp olive oil
            ... 3 cloves garlic, minced
            ... 1/4 tsp red pepper flakes
            ... 1/2 cup parmesan cheese
            ... Salt and pepper to taste
            ...
            ... Instructions:
            ... 1. Boil pasta according to package directions.
            ... 2. Heat olive oil in a large pan over medium heat.
            ... 3. Sauté garlic until fragrant, about 1 minute.
            ... 4. Add red pepper flakes and cooked pasta.
            ... 5. Toss with parmesan and season to taste.
            ... '''
            >>> recipe = parser.parse_recipe(text)
            >>> recipe.name
            'Simple Pasta'
            >>> len(recipe.ingredients)
            6
            >>> 'sauté' in recipe.cooking_methods or 'saute' in recipe.cooking_methods
            True
        """
        # Split into sections
        text_lower = text.lower()
        
        # Find section boundaries
        ingredients_start = -1
        instructions_start = -1
        
        for marker in ['ingredients:', 'ingredients']:
            idx = text_lower.find(marker)
            if idx != -1:
                ingredients_start = idx
                break
        
        for marker in ['instructions:', 'directions:', 'method:', 'steps:']:
            idx = text_lower.find(marker)
            if idx != -1:
                instructions_start = idx
                break
        
        # Extract name (before ingredients section)
        if ingredients_start > 0:
            name_section = text[:ingredients_start]
        else:
            name_section = text
        name = self.extract_recipe_name(name_section)
        
        # Extract ingredients
        if ingredients_start != -1 and instructions_start != -1:
            ingredients_section = text[ingredients_start:instructions_start]
        elif ingredients_start != -1:
            ingredients_section = text[ingredients_start:]
        else:
            ingredients_section = ""
        
        ingredients = self.parse_ingredients(ingredients_section)
        
        # Extract instructions
        if instructions_start != -1:
            instructions_section = text[instructions_start:]
        else:
            instructions_section = ""
        
        instructions = self.parse_instructions(instructions_section)
        
        # Extract cooking methods
        cooking_methods = self.extract_cooking_methods(instructions)
        
        # Guess cuisine
        cuisine = self._guess_cuisine(ingredients, cooking_methods)
        
        # Calculate flavor profile
        flavor_profile = self._calculate_recipe_flavor_profile(ingredients)
        
        return Recipe(
            name=name,
            ingredients=ingredients,
            instructions=instructions,
            cuisine=cuisine,
            cooking_methods=cooking_methods,
            flavor_profile=flavor_profile
        )


# Test examples (run with: python -m services.parser)
if __name__ == "__main__":
    parser = RecipeParser()
    
    # Test recipe 1: Chocolate Chip Cookies
    test_recipe_1 = """
    Chocolate Chip Cookies
    
    Ingredients:
    2 1/4 cups all-purpose flour
    1 tsp baking soda
    1 tsp salt
    1 cup butter, softened
    3/4 cup granulated sugar
    3/4 cup packed brown sugar
    2 large eggs
    1 tsp vanilla extract
    2 cups chocolate chips
    
    Instructions:
    1. Preheat oven to 375°F.
    2. Combine flour, baking soda and salt in small bowl.
    3. Beat butter, granulated sugar, brown sugar and vanilla extract in large mixer bowl until creamy.
    4. Add eggs, one at a time, beating well after each addition.
    5. Gradually beat in flour mixture.
    6. Stir in chocolate chips.
    7. Drop rounded tablespoon of dough onto ungreased baking sheets.
    8. Bake for 9 to 11 minutes or until golden brown.
    9. Cool on baking sheets for 2 minutes.
    """
    
    print("=" * 60)
    print("TEST 1: Chocolate Chip Cookies")
    print("=" * 60)
    recipe1 = parser.parse_recipe(test_recipe_1)
    print(f"Name: {recipe1.name}")
    print(f"Cuisine: {recipe1.cuisine}")
    print(f"Cooking Methods: {recipe1.cooking_methods}")
    print(f"Flavor Profile: {recipe1.flavor_profile}")
    print(f"\nIngredients ({len(recipe1.ingredients)}):")
    for ing in recipe1.ingredients:
        print(f"  - {ing.quantity} {ing.unit} {ing.name} [{ing.category}]")
    print(f"\nInstructions ({len(recipe1.instructions)}):")
    for i, inst in enumerate(recipe1.instructions, 1):
        print(f"  {i}. {inst}")
    
    # Test recipe 2: Stir Fry
    test_recipe_2 = """
    Chicken Stir Fry
    
    Ingredients:
    1 lb chicken breast, sliced
    2 tbsp soy sauce
    1 tbsp sesame oil
    2 cloves garlic, minced
    1 inch ginger, grated
    2 cups mixed vegetables
    1/4 cup chicken broth
    
    Instructions:
    1. Heat sesame oil in a wok over high heat.
    2. Stir-fry chicken until golden, about 5 minutes.
    3. Add garlic and ginger, sauté for 30 seconds.
    4. Add vegetables and stir-fry for 3 minutes.
    5. Pour in soy sauce and broth.
    6. Simmer until sauce thickens.
    """
    
    print("\n" + "=" * 60)
    print("TEST 2: Chicken Stir Fry")
    print("=" * 60)
    recipe2 = parser.parse_recipe(test_recipe_2)
    print(f"Name: {recipe2.name}")
    print(f"Cuisine: {recipe2.cuisine}")
    print(f"Cooking Methods: {recipe2.cooking_methods}")
    print(f"Flavor Profile: {recipe2.flavor_profile}")
    print(f"\nIngredients ({len(recipe2.ingredients)}):")
    for ing in recipe2.ingredients:
        print(f"  - {ing.quantity} {ing.unit} {ing.name} [{ing.category}]")

