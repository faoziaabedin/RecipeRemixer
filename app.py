"""
Recipe Remixer - Main Streamlit app

This is the entry point. Paste two recipes, hit remix, get a fusion.
The heavy lifting happens in services/ - this file mostly handles UI.
"""

import streamlit as st
import json
import os
from datetime import datetime
from pathlib import Path
import io

# PDF export is optional - works fine without it
try:
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib.colors import HexColor
    from reportlab.lib.units import inch
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False

# Our backend services
from services.parser import RecipeParser
from services.compatibility import CompatibilityAnalyzer
from services.fusion import RecipeFusion
from services.instruction_generator import InstructionGenerator
from services.scraper import RecipeScraper, ScraperError
from utils.flavor_chemistry import FlavorChemistry

st.set_page_config(
    page_title="Recipe Remixer",
    page_icon="🍳",
    layout="wide",
    initial_sidebar_state="collapsed"
)

HISTORY_PATH = Path(__file__).parent / "data" / "history.json"

# Clean, editorial CSS - warm cream + forest green
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Instrument+Serif&family=DM+Sans:wght@400;500;600&family=DM+Mono:wght@400&display=swap');

:root {
    --bg: #f9f7f4;
    --surface: #ffffff;
    --surface-2: #f3f0eb;
    --border: #e5e0d8;
    --text: #1a1815;
    --text-dim: #7a756d;
    --accent: #1b5e4a;
    --accent-light: #e8f0ed;
    --green: #1b5e4a;
    --yellow: #b5890a;
    --red: #b94a3d;
}

.stApp {
    background: var(--bg);
    font-family: 'DM Sans', -apple-system, sans-serif;
    color: var(--text);
}

#MainMenu, footer, header { visibility: hidden; }

/* Typography */
h1, h2, h3 { 
    font-family: 'DM Sans', sans-serif !important;
    font-weight: 600 !important;
    letter-spacing: -0.01em;
    color: var(--text);
}

.hero-title {
    font-family: 'Instrument Serif', Georgia, serif !important;
    font-size: 3.2rem;
    font-weight: 400;
    color: var(--text);
    margin: 0;
    letter-spacing: -0.02em;
}

.hero-title span {
    color: var(--accent);
}

.hero-sub {
    color: var(--text-dim);
    font-size: 1rem;
    margin-top: 0.25rem;
}

/* Remove excessive padding */
.block-container {
    padding: 2rem 3rem !important;
    max-width: 1200px;
}

/* Clean inputs */
.stTextArea textarea {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 6px !important;
    color: var(--text) !important;
    font-family: 'DM Mono', monospace !important;
    font-size: 0.85rem !important;
    padding: 0.75rem !important;
    resize: none !important;
}

.stTextArea textarea:focus {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 2px var(--accent-light) !important;
}

.stTextArea textarea::placeholder {
    color: #b5b0a8 !important;
}

.stTextInput input {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 4px !important;
    color: var(--text) !important;
    font-size: 0.85rem !important;
    padding: 0.5rem 0.75rem !important;
}

.stTextInput input:focus {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 2px var(--accent-light) !important;
}

/* Buttons */
.stButton > button {
    background: var(--accent) !important;
    color: white !important;
    border: none !important;
    border-radius: 4px !important;
    padding: 0.6rem 1.2rem !important;
    font-size: 0.85rem !important;
    font-weight: 500 !important;
    font-family: 'DM Sans', sans-serif !important;
    transition: all 0.15s ease !important;
    box-shadow: none !important;
}

.stButton > button:hover {
    background: #164a3b !important;
    transform: none !important;
    box-shadow: none !important;
}

/* Secondary buttons */
.fetch-btn button {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    color: var(--text-dim) !important;
}

.fetch-btn button:hover {
    border-color: var(--accent) !important;
    color: var(--accent) !important;
    background: var(--accent-light) !important;
}

/* Labels */
.input-label {
    font-size: 0.7rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--text-dim);
    margin-bottom: 0.5rem;
    font-weight: 500;
}

/* Score display */
.score-box {
    text-align: center;
    padding: 1.5rem;
}

