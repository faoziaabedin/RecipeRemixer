"""
Recipe Scraper

Grabs recipes from URLs so you don't have to copy-paste.

Works best with sites that use schema.org markup (most big recipe sites do).
Falls back to HTML scraping for others, but that's more hit-or-miss since
every site structures their HTML differently.

Tested with: AllRecipes, Epicurious, Food.com, SimplyRecipes
Might work with: most other recipe sites
Won't work with: sites that block scrapers, paywalled content
"""

import re
import requests
from bs4 import BeautifulSoup
from typing import Optional
from urllib.parse import urlparse


class RecipeScraper:
    """
    Fetches recipes from URLs.
    
    Tries JSON-LD first (structured data embedded in the page - super reliable),
    then falls back to site-specific CSS selectors, then generic HTML patterns.
    """
    
    # User agent to avoid being blocked
    HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
    }
    
    # Site-specific selectors
    SITE_SELECTORS = {
        "allrecipes.com": {
            "title": ["h1.article-heading", "h1.headline", ".recipe-title"],
            "ingredients": [
                ".mm-recipes-structured-ingredients__list-item",
                ".ingredients-item-name",
                ".recipe-ingred_txt",
            ],
            "instructions": [
                ".mm-recipes-steps__content p",
                ".instructions-section-item .section-body",
                ".recipe-directions__list--item",
            ],
        },
        "food.com": {
            "title": ["h1.recipe-title", ".recipe-title"],
            "ingredients": [".recipe-ingredients__item", ".ingredient"],
            "instructions": [".recipe-directions__step", ".direction"],
        },
        "epicurious.com": {
            "title": ["h1[data-testid='ContentHeaderHed']", "h1"],
            "ingredients": ["[data-testid='IngredientList'] div", ".ingredient"],
            "instructions": ["[data-testid='InstructionsWrapper'] p", ".preparation-step"],
        },
        "simplyrecipes.com": {
            "title": ["h2.recipe-block__header", "h1.entry-title"],
            "ingredients": [".structured-ingredients__list-item", ".ingredient"],
            "instructions": [".structured-project__steps p", ".recipe-instructions p"],
        },
        "foodnetwork.com": {
            "title": [".o-AssetTitle__a-HeadlineText", "h1"],
            "ingredients": [".o-Ingredients__a-Ingredient", ".ingredient"],
            "instructions": [".o-Method__m-Body p", ".recipe-procedure"],
        },
        "bonappetit.com": {
            "title": ["h1[data-testid='ContentHeaderHed']", "h1"],
            "ingredients": ["[data-testid='IngredientList'] p", ".ingredients li"],
            "instructions": ["[data-testid='InstructionsWrapper'] p", ".instructions p"],
        },
        "seriouseats.com": {
            "title": ["h1.recipe-title", "h1.heading__title"],
            "ingredients": [".structured-ingredients__list-item", ".ingredient"],
            "instructions": [".structured-project__steps li", ".recipe-procedure-text"],
        },
    }
    
    def __init__(self, timeout: int = 15):
        """
        Initialize the scraper.
        
        Args:
            timeout: Request timeout in seconds
        """
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(self.HEADERS)
    
    def _get_domain(self, url: str) -> str:
        """Extract domain from URL."""
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        # Remove www. prefix
        if domain.startswith("www."):
            domain = domain[4:]
        return domain
    
    def _fetch_page(self, url: str) -> Optional[BeautifulSoup]:
        """
        Fetch and parse a webpage.
        
        Args:
            url: URL to fetch
            
        Returns:
            BeautifulSoup object or None if failed
        """
        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            return BeautifulSoup(response.text, "html.parser")
        except requests.exceptions.Timeout:
            raise ScraperError(f"Request timed out after {self.timeout} seconds")
        except requests.exceptions.ConnectionError:
            raise ScraperError("Could not connect to the website. Check your internet connection.")
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                raise ScraperError("Recipe not found (404). Check the URL.")
            elif e.response.status_code == 403:
                raise ScraperError("Access denied (403). This site may block scrapers.")
            else:
                raise ScraperError(f"HTTP error: {e.response.status_code}")
        except Exception as e:
            raise ScraperError(f"Failed to fetch page: {str(e)}")
    
    def _extract_json_ld(self, soup: BeautifulSoup) -> Optional[dict]:
        """
        Extract recipe data from JSON-LD structured data.
        
        Many recipe sites use schema.org Recipe markup.
        """
        import json
        
        scripts = soup.find_all("script", type="application/ld+json")
        
        for script in scripts:
            try:
                data = json.loads(script.string)
                
                # Handle array of items
                if isinstance(data, list):
                    for item in data:
                        if isinstance(item, dict) and item.get("@type") == "Recipe":
                            return item
                
                # Handle single item
                if isinstance(data, dict):
                    if data.get("@type") == "Recipe":
                        return data
                    # Check @graph for recipes
                    if "@graph" in data:
                        for item in data["@graph"]:
                            if isinstance(item, dict) and item.get("@type") == "Recipe":
                                return item
            except (json.JSONDecodeError, TypeError):
                continue
        
        return None
    
    def _parse_json_ld_recipe(self, data: dict) -> dict:
        """Parse recipe from JSON-LD data."""
        result = {
            "title": "",
            "ingredients": [],
            "instructions": [],
        }
        
        # Title
        result["title"] = data.get("name", "Untitled Recipe")
        
        # Ingredients
        ingredients = data.get("recipeIngredient", [])
        if isinstance(ingredients, list):
            result["ingredients"] = [
                self._clean_text(ing) for ing in ingredients if ing
            ]
        
        # Instructions
        instructions = data.get("recipeInstructions", [])
        if isinstance(instructions, list):
            for inst in instructions:
                if isinstance(inst, str):
                    result["instructions"].append(self._clean_text(inst))
                elif isinstance(inst, dict):
                    text = inst.get("text", "") or inst.get("name", "")
                    if text:
                        result["instructions"].append(self._clean_text(text))
        elif isinstance(instructions, str):
            # Split by common delimiters
            steps = re.split(r'\d+\.\s*|\n+', instructions)
            result["instructions"] = [
                self._clean_text(s) for s in steps if s.strip()
            ]
        
        return result
    
    def _extract_with_selectors(
        self, 
        soup: BeautifulSoup, 
        selectors: list[str]
    ) -> list[str]:
        """Try multiple CSS selectors until one works."""
        for selector in selectors:
            try:
                elements = soup.select(selector)
                if elements:
                    return [self._clean_text(el.get_text()) for el in elements if el.get_text().strip()]
            except Exception:
                continue
        return []
    
    def _extract_title(self, soup: BeautifulSoup, selectors: list[str]) -> str:
        """Extract recipe title."""
        for selector in selectors:
            try:
                element = soup.select_one(selector)
                if element:
                    return self._clean_text(element.get_text())
            except Exception:
                continue
        
        # Fallback to page title
        title_tag = soup.find("title")
        if title_tag:
            title = title_tag.get_text()
            # Clean up common suffixes
            for suffix in [" - Allrecipes", " | Food.com", " Recipe", " | Epicurious"]:
                title = title.replace(suffix, "")
            return self._clean_text(title)
        
        return "Untitled Recipe"
    
    def _clean_text(self, text: str) -> str:
        """Clean extracted text."""
        if not text:
            return ""
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove leading/trailing whitespace
        text = text.strip()
        # Remove leading numbers/bullets
        text = re.sub(r'^[\d\.\)\-\•\*]+\s*', '', text)
        
        return text
    
    def _fallback_extraction(self, soup: BeautifulSoup) -> dict:
        """
        Fallback extraction using common patterns.
        
        Used when site-specific selectors and JSON-LD fail.
        """
        result = {
            "title": "",
            "ingredients": [],
            "instructions": [],
        }
        
        # Title - try h1
        h1 = soup.find("h1")
        if h1:
            result["title"] = self._clean_text(h1.get_text())
        
        # Look for ingredient lists
        ingredient_patterns = [
            soup.find_all("li", class_=re.compile(r"ingredient", re.I)),
            soup.find_all(class_=re.compile(r"ingredient", re.I)),
            soup.select("ul.ingredients li"),
            soup.select("[itemprop='recipeIngredient']"),
        ]
        
        for pattern in ingredient_patterns:
            if pattern:
                result["ingredients"] = [
                    self._clean_text(el.get_text()) 
                    for el in pattern 
                    if el.get_text().strip()
                ][:30]  # Limit to 30 ingredients
                break
        
        # Look for instructions
        instruction_patterns = [
            soup.find_all("li", class_=re.compile(r"instruction|direction|step", re.I)),
            soup.find_all(class_=re.compile(r"instruction|direction|step", re.I)),
            soup.select("ol.instructions li"),
            soup.select("[itemprop='recipeInstructions'] li"),
            soup.select("[itemprop='recipeInstructions'] p"),
        ]
        
        for pattern in instruction_patterns:
            if pattern:
                result["instructions"] = [
                    self._clean_text(el.get_text()) 
                    for el in pattern 
                    if el.get_text().strip() and len(el.get_text().strip()) > 10
                ][:20]  # Limit to 20 steps
                break
        
        return result
    
    def scrape(self, url: str) -> dict:
        """
        Scrape a recipe from a URL.
        
        Args:
            url: Recipe URL
            
        Returns:
            Dict with title, ingredients, and instructions
            
        Raises:
            ScraperError: If scraping fails
        """
        # Validate URL
        if not url or not url.startswith(("http://", "https://")):
            raise ScraperError("Invalid URL. Must start with http:// or https://")
        
        # Fetch page
        soup = self._fetch_page(url)
        
        # Try JSON-LD first (most reliable)
        json_ld = self._extract_json_ld(soup)
        if json_ld:
            result = self._parse_json_ld_recipe(json_ld)
            if result["ingredients"] and result["instructions"]:
                return result
        
        # Try site-specific selectors
        domain = self._get_domain(url)
        
        if domain in self.SITE_SELECTORS:
            selectors = self.SITE_SELECTORS[domain]
            
            title = self._extract_title(soup, selectors["title"])
            ingredients = self._extract_with_selectors(soup, selectors["ingredients"])
            instructions = self._extract_with_selectors(soup, selectors["instructions"])
            
            if ingredients or instructions:
                return {
                    "title": title,
                    "ingredients": ingredients,
                    "instructions": instructions,
                }
        
        # Fallback to generic extraction
        result = self._fallback_extraction(soup)
        
        if not result["ingredients"] and not result["instructions"]:
            raise ScraperError(
                "Could not extract recipe data. This site may not be supported or "
                "the page structure may have changed."
            )
        
        return result
    
    def to_recipe_text(self, scraped: dict) -> str:
        """
        Convert scraped data to recipe text format.
        
        Args:
            scraped: Dict with title, ingredients, instructions
            
        Returns:
            Formatted recipe text suitable for the parser
        """
        lines = []
        
        # Title
        lines.append(scraped.get("title", "Untitled Recipe"))
        lines.append("")
        
        # Ingredients
        lines.append("Ingredients:")
        for ing in scraped.get("ingredients", []):
            lines.append(f"- {ing}")
        lines.append("")
        
        # Instructions
        lines.append("Instructions:")
        for i, inst in enumerate(scraped.get("instructions", []), 1):
            lines.append(f"{i}. {inst}")
        
        return "\n".join(lines)


class ScraperError(Exception):
    """Custom exception for scraper errors."""
    pass


# Test
if __name__ == "__main__":
    scraper = RecipeScraper()
    
    # Test with a sample URL (update with actual URL for testing)
    test_url = "https://www.allrecipes.com/recipe/23891/grilled-cheese-sandwich/"
    
    try:
        print(f"Scraping: {test_url}")
        print("=" * 60)
        
        result = scraper.scrape(test_url)
        
        print(f"Title: {result['title']}")
        print(f"\nIngredients ({len(result['ingredients'])}):")
        for ing in result['ingredients']:
            print(f"  • {ing}")
        
        print(f"\nInstructions ({len(result['instructions'])}):")
        for i, inst in enumerate(result['instructions'], 1):
            print(f"  {i}. {inst}")
        
        print("\n" + "=" * 60)
        print("FORMATTED TEXT:")
        print("=" * 60)
        print(scraper.to_recipe_text(result))
        
    except ScraperError as e:
        print(f"Scraper Error: {e}")
    except Exception as e:
        print(f"Unexpected Error: {e}")

