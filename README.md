# Recipe Remixer

A web app that mashes up two recipes into one fusion dish. Paste in a chocolate cake recipe and a chili recipe, and it'll figure out how to combine them into something like "Chocolate Chili Cake with Spiced Ganache."

## What it does

- **Parses recipes** from plain text or URLs (works with AllRecipes, Epicurious, etc.)
- **Analyzes compatibility** using flavor science - checks if sweet+spicy works, warns if bitter+bitter might clash
- **Generates fusions** with combined ingredients, blended cooking methods, and new instructions
- **Suggests bridges** - ingredients that help tie two different cuisines together (like adding lime to connect Mexican and Thai)

## Quick start

```bash
# Make a virtual env (recommended)
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Optional: get smarter parsing with spaCy
python -m spacy download en_core_web_sm

# Run it
streamlit run app.py
```

Then open http://localhost:8501

## How to use

1. Paste two recipes in the text boxes (or click "Load examples" to try it out)
2. Hit "Remix"
3. See the compatibility score and what works/what might clash
4. If score is decent (40+), you get a fused recipe with ingredients and instructions

You can also:
- Paste a URL and click "Fetch" to scrape a recipe from the web
- Click "Random pair" to get two recipes from the built-in database
- Download your fusion as TXT or PDF

## Project structure

```
RecipeRemixer/
├── app.py                    # Main Streamlit app
├── models/
│   └── recipe.py             # Recipe and Ingredient data classes
├── services/
│   ├── parser.py             # Turns recipe text into structured data
│   ├── compatibility.py      # Scores how well two recipes go together
│   ├── fusion.py             # Combines two recipes into one
│   ├── instruction_generator.py  # Writes the fusion instructions
│   └── scraper.py            # Grabs recipes from URLs
├── utils/
│   ├── flavor_db.py          # Looks up flavor profiles for ingredients
│   └── flavor_chemistry.py   # Advanced stuff - conflict detection, bridge suggestions
├── data/
│   ├── flavor_profiles.json  # Flavor data for 90+ ingredients
│   └── history.json          # Your past remixes (auto-generated)
└── test_recipe_remixer.py    # Tests to make sure everything works
```

## The flavor system

Each ingredient has scores from 0-10 for:
- **Sweet** - sugar, honey, chocolate
- **Salty** - soy sauce, cheese, bacon
- **Sour** - lemon, vinegar, tomato
- **Bitter** - coffee, dark greens, cocoa
- **Umami** - parmesan, mushrooms, fish sauce
- **Spicy** - chili, pepper, ginger

The analyzer uses these to find synergies (sweet+salty = good) and conflicts (bitter+bitter = maybe too much).

## Compatibility scoring

Starts at 50, then adds/subtracts based on:
- Flavor matches (+15 for sweet+salty, +12 for sweet+spicy, etc.)
- Shared cooking methods (+5 each)
- Cuisine compatibility (Italian+French = +9, Korean+Mexican = +8)
- Shared ingredients (+3 each)

Score 70+ = great fusion, 40-70 = worth trying, under 40 = might be weird but go for it

## Running tests

```bash
python test_recipe_remixer.py
```

## Tech

- **Streamlit** for the web UI
- **spaCy** for smarter text parsing (optional but recommended)
- **BeautifulSoup** for web scraping
- **ReportLab** for PDF export

## Notes

- The scraper works best with sites that use standard recipe markup (schema.org). Some sites block scrapers.
- spaCy makes parsing way better but adds ~100MB to install. The regex fallback works fine for most recipes.
- Fusion results are algorithmic - they're a starting point, not a finished recipe. Use your judgment!