.score-num {
    font-family: 'Instrument Serif', Georgia, serif;
    font-size: 5rem;
    font-weight: 400;
    line-height: 1;
    letter-spacing: -0.03em;
}

.score-num.high { color: var(--green); }
.score-num.mid { color: var(--yellow); }
.score-num.low { color: var(--red); }

.score-label {
    color: var(--text-dim);
    font-size: 0.75rem;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    margin-top: 0.5rem;
}

/* Results */
.result-section {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 1.25rem;
    margin: 0.5rem 0;
}

.result-title {
    font-family: 'Instrument Serif', Georgia, serif;
    font-size: 1.75rem;
    font-weight: 400;
    color: var(--text);
    margin-bottom: 0.25rem;
}

.result-meta {
    color: var(--text-dim);
    font-size: 0.85rem;
}

/* Tags */
.tag {
    display: inline-block;
    padding: 0.3rem 0.65rem;
    border-radius: 3px;
    font-size: 0.72rem;
    margin: 0.15rem;
    font-weight: 500;
}

.tag-green {
    background: var(--accent-light);
    color: var(--green);
}

.tag-red {
    background: #fae8e6;
    color: var(--red);
}

.tag-blue {
    background: #e8f4f8;
    color: #2563a8;
}

/* Ingredient list */
.ing-item {
    padding: 0.4rem 0;
    border-bottom: 1px solid var(--border);
    font-size: 0.9rem;
    color: var(--text);
}

.ing-item:last-child { border-bottom: none; }

.ing-qty {
    color: var(--accent);
    font-weight: 600;
    font-family: 'DM Mono', monospace;
}

/* Steps */
.step {
    padding: 0.75rem;
    background: var(--surface);
    border-left: 2px solid var(--accent);
    margin: 0.4rem 0;
    font-size: 0.9rem;
    color: var(--text);
    line-height: 1.5;
}

.step-num {
    color: var(--accent);
    font-weight: 600;
    margin-right: 0.5rem;
}

/* Flavor bars */
.flavor-row {
    display: flex;
    align-items: center;
    margin: 0.35rem 0;
    font-size: 0.8rem;
}

.flavor-name {
    width: 55px;
    color: var(--text-dim);
    font-size: 0.75rem;
}

.flavor-bar {
    flex: 1;
    height: 4px;
    background: var(--surface-2);
    border-radius: 2px;
    margin: 0 0.5rem;
    overflow: hidden;
}

.flavor-fill {
    height: 100%;
    border-radius: 2px;
}

.flavor-val {
    width: 24px;
    text-align: right;
    color: var(--text-dim);
    font-family: 'DM Mono', monospace;
    font-size: 0.75rem;
}

/* Time display */
.time-row {
    display: flex;
    gap: 1.5rem;
    margin: 0.75rem 0;
}

.time-item {
    font-size: 0.85rem;
}

.time-val {
    font-weight: 600;
    color: var(--text);
}

.time-label {
    color: var(--text-dim);
    margin-left: 0.25rem;
}

/* Expander */
.streamlit-expanderHeader {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 4px !important;
    font-size: 0.85rem !important;
    color: var(--text) !important;
}

.streamlit-expanderContent {
    border: 1px solid var(--border) !important;
    border-top: none !important;
    background: var(--surface) !important;
}

/* Divider */
.divider {
    height: 1px;
    background: var(--border);
    margin: 1.5rem 0;
}

/* Download buttons */
.stDownloadButton > button {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    color: var(--text) !important;
}

.stDownloadButton > button:hover {
    border-color: var(--accent) !important;
    background: var(--accent-light) !important;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: var(--surface);
    border-right: 1px solid var(--border);
}

/* Error/Warning/Success messages */
.stAlert {
    border-radius: 4px !important;
}

/* Hide streamlit elements */
.stDeployButton { display: none; }
div[data-testid="stToolbar"] { display: none; }

/* Spinner */
.stSpinner > div {
    border-top-color: var(--accent) !important;
}
</style>
""", unsafe_allow_html=True)

# Sample recipes
SAMPLE_1 = """Classic Carbonara

Ingredients:
400g spaghetti
200g guanciale, cubed
4 egg yolks
100g pecorino romano
Black pepper

