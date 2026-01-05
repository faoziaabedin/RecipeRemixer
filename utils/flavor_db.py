"""
Flavor database utilities.

This is where we look up what an ingredient tastes like.
The actual data lives in data/flavor_profiles.json - about 90 ingredients
with scores for sweet, salty, sour, bitter, umami, and spicy.
"""

import json
import math
from pathlib import Path
from typing import Optional


# Find the JSON file relative to this script
FLAVOR_PROFILES_PATH = Path(__file__).parent.parent / "data" / "flavor_profiles.json"

# We cache the loaded data so we don't read the file every time
_flavor_data: Optional[dict] = None


def _load_flavor_data() -> dict:
    """Load the flavor data once and cache it."""
    global _flavor_data
    
    if _flavor_data is None:
        with open(FLAVOR_PROFILES_PATH, "r") as f:
            _flavor_data = json.load(f)
    
    return _flavor_data


def get_all_ingredients() -> list[str]:
    """Get every ingredient name we have data for."""
    data = _load_flavor_data()
    return list(data["ingredients"].keys())


def get_flavor_profile(ingredient_name: str) -> dict:
    """
    Look up flavor scores for an ingredient.
    
    Pass in something like "chocolate" or "soy_sauce" (underscores for spaces).
    Returns dict with sweet/salty/sour/bitter/umami/spicy scores (0-10 each),
    plus a category. Empty dict if we don't have that ingredient.
    
    Example:
        get_flavor_profile("chocolate")
        # -> {'sweet': 8, 'salty': 1, 'sour': 0, 'bitter': 6, 'umami': 2, 'spicy': 0, 'category': 'sweet'}
    """
    data = _load_flavor_data()
    
    # Normalize: lowercase, replace spaces with underscores
    normalized_name = ingredient_name.lower().strip().replace(" ", "_")
    
    return data["ingredients"].get(normalized_name, {})


def _calculate_similarity(profile1: dict, profile2: dict) -> float:
    """
    How similar are two flavor profiles?
    
    Uses Euclidean distance across all 6 flavor dimensions.
    Returns 0-1 where 1 means identical and 0 means total opposites.
    """
    flavor_keys = ["sweet", "salty", "sour", "bitter", "umami", "spicy"]
    
    # Sum up squared differences
    squared_diff_sum = 0
    for key in flavor_keys:
        val1 = profile1.get(key, 0)
        val2 = profile2.get(key, 0)
        squared_diff_sum += (val1 - val2) ** 2
    
    distance = math.sqrt(squared_diff_sum)
    
    # Max possible distance is if one is all 10s and other is all 0s
    # sqrt(6 * 100) ≈ 24.5
    max_distance = math.sqrt(6 * 100)
    
    # Flip it so higher = more similar
    similarity = 1 - (distance / max_distance)
    
    return similarity


def find_similar_ingredients(
    ingredient_name: str,
    top_n: int = 5,
    same_category_only: bool = False
) -> list[dict]:
    """
    Find ingredients with similar taste profiles.
    
    Good for suggesting substitutions or finding complementary ingredients.
    
    Args:
        ingredient_name: What to find similar things to
        top_n: How many results (default 5)
        same_category_only: If True, only return same type (all proteins, all spices, etc.)
    
    Returns:
        List of {name, similarity, profile} dicts, best matches first
    
    Example:
        find_similar_ingredients("parmesan", top_n=3)
        # -> [{'name': 'pecorino', 'similarity': 0.95, ...}, ...]
    """
    data = _load_flavor_data()
    target_profile = get_flavor_profile(ingredient_name)
    
    if not target_profile:
        return []  # Don't know this ingredient
    
    target_category = target_profile.get("category")
    similarities = []
    
    normalized_name = ingredient_name.lower().strip().replace(" ", "_")
    
    for name, profile in data["ingredients"].items():
        # Skip the ingredient we're searching for
        if name == normalized_name:
            continue
            
        # Category filter if requested
        if same_category_only and profile.get("category") != target_category:
            continue
        
        similarity = _calculate_similarity(target_profile, profile)
        similarities.append({
            "name": name,
            "similarity": round(similarity, 3),
            "profile": profile
        })
    
    # Best matches first
    similarities.sort(key=lambda x: x["similarity"], reverse=True)
    
    return similarities[:top_n]


def get_ingredients_by_category(category: str) -> list[str]:
    """
    Get all ingredients in a category.
    
    Categories are things like: vegetable, protein, spice, dairy, grain, herb, etc.
    """
    data = _load_flavor_data()
    
    return [
        name for name, profile in data["ingredients"].items()
        if profile.get("category") == category.lower()
    ]


def get_all_categories() -> list[str]:
    """List all the categories we have."""
    data = _load_flavor_data()
    
    categories = set()
    for profile in data["ingredients"].values():
        if "category" in profile:
            categories.add(profile["category"])
    
    return sorted(list(categories))
