"""
Flavor Database Utility
Provides functions to load and query ingredient flavor profiles.
"""

import json
import math
from pathlib import Path
from typing import Optional


# Path to the flavor profiles JSON file
FLAVOR_PROFILES_PATH = Path(__file__).parent.parent / "data" / "flavor_profiles.json"

# Cache for loaded flavor data
_flavor_data: Optional[dict] = None


def _load_flavor_data() -> dict:
    """Load flavor data from JSON file, with caching."""
    global _flavor_data
    
    if _flavor_data is None:
        with open(FLAVOR_PROFILES_PATH, "r") as f:
            _flavor_data = json.load(f)
    
    return _flavor_data


def get_all_ingredients() -> list[str]:
    """Get a list of all available ingredient names."""
    data = _load_flavor_data()
    return list(data["ingredients"].keys())


def get_flavor_profile(ingredient_name: str) -> dict:
    """
    Get the flavor profile for a specific ingredient.
    
    Args:
        ingredient_name: Name of the ingredient (use underscores for spaces)
        
    Returns:
        Dictionary with flavor scores (sweet, salty, sour, bitter, umami, spicy)
        and category. Returns empty dict if ingredient not found.
        
    Example:
        >>> get_flavor_profile("chocolate")
        {'sweet': 8, 'salty': 1, 'sour': 0, 'bitter': 6, 'umami': 2, 'spicy': 0, 'category': 'sweet'}
    """
    data = _load_flavor_data()
    
    # Normalize the ingredient name
    normalized_name = ingredient_name.lower().strip().replace(" ", "_")
    
    return data["ingredients"].get(normalized_name, {})


def _calculate_similarity(profile1: dict, profile2: dict) -> float:
    """
    Calculate similarity between two flavor profiles using Euclidean distance.
    Lower distance = more similar. Returns similarity score (0-1, where 1 is identical).
    """
    flavor_keys = ["sweet", "salty", "sour", "bitter", "umami", "spicy"]
    
    # Calculate Euclidean distance
    squared_diff_sum = 0
    for key in flavor_keys:
        val1 = profile1.get(key, 0)
        val2 = profile2.get(key, 0)
        squared_diff_sum += (val1 - val2) ** 2
    
    distance = math.sqrt(squared_diff_sum)
    
    # Max possible distance is sqrt(6 * 10^2) ≈ 24.49
    max_distance = math.sqrt(6 * 100)
    
    # Convert to similarity (1 = identical, 0 = completely different)
    similarity = 1 - (distance / max_distance)
    
    return similarity


def find_similar_ingredients(
    ingredient_name: str,
    top_n: int = 5,
    same_category_only: bool = False
) -> list[dict]:
    """
    Find ingredients with similar flavor profiles.
    
    Args:
        ingredient_name: Name of the ingredient to find similar ones for
        top_n: Number of similar ingredients to return (default: 5)
        same_category_only: If True, only return ingredients from the same category
        
    Returns:
        List of dicts with 'name', 'similarity' (0-1), and 'profile' for each similar ingredient.
        Sorted by similarity (most similar first).
        
    Example:
        >>> find_similar_ingredients("chocolate", top_n=3)
        [
            {'name': 'dark_chocolate', 'similarity': 0.92, 'profile': {...}},
            {'name': 'cocoa_powder', 'similarity': 0.85, 'profile': {...}},
            ...
        ]
    """
    data = _load_flavor_data()
    target_profile = get_flavor_profile(ingredient_name)
    
    if not target_profile:
        return []
    
    target_category = target_profile.get("category")
    similarities = []
    
    # Normalize the ingredient name for comparison
    normalized_name = ingredient_name.lower().strip().replace(" ", "_")
    
    for name, profile in data["ingredients"].items():
        # Skip the ingredient itself
        if name == normalized_name:
            continue
            
        # Filter by category if requested
        if same_category_only and profile.get("category") != target_category:
            continue
        
        similarity = _calculate_similarity(target_profile, profile)
        similarities.append({
            "name": name,
            "similarity": round(similarity, 3),
            "profile": profile
        })
    
    # Sort by similarity (highest first) and return top N
    similarities.sort(key=lambda x: x["similarity"], reverse=True)
    
    return similarities[:top_n]


def get_ingredients_by_category(category: str) -> list[str]:
    """
    Get all ingredients in a specific category.
    
    Args:
        category: Category name (e.g., 'vegetable', 'protein', 'spice', 'dairy', etc.)
        
    Returns:
        List of ingredient names in that category.
    """
    data = _load_flavor_data()
    
    return [
        name for name, profile in data["ingredients"].items()
        if profile.get("category") == category.lower()
    ]


def get_all_categories() -> list[str]:
    """Get a list of all available ingredient categories."""
    data = _load_flavor_data()
    
    categories = set()
    for profile in data["ingredients"].values():
        if "category" in profile:
            categories.add(profile["category"])
    
    return sorted(list(categories))