Instructions:
1. Cook pasta in salted water until al dente
2. Crisp guanciale in pan until golden
3. Whisk yolks with grated pecorino
4. Toss hot pasta with guanciale
5. Remove from heat, add egg mixture
6. Toss quickly, season with pepper"""

SAMPLE_2 = """Thai Basil Stir Fry

Ingredients:
500g chicken thigh, sliced
3 tbsp soy sauce
2 tbsp fish sauce
1 tbsp oyster sauce
4 cloves garlic
3 Thai chilies
1 cup Thai basil

Instructions:
1. Heat wok until smoking
2. Stir-fry chicken until golden
3. Add garlic and chilies, 30 seconds
4. Pour in sauces, toss well
5. Add basil, toss until wilted
6. Serve over rice"""

PLACEHOLDER = """Recipe Name

Ingredients:
1 cup ingredient
2 tbsp another
1 lb protein

Instructions:
1. First step
2. Second step
3. Third step"""


def load_history():
    try:
        if HISTORY_PATH.exists():
            with open(HISTORY_PATH, 'r') as f:
                return json.load(f)
    except:
        pass
    return []


def save_history(history):
    try:
        HISTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(HISTORY_PATH, 'w') as f:
            json.dump(history[-15:], f)
    except:
        pass


def add_to_history(name, r1, r2, score):
    history = load_history()
    history.append({
        "name": name, "r1": r1, "r2": r2,
        "score": score, "ts": datetime.now().isoformat()
    })
    save_history(history)


def gen_text(recipe, instructions):
    lines = [recipe.name, f"Cuisine: {recipe.cuisine}", ""]
    t = instructions["time_estimate"]
    lines.append(f"Time: {t['total_time']}min (prep {t['prep_time']}, cook {t['cook_time']})")
    lines.extend(["", "INGREDIENTS:"])
    for i in recipe.ingredients:
        q = f"{i.quantity:.2g}"
        lines.append(f"  {q} {i.unit} {i.name}")
    lines.extend(["", "INSTRUCTIONS:"])
    for n, s in enumerate(instructions["instructions"], 1):
        if not s.startswith(("📋", "🔥", "💡", "🌏", "🍽️", "✨")):
            lines.append(f"  {n}. {s}")
    return "\n".join(lines)


def gen_pdf(recipe, instructions):
    if not REPORTLAB_AVAILABLE:
        return None
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter)
    styles = getSampleStyleSheet()
    story = [
        Paragraph(recipe.name, styles['Title']),
        Paragraph(f"{recipe.cuisine} | {instructions['time_estimate']['total_time']} min", styles['Normal']),
        Spacer(1, 12),
        Paragraph("<b>Ingredients</b>", styles['Heading2'])
    ]
    for i in recipe.ingredients:
        story.append(Paragraph(f"• {i.quantity:.2g} {i.unit} {i.name}", styles['Normal']))
    story.append(Spacer(1, 12))
    story.append(Paragraph("<b>Instructions</b>", styles['Heading2']))
    n = 1
    for s in instructions["instructions"]:
        if not s.startswith(("📋", "🔥", "💡", "🌏", "🍽️", "✨")):
            story.append(Paragraph(f"{n}. {s}", styles['Normal']))
            n += 1
    doc.build(story)
    buf.seek(0)
    return buf.getvalue()


FLAVOR_COLORS = {
    "sweet": "#c45a8a", "salty": "#5a8fc4", "sour": "#c4a85a",
    "bitter": "#1b5e4a", "umami": "#8a5ac4", "spicy": "#c45a5a"
}


def render_flavors(profile):
    if not profile:
        return
    for f, v in profile.items():
        if f in FLAVOR_COLORS:
            pct = v * 10
            st.markdown(f'''
                <div class="flavor-row">
                    <span class="flavor-name">{f}</span>
                    <div class="flavor-bar">
                        <div class="flavor-fill" style="width:{pct}%;background:{FLAVOR_COLORS[f]}"></div>
                    </div>
                    <span class="flavor-val">{v}</span>
                </div>
            ''', unsafe_allow_html=True)


def main():
    parser = RecipeParser()
    analyzer = CompatibilityAnalyzer()
    fusion = RecipeFusion()
    instructor = InstructionGenerator()
    scraper = RecipeScraper()
    chemistry = FlavorChemistry()

    if "r1" not in st.session_state:
        st.session_state.r1 = ""
    if "r2" not in st.session_state:
        st.session_state.r2 = ""
    if "results" not in st.session_state:
        st.session_state.results = None

    # Header
    st.markdown('<h1 class="hero-title">Recipe <span>Remixer</span></h1>', unsafe_allow_html=True)
    st.markdown('<p class="hero-sub">Combine two recipes into something new</p>', unsafe_allow_html=True)

    # Quick actions
    col_a, col_b, col_c = st.columns([1, 1, 4])
    with col_a:
        if st.button("Load examples", use_container_width=True):
            st.session_state.r1 = SAMPLE_1
            st.session_state.r2 = SAMPLE_2
            st.session_state.results = None
            st.rerun()
    with col_b:
        if st.button("Random pair", use_container_width=True):
            p1, p2 = chemistry.get_random_recipe_pair()
            st.session_state.r1 = chemistry.recipe_dict_to_text(p1)
            st.session_state.r2 = chemistry.recipe_dict_to_text(p2)
            st.session_state.results = None
            st.rerun()

    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

    # Input columns
    col1, col2 = st.columns(2, gap="medium")

    with col1:
        st.markdown('<p class="input-label">First Recipe</p>', unsafe_allow_html=True)
        url1 = st.text_input("URL", placeholder="Paste URL to fetch...", key="url1", label_visibility="collapsed")
        c1, c2 = st.columns([4, 1])
        with c2:
            st.markdown('<div class="fetch-btn">', unsafe_allow_html=True)
            fetch1 = st.button("Fetch", key="f1", use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)
        if fetch1 and url1:
            try:
                with st.spinner("Fetching..."):
                    r = scraper.scrape(url1)
                    st.session_state.r1 = scraper.to_recipe_text(r)
                    st.rerun()
            except Exception as e:
                st.error(f"Could not fetch: {e}")
        r1_text = st.text_area("Recipe 1", value=st.session_state.r1, height=280, 
                               placeholder=PLACEHOLDER, label_visibility="collapsed")

    with col2:
        st.markdown('<p class="input-label">Second Recipe</p>', unsafe_allow_html=True)
        url2 = st.text_input("URL", placeholder="Paste URL to fetch...", key="url2", label_visibility="collapsed")
        c1, c2 = st.columns([4, 1])
        with c2:
            st.markdown('<div class="fetch-btn">', unsafe_allow_html=True)
            fetch2 = st.button("Fetch", key="f2", use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)
        if fetch2 and url2:
            try:
                with st.spinner("Fetching..."):
                    r = scraper.scrape(url2)
                    st.session_state.r2 = scraper.to_recipe_text(r)
                    st.rerun()
            except Exception as e:
                st.error(f"Could not fetch: {e}")
        r2_text = st.text_area("Recipe 2", value=st.session_state.r2, height=280,
                               placeholder=PLACEHOLDER, label_visibility="collapsed")

    # Update session state from text areas if user typed
    if r1_text != st.session_state.r1:
        st.session_state.r1 = r1_text
    if r2_text != st.session_state.r2:
        st.session_state.r2 = r2_text

    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

    # Remix button
    col_btn = st.columns([2, 1, 2])
    with col_btn[1]:
        remix = st.button("Remix", use_container_width=True, type="primary")

    if remix:
        if not r1_text.strip() or not r2_text.strip():
            st.error("Enter both recipes first")
        else:
            with st.spinner("Analyzing..."):
                try:
                    rec1 = parser.parse_recipe(r1_text)
                    rec2 = parser.parse_recipe(r2_text)
                    compat = analyzer.analyze(rec1, rec2)
                    chem = chemistry.analyze_fusion_potential(rec1, rec2)
                    
                    if compat["score"] >= 40:
                        fused = fusion.fuse(rec1, rec2)
                        instr = instructor.generate(fused, (rec1.cuisine, rec2.cuisine))
                        add_to_history(fused.name, rec1.name, rec2.name, compat["score"])
                        st.session_state.results = {
                            "rec1": rec1, "rec2": rec2, "compat": compat,
                            "chem": chem, "fused": fused, "instr": instr
                        }
                    else:
                        st.session_state.results = {
                            "rec1": rec1, "rec2": rec2, "compat": compat,
                            "chem": chem, "fused": None, "instr": None
                        }
                except Exception as e:
                    st.error(f"Error: {e}")

    # Results
    if st.session_state.results:
        res = st.session_state.results
        
        st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
        
        # Score
        score = res["compat"]["score"]
        score_class = "high" if score >= 70 else "mid" if score >= 50 else "low"
        
        col_s1, col_s2, col_s3 = st.columns([1, 1, 1])
        with col_s2:
            st.markdown(f'''
                <div class="score-box">
                    <div class="score-num {score_class}">{score}</div>
                    <div class="score-label">compatibility score</div>
                </div>
            ''', unsafe_allow_html=True)

        # Analysis
        col_a1, col_a2 = st.columns(2)
        with col_a1:
            st.markdown("**Works well**")
            for s in res["compat"]["synergies"][:4]:
                # Clean up the synergy text
                clean = s.split("(")[0].strip() if "(" in s else s
                st.markdown(f'<span class="tag tag-green">{clean[:50]}</span>', unsafe_allow_html=True)
        with col_a2:
            st.markdown("**Watch out**")
            if res["compat"]["conflicts"]:
                for c in res["compat"]["conflicts"][:4]:
                    clean = c.split("(")[0].strip() if "(" in c else c
                    st.markdown(f'<span class="tag tag-red">{clean[:50]}</span>', unsafe_allow_html=True)
            else:
                st.markdown('<span class="tag tag-green">No conflicts</span>', unsafe_allow_html=True)

        # Bridge suggestions
        if res["chem"]["bridges"]:
            st.markdown("**Try adding**")
            for b in res["chem"]["bridges"][:3]:
                st.markdown(f'<span class="tag tag-blue">+ {b["ingredient"]}</span>', unsafe_allow_html=True)

        # Fused recipe
        if res["fused"]:
            st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
            
            fused = res["fused"]
            instr = res["instr"]
            t = instr["time_estimate"]
            
            st.markdown(f'''
                <div class="result-section">
                    <div class="result-title">{fused.name}</div>
                    <div class="result-meta">{fused.cuisine}</div>
                    <div class="time-row">
                        <span class="time-item"><span class="time-val">{t["total_time"]}</span><span class="time-label">min total</span></span>
                        <span class="time-item"><span class="time-val">{t["prep_time"]}</span><span class="time-label">prep</span></span>
                        <span class="time-item"><span class="time-val">{t["cook_time"]}</span><span class="time-label">cook</span></span>
                    </div>
                </div>
            ''', unsafe_allow_html=True)

            col_i, col_f = st.columns([2, 1])
            
            with col_i:
                with st.expander("Ingredients", expanded=True):
                    for ing in fused.ingredients:
                        q = f"{ing.quantity:.2g}"
                        st.markdown(f'<div class="ing-item"><span class="ing-qty">{q} {ing.unit}</span> {ing.name}</div>', unsafe_allow_html=True)
            
            with col_f:
                with st.expander("Flavors", expanded=True):
                    render_flavors(fused.flavor_profile)

            with st.expander("Instructions", expanded=True):
                n = 1
                for step in instr["instructions"]:
                    if step.startswith(("📋", "🔥", "💡", "🌏", "🍽️", "✨")):
                        continue
                    st.markdown(f'<div class="step"><span class="step-num">{n}.</span>{step}</div>', unsafe_allow_html=True)
                    n += 1

            # Export
            col_d1, col_d2, col_d3 = st.columns([1, 1, 2])
            with col_d1:
                txt = gen_text(fused, instr)
                st.download_button("Download TXT", txt, f"{fused.name}.txt", "text/plain", use_container_width=True)
            with col_d2:
                if REPORTLAB_AVAILABLE:
                    pdf = gen_pdf(fused, instr)
                    if pdf:
                        st.download_button("Download PDF", pdf, f"{fused.name}.pdf", "application/pdf", use_container_width=True)
        else:
            st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
            st.warning("Score too low for fusion. Try recipes with more compatible flavors or cuisines.")


if __name__ == "__main__":
    main()
