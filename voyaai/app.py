import streamlit as st
import pandas as pd
import datetime
import os
import plotly.express as px
import plotly.graph_objects as go

# Import local modules
import database as db
import route as rt
import weather as wt
import chatbot as cb
import model as md
import report_generator as rg
import utils

# Page Configuration
st.set_page_config(
    page_title="VoyaAI – Smart AI Travel Planner",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Inject custom styling
utils.inject_theme()

# Ensure reports directory exists
os.makedirs(os.path.join(os.path.dirname(__file__), "reports"), exist_ok=True)

# ----------------- SESSION STATE INITIALIZATION -----------------
if "gemini_key" not in st.session_state:
    st.session_state.gemini_key = os.environ.get("GEMINI_API_KEY", "")

if "active_trip_id" not in st.session_state:
    # Load most recent trip from database if exists
    trips = db.get_trips()
    if trips:
        st.session_state.active_trip_id = trips[0]["id"]
    else:
        st.session_state.active_trip_id = None

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []



# ----------------- SIDEBAR NAVIGATION -----------------
with st.sidebar:
    st.markdown("<h1 style='text-align: center; color: #7EBCA3;'>🌸 VoyaAI</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; font-size: 0.9rem; color: #7F8C8D; margin-top: -15px;'>Smart AI Travel Planner</p>", unsafe_allow_html=True)
    st.markdown("<hr style='margin-top: 5px; margin-bottom: 15px;' />", unsafe_allow_html=True)
    
    # User Profile Snippet
    user = db.get_user_profile()
    if user:
        style_emoji = utils.get_style_emoji(user['travel_style'])
        st.markdown(f"""
        <div class='card-container card-teal' style='padding: 12px; margin-bottom: 15px;'>
            <p style='margin: 0; font-size: 0.8rem; color: #7F8C8D;'>ACTIVE TRAVELER</p>
            <h3 style='margin: 0; font-size: 1.1rem; color: #2C3E50;'>👤 {user['name']}</h3>
            <p style='margin: 0; font-size: 0.85rem; color: #34495E;'>
                Age {user['age']} | {user['country']}<br/>
                <b>Style:</b> {style_emoji} {user['travel_style']}
            </p>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div class='card-container card-coral' style='padding: 12px; margin-bottom: 15px;'>
            <p style='margin: 0; font-size: 0.85rem; color: #E74C3C;'>⚠️ No Profile Configured</p>
            <p style='margin: 0; font-size: 0.8rem; color: #7F8C8D;'>Set up profile in User Profile tab.</p>
        </div>
        """, unsafe_allow_html=True)
        
    # Navigation Radio
    page = st.radio(
        "NAVIGATION",
        ["👤 User Profile", "🗺️ Smart Trip Planner", "📅 Trip Dashboard & Analytics", "💬 VoyaAI Chatbot"],
        index=0 if not user else 1
    )
    
    st.markdown("<hr style='margin: 15px 0;' />", unsafe_allow_html=True)
    
    # Gemini Key Configuration
    st.markdown("##### 🔑 API Configuration")
    gemini_input = st.text_input(
        "Google Gemini API Key",
        value=st.session_state.gemini_key,
        type="password",
        help="Optional. Leave blank to run the application in Offline Fallback Mode."
    )
    if gemini_input != st.session_state.gemini_key:
        st.session_state.gemini_key = gemini_input
        st.success("API key updated!")
        st.rerun()
        
    if not st.session_state.gemini_key:
        st.info("ℹ️ Running in Offline Mode.")
    else:
        st.success("✨ Gemini AI Connected.")

# ----------------- PAGE 1: USER PROFILE -----------------
if page == "👤 User Profile":
    st.markdown("<h1>👤 Traveler Profile</h1>", unsafe_allow_html=True)
    st.write("Configure your profile information to personalize all AI recommendations and deep learning predictions.")
    
    # Load existing profile details
    name_val = user["name"] if user else ""
    age_val = user["age"] if user else 30
    country_val = user["country"] if user else "India"
    style_val = user["travel_style"] if user else "Solo"
    
    countries_list = ["India", "United States", "Canada", "United Kingdom", "Germany", "Australia", "Japan", "France", "Others"]
    styles_list = ["Solo", "Couple", "Family", "Friends"]
    
    with st.form("profile_form"):
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input("Name / Pseudonym", value=name_val, placeholder="John Doe")
            age = st.number_input("Age", min_value=1, max_value=120, value=int(age_val))
        with col2:
            country = st.selectbox(
                "Home Country",
                options=countries_list,
                index=countries_list.index(country_val) if country_val in countries_list else 0
            )
            travel_style = st.selectbox(
                "Preferred Travel Style",
                options=styles_list,
                index=styles_list.index(style_val) if style_val in styles_list else 0
            )
            
        submit_btn = st.form_submit_button("Save Profile Settings")
        
        if submit_btn:
            if not name.strip():
                st.error("Please enter a valid name.")
            else:
                db.save_user_profile(name, age, country, travel_style)
                st.success("🎉 Profile updated successfully! You can now navigate to the Smart Trip Planner.")
                st.rerun()

# ----------------- PAGE 2: SMART TRIP PLANNER -----------------
elif page == "🗺️ Smart Trip Planner":
    st.markdown("<h1>🗺️ Plan a New Adventure</h1>", unsafe_allow_html=True)
    
    if not user:
        st.warning("⚠️ Please configure your Traveler Profile first before designing a trip.")
        if st.button("Set Up Profile"):
            st.session_state.page = "👤 User Profile"
            st.rerun()
        st.stop()
        
    st.write("Tell us about your upcoming travel vision. VoyaAI will map out routing, calculate logistics, and predict travel factors using deep learning.")
    
    # Month list
    months_list = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
    interests_list = ["Adventure", "Nature", "Beaches", "Shopping", "Food", "Wildlife", "Historical Places", "Photography"]
    
    with st.form("trip_form"):
        col1, col2 = st.columns(2)
        with col1:
            start_loc = st.text_input("Starting Location", placeholder="e.g. Mumbai, India")
            dest_loc = st.text_input("Destination City / Country", placeholder="e.g. New Delhi, India")
            budget = st.number_input("Total Trip Budget (₹ INR)", min_value=1000.0, value=75000.0, step=5000.0)
            
        with col2:
            days = st.slider("Trip Duration (Days)", min_value=1, max_value=30, value=7)
            travelers = st.number_input("Number of Travelers", min_value=1, max_value=20, value=1)
            month = st.selectbox("Travel Month", options=months_list, index=datetime.datetime.now().month - 1)
            
        interests = st.multiselect(
            "Select Key Interests",
            options=interests_list,
            default=["Food", "Nature"]
        )
        
        st.markdown("<br/>", unsafe_allow_html=True)
        plan_btn = st.form_submit_button("Generate & Save Trip Plan")
        
        if plan_btn:
            if not start_loc.strip() or not dest_loc.strip():
                st.error("Please provide both starting location and destination.")
            elif budget <= 0:
                st.error("Please provide a travel budget greater than ₹ 0.")
            elif travelers <= 0:
                st.error("Number of travelers must be at least 1.")
            elif not interests:
                st.error("Please select at least one travel interest.")
            else:
                progress_bar = st.progress(10)
                st.info("🔍 Geocoding locations and mapping route details...")
                
                # Fetch route
                route_data = rt.fetch_route_details(start_loc, dest_loc)
                progress_bar.progress(30)
                
                # Fetch weather
                st.info("🌤️ Querying weather forecast details...")
                lat, lon = route_data["dest_coords"]
                weather_data = wt.fetch_weather(lat, lon)
                progress_bar.progress(50)
                
                # Save trip details to SQLite
                st.info("💾 Storing trip information in SQLite database...")
                interests_str = ", ".join(interests)
                trip_id = db.save_trip(
                    starting_location=start_loc,
                    destination=dest_loc,
                    budget=budget,
                    number_of_days=days,
                    number_of_travelers=travelers,
                    travel_month=month,
                    interests=interests_str,
                    travel_distance=route_data["distance_km"],
                    travel_time=route_data["duration_hours"],
                    transport_mode=route_data["transport_mode"],
                    route_summary=route_data["route_summary"]
                )
                st.session_state.active_trip_id = trip_id
                progress_bar.progress(65)
                
                # Generate AI Itinerary and Final AI Recommendations
                st.info("🧠 Generating day-wise travel itinerary...")
                
                itinerary_content = cb.generate_itinerary(
                    dest=dest_loc,
                    budget=budget,
                    days=days,
                    interests=interests,
                    style=user["travel_style"],
                    travelers=travelers,
                    month=month,
                    api_key=st.session_state.gemini_key
                )
                progress_bar.progress(80)
                
                st.info("🎒 Compiling customized packing checklist...")
                weather_summary = f"{weather_data['current']['temp']}°C, {weather_data['current']['condition']}"
                packing_checklist = cb.generate_packing_checklist(
                    dest=dest_loc,
                    weather_desc=weather_summary,
                    month=month,
                    days=days,
                    activities=interests,
                    api_key=st.session_state.gemini_key
                )
                progress_bar.progress(90)
                
                st.info("🧠 Generating expert travel recommendations...")
                final_recs = cb.generate_final_recommendations(
                    dest=dest_loc,
                    budget=budget,
                    days=days,
                    interests=interests,
                    style=user["travel_style"],
                    travelers=travelers,
                    api_key=st.session_state.gemini_key
                )
                
                # Store itinerary details
                db.save_itinerary(trip_id, itinerary_content, packing_checklist, final_recs)
                progress_bar.progress(100)
                st.success("🎉 Trip successfully generated and saved! Redirecting to Dashboard...")
                
                # Reset chat history for the new trip
                st.session_state.chat_history = []
                
                st.rerun()

# ----------------- PAGE 3: TRIP DASHBOARD & ANALYTICS -----------------
elif page == "📅 Trip Dashboard & Analytics":
    st.markdown("<h1>📅 Trip Dashboard & Analytics</h1>", unsafe_allow_html=True)
    
    if not user:
        st.warning("⚠️ Please configure your Traveler Profile first under the 'User Profile' section before viewing the dashboard.")
        st.stop()
        
    # Load all trips for selection dropdown
    trips = db.get_trips()
    
    if not trips:
        st.warning("⚠️ No trip plans found in history. Use the Smart Trip Planner to create one!")
        st.stop()
        
    trip_options = {f"✈️ {t['destination']} ({t['number_of_days']} days, {t['travel_month']})": t['id'] for t in trips}
    
    # Find index of active trip
    active_idx = 0
    if st.session_state.active_trip_id:
        for idx, (label, tid) in enumerate(trip_options.items()):
            if tid == st.session_state.active_trip_id:
                active_idx = idx
                break
                
    selected_label = st.selectbox("Select Active Trip", options=list(trip_options.keys()), index=active_idx)
    selected_trip_id = trip_options[selected_label]
    st.session_state.active_trip_id = selected_trip_id
    
    # Load current active trip details
    trip = db.get_trip(selected_trip_id)
    itinerary = db.get_itinerary(selected_trip_id)
    expenses = db.get_expenses(selected_trip_id)
    
    # Perform Deep Learning Predictions on active trip details
    # Parse month string to number (1-12)
    month_map = {"January":1, "February":2, "March":3, "April":4, "May":5, "June":6, "July":7, "August":8, "September":9, "October":10, "November":11, "December":12}
    month_num = month_map.get(trip["travel_month"], 6)
    trip_interests = [i.strip() for i in trip["interests"].split(",")]
    
    dl_predictions = md.predict_trip(
        age=user["age"],
        country=user["country"],
        travel_style=user["travel_style"],
        budget=trip["budget"],
        days=trip["number_of_days"],
        travelers=trip["number_of_travelers"],
        month=month_num,
        interests=trip_interests
    )
    
    # Fetch weather forecast for coordinates
    lat, lon = rt.geocode_location(trip["destination"])
    weather = wt.fetch_weather(lat, lon)
    
    # Setup Tabs
    tab_itin, tab_route_weather, tab_predictions, tab_expenses, tab_dashboard, tab_pdf = st.tabs([
        "🗺️ Itinerary & Distance Details", 
        "🌦️ Route & Weather", 
        "🧠 AI Deep Learning Predictions", 
        "💵 Expense Tracker", 
        "📊 Interactive Dashboard",
        "📄 Export Report"
    ])
    
    # --- TAB 1: ITINERARY & DISTANCE DETAILS ---
    with tab_itin:
        st.markdown(f"### 🗺️ AI Travel Itinerary, Packing & Distance Details: {trip['destination']}")
        
        col_itin, col_pack, col_dist = st.columns([1.5, 1.2, 1.3])
        
        with col_itin:
            st.markdown("### 📅 Day-by-Day Schedule")
            st.markdown("<div class='card-container card-teal'>", unsafe_allow_html=True)
            if itinerary:
                st.markdown(itinerary["itinerary_content"])
            else:
                st.info("No itinerary content generated for this trip yet.")
            st.markdown("</div>", unsafe_allow_html=True)
            
        with col_pack:
            st.markdown("### 🎒 Smart Packing Checklist")
            st.markdown("<div class='card-container card-lavender'>", unsafe_allow_html=True)
            if itinerary and itinerary.get("packing_checklist"):
                pack_content = itinerary["packing_checklist"]
                lines = pack_content.split("\n")
                checkbox_index = 0
                for line in lines:
                    line_s = line.strip()
                    if not line_s:
                        continue
                    if line_s.startswith("- [ ]") or line_s.startswith("- [x]"):
                        item = line_s[5:].strip()
                        is_checked = line_s.startswith("- [x]")
                        st.checkbox(item, value=is_checked, key=f"pchk_{trip['id']}_{checkbox_index}")
                        checkbox_index += 1
                    elif line_s.startswith("###") or line_s.startswith("####"):
                        st.markdown(f"**{line_s.replace('#', '').strip()}**")
                    elif line_s.startswith("- ") or line_s.startswith("* "):
                        item = line_s[2:].strip()
                        st.checkbox(item, value=False, key=f"pchk_{trip['id']}_{checkbox_index}")
                        checkbox_index += 1
                    else:
                        st.write(line_s)
            else:
                st.info("No packing checklist compiled for this trip.")
            st.markdown("</div>", unsafe_allow_html=True)
            
        with col_dist:
            st.markdown("### 📏 Travel Distance & Routing Logistics")
            st.markdown("<div class='card-container card-coral'>", unsafe_allow_html=True)
            
            # Fetch extended route details
            ext_route = rt.get_extended_route_details(
                start_loc=trip["starting_location"],
                dest_loc=trip["destination"],
                distance_km=trip["travel_distance"],
                duration_hours=trip["travel_time"],
                transport_mode=trip["transport_mode"],
                days=trip["number_of_days"]
            )
            
            st.markdown(f"**Starting Location:** {trip['starting_location']}")
            st.markdown(f"**Destination:** {trip['destination']}")
            st.markdown(f"**Recommended Transport:** {trip['transport_mode']}")
            st.markdown(f"**Transit Distance:** {trip['travel_distance']} km (One-Way)")
            st.markdown(f"**Estimated Travel Time:** {trip['travel_time']} hours")
            st.markdown(f"**Estimated Travel/Fuel Cost:** {utils.format_currency(ext_route['travel_cost_inr'])}")
            st.markdown(f"**Fastest Route:** {ext_route['fastest_route']}")
            st.markdown(f"**Daily Sightseeing Distance:** {ext_route['daily_local_distance_km']} km")
            st.markdown(f"**Total Trip Travel Distance:** {ext_route['total_trip_distance_km']} km (incl. return + local)")
            
            st.markdown("<hr style='margin: 10px 0;'/>", unsafe_allow_html=True)
            st.markdown("**Distances Between Major Attractions:**")
            for dist_item in ext_route["attraction_distances"]:
                st.markdown(f"📍 {dist_item['from']} ➔ {dist_item['to']}: **{dist_item['distance_km']} km**")
                
            st.markdown("</div>", unsafe_allow_html=True)
            
    # --- TAB 2: ROUTE & WEATHER ---
    with tab_route_weather:
        col_r, col_w = st.columns([1, 1])
        
        with col_r:
            st.markdown("### 🗺️ Route Summary & Logistics")
            st.markdown(f"""
            <div class='card-container card-blue'>
                <p><b>Starting Point:</b> {trip['starting_location']}</p>
                <p><b>Destination Point:</b> {trip['destination']}</p>
                <p><b>Recommended Travel Method:</b> 🚅 {trip['transport_mode']}</p>
                <p><b>Total Road/Air Distance:</b> {trip['travel_distance']} km</p>
                <p><b>Estimated Duration:</b> {trip['travel_time']} hours</p>
                <hr style='border-top: 1px solid #e2f0cb; margin: 10px 0;'/>
                <p><b>Summary details:</b><br/>{trip['route_summary']}</p>
            </div>
            """, unsafe_allow_html=True)
            
        with col_w:
            st.markdown(f"### 🌦️ Local Weather & Recommendations: {trip['destination']}")
            st.markdown("<div class='card-container card-lavender'>", unsafe_allow_html=True)
            if weather:
                curr_w = weather["current"]
                
                # Current Weather Cards
                c1, c2, c3, c4, c5 = st.columns(5)
                c1.metric("Current Temp", f"{curr_w['temp']}°C")
                c2.metric("Feels Like", f"{curr_w.get('feels_like', curr_w['temp'])}°C")
                c3.metric("Condition", f"{curr_w['emoji']} {curr_w['condition']}")
                c4.metric("Humidity", f"{curr_w['humidity']}%")
                c5.metric("Chance of Rain", f"{curr_w.get('rain_probability', 10)}%")
                
                # Row 2 for extra parameters
                st.markdown("<div style='margin-top: 10px;'></div>", unsafe_allow_html=True)
                c6, c7, c8, c9 = st.columns(4)
                c6.metric("Wind Speed", f"{curr_w['wind_speed']} km/h")
                c7.metric("Visibility", f"{curr_w.get('visibility', 10.0)} km")
                c8.metric("Sunrise", curr_w.get("sunrise", "N/A"))
                c9.metric("Sunset", curr_w.get("sunset", "N/A"))
                
                st.markdown("<hr style='margin: 15px 0 10px 0;'/>", unsafe_allow_html=True)
                st.markdown(f"🍂 **Best Season to Visit**: {weather.get('best_season', 'Winter & Dry Season (October - March)')}")
                st.markdown(f"👚 **Clothing Recommendation**: {weather.get('clothing_recommendation', 'Pack standard light cottons.')}")
                st.markdown("<hr style='margin: 10px 0 15px 0;'/>", unsafe_allow_html=True)
                
                st.markdown("<b>5-Day Forecast:</b>", unsafe_allow_html=True)
                
                # Render 5 Day Forecast Grid
                fc_cols = st.columns(5)
                for idx, day_f in enumerate(weather["forecast"]):
                    with fc_cols[idx]:
                        st.markdown(f"""
                        <div style='background-color: #F8F9FA; border-radius: 8px; padding: 10px; border: 1px solid #EAECEE; text-align: center;'>
                            <p style='margin: 0; font-size: 0.8rem; font-weight: bold;'>{day_f['date']}</p>
                            <h2 style='margin: 5px 0; font-size: 1.5rem;'>{day_f['emoji']}</h2>
                            <p style='margin: 0; font-size: 0.75rem; color: #7F8C8D;'>{day_f['condition']}</p>
                             <p style='margin: 5px 0 0 0; font-size: 0.8rem;'><b>{day_f['max_temp']}°C</b> | {day_f['min_temp']}°C</p>
                            <p style='margin: 2px 0 0 0; font-size: 0.75rem; color: #2980B9;'>🌧️ {day_f.get('rain_probability', 0)}%</p>
                        </div>
                        """, unsafe_allow_html=True)
            else:
                st.info("Weather forecast currently unavailable.")
            st.markdown("</div>", unsafe_allow_html=True)
            
    # --- TAB 3: DEEP LEARNING PREDICTIONS ---
    with tab_predictions:
        st.markdown("### 🧠 TensorFlow/Keras Neural Network Predictions")
        st.write("Using our multi-output deep neural network model, we evaluated your custom trip criteria:")
        
        col_p1, col_p2 = st.columns([1, 1])
        
        with col_p1:
            st.markdown("<div class='card-container card-teal'>", unsafe_allow_html=True)
            cost_conf_pct = dl_predictions.get('estimated_cost_confidence', 0.95) * 100.0
            st.markdown(f"#### 💰 Estimated Trip Cost: **{utils.format_currency(dl_predictions['estimated_cost'])}**")
            st.markdown(f"**Confidence Score:** **{cost_conf_pct:.1f}%**")
            st.write(f"The neural network calculates that your activities, travelers ({trip['number_of_travelers']}), and duration ({trip['number_of_days']} days) will yield a total actual cost of around **{utils.format_currency(dl_predictions['estimated_cost'])}**.")
            st.markdown("</div>", unsafe_allow_html=True)
            
            st.markdown("<div class='card-container card-blue'>", unsafe_allow_html=True)
            sat_conf_pct = dl_predictions.get('satisfaction_confidence', 0.92) * 100.0
            st.markdown(f"##### Predicted Trip Satisfaction: **{dl_predictions['satisfaction_score']}%** (Confidence: **{sat_conf_pct:.1f}%**)")
            # Satisfactory Gauge Chart
            fig_sat = go.Figure(go.Indicator(
                mode = "gauge+number",
                value = dl_predictions['satisfaction_score'],
                domain = {'x': [0, 1], 'y': [0, 1]},
                title = {'text': "Predicted Trip Satisfaction Index", 'font': {'size': 16}},
                gauge = {
                    'axis': {'range': [0, 100], 'tickwidth': 1, 'tickcolor': "#2C3E50"},
                    'bar': {'color': "#7EBCA3"},
                    'bgcolor': "white",
                    'borderwidth': 2,
                    'bordercolor': "#E5EFEA",
                    'steps': [
                        {'range': [0, 40], 'color': '#FFB7B2'},
                        {'range': [40, 75], 'color': '#FFDAC1'},
                        {'range': [75, 100], 'color': '#E2F0CB'}
                    ]
                }
            ))
            fig_sat.update_layout(height=200, margin=dict(t=30, b=10, l=30, r=30))
            st.plotly_chart(fig_sat, use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)
            
        with col_p2:
            st.markdown("<div class='card-container card-coral'>", unsafe_allow_html=True)
            st.markdown(f"#### 🍂 Best Season to Visit: **{dl_predictions['best_season']}**")
            st.write(f"**Confidence Score:** {dl_predictions['best_season_confidence']*100:.1f}%")
            
            # Plotly Bar Chart for Season probabilities
            seasons = ["Spring", "Summer", "Autumn", "Winter"]
            fig_season = px.bar(
                x=seasons, 
                y=[p * 100.0 for p in dl_predictions['best_season_probabilities']],
                labels={"x": "Season", "y": "Probability (%)"},
                title="Best Season Probability Distribution",
                color=seasons,
                color_discrete_sequence=['#E2F0CB', '#FFDAC1', '#FFB7B2', '#C7CEEA']
            )
            fig_season.update_layout(height=180, margin=dict(t=30, b=10, l=10, r=10), showlegend=False)
            st.plotly_chart(fig_season, use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)
            
            st.markdown("<div class='card-container card-lavender'>", unsafe_allow_html=True)
            st.markdown(f"#### 👥 Tourist Crowd Level: **{dl_predictions['crowd_level']}**")
            st.write(f"**Confidence Score:** {dl_predictions['crowd_level_confidence']*100:.1f}%")
            
            # Plotly Bar Chart for Crowd probabilities
            crowd_labels = ["Low", "Medium", "High"]
            fig_crowd = px.bar(
                x=crowd_labels, 
                y=[p * 100.0 for p in dl_predictions['crowd_level_probabilities']],
                labels={"x": "Crowd Level", "y": "Probability (%)"},
                title="Tourist Crowd Level Probability Distribution",
                color=crowd_labels,
                color_discrete_sequence=['#B5E2C4', '#FFDAC1', '#FFB7B2']
            )
            fig_crowd.update_layout(height=180, margin=dict(t=30, b=10, l=10, r=10), showlegend=False)
            st.plotly_chart(fig_crowd, use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)
            
    # --- TAB 4: EXPENSE TRACKER ---
    with tab_expenses:
        st.markdown("### 💵 Trip Expense Tracker")
        
        st.markdown("<div class='card-container card-teal'>", unsafe_allow_html=True)
        st.write("Enter your total travel spending below to update your budget tracking status. This updates in real-time.")
        
        # Spent amount input
        current_spent = float(trip.get("total_spent", 0.0) or 0.0)
        new_total_spent = st.number_input(
            "Enter Total Travel Spending (₹ INR)",
            min_value=0.0,
            value=current_spent,
            step=500.0,
            key=f"total_spent_input_{trip['id']}"
        )
        
        if new_total_spent != current_spent:
            db.update_trip_total_spent(trip["id"], new_total_spent)
            st.success("🎉 Total spending successfully updated!")
            st.rerun()
            
        st.markdown("</div>", unsafe_allow_html=True)
        
        # Metrics Row
        budget_val = float(trip["budget"])
        diff_val = budget_val - new_total_spent
        
        col_m1, col_m2, col_m3 = st.columns(3)
        with col_m1:
            st.metric("Planned Budget", utils.format_currency(budget_val))
        with col_m2:
            st.metric("Total Amount Spent", utils.format_currency(new_total_spent))
        with col_m3:
            if diff_val >= 0:
                st.metric("Remaining Budget", utils.format_currency(diff_val))
            else:
                st.metric("Budget Exceeded", utils.format_currency(abs(diff_val)), delta=f"-{utils.format_currency(abs(diff_val))}", delta_color="inverse")

    # --- TAB 5: INTERACTIVE DASHBOARD ---
    with tab_dashboard:
        st.markdown("### 📊 Interactive Visual Analytics Dashboard")
        st.write("Overview of trip metrics, deep learning predictions, weather forecasts, and travel interests.")
        
        # Row 1: Budget vs Actual & Predicted Cost
        col_r1_1, col_r1_2 = st.columns(2)
        with col_r1_1:
            st.markdown("<div class='card-container card-teal' style='padding: 15px;'>", unsafe_allow_html=True)
            # Chart 1: Budget vs Actual Spending
            fig_budget_vs_actual = go.Figure(data=[
                go.Bar(name='Planned Budget', x=['Budget Status'], y=[trip["budget"]], marker_color='#7EBCA3'),
                go.Bar(name='Actual Spending', x=['Budget Status'], y=[trip.get("total_spent", 0.0)], marker_color='#F2C1B6')
            ])
            fig_budget_vs_actual.update_layout(
                barmode='group',
                title="Budget vs Actual Spending (₹)",
                height=220,
                margin=dict(l=20, r=20, t=40, b=10),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
            )
            st.plotly_chart(fig_budget_vs_actual, use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)
            
        with col_r1_2:
            st.markdown("<div class='card-container card-blue' style='padding: 15px;'>", unsafe_allow_html=True)
            # Chart 2: Predicted Trip Cost
            fig_pred_cost = go.Figure(go.Indicator(
                mode = "number+gauge+delta",
                value = dl_predictions['estimated_cost'],
                delta = {'reference': trip["budget"], 'position': "top", 'valueformat': ".2f"},
                title = {'text': "Predicted Trip Cost (₹ INR)"},
                gauge = {
                    'axis': {'range': [0, max(trip["budget"] * 1.5, dl_predictions['estimated_cost'] * 1.2)]},
                    'bar': {'color': "#A2C2E8"},
                    'bgcolor': "white",
                    'threshold': {
                        'line': {'color': "red", 'width': 4},
                        'thickness': 0.75,
                        'value': trip["budget"]
                    }
                }
            ))
            fig_pred_cost.update_layout(height=220, margin=dict(l=20, r=20, t=50, b=10))
            st.plotly_chart(fig_pred_cost, use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)
            
        # Row 2: Crowd Level & Trip Satisfaction Score
        col_r2_1, col_r2_2 = st.columns(2)
        with col_r2_1:
            st.markdown("<div class='card-container card-coral' style='padding: 15px;'>", unsafe_allow_html=True)
            # Chart 3: Tourist Crowd Level
            crowd_labels = ["Low", "Medium", "High"]
            fig_crowd_dist = px.bar(
                x=crowd_labels, 
                y=[p * 100.0 for p in dl_predictions['crowd_level_probabilities']],
                title="Tourist Crowd Level Probability (%)",
                color=crowd_labels,
                color_discrete_sequence=['#B5E2C4', '#FFDAC1', '#FFB7B2']
            )
            fig_crowd_dist.update_layout(height=220, margin=dict(l=10, r=10, t=40, b=10), showlegend=False)
            st.plotly_chart(fig_crowd_dist, use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)
            
        with col_r2_2:
            st.markdown("<div class='card-container card-teal' style='padding: 15px;'>", unsafe_allow_html=True)
            # Chart 4: Trip Satisfaction Score
            fig_sat_dial = go.Figure(go.Indicator(
                mode = "gauge+number",
                value = dl_predictions['satisfaction_score'],
                domain = {'x': [0, 1], 'y': [0, 1]},
                title = {'text': "Predicted Trip Satisfaction Index", 'font': {'size': 14}},
                gauge = {
                    'axis': {'range': [0, 100], 'tickwidth': 1, 'tickcolor': "#2C3E50"},
                    'bar': {'color': "#7EBCA3"},
                    'bgcolor': "white",
                    'borderwidth': 1,
                    'steps': [
                        {'range': [0, 40], 'color': '#FFB7B2'},
                        {'range': [40, 75], 'color': '#FFDAC1'},
                        {'range': [75, 100], 'color': '#E2F0CB'}
                    ]
                }
            ))
            fig_sat_dial.update_layout(height=220, margin=dict(t=50, b=10, l=10, r=10))
            st.plotly_chart(fig_sat_dial, use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)

        # Row 3: Best Season Recommendation & Weather Forecast Visualization
        col_r3_1, col_r3_2 = st.columns(2)
        with col_r3_1:
            st.markdown("<div class='card-container card-lavender' style='padding: 15px;'>", unsafe_allow_html=True)
            # Chart 5: Best Season Recommendation
            seasons = ["Spring", "Summer", "Autumn", "Winter"]
            fig_season = px.bar(
                x=seasons, 
                y=[p * 100.0 for p in dl_predictions['best_season_probabilities']],
                title="Best Season Probability (%)",
                color=seasons,
                color_discrete_sequence=['#E2F0CB', '#FFDAC1', '#FFB7B2', '#C7CEEA']
            )
            fig_season.update_layout(height=220, margin=dict(l=10, r=10, t=40, b=10), showlegend=False)
            st.plotly_chart(fig_season, use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)
            
        with col_r3_2:
            st.markdown("<div class='card-container card-blue' style='padding: 15px;'>", unsafe_allow_html=True)
            # Chart 6: Weather Forecast Visualization
            if weather:
                df_w = pd.DataFrame(weather["forecast"])
                fig_w_trend = go.Figure()
                fig_w_trend.add_trace(go.Scatter(
                    x=df_w["date"], y=df_w["max_temp"],
                    mode='lines+markers', name='Max Temp (°C)',
                    line=dict(color='#FFB7B2', width=3)
                ))
                fig_w_trend.add_trace(go.Scatter(
                    x=df_w["date"], y=df_w["min_temp"],
                    mode='lines+markers', name='Min Temp (°C)',
                    line=dict(color='#A2C2E8', width=3)
                ))
                fig_w_trend.update_layout(
                    title="5-Day Weather Temp Trend (°C)",
                    height=220,
                    margin=dict(l=10, r=10, t=40, b=10),
                    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
                )
                st.plotly_chart(fig_w_trend, use_container_width=True)
            else:
                st.info("Weather forecast currently unavailable.")
            st.markdown("</div>", unsafe_allow_html=True)

        # Row 4: Travel Interest Distribution & Trip Duration Overview
        col_r4_1, col_r4_2 = st.columns(2)
        with col_r4_1:
            st.markdown("<div class='card-container card-coral' style='padding: 15px;'>", unsafe_allow_html=True)
            # Chart 7: Travel Interest Distribution
            interests_list = [i.strip() for i in trip["interests"].split(",")]
            fig_interests = px.pie(
                names=interests_list,
                values=[1] * len(interests_list),
                title="Travel Interest Distribution",
                hole=0.4,
                color_discrete_sequence=['#E2F0CB', '#FFDAC1', '#FFB7B2', '#C7CEEA', '#B5E2C4', '#A2C2E8']
            )
            fig_interests.update_layout(height=220, margin=dict(l=10, r=10, t=40, b=10))
            st.plotly_chart(fig_interests, use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)
            
        with col_r4_2:
            st.markdown("<div class='card-container card-teal' style='padding: 15px;'>", unsafe_allow_html=True)
            # Chart 8: Trip Duration Overview
            duration_categories = ["Weekend Trip", "Long Weekend", "Standard Vacation", "Active Trip"]
            duration_days = [2, 4, 7, trip["number_of_days"]]
            fig_duration = px.bar(
                x=duration_categories,
                y=duration_days,
                title="Trip Duration Comparison (Days)",
                labels={"x": "Trip Category", "y": "Days"},
                color=duration_categories,
                color_discrete_sequence=['#C7CEEA', '#C7CEEA', '#C7CEEA', '#7EBCA3']
            )
            fig_duration.update_layout(height=220, margin=dict(l=10, r=10, t=40, b=10), showlegend=False)
            st.plotly_chart(fig_duration, use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)

    # --- TAB 6: PDF DOWNLOAD ---
    with tab_pdf:
        st.markdown("### 📄 Export PDF Travel Guide")
        st.write("Generate a printable, professionally typeset PDF document containing all itineraries, route charts, budgets, local attraction distances, and forecast grids.")
        
        if st.button("🚀 Compile and Generate PDF Guide"):
            with st.spinner("Compiling travel elements and building PDF layout..."):
                pdf_file_path = rg.build_pdf_report(
                    user=user,
                    trip=trip,
                    itinerary=itinerary,
                    weather=weather,
                    expenses=expenses,
                    predictions=dl_predictions
                )
                
                if os.path.exists(pdf_file_path):
                    st.success("🎉 PDF Guide compiled successfully!")
                    with open(pdf_file_path, "rb") as f:
                        st.download_button(
                            label="📥 Download PDF Travel Report",
                            data=f,
                            file_name=os.path.basename(pdf_file_path),
                            mime="application/pdf"
                        )
                else:
                    st.error("Failed to generate PDF Report file.")

# ----------------- PAGE 4: VOYAAI TRAVEL CHATBOT -----------------
elif page == "💬 VoyaAI Chatbot":
    st.markdown("<h1>💬 AI Travel Chatbot</h1>", unsafe_allow_html=True)
    
    trip = None
    if st.session_state.active_trip_id:
        trip = db.get_trip(st.session_state.active_trip_id)
        
    context = ""
    if trip and user:
        # Load weather for context if available
        w_desc = "Unknown weather"
        try:
            lat, lon = rt.geocode_location(trip["destination"])
            weather_ctx = wt.fetch_weather(lat, lon)
            if weather_ctx and not weather_ctx.get("is_mock", True):
                curr_w = weather_ctx["current"]
                w_desc = f"{curr_w['temp']}°C, {curr_w['condition']} (humidity: {curr_w['humidity']}%, wind: {curr_w['wind_speed']} km/h, rain probability: {curr_w.get('rain_probability', 10)}%), best season to visit: {weather_ctx.get('best_season')}"
        except Exception as ex:
            print(f"Failed to fetch weather for chatbot context: {ex}")
            
        context = f"The user is {user['name']} (Age {user['age']}, Home: {user['country']}), traveling with style '{user['travel_style']}'. " \
                  f"Active Trip: Going from '{trip['starting_location']}' to '{trip['destination']}' for {trip['number_of_days']} days in {trip['travel_month']} " \
                  f"with a budget of ₹{trip['budget']} INR and interests: {trip['interests']}. " \
                  f"Calculated travel distance between '{trip['starting_location']}' and '{trip['destination']}' is {trip['travel_distance']} km, travel time is {trip['travel_time']} hours, recommended transport mode is {trip['transport_mode']}. " \
                  f"Expected weather at destination: {w_desc}."
                  
    st.write("Ask VoyaAI any travel questions! I can help you plan sights, suggest dining, or provide hotel listings based on your active trip context.")
    
    # Clear chat button
    if st.button("🗑️ Clear Chat History"):
        st.session_state.chat_history = []
        st.success("Chat history cleared!")
        st.rerun()
        
    st.markdown("<hr style='margin: 10px 0 20px 0;'/>", unsafe_allow_html=True)
    
    # Render chat messages
    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            
    # User Input
    user_prompt = st.chat_input("Enter your travel query...")
    
    if user_prompt:
        # Display user message
        with st.chat_message("user"):
            st.markdown(user_prompt)
            
        st.session_state.chat_history.append({"role": "user", "content": user_prompt})
        
        # Display assistant response
        with st.chat_message("assistant"):
            with st.spinner("VoyaAI is thinking..."):
                response_text = cb.ask_chatbot(
                    user_message=user_prompt,
                    chat_history=st.session_state.chat_history[:-1], # pass previous history
                    context_info=context,
                    api_key=st.session_state.gemini_key
                )
                st.markdown(response_text)
                
        st.session_state.chat_history.append({"role": "assistant", "content": response_text})
