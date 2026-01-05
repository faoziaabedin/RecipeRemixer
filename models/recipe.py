"""
Data models for recipes and ingredients.

Nothing fancy here - just dataclasses to keep things organized.
"""

from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class Ingredient:
    """
    One ingredient from a recipe.
    
    Stores the parsed info like "2 cups flour" broken into:
    - quantity: 2
    - unit: cups
    - name: flour
    - category: grain (guessed from the name)
    - flavor_profile: {sweet: 1, salty: 0, ...} (from our flavor database)
    """
    
    name: str
    quantity: float
    unit: str
    category: str
    flavor_profile: dict[str, int] = field(default_factory=dict)
    
    def to_dict(self) -> dict:
        """Convert to plain dict - useful for JSON serialization."""
        return asdict(self)


@dataclass
class Recipe:
    """
    A complete recipe with all its parts.
    
    The parser fills this in from raw recipe text. The fusion service
    creates new ones by combining two existing recipes.
    """
    
    name: str
    ingredients: list[Ingredient]
    instructions: list[str]
    cuisine: str  # "Italian", "Thai", etc. - guessed from ingredients
    cooking_methods: list[str] = field(default_factory=list)  # ["bake", "fry", ...]
    flavor_profile: dict[str, int] = field(default_factory=dict)  # overall recipe flavor
    
    def to_dict(self) -> dict:
        """Convert everything to dicts, including the nested ingredients."""
        return {
            "name": self.name,
            "ingredients": [ing.to_dict() for ing in self.ingredients],
            "instructions": self.instructions,
            "cuisine": self.cuisine,
            "cooking_methods": self.cooking_methods,
            "flavor_profile": self.flavor_profile
        }
