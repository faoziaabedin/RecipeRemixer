from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class Ingredient:
    """Represents an ingredient with its properties and flavor profile."""
    
    name: str
    quantity: float
    unit: str
    category: str
    flavor_profile: dict[str, int] = field(default_factory=dict)
    
    def to_dict(self) -> dict:
        """Convert the Ingredient to a dictionary."""
        return asdict(self)


@dataclass
class Recipe:
    """Represents a recipe with ingredients, instructions, and flavor characteristics."""
    
    name: str
    ingredients: list[Ingredient]
    instructions: list[str]
    cuisine: str
    cooking_methods: list[str] = field(default_factory=list)
    flavor_profile: dict[str, int] = field(default_factory=dict)
    
    def to_dict(self) -> dict:
        """Convert the Recipe to a dictionary, including nested Ingredients."""
        return {
            "name": self.name,
            "ingredients": [ing.to_dict() for ing in self.ingredients],
            "instructions": self.instructions,
            "cuisine": self.cuisine,
            "cooking_methods": self.cooking_methods,
            "flavor_profile": self.flavor_profile
        }

