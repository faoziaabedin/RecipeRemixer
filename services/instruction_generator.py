"""
Instruction Generator

Writes human-readable cooking instructions for fused recipes.

Orders things sensibly (prep first, then cook, then plate) and
throws in fusion tips where relevant. Also estimates cook time
based on the methods used - not perfect but usually close enough.
"""

import re
from models.recipe import Recipe, Ingredient
from typing import Optional


class InstructionGenerator:
    """
    Turns a fused Recipe into step-by-step instructions you can actually follow.
    
    Handles the boring stuff like:
    - Putting prep before cooking (duh but computers need to be told)
    - Estimating how long each step takes
    - Adding tips about where the fusion magic happens
    """
    
    # Time estimates for different cooking methods (in minutes)
    METHOD_TIMES = {
        # Prep methods
        "chop": 5, "dice": 5, "mince": 3, "slice": 4, "julienne": 8,
        "grate": 3, "shred": 4, "zest": 2, "peel": 3,
        "marinate": 30, "brine": 60,
        
        # Cooking methods
        "boil": 15, "simmer": 25, "blanch": 3, "poach": 12,
        "sauté": 8, "fry": 10, "stir-fry": 8, "pan-fry": 12, "deep-fry": 15,
        "bake": 35, "roast": 45, "broil": 10, "toast": 5,
        "grill": 15, "char": 8, "smoke": 60,
        "braise": 90, "stew": 60,
        "steam": 15, "reduce": 10,
        "sear": 5, "brown": 6, "caramelize": 15,
        
        # Finishing
        "mix": 2, "whisk": 3, "beat": 5, "blend": 3,
        "fold": 2, "toss": 1, "stir": 2,
        "garnish": 2, "plate": 3, "drizzle": 1,
    }
    
    # Prep time per ingredient (base minutes)
    INGREDIENT_PREP_TIME = {
        "protein": 8,
        "vegetable": 4,
        "fruit": 3,
        "dairy": 1,
        "grain": 2,
        "spice": 1,
        "herb": 2,
        "condiment": 1,
        "nut": 2,
        "other": 2,
    }
    
    # Cuisine technique descriptions
    CUISINE_TECHNIQUES = {
        "Italian": ["al dente pasta cooking", "olive oil infusion", "fresh herb finishing"],
        "Asian": ["wok hei (breath of the wok)", "umami layering", "aromatic stir-frying"],
        "Thai": ["balance of sweet-sour-salty-spicy", "fish sauce depth", "fresh herb brightness"],
        "Mexican": ["layered spice building", "char and smoke", "fresh salsa techniques"],
        "French": ["classical sauce making", "proper browning", "herb bouquet"],
        "Indian": ["spice blooming in oil", "slow-cooked depth", "tempering aromatics"],
        "Korean": ["fermented flavor integration", "sweet-savory balance", "bold seasoning"],
        "Japanese": ["umami maximization", "precise cuts", "subtle seasoning"],
        "Mediterranean": ["olive oil foundation", "bright acid balance", "herb freshness"],
        "Chinese": ["wok technique", "sauce glazing", "aromatic trinity (ginger, garlic, scallion)"],
    }
    
    # Step templates for different phases
    STEP_TEMPLATES = {
        "prep_intro": [
            "Gather all ingredients and prep your workspace. Read through the entire recipe first.",
            "Set up your mise en place. Having everything ready makes the cooking flow smoothly.",
        ],
        "protein_prep": [
            "Prepare the {protein}: {action}. Pat dry with paper towels for better browning.",
            "{action} the {protein}. Season generously with salt and pepper.",
        ],
        "veg_prep": [
            "{action} the {vegetables}. Keep similar sizes for even cooking.",
            "Prep your vegetables: {action}. Set aside in separate bowls by cooking time.",
        ],
        "aromatics": [
            "Prepare aromatics: {aromatics}. These are the flavor foundation.",
            "Mince or slice your aromatics ({aromatics}). They'll go in first to build flavor.",
        ],
        "sauce_prep": [
            "Mix the sauce components: {ingredients}. Set aside until needed.",
            "Combine {ingredients} for the sauce. Taste and adjust seasoning.",
        ],
        "heat_pan": [
            "Heat your {cookware} over {heat} heat until {indicator}.",
            "Get your {cookware} ripping hot - patience here means better results.",
        ],
        "cook_protein": [
            "Add {protein} to the hot pan. Don't crowd - work in batches if needed. Cook until {doneness}.",
            "Sear {protein} until golden brown, about {time} minutes per side. Set aside.",
        ],
        "cook_veg": [
            "Add {vegetables} and cook until {doneness}, about {time} minutes.",
            "Toss in {vegetables}, keeping them moving. Cook until {doneness}.",
        ],
        "combine": [
            "Return all components to the pan. Add sauce and toss to coat.",
            "Bring everything together. Toss gently to combine without breaking up ingredients.",
        ],
        "finish": [
            "Finish with {garnish}. Taste and adjust seasoning as needed.",
            "Garnish with {garnish}. Serve immediately while hot.",
        ],
    }
    
    # Fusion tip templates
    FUSION_TIP_TEMPLATES = [
        "🔥 FUSION TIP: This step combines {cuisine1} {technique1} with {cuisine2} {technique2}.",
        "✨ CROSSOVER: Here's where {cuisine1} meets {cuisine2} - {explanation}.",
        "💡 TECHNIQUE: We're borrowing {technique} from {cuisine} cuisine here.",
        "🌏 FUSION MOMENT: The {ingredient} gets the {cuisine} treatment.",
    ]
    
    def __init__(self):
        """Initialize the instruction generator."""
        pass
    
    def _estimate_prep_time(self, ingredients: list[Ingredient]) -> int:
        """Estimate preparation time based on ingredients."""
        total_time = 5  # Base setup time
        
        for ing in ingredients:
            category = ing.category.lower() if ing.category else "other"
            base_time = self.INGREDIENT_PREP_TIME.get(category, 2)
            
            # Adjust for quantity
            qty_multiplier = min(ing.quantity / 2, 2) if ing.quantity > 1 else 1
            total_time += base_time * qty_multiplier
        
        return int(total_time)
    
    def _estimate_cook_time(self, methods: list[str]) -> int:
        """Estimate cooking time based on methods used."""
        if not methods:
            return 20  # Default
        
        total_time = 0
        for method in methods:
            method_lower = method.lower()
            time = self.METHOD_TIMES.get(method_lower, 10)
            total_time += time
        
        # Don't double count overlapping methods
        return int(total_time * 0.7)  # Some parallelization
    
    def estimate_total_time(self, recipe: Recipe) -> dict:
        """
        Estimate total cooking time.
        
        Returns:
            Dict with prep_time, cook_time, and total_time in minutes
        """
        prep_time = self._estimate_prep_time(recipe.ingredients)
        cook_time = self._estimate_cook_time(recipe.cooking_methods)
        
        return {
            "prep_time": prep_time,
            "cook_time": cook_time,
            "total_time": prep_time + cook_time
        }
    
    def _get_cuisine_technique(self, cuisine: str) -> str:
        """Get a relevant technique for a cuisine."""
        techniques = self.CUISINE_TECHNIQUES.get(cuisine, ["classic cooking"])
        return techniques[0] if techniques else "traditional technique"
    
    def _categorize_ingredients(self, ingredients: list[Ingredient]) -> dict:
        """Categorize ingredients by type."""
        categories = {
            "proteins": [],
            "vegetables": [],
            "aromatics": [],
            "grains": [],
            "dairy": [],
            "sauces": [],
            "herbs": [],
            "spices": [],
            "other": [],
        }
        
        aromatic_names = {"garlic", "onion", "shallot", "ginger", "scallion", "leek", "chili", "jalapeno"}
        
        for ing in ingredients:
            name_lower = ing.name.lower()
            category = ing.category.lower() if ing.category else "other"
            
            # Check for aromatics first
            if any(a in name_lower for a in aromatic_names):
                categories["aromatics"].append(ing)
            elif category == "protein":
                categories["proteins"].append(ing)
            elif category == "vegetable":
                categories["vegetables"].append(ing)
            elif category == "grain":
                categories["grains"].append(ing)
            elif category == "dairy":
                categories["dairy"].append(ing)
            elif category == "condiment":
                categories["sauces"].append(ing)
            elif category == "herb":
                categories["herbs"].append(ing)
            elif category == "spice":
                categories["spices"].append(ing)
            else:
                categories["other"].append(ing)
        
        return categories
    
    def _format_ingredient_list(self, ingredients: list[Ingredient], max_items: int = 3) -> str:
        """Format a list of ingredients for natural language."""
        if not ingredients:
            return ""
        
        names = [ing.name for ing in ingredients[:max_items]]
        
        if len(ingredients) > max_items:
            return f"{', '.join(names)}, and more"
        elif len(names) == 1:
            return names[0]
        elif len(names) == 2:
            return f"{names[0]} and {names[1]}"
        else:
            return f"{', '.join(names[:-1])}, and {names[-1]}"
    
    def _generate_prep_steps(self, categorized: dict, cuisine: str) -> list[str]:
        """Generate preparation steps."""
        steps = []
        
        # Intro
        steps.append(
            "📋 **PREP PHASE**: Gather all ingredients and equipment. "
            "Read through the recipe once before starting."
        )
        
        # Protein prep
        if categorized["proteins"]:
            protein_names = self._format_ingredient_list(categorized["proteins"])
            steps.append(
                f"Prepare the protein: Cut {protein_names} into bite-sized pieces. "
                "Pat dry with paper towels for better browning. Season with salt and pepper."
            )
        
        # Vegetable prep
        if categorized["vegetables"]:
            veg_names = self._format_ingredient_list(categorized["vegetables"])
            steps.append(
                f"Prep vegetables: Wash and cut {veg_names}. "
                "Keep similar sizes for even cooking. Set aside in separate bowls."
            )
        
        # Aromatics
        if categorized["aromatics"]:
            aromatic_names = self._format_ingredient_list(categorized["aromatics"])
            steps.append(
                f"Prepare aromatics: Mince or slice {aromatic_names}. "
                "These build the flavor foundation of the dish."
            )
        
        # Sauce prep
        if categorized["sauces"]:
            sauce_names = self._format_ingredient_list(categorized["sauces"])
            steps.append(
                f"Mix sauce components: Combine {sauce_names} in a small bowl. "
                "Whisk until smooth and set aside."
            )
        
        return steps
    
    def _generate_cooking_steps(
        self, 
        categorized: dict, 
        methods: list[str],
        cuisines: list[str]
    ) -> list[str]:
        """Generate main cooking steps."""
        steps = []
        
        # Determine primary cooking method
        primary_method = methods[0] if methods else "cook"
        
        # Heat step
        if any(m in methods for m in ["fry", "sauté", "stir-fry", "sear"]):
            steps.append(
                "🔥 **COOKING PHASE**: Heat a large pan or wok over high heat. "
                "Add oil and swirl to coat. Wait until the oil shimmers - this is crucial for good searing."
            )
        elif any(m in methods for m in ["bake", "roast"]):
            steps.append(
                "🔥 **COOKING PHASE**: Preheat your oven to 400°F (200°C). "
                "Position rack in the center for even heat distribution."
            )
        elif any(m in methods for m in ["boil", "simmer"]):
            steps.append(
                "🔥 **COOKING PHASE**: Bring a large pot of salted water to a rolling boil. "
                "The water should taste like the sea."
            )
        else:
            steps.append(
                "🔥 **COOKING PHASE**: Prepare your cooking station. "
                "Have all ingredients within reach."
            )
        
        # Aromatics first
        if categorized["aromatics"]:
            aromatic_names = self._format_ingredient_list(categorized["aromatics"])
            steps.append(
                f"Add {aromatic_names} to the hot pan. Cook until fragrant, about 30 seconds to 1 minute. "
                "Don't let them burn - reduce heat if needed."
            )
        
        # Protein cooking
        if categorized["proteins"]:
            protein_names = self._format_ingredient_list(categorized["proteins"])
            steps.append(
                f"Add {protein_names} in a single layer. Let it sear undisturbed for 2-3 minutes until golden. "
                "Flip and cook until done. Remove and set aside."
            )
        
        # Vegetable cooking
        if categorized["vegetables"]:
            veg_names = self._format_ingredient_list(categorized["vegetables"])
            steps.append(
                f"Add {veg_names} to the pan. Cook until tender-crisp, stirring occasionally. "
                "Add heartier vegetables first, delicate ones last."
            )
        
        # Grains
        if categorized["grains"]:
            grain_names = self._format_ingredient_list(categorized["grains"])
            steps.append(
                f"Cook {grain_names} according to package directions or until tender. "
                "Drain if needed, reserving some cooking liquid."
            )
        
        # Add sauce
        if categorized["sauces"]:
            steps.append(
                "Pour in the prepared sauce. Toss everything to coat evenly. "
                "Let it bubble and reduce slightly, about 1-2 minutes."
            )
        
        return steps
    
    def _generate_fusion_tips(self, cuisine1: str, cuisine2: str) -> list[str]:
        """Generate fusion-specific tips."""
        tips = []
        
        tech1 = self._get_cuisine_technique(cuisine1)
        tech2 = self._get_cuisine_technique(cuisine2)
        
        tips.append(
            f"💡 **FUSION INSIGHT**: This recipe marries {cuisine1} {tech1} with {cuisine2} {tech2}. "
            "The key is respecting both traditions while creating something new."
        )
        
        # Specific fusion advice
        if "Asian" in [cuisine1, cuisine2] or "Thai" in [cuisine1, cuisine2]:
            if "Italian" in [cuisine1, cuisine2] or "French" in [cuisine1, cuisine2]:
                tips.append(
                    "🌏 **EAST MEETS WEST**: Balance is everything. "
                    "The umami depth of Asian cooking pairs beautifully with European butter and cream. "
                    "Don't be afraid to let both shine."
                )
        
        if "Mexican" in [cuisine1, cuisine2]:
            if "Korean" in [cuisine1, cuisine2]:
                tips.append(
                    "🔥 **KOREAN-MEXICAN FUSION**: This is a proven winner! "
                    "The fermented flavors of gochujang complement Mexican spices perfectly. "
                    "Think kimchi tacos energy."
                )
        
        if "Indian" in [cuisine1, cuisine2]:
            tips.append(
                "✨ **SPICE TIP**: Toast your spices briefly in dry pan before adding oil. "
                "This blooms their essential oils and deepens the flavor significantly."
            )
        
        return tips
    
    def _generate_assembly_steps(self, categorized: dict) -> list[str]:
        """Generate assembly and finishing steps."""
        steps = []
        
        steps.append(
            "🍽️ **ASSEMBLY**: Return all cooked components to the pan. "
            "Toss gently to combine and let the flavors meld for 1-2 minutes."
        )
        
        # Dairy finishing
        if categorized["dairy"]:
            dairy_names = self._format_ingredient_list(categorized["dairy"])
            steps.append(
                f"Remove from heat and stir in {dairy_names}. "
                "Adding dairy off-heat prevents curdling and creates a silky finish."
            )
        
        # Herb finishing
        if categorized["herbs"]:
            herb_names = self._format_ingredient_list(categorized["herbs"])
            steps.append(
                f"Fold in fresh {herb_names} at the very end. "
                "Heat wilts delicate herbs quickly, so add them just before serving."
            )
        
        return steps
    
    def _generate_finishing_steps(self, recipe: Recipe) -> list[str]:
        """Generate final plating and serving steps."""
        steps = []
        
        steps.append(
            "✨ **FINISHING**: Taste and adjust seasoning. "
            "A squeeze of citrus or splash of acid can brighten everything."
        )
        
        steps.append(
            "🍽️ **SERVE**: Transfer to warmed plates or a serving dish. "
            f"This {recipe.cuisine} fusion is best enjoyed immediately while hot and fresh!"
        )
        
        return steps
    
    def generate(
        self, 
        fused_recipe: Recipe,
        source_cuisines: Optional[tuple[str, str]] = None
    ) -> dict:
        """
        Generate complete cooking instructions for a fused recipe.
        
        Args:
            fused_recipe: The fused Recipe object
            source_cuisines: Optional tuple of (cuisine1, cuisine2) for tips
            
        Returns:
            Dict containing:
                - instructions: list[str] of numbered steps
                - fusion_tips: list[str] of fusion-specific advice
                - time_estimate: dict with prep, cook, and total times
                - phase_breakdown: dict with steps per phase
        """
        # Extract cuisines from fusion cuisine string if not provided
        if source_cuisines is None:
            cuisine_str = fused_recipe.cuisine
            if "-" in cuisine_str and "Fusion" in cuisine_str:
                parts = cuisine_str.replace(" Fusion", "").split("-")
                source_cuisines = (parts[0].strip(), parts[1].strip()) if len(parts) >= 2 else (cuisine_str, cuisine_str)
            else:
                source_cuisines = (cuisine_str, cuisine_str)
        
        cuisine1, cuisine2 = source_cuisines
        
        # Categorize ingredients
        categorized = self._categorize_ingredients(fused_recipe.ingredients)
        
        # Generate steps for each phase
        prep_steps = self._generate_prep_steps(categorized, cuisine1)
        cooking_steps = self._generate_cooking_steps(
            categorized, 
            fused_recipe.cooking_methods,
            [cuisine1, cuisine2]
        )
        assembly_steps = self._generate_assembly_steps(categorized)
        finishing_steps = self._generate_finishing_steps(fused_recipe)
        
        # Generate fusion tips
        fusion_tips = self._generate_fusion_tips(cuisine1, cuisine2)
        
        # Combine all steps
        all_steps = []
        all_steps.extend(prep_steps)
        
        # Insert a fusion tip after prep
        if fusion_tips:
            all_steps.append(fusion_tips[0])
        
        all_steps.extend(cooking_steps)
        
        # Insert remaining fusion tips during cooking
        for tip in fusion_tips[1:]:
            insert_pos = len(all_steps) - 2
            if insert_pos > 0:
                all_steps.insert(insert_pos, tip)
        
        all_steps.extend(assembly_steps)
        all_steps.extend(finishing_steps)
        
        # Estimate time
        time_estimate = self.estimate_total_time(fused_recipe)
        
        return {
            "instructions": all_steps,
            "fusion_tips": fusion_tips,
            "time_estimate": time_estimate,
            "phase_breakdown": {
                "prep": len(prep_steps),
                "cooking": len(cooking_steps),
                "assembly": len(assembly_steps),
                "finishing": len(finishing_steps),
            }
        }
    
    def format_instructions_markdown(self, generated: dict) -> str:
        """Format generated instructions as markdown."""
        lines = []
        
        # Time header
        time_est = generated["time_estimate"]
        lines.append(f"⏱️ **Total Time**: {time_est['total_time']} minutes ")
        lines.append(f"(Prep: {time_est['prep_time']}min | Cook: {time_est['cook_time']}min)")
        lines.append("")
        lines.append("---")
        lines.append("")
        
        # Instructions
        for i, step in enumerate(generated["instructions"], 1):
            # Check if it's a phase header or tip
            if step.startswith("📋") or step.startswith("🔥") or step.startswith("🍽️") or step.startswith("✨"):
                lines.append(f"\n{step}\n")
            elif step.startswith("💡") or step.startswith("🌏"):
                lines.append(f"\n> {step}\n")
            else:
                lines.append(f"**{i}.** {step}")
                lines.append("")
        
        return "\n".join(lines)


