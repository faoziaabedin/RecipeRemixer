import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="Recipe Remixer",
    page_icon="🍳",
    layout="wide",
    initial_sidebar_state="collapsed"
)

SAMPLE_RECIPE_1 = """Chocolate Lava Cake

Ingredients:
4 oz dark chocolate
1/2 cup butter
1 cup powdered sugar
2 eggs
2 egg yolks
6 tbsp flour
1 tsp vanilla extract

Instructions:
1. Preheat oven to 425°F.
2. Melt chocolate and butter together.
3. Stir in powdered sugar until smooth.
4. Whisk in eggs and yolks.
5. Fold in flour and vanilla.
6. Pour into greased ramekins.
7. Bake for 12-14 minutes.
8. Let cool 1 minute, then invert onto plates."""

SAMPLE_RECIPE_2 = """Spicy Chili Oil Noodles

Ingredients:
8 oz fresh noodles
3 tbsp chili oil
2 tbsp soy sauce
1 tbsp rice vinegar
2 cloves garlic, minced
1 tsp sesame oil
2 green onions, chopped
1 tsp sugar
Crushed peanuts for garnish

Instructions:
1. Boil noodles until al dente, drain.
2. Mix chili oil, soy sauce, vinegar, and sugar.
3. Sauté garlic in sesame oil briefly.
4. Toss hot noodles with sauce.
5. Top with green onions and peanuts.
6. Serve immediately while hot."""

PLACEHOLDER = """Pasta Primavera

Ingredients:
8 oz penne
2 tbsp olive oil
1 zucchini, sliced
...

Instructions:
1. Cook pasta
2. Sauté vegetables
3. Combine and serve"""

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Instrument+Serif&family=DM+Sans:wght@400;500&display=swap');
    
    .stApp {
        background: #f9f6f1;
    }
    
    #MainMenu, footer, header {visibility: hidden;}
    
    .hero {
        padding: 3rem 0 1.5rem 0;
        border-bottom: 1px solid #e8e2d9;
        margin-bottom: 2rem;
    }
    
    .hero h1 {
        font-family: 'Instrument Serif', Georgia, serif;
        font-size: 3.2rem;
        font-weight: 400;
        color: #1a1a1a;
        margin: 0;
        letter-spacing: -0.5px;
    }
    
    .hero h1 span {
        color: #c45d3a;
    }
    
    .tagline {
        font-family: 'DM Sans', sans-serif;
        font-size: 1rem;
        color: #6b6b6b;
        margin-top: 0.25rem;
    }
    
    .section-label {
        font-family: 'DM Sans', sans-serif;
        font-size: 0.7rem;
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 1.5px;
        color: #9a9a9a;
        margin-bottom: 0.5rem;
    }
    
    .recipe-title {
        font-family: 'Instrument Serif', Georgia, serif;
        font-size: 1.4rem;
        color: #1a1a1a;
        margin-bottom: 0.75rem;
    }
    
    .stTextArea textarea {
        background: #fff !important;
        border: 1px solid #e0e0e0 !important;
        border-radius: 2px !important;
        font-family: 'DM Sans', monospace !important;
        font-size: 0.9rem !important;
        color: #333 !important;
        padding: 1rem !important;
        line-height: 1.6 !important;
    }
    
    .stTextArea textarea:focus {
        border-color: #c45d3a !important;
        box-shadow: none !important;
    }
    
    .stTextArea textarea::placeholder {
        color: #b0b0b0 !important;
    }
    
    .divider-col {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        height: 100%;
        padding-top: 3rem;
    }
    
    .plus-sign {
        font-family: 'Instrument Serif', serif;
        font-size: 2rem;
        color: #c45d3a;
    }
    
    .stButton > button {
        background: #1a1a1a !important;
        color: #f9f6f1 !important;
        font-family: 'DM Sans', sans-serif !important;
        font-size: 0.85rem !important;
        font-weight: 500 !important;
        padding: 0.75rem 2rem !important;
        border: none !important;
        border-radius: 2px !important;
        letter-spacing: 0.5px !important;
        transition: background 0.2s !important;
    }
    
    .stButton > button:hover {
        background: #c45d3a !important;
    }
    
    .example-btn button {
        background: transparent !important;
        color: #6b6b6b !important;
        border: 1px solid #d0d0d0 !important;
        font-size: 0.8rem !important;
        padding: 0.5rem 1rem !important;
    }
    
    .example-btn button:hover {
        color: #c45d3a !important;
        border-color: #c45d3a !important;
        background: transparent !important;
    }
    
    .result-section {
        margin-top: 2.5rem;
        padding-top: 2rem;
        border-top: 1px solid #e8e2d9;
    }
    
    .result-title {
        font-family: 'Instrument Serif', Georgia, serif;
        font-size: 1.8rem;
        color: #1a1a1a;
    }
    
    .stAlert {
        background: #fff !important;
        border: 1px solid #e8e2d9 !important;
        border-radius: 2px !important;
        border-left: 3px solid #c45d3a !important;
    }
    
    .footer-note {
        font-family: 'DM Sans', sans-serif;
        font-size: 0.8rem;
        color: #9a9a9a;
        text-align: center;
        margin-top: 3rem;
        padding-bottom: 2rem;
    }
    
    .block-container {
        padding-top: 1rem !important;
        max-width: 1100px !important;
    }
    
    /* Expander styling */
    .streamlit-expanderHeader {
        font-family: 'DM Sans', sans-serif !important;
        font-size: 0.9rem !important;
        color: #1a1a1a !important;
        background: transparent !important;
    }
