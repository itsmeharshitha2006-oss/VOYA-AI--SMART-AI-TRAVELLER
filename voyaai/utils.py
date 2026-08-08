import os
import streamlit as st

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSS_PATH = os.path.join(BASE_DIR, "assets", "style.css")

def load_css():
    """Loads and returns the custom CSS file for UI styling."""
    if os.path.exists(CSS_PATH):
        try:
            with open(CSS_PATH, "r") as f:
                return f"<style>{f.read()}</style>"
        except Exception as e:
            print(f"Error loading CSS: {e}")
    return ""

def inject_theme():
    """Injects custom pastel theme styles into the Streamlit session."""
    css = load_css()
    if css:
        st.markdown(css, unsafe_allow_html=True)
    else:
        # Fallback inline CSS if style.css is not found
        st.markdown("""
        <style>
            .stApp {
                background-color: #F8F9FA;
            }
            .metric-card {
                background-color: white;
                border-radius: 12px;
                padding: 16px;
                box-shadow: 0 4px 6px rgba(0,0,0,0.05);
                border-left: 5px solid #7EBCA3;
                margin-bottom: 15px;
            }
        </style>
        """, unsafe_allow_html=True)

def format_currency(val):
    """Formats a numeric value as INR currency."""
    try:
        return f"₹ {float(val):,.2f}"
    except (ValueError, TypeError):
        return "₹ 0.00"

def get_interest_emoji(interest):
    """Returns a matching emoji for a given travel interest."""
    emoji_map = {
        "Adventure": "🧗",
        "Nature": "🌳",
        "Beaches": "🏖️",
        "Shopping": "🛍️",
        "Food": "🍔",
        "Wildlife": "🦁",
        "Historical Places": "🏛️",
        "Photography": "📷"
    }
    return emoji_map.get(interest, "✈️")

def get_style_emoji(style):
    """Returns a matching emoji for a travel style."""
    emoji_map = {
        "Solo": "🎒",
        "Couple": "💑",
        "Family": "👨‍👩‍👧‍👦",
        "Friends": "🥳"
    }
    return emoji_map.get(style, "🚶")