# Test
if __name__ == "__main__":
    from services.parser import RecipeParser
    from services.fusion import RecipeFusion
    
    parser = RecipeParser()
    fusion_engine = RecipeFusion()
    generator = InstructionGenerator()
    
    # Test recipes
    italian = """
    Creamy Garlic Pasta
    
    Ingredients:
    8 oz fettuccine
    4 cloves garlic, minced
    1 cup heavy cream
    1/2 cup parmesan cheese
    2 tbsp butter
    Fresh parsley
    
    Instructions:
    1. Boil pasta.
    2. Sauté garlic in butter.
    3. Add cream and cheese.
    4. Toss with pasta.
    """
    
    asian = """
    Spicy Szechuan Noodles
    
    Ingredients:
    8 oz noodles
    1 lb ground pork
    3 cloves garlic
    2 tbsp chili oil
    2 tbsp soy sauce
    1 tsp Sichuan peppercorns
    Green onions
    
    Instructions:
    1. Cook noodles.
    2. Brown pork.
    3. Add aromatics and sauce.
    4. Toss together.
    """
    
    recipe1 = parser.parse_recipe(italian)
    recipe2 = parser.parse_recipe(asian)
    
    fused = fusion_engine.fuse(recipe1, recipe2)
    
    result = generator.generate(fused, (recipe1.cuisine, recipe2.cuisine))
    
    print("=" * 60)
    print(f"GENERATED INSTRUCTIONS FOR: {fused.name}")
    print("=" * 60)
    print(generator.format_instructions_markdown(result))

