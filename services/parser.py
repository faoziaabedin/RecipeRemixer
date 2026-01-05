"""
Recipe Parser

Takes messy recipe text and turns it into structured data.
Handles stuff like "2 1/2 cups flour, sifted" -> Ingredient(name="flour", quantity=2.5, unit="cup")

Uses spaCy for smarter parsing when available, falls back to regex otherwise.
The regex version works fine for most recipes - spaCy just handles edge cases better.
"""

import re
from typing import Optional
from models.recipe import Recipe, Ingredient
from utils.flavor_db import get_flavor_profile

# spaCy is optional but makes parsing way better
# Install with: pip install spacy && python -m spacy download en_core_web_sm
try:
    import spacy
    try:
        nlp = spacy.load("en_core_web_sm")
        SPACY_AVAILABLE = True
    except OSError:
        nlp = None
        SPACY_AVAILABLE = False  # spacy installed but model not downloaded
except ImportError:
    nlp = None
    SPACY_AVAILABLE = False


class RecipeParser:
    """
    Parser for extracting structured recipe data from raw text.
    
    Uses spaCy NLP for:
    - Better ingredient name identification (noun chunks)
    - Cooking verb extraction
    - Enhanced quantity/measurement parsing
    - Cuisine style identification from patterns
    
    Falls back to regex-based parsing if spaCy unavailable.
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
        "whole", "inch", "inches",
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
        "glaze", "toss", "coat",
    }
    
    # spaCy cooking verb lemmas
    COOKING_VERBS = {
        "bake", "roast", "broil", "grill", "toast", "fry", "sauté", "saute",
        "boil", "simmer", "poach", "blanch", "steam", "braise", "stew",
        "sear", "brown", "caramelize", "smoke", "char", "mix", "stir",
        "whisk", "beat", "blend", "fold", "chop", "dice", "mince", "slice",
        "grate", "shred", "knead", "roll", "marinate", "reduce", "deglaze",
        "cream", "whip", "puree", "mash", "season", "garnish", "drizzle",
        "combine", "add", "heat", "cook", "prepare", "serve", "toss",
    }
    
    # Cuisine indicators for spaCy-enhanced detection
    CUISINE_PATTERNS = {
        "Italian": {
            "ingredients": ["parmesan", "mozzarella", "basil", "oregano", "olive oil", 
                          "tomato", "pasta", "ricotta", "prosciutto", "pancetta"],
            "methods": ["al dente", "sauté"],
            "weight": 1.0
        },
        "Asian": {
            "ingredients": ["soy sauce", "sesame", "ginger", "rice vinegar", "tofu",
                          "bok choy", "miso", "sake", "mirin", "nori"],
            "methods": ["stir-fry", "steam"],
            "weight": 1.0
        },
        "Thai": {
            "ingredients": ["fish sauce", "coconut milk", "lemongrass", "thai basil",
                          "galangal", "kaffir lime", "palm sugar", "tamarind"],
            "methods": ["stir-fry"],
            "weight": 1.2
        },
        "Mexican": {
            "ingredients": ["tortilla", "jalapeño", "cilantro", "cumin", "lime",
                          "chipotle", "avocado", "cotija", "chorizo", "tomatillo"],
            "methods": ["char", "grill"],
            "weight": 1.0
        },
        "Indian": {
            "ingredients": ["curry", "turmeric", "garam masala", "cumin", "cardamom",
                          "ghee", "paneer", "naan", "masala", "coriander"],
            "methods": ["simmer", "toast"],
            "weight": 1.0
        },
        "French": {
            "ingredients": ["butter", "cream", "wine", "shallot", "tarragon",
                          "dijon", "gruyere", "herbes de provence", "cognac"],
            "methods": ["sauté", "braise", "deglaze", "reduce"],
            "weight": 1.0
        },
        "Korean": {
            "ingredients": ["gochujang", "kimchi", "sesame oil", "gochugaru",
                          "doenjang", "soju", "korean chili"],
            "methods": ["grill", "ferment"],
            "weight": 1.2
        },
        "Japanese": {
            "ingredients": ["dashi", "miso", "sake", "mirin", "wasabi", "nori",
                          "ponzu", "katsuobushi", "kombu", "shoyu"],
            "methods": ["steam", "grill"],
            "weight": 1.2
        },
        "Mediterranean": {
            "ingredients": ["feta", "oregano", "olive", "lemon", "yogurt",
                          "tahini", "sumac", "za'atar", "hummus"],
            "methods": ["grill", "roast"],
            "weight": 1.0
        },
        "Chinese": {
            "ingredients": ["soy sauce", "oyster sauce", "hoisin", "five spice",
                          "shaoxing wine", "black bean", "szechuan pepper"],
            "methods": ["stir-fry", "steam", "braise"],
            "weight": 1.1
        },
    }
    
    # Regex patterns
    FRACTION_PATTERN = r'(\d+\s+)?(\d+/\d+)'
    NUMBER_PATTERN = r'\d+\.?\d*'
    
    # Build unit pattern dynamically
    UNIT_PATTERN = r'(?:' + '|'.join(
        re.escape(u) for u in sorted(UNITS, key=len, reverse=True)
    ) + r')\.?'
    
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
    
    def __init__(self, use_spacy: bool = True):
        """
        Initialize the recipe parser.
        
        Args:
            use_spacy: Whether to use spaCy for enhanced parsing (if available)
        """
        self.use_spacy = use_spacy and SPACY_AVAILABLE
        if self.use_spacy:
            self.nlp = nlp
    
    def _parse_fraction(self, fraction_str: str) -> float:
        """Convert fraction string to float."""
        if not fraction_str:
            return 0.0
            
        fraction_str = fraction_str.strip()
        if not fraction_str:
            return 0.0
            
        parts = fraction_str.split()
        total = 0.0
        
        for part in parts:
            part = part.strip()
            if not part:
                continue
            if '/' in part:
                try:
                    num, denom = part.split('/', 1)
                    num = num.strip()
                    denom = denom.strip()
                    if num and denom:
                        total += float(num) / float(denom)
                except (ValueError, ZeroDivisionError):
                    pass
            else:
                try:
                    total += float(part)
                except ValueError:
                    pass
        
        return total if total > 0 else 1.0
    
    def _parse_quantity(self, qty_str: str) -> float:
        """Parse quantity string to float, handling fractions and decimals."""
        if not qty_str:
            return 1.0
            
        qty_str = qty_str.strip()
        
        if '/' in qty_str:
            return self._parse_fraction(qty_str)
        
        try:
            return float(qty_str)
        except ValueError:
            return 1.0
    
    def _normalize_unit(self, unit: str) -> str:
        """Normalize unit to standard form."""
        if not unit:
            return "whole"
            
        unit = unit.lower().strip().rstrip('.')
        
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
        """Clean and extract the core ingredient name."""
        prep_words = [
            r',.*$',
            r'\(.*?\)',
            r'\bsoftened\b', r'\bmelted\b', r'\bchilled\b', r'\broom temperature\b',
            r'\bchopped\b', r'\bdiced\b', r'\bminced\b', r'\bsliced\b', r'\bcubed\b',
            r'\bfresh\b', r'\bfrozen\b', r'\bdried\b', r'\bcanned\b',
            r'\bfinely\b', r'\bcoarsely\b', r'\broughly\b',
            r'\boptional\b', r'\bto taste\b', r'\bfor garnish\b',
            r'\bpeeled\b', r'\bcored\b', r'\bseeded\b', r'\bpitted\b',
            r'\bboneless\b', r'\bskinless\b', r'\bthin\b', r'\bthick\b',
            r'\bgrated\b', r'\bshredded\b', r'\bcracked\b', r'\bground\b',
        ]
        
        cleaned = raw_name.strip()
        for pattern in prep_words:
            cleaned = re.sub(pattern, '', cleaned, flags=re.IGNORECASE)
        
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()
        
        return cleaned
    
    def _extract_ingredient_with_spacy(self, line: str) -> Optional[Ingredient]:
        """Use spaCy to extract ingredient from a line."""
        if not self.use_spacy or not self.nlp:
            return None
        
        doc = self.nlp(line)
        
        # Extract quantity (numbers)
        quantity = 1.0
        unit = "whole"
        name = ""
        
        # Look for numbers
        for token in doc:
            token_text = token.text.strip()
            if not token_text:
                continue
            if token.like_num or token_text.replace('/', '').replace('.', '').replace('-', '').isdigit():
                try:
                    if '/' in token_text:
                        parsed_qty = self._parse_fraction(token_text)
                        if parsed_qty > 0:
                            quantity = parsed_qty
                    else:
                        quantity = float(token_text)
                except (ValueError, TypeError):
                    pass
                break
        
        # Look for units
        for token in doc:
            if token.text.lower().rstrip('.') in self.UNITS:
                unit = self._normalize_unit(token.text)
                break
        
        # Extract noun chunks for ingredient name
        noun_chunks = list(doc.noun_chunks)
        if noun_chunks:
            # Get the last/main noun chunk (usually the ingredient)
            best_chunk = None
            for chunk in noun_chunks:
                # Skip chunks that are just numbers or units
                chunk_text = chunk.text.lower()
                if chunk_text not in self.UNITS and not chunk.root.like_num:
                    best_chunk = chunk
            
            if best_chunk:
                name = self._extract_ingredient_name(best_chunk.text)
        
        # Fallback to regex if spaCy didn't find a name
        if not name:
            return None
        
        # Get flavor profile
        flavor_profile = get_flavor_profile(name.replace(' ', '_').replace('-', '_'))
        if not flavor_profile:
            first_word = name.split()[0] if name.split() else name
            flavor_profile = get_flavor_profile(first_word)
        
        category = self._guess_category(name)
        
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
    
    def _parse_ingredient_line(self, line: str) -> Optional[Ingredient]:
        """Parse a single ingredient line."""
        line = line.strip()
        line = re.sub(r'^[\d\.\)]+\s*', '', line)
        line = re.sub(r'^[-\•\*]\s*', '', line)
        
        if not line:
            return None
        
        # Try spaCy first
        if self.use_spacy:
            result = self._extract_ingredient_with_spacy(line)
            if result:
                return result
        
        # Fallback to regex parsing
        pattern = re.compile(
            r'^([\d\s/\.]+)?\s*'
            r'(' + self.UNIT_PATTERN + r')?\s*'
            r'(?:of\s+)?'
            r'(.+)$',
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
            
            flavor_profile = get_flavor_profile(name.replace(' ', '_').replace('-', '_'))
            if not flavor_profile:
                first_word = name.split()[0] if name.split() else name
                flavor_profile = get_flavor_profile(first_word)
            
            category = self._guess_category(name)
            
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
    
    def parse_ingredients(self, text: str) -> list[Ingredient]:
        """Parse ingredient lines from text."""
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
    
    def parse_instructions(self, text: str) -> list[str]:
        """Parse instructions from text."""
        instructions = []
        lines = text.strip().split('\n')
        
        for line in lines:
            line = line.strip()
            if not line or line.lower() in ('instructions:', 'directions:', 'method:', 'steps:'):
                continue
            
            cleaned = re.sub(r'^[\d\.\)\-\•\*]+\s*', '', line)
            if cleaned:
                instructions.append(cleaned)
        
        return instructions
    
    def _extract_cooking_methods_spacy(self, instructions: list[str]) -> list[str]:
        """Use spaCy to extract cooking methods from instructions."""
        if not self.use_spacy or not self.nlp:
            return []
        
        methods = []
        full_text = ' '.join(instructions)
        doc = self.nlp(full_text)
        
        for token in doc:
            # Look for verbs that are cooking-related
            if token.pos_ == "VERB":
                lemma = token.lemma_.lower()
                if lemma in self.COOKING_VERBS:
                    method = lemma
                    # Convert to standard forms
                    if method == "saute":
                        method = "sauté"
                    if method not in methods:
                        methods.append(method)
        
        return methods
    
    def extract_cooking_methods(self, instructions: list[str]) -> list[str]:
        """Extract cooking methods mentioned in instructions."""
        # Try spaCy first
        if self.use_spacy:
            methods = self._extract_cooking_methods_spacy(instructions)
            if methods:
                return methods
        
        # Fallback to regex
        found_methods = []
        full_text = ' '.join(instructions).lower()
        
        for method in self.COOKING_METHODS:
            pattern = rf'\b{re.escape(method)}(?:s|d|ed|ing)?\b'
            if re.search(pattern, full_text):
                if method not in found_methods:
                    found_methods.append(method)
        
        return found_methods
    
    def extract_recipe_name(self, text: str) -> str:
        """Extract recipe name from text."""
        lines = text.strip().split('\n')
        
        for line in lines:
            line = line.strip()
            if line and line.lower() not in (
                'ingredients:', 'ingredients', 
                'instructions:', 'directions:', 'method:',
                '---', '***'
            ):
                cleaned = re.sub(r'^#+\s*', '', line)
                if cleaned and len(cleaned) < 100:
                    return cleaned
        
        return "Untitled Recipe"
    
    def _guess_cuisine_spacy(self, ingredients: list[Ingredient], methods: list[str]) -> str:
        """Use pattern matching to identify cuisine."""
        ingredient_text = ' '.join(i.name.lower() for i in ingredients)
        methods_set = set(m.lower() for m in methods)
        
        scores = {}
        
        for cuisine, patterns in self.CUISINE_PATTERNS.items():
            score = 0.0
            
            # Check ingredients
            for ing in patterns["ingredients"]:
                if ing.lower() in ingredient_text:
                    score += 1.0
            
            # Check methods
            for method in patterns["methods"]:
                if method.lower() in methods_set:
                    score += 0.5
            
            # Apply weight
            score *= patterns["weight"]
            
            if score > 0:
                scores[cuisine] = score
        
        if scores:
            return max(scores, key=scores.get)
        
        return "International"
    
    def _guess_cuisine(self, ingredients: list[Ingredient], methods: list[str]) -> str:
        """Make an educated guess about the cuisine."""
        # Try enhanced pattern matching
        if self.use_spacy:
            return self._guess_cuisine_spacy(ingredients, methods)
        
        # Fallback to simple matching
        ingredient_names = ' '.join(i.name.lower() for i in ingredients)
        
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
        """Calculate overall flavor profile for a recipe."""
        if not ingredients:
            return {}
        
        flavor_keys = ["sweet", "salty", "sour", "bitter", "umami", "spicy"]
        totals = {key: 0.0 for key in flavor_keys}
        weights = {key: 0.0 for key in flavor_keys}
        
        for ingredient in ingredients:
            if not ingredient.flavor_profile:
                continue
            
            weight = min(ingredient.quantity, 10) / 10 + 0.5
            
            for key in flavor_keys:
                value = ingredient.flavor_profile.get(key, 0)
                if value > 0:
                    totals[key] += value * weight
                    weights[key] += weight
        
        result = {}
        for key in flavor_keys:
            if weights[key] > 0:
                avg = totals[key] / weights[key]
                result[key] = round(avg)
        
        return result
    
    def parse_recipe(self, text: str) -> Recipe:
        """Parse complete recipe from raw text."""
        text_lower = text.lower()
        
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
        
        if ingredients_start > 0:
            name_section = text[:ingredients_start]
        else:
            name_section = text
        name = self.extract_recipe_name(name_section)
        
        if ingredients_start != -1 and instructions_start != -1:
            ingredients_section = text[ingredients_start:instructions_start]
        elif ingredients_start != -1:
            ingredients_section = text[ingredients_start:]
        else:
            ingredients_section = ""
        
        ingredients = self.parse_ingredients(ingredients_section)
        
        if instructions_start != -1:
            instructions_section = text[instructions_start:]
        else:
            instructions_section = ""
        
        instructions = self.parse_instructions(instructions_section)
        cooking_methods = self.extract_cooking_methods(instructions)
        cuisine = self._guess_cuisine(ingredients, cooking_methods)
        flavor_profile = self._calculate_recipe_flavor_profile(ingredients)
        
        return Recipe(
            name=name,
            ingredients=ingredients,
            instructions=instructions,
            cuisine=cuisine,
            cooking_methods=cooking_methods,
            flavor_profile=flavor_profile
        )


# Test examples
if __name__ == "__main__":
    print(f"spaCy available: {SPACY_AVAILABLE}")
    
    parser = RecipeParser()
    
    test_recipe = """
    Thai Green Curry
    
    Ingredients:
    1 lb chicken breast, sliced
    2 tbsp green curry paste
    1 can coconut milk
    1 tbsp fish sauce
    2 tsp palm sugar
    Thai basil leaves
    1 red bell pepper, sliced
    
    Instructions:
    1. Heat oil in a wok over high heat.
    2. Add curry paste and stir-fry for 1 minute.
    3. Add chicken and cook until browned.
    4. Pour in coconut milk and bring to a simmer.
    5. Season with fish sauce and palm sugar.
    6. Add bell pepper and basil.
    7. Serve over jasmine rice.
    """
    
    recipe = parser.parse_recipe(test_recipe)
    
    print("=" * 60)
    print(f"Recipe: {recipe.name}")
    print(f"Cuisine: {recipe.cuisine}")
    print(f"Methods: {recipe.cooking_methods}")
    print(f"Flavor: {recipe.flavor_profile}")
    print(f"\nIngredients ({len(recipe.ingredients)}):")
    for ing in recipe.ingredients:
        print(f"  - {ing.quantity} {ing.unit} {ing.name} [{ing.category}]")