</style>
""", unsafe_allow_html=True)

# Hero
st.markdown('''
<div class="hero">
    <h1>Recipe <span>Remixer</span></h1>
    <p class="tagline">Combine two recipes into something new</p>
</div>
''', unsafe_allow_html=True)

# Session state
if 'recipe_1' not in st.session_state:
    st.session_state.recipe_1 = ""
if 'recipe_2' not in st.session_state:
    st.session_state.recipe_2 = ""

# Load examples button
col_ex = st.columns([1, 6])
with col_ex[0]:
    st.markdown('<div class="example-btn">', unsafe_allow_html=True)
    if st.button("Load examples"):
        st.session_state.recipe_1 = SAMPLE_RECIPE_1
        st.session_state.recipe_2 = SAMPLE_RECIPE_2
        st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

st.markdown("<div style='height: 1rem'></div>", unsafe_allow_html=True)

# Two columns
col1, col_mid, col2 = st.columns([10, 1, 10])

with col1:
    st.markdown('<p class="section-label">First Recipe</p>', unsafe_allow_html=True)
    recipe_1 = st.text_area(
        "r1",
        value=st.session_state.recipe_1,
        height=320,
        placeholder=PLACEHOLDER,
        label_visibility="collapsed"
    )

with col_mid:
    st.markdown('<div class="divider-col"><span class="plus-sign">+</span></div>', unsafe_allow_html=True)

with col2:
    st.markdown('<p class="section-label">Second Recipe</p>', unsafe_allow_html=True)
    recipe_2 = st.text_area(
        "r2",
        value=st.session_state.recipe_2,
        height=320,
        placeholder=PLACEHOLDER,
        label_visibility="collapsed"
    )

st.markdown("<div style='height: 1.5rem'></div>", unsafe_allow_html=True)

# Remix button
col_btn = st.columns([1, 1, 1])
with col_btn[1]:
    remix = st.button("Remix these recipes", use_container_width=True)

# Result
if remix:
    if not recipe_1.strip() or not recipe_2.strip():
        st.warning("Enter both recipes first.")
    else:
        st.markdown('<div class="result-section">', unsafe_allow_html=True)
        st.markdown('<p class="section-label">Result</p>', unsafe_allow_html=True)
        
        with st.spinner("Working..."):
            import time
            time.sleep(0.8)
        
        r1_name = recipe_1.strip().split('\n')[0]
        r2_name = recipe_2.strip().split('\n')[0]
        
        st.markdown(f'<h2 class="result-title">{r1_name} × {r2_name}</h2>', unsafe_allow_html=True)
        st.info("Remixed recipe will appear here once the remix engine is connected.")
        
        with st.expander("View parsed ingredients"):
            c1, c2 = st.columns(2)
            with c1:
                st.caption(r1_name)
            with c2:
                st.caption(r2_name)
        
        st.markdown('</div>', unsafe_allow_html=True)

st.markdown('<p class="footer-note">Tip: Try sweet + spicy, or Italian + Asian</p>', unsafe_allow_html=True)
