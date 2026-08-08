import os
import google.generativeai as genai

def init_gemini(api_key=None):
    """Initializes the Google Gemini API config."""
    # Find the API key
    if not api_key:
        api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return False
        
    try:
        genai.configure(api_key=api_key)
        return True
    except Exception as e:
        print(f"Failed to configure Gemini API: {e}")
        return False

def generate_itinerary(dest, budget, days, interests, style, travelers, month=None, api_key=None):
    """Generates a day-wise travel itinerary using Google Gemini, with a robust offline fallback."""
    interests_str = ', '.join(interests) if isinstance(interests, list) else interests
    month_str = f"in {month}" if month else ""
    prompt = f"""
    Create a highly detailed, personalized day-wise travel itinerary for a trip to {dest} {month_str}.
    Trip parameters:
    - Duration: {days} Days
    - Budget: ₹ {budget} INR
    - Travel Style: {style}
    - Number of Travelers: {travelers}
    - Travel Interests: {interests_str}
    
    Strict constraints for the itinerary:
    1. Generate a completely different, unique schedule for every single day. Never repeat the same tourist attractions, restaurants, or specific activities on multiple days.
    2. Display all prices, costs, and budgets ONLY in Indian Rupees (₹ INR). Do not use USD ($) or other currencies.
    3. For every day, include exactly these four structured segments:
       - **Morning**: Detailed morning schedule including:
         - Breakfast: Specific breakfast food and local restaurant recommendation (must be different every day).
         - Morning Attraction: Major sightseeing place/activity with timing (e.g. 09:00 AM - 11:30 AM), ticket price, opening hours, best visiting time, and local tip.
         - Morning Transportation: Specific mode and details of travel.
       - **Afternoon**: Detailed afternoon schedule including:
         - Lunch: Local lunch food and restaurant recommendation (different every day).
         - Afternoon Attraction: Sightseeing place/activity with timing (e.g. 02:00 PM - 05:00 PM), ticket price, opening hours, best visiting time, and local tip.
         - Afternoon Transportation: Specific mode and details of travel.
       - **Evening**: Detailed evening schedule including:
         - Evening activity (shopping at markets, local walks, photography, cultural experiences like festivals or rituals) with timing.
         - Evening Transportation.
       - **Night**: Detailed night schedule including:
         - Dinner: Local dinner food and restaurant recommendation (different every day).
         - Night attraction / accommodation details / evening wind-down tip.
    4. Provide travel safety tips specific to {dest}.
    5. Format the output in clean, readable Markdown.
    """
    
    if init_gemini(api_key):
        try:
            model = genai.GenerativeModel("gemini-1.5-flash")
            response = model.generate_content(prompt)
            return response.text
        except Exception as e:
            print(f"Gemini Itinerary Generation failed: {e}. Falling back to offline generation...")
            
    return get_fallback_itinerary(dest, budget, days, interests, style, travelers, month)

def generate_packing_checklist(dest, weather_desc, days, activities, month="July", api_key=None):
    """Generates a custom packing checklist using Google Gemini, with a robust offline fallback."""
    interests_str = ', '.join(activities) if isinstance(activities, list) else activities
    prompt = f"""
    Create a highly personalized, custom packing checklist for a trip to {dest}.
    Trip parameters:
    - Duration: {days} Days
    - Travel Month: {month}
    - Expected Weather: {weather_desc}
    - Interests / Activities planned: {interests_str}
    
    Ensure the checklist is highly customized:
    1. If the weather is warm/cold/rainy, include appropriate clothing and gear.
    2. If duration is long/short, adjust quantities of items.
    3. Include items specific to their interests (e.g. hiking boots for Adventure, camera/tripod for Photography, gear for Beaches, walking shoes for Historical Places, stomach medicine / local food safety items for Food).
    
    Format the output in clean Markdown using checklist checkboxes (- [ ]). Group into logical categories (e.g., Clothing, Electronics, Toiletries, Documents, Interest-Specific).
    """
    
    if init_gemini(api_key):
        try:
            model = genai.GenerativeModel("gemini-1.5-flash")
            response = model.generate_content(prompt)
            return response.text
        except Exception as e:
            print(f"Gemini Checklist Generation failed: {e}. Falling back to offline generation...")
            
    return get_fallback_packing_list(dest, weather_desc, month, days, activities)

def generate_final_recommendations(dest, budget, days, interests, style, travelers, api_key=None):
    """Generates brief, expert travel hacks, cultural rules, and emergency guidelines using Gemini or fallback."""
    interests_str = ', '.join(interests) if isinstance(interests, list) else interests
    prompt = f"""
    Based on the destination '{dest}', budget ₹{budget} INR, travel style '{style}', and interests '{interests_str}',
    provide a list of 4-5 high-value, specific AI Travel Recommendations. Include:
    - Crucial local travel hacks
    - Visa or entry requirements (briefly)
    - Cultural etiquette rules to avoid offending locals
    - Emergency contact advice for {dest}
    Format as clean Markdown with bullet points. Display all monetary values in ₹ INR.
    """
    
    if init_gemini(api_key):
        try:
            model = genai.GenerativeModel("gemini-1.5-flash")
            response = model.generate_content(prompt)
            return response.text
        except Exception as e:
            print(f"Gemini Recommendations Generation failed: {e}. Falling back to offline...")
            
    return get_fallback_recommendations(dest, budget, style)

def ask_chatbot(user_message, chat_history, context_info=None, api_key=None):
    """
    Interacts with the Gemini Chatbot.
    chat_history: list of dicts with keys 'role' ('user'/'assistant') and 'content' ('text')
    """
    system_context = "You are VoyaAI, a helpful, polite, and knowledgeable AI travel assistant. "
    if context_info:
        system_context += f"The user is planning a trip. Context details: {context_info}. "
    system_context += "Keep answers engaging, formatted in clean markdown, and focused on tourism, food, hotels, transport, and budget. " \
                      "If the user asks about destinations, attractions, hotels, weather, or itineraries other than their active trip, " \
                      "use your broad travel knowledge base to answer accurately and naturally. " \
                      "Always ensure temperature values are discussed and displayed in Degree Celsius (°C) and never in Fahrenheit or Kelvin. " \
                      "Always discuss budgets, estimations, and prices strictly in Indian Rupees (₹ INR)."
    
    if init_gemini(api_key):
        try:
            # Configure generative model with system instruction
            model = genai.GenerativeModel("gemini-1.5-flash", system_instruction=system_context)
            
            # Format history for Gemini chat interface
            formatted_history = []
            for item in chat_history:
                role = "user" if item["role"] == "user" else "model"
                formatted_history.append({
                    "role": role,
                    "parts": [item["content"]]
                })
                
            chat = model.start_chat(history=formatted_history)
            response = chat.send_message(user_message)
            return response.text
        except Exception as e:
            print(f"Gemini Chatbot failed: {e}. Falling back to offline responses...")
            
    return get_fallback_chat_response(user_message, context_info)


# Robust Fallback Content Generators (Offline Mode)

def get_fallback_itinerary(dest, budget, days, interests, style, travelers, month=None):
    """Generates a detailed rule-based travel itinerary when Gemini API is unavailable."""
    import random
    import hashlib
    
    interests_str = ", ".join(interests) if isinstance(interests, list) else interests
    
    # Deterministic seed based on destination
    seed_num = int(hashlib.md5(dest.encode("utf-8")).hexdigest(), 16) % 10000
    rng = random.Random(seed_num)
    
    # Attraction templates to ensure they never repeat
    attraction_templates = {
        "Adventure": [
            "Skyline Zip-line Adventure Park", "Mountain Trekking Trailhead", "Wild Water Rafting Center", 
            "Paragliding Launch Spot", "Deep Canyon Climbing Spot", "ATV Forest Offroad Trail", "Coastal Cliff Diving Zone",
            "Canyon Suspension Bridge Hike", "High-Ropes Aerial Course", "Volcanic Cave Spelunking Site"
        ],
        "Nature": [
            "Centennial Botanical Gardens", "Tranquil Waterfall Nature Park", "Scenic Lake Viewpoint", 
            "Alpine Forest Hiking Trail", "Echo Valley Meadow Walk", "Sunset Cliff Lookout Point", "Serene River Sanctuary",
            "Panoramic Valley Gorge", "Whispering Pines Nature Trail", "Mossy Creek Wetland Reserve"
        ],
        "Beaches": [
            "Golden Sandy Beach Front", "Rocky Cove Tidal Pools", "Sunset Bay Promenade", 
            "Lighthouse Coastline Walk", "Coral Reef Snorkeling Beach", "Seagull Bay Surf Point", "Palm Grove Lagoon",
            "Schooner Cove Beach", "Hidden Emerald Lagoon", "Driftwood Coastal Path"
        ],
        "Shopping": [
            "Grand Central Shopping Arcade", "Traditional Artisans Market", "Fashion Boulevard District", 
            "Local Flea & Antique Market", "Crafts Village Street", "Waterfront Souvenir Plaza", "Heritage Spice Bazaar",
            "Handloom Textile Emporium", "Local Ceramic & Pottery Lane", "Open-Air Jewelry Market"
        ],
        "Food": [
            "Gourmet Food Truck Yard", "Riverside Dining Wharf", "Traditional Food Street", 
            "Historic Tea & Spice Room", "Bustling Night Food Bazaar", "Local Culinary Heritage Square", "Organic Farm Bistro",
            "Famous Street Sweets Corner", "Harbor Seafood Market Walk", "Spicy Tandoor Dining Patio"
        ],
        "Wildlife": [
            "Local Bird Sanctuary Wetlands", "National Wildlife Safari Park", "Marine Life Aquarium Center", 
            "Butterfly Conservatory Park", "Deer & Nature Reserve Forest", "Crocodile Creek Wetland", "Elephant Heritage Center",
            "Turtle Nesting Conservation Coast", "Red Panda Sanctuary Trail", "Reptile Reserve Conservatory"
        ],
        "Historical Places": [
            "Ancient Heritage Castle ruins", "Royal Palace Museum Grounds", "Old Clocktower & Historic Quarter", 
            "Renaissance Cathedral & Plaza", "Fortress Outlook Hill", "Archaeological Excavation Site", "Centennial Memorial Hall",
            "Ancient Roman Theater Remains", "Colonial Heritage Mansion", "Medieval Defense Ramparts"
        ],
        "Photography": [
            "Panoramic Valley View Point", "Historic Stone Arch Bridge", "Colorful Graffiti Street Lane", 
            "Majestic Hilltop Temple", "Old Harbor Fishing Wharf", "Secret Bamboo Forest Path", "Scenic Skyline Bridge Deck",
            "Vibrant Flower Farm Walkway", "Lighthouse Cliffside Spot", "Misty Mountain Observation Deck"
        ]
    }
    
    default_attractions = [
        "Major City Plaza & Fountain", "Central Botanical Conservatory", "Historic Old Town Walkways",
        "Waterfront Harbor Walk", "Scenic Hilltop Castle Lookout", "Art & Sculpture Gallery Plaza",
        "Memorial Park & Rose Gardens", "Bustling Crafts Street Bazaar", "Old Stone Bridge Corridor",
        "Cultural Heritage Museum", "Scenic Riverfront Promenade", "Panoramic Hilltop Viewpoint",
        "Arboretum & Botanical Gardens", "Eco-Nature Reserve Path", "Local Craft & Flea Market",
        "Traditional Heritage Quarter", "Sunset Viewpoint Cliff", "Modern Art District Lane"
    ]
    
    # 1. Generate unique dining recommendations for each day
    b_adjectives = ["Sunny", "Golden", "Early Bird", "Morning Dew", "Rise & Shine", "Urban Green", "Sprout", "Bakehouse", "Coastal", "Sweet Blossom"]
    b_nouns = ["Cafe", "Bespoke Bakery", "Bistro", "Espresso Bar", "Grind Corner", "Breakfast Club", "Pantry", "Toast & Jam", "Kitchen", "Creperie"]
    
    l_adjectives = ["Heritage", "Royal", "Riverside", "Saffron", "Spicy", "Savory", "Local Plate", "Botanical", "Woodland", "Salt & Pepper"]
    l_nouns = ["Tavern", "Bistro", "Lunchroom", "Diner", "Grill House", "Eatery", "Noodle House", "Salad Lab", "Street Food Court", "Flavors Garden"]
    
    d_adjectives = ["Starlight", "Skyline", "Rustic Oak", "Golden Lantern", "Ocean Breeze", "Whispering Pines", "The Velvet", "Signature", "Heritage Feast", "Twinkling"]
    d_nouns = ["Terrace Grill", "Dining Deck", "Tavern & Bar", "Lounge Room", "Bistro & Lounge", "Feast Hall", "Grand Pavilion", "Supper Club", "Culinary Room", "Gourmet Table"]
    
    b_adj_shuffled = b_adjectives.copy()
    rng.shuffle(b_adj_shuffled)
    b_noun_shuffled = b_nouns.copy()
    rng.shuffle(b_noun_shuffled)
    
    l_adj_shuffled = l_adjectives.copy()
    rng.shuffle(l_adj_shuffled)
    l_noun_shuffled = l_nouns.copy()
    rng.shuffle(l_noun_shuffled)
    
    d_adj_shuffled = d_adjectives.copy()
    rng.shuffle(d_adj_shuffled)
    d_noun_shuffled = d_nouns.copy()
    rng.shuffle(d_noun_shuffled)
    
    # 2. Unique shopping, cultural experiences and evening activities pools
    shopping_pool = [
        "local artisanal crafts emporium to browse unique souvenirs and handmade goods",
        "heritage spice and tea bazaar to experience regional aromas and flavors",
        "central pedestrian fashion boulevard for trendy local clothing designs",
        "lively waterfront market plaza to find hand-crafted accessories",
        "historic antique lanes to search for vintage artifacts and traditional relics",
        "bustling weekend flea stalls to discover local artwork and second-hand treasures",
        "regional food hall to purchase locally produced cheeses, honey, and sweets",
        "famous street arcade containing traditional textiles and hand-loom garments",
        "local pottery and clay studio offering authentic ceramics and pottery items",
        "open-air bazaar specializing in local leather goods and embroidered fabrics"
    ]
    
    cultural_pool = [
        "Attend a traditional music performance showcase highlighting regional instruments.",
        "Participate in a local craft-making demonstration led by resident heritage artisans.",
        "Observe the historic evening prayers and sacred rituals at a central community landmark.",
        "Join a guided walking tour of the town's historic neighborhoods and architectural monuments.",
        "Witness a traditional folk dance performance demonstrating regional legends and folklore.",
        "Visit a local art cooperative exhibiting contemporary regional paintings and sculptures.",
        "Participate in an interactive street festival celebration happening in the heritage square.",
        "Enjoy a cultural storytelling session detailing the ancient origin history of the city.",
        "Visit a local heritage museum displaying historical artifacts, attire, and royal chronicles.",
        "Experience a traditional puppet show illustrating classical regional folklore tales."
    ]
    
    evening_activities = [
        "Stroll through the illuminated city park pathways and relax near the musical water fountain.",
        "Take a scenic sunset cruise along the harbor waters, viewing the twinkling skyline.",
        "Explore the lively food truck lane and sample fresh sweet dessert delicacies.",
        "Walk along the panoramic viewpoint bridge deck to capture stunning night-sky photographs.",
        "Relax at a cozy rooftop café playing acoustic background melodies.",
        "Explore the vibrant night food market street filled with local music and energy.",
        "Walk down the historical cobblestone alleys illuminated by vintage lanterns.",
        "Enjoy a scenic evening ride in a traditional horse-drawn carriage or local rickshaw.",
        "Relax by a scenic lake bank watching the reflection of the starry night sky.",
        "Visit a famous local theater hall to watch an inspiring theatrical performance."
    ]
    
    transit_modes = [
        "Local Metro rail transit system",
        "Public electric double-decker bus line",
        "Local registered cab/taxi ride",
        "Environment-friendly battery-operated rickshaw service",
        "Short scenic ferry ride across the harbor river",
        "Guided heritage open-top sightseeing coach tour",
        "Scenic walking paths through the historic pedestrian street zones"
    ]
    
    safety_tips_pool = [
        f"Respect local cultural dress codes when visiting heritage monuments in {dest}.",
        "Keep digital copies of your passport, tickets, and hotel bookings stored securely on your cloud drive.",
        "Store cash and credit cards in separate pockets; avoid displaying large amounts of currency in public.",
        "Use licensed pre-paid taxis or ride-hailing mobile applications rather than boarding unmarked vehicles.",
        f"Keep the emergency services numbers of {dest} saved in your phone contacts.",
        "Secure your personal bags and cameras when exploring crowded public markets or transit terminals.",
        "Only purchase tickets for famous tourist spots from official online booking portals or ticket windows."
    ]
    
    rng.shuffle(shopping_pool)
    rng.shuffle(cultural_pool)
    rng.shuffle(evening_activities)
    rng.shuffle(transit_modes)
    rng.shuffle(safety_tips_pool)
    
    # 3. Assemble unique attractions list based on interests
    chosen_interests = interests if isinstance(interests, list) else [interests]
    attr_list = []
    for interest in chosen_interests:
        if interest in attraction_templates:
            interest_attrs = attraction_templates[interest].copy()
            rng.shuffle(interest_attrs)
            attr_list.extend(interest_attrs)
            
    attr_list = list(dict.fromkeys(attr_list)) # Remove duplicates
    
    # Shuffle default attractions as well
    shuffled_defaults = default_attractions.copy()
    rng.shuffle(shuffled_defaults)
    
    if len(attr_list) < days * 2:
        attr_list.extend(shuffled_defaults)
    attr_list = list(dict.fromkeys(attr_list))
    
    # If still not enough (for extremely long days), generate more with numbers
    while len(attr_list) < days * 2:
        extra_attr = f"{dest} Scenic Local Spot {len(attr_list) + 1}"
        attr_list.append(extra_attr)
        
    month_val = f" ({month})" if month else ""
    content = f"""# 🗺️ Travel Itinerary for {dest}{month_val} ({days} Days)
*Custom curated for a **{style}** trip of **{travelers} traveler(s)** interested in **{interests_str}**.*

---

## 📅 Day-by-Day Schedule

"""
    
    for d in range(1, days + 1):
        att1 = attr_list[(d-1)*2]
        att2 = attr_list[(d-1)*2 + 1]
        
        # Format attraction names to include destination if not already containing it
        if dest.lower() not in att1.lower():
            att1_str = f"{dest} {att1}"
        else:
            att1_str = att1
            
        if dest.lower() not in att2.lower():
            att2_str = f"{dest} {att2}"
        else:
            att2_str = att2
            
        # Select dining
        b_name = f"{b_adj_shuffled[(d-1) % len(b_adj_shuffled)]} {b_noun_shuffled[(d*2-1) % len(b_noun_shuffled)]}"
        l_name = f"{l_adj_shuffled[(d-1) % len(l_adj_shuffled)]} {l_noun_shuffled[(d*2-1) % len(l_noun_shuffled)]}"
        d_name = f"{d_adj_shuffled[(d-1) % len(d_adj_shuffled)]} {d_noun_shuffled[(d*2-1) % len(d_noun_shuffled)]}"
        
        breakfast = f"{dest} {b_name}"
        lunch = f"{l_name} in {dest}"
        dinner = f"{d_name}"
        
        # Select activities and transit
        transit1 = transit_modes[(d*2 - 2) % len(transit_modes)]
        transit2 = transit_modes[(d*2 - 1) % len(transit_modes)]
        shopping = shopping_pool[(d-1) % len(shopping_pool)]
        culture = cultural_pool[(d-1) % len(cultural_pool)]
        evening = evening_activities[(d-1) % len(evening_activities)]
        
        daily_budget = budget / days
        acc_cost = daily_budget * 0.4
        food_cost = daily_budget * 0.25
        act_cost = daily_budget * 0.20
        trans_cost = daily_budget * 0.15
        
        content += f"""### Day {d}: Unique Discoveries & Culture

*   **Morning (08:30 AM - 12:00 PM)**
    *   **Breakfast**: Try the traditional morning breakfast menu at **{breakfast}** (est. cost: ₹ {round(daily_budget * 0.05, 0):.0f}).
    *   **Morning Attraction**: Visit the famous **{att1_str}** (approx. visiting duration: 2.5 hours). Opening hours: 09:00 AM - 05:00 PM. Entry ticket: ₹ 50. Best visiting time: Early morning. Local tip: Wear comfortable walking shoes.
    *   **Morning Transportation**: Take the **{transit1}** to travel from breakfast to your morning site.
*   **Afternoon (12:30 PM - 04:30 PM)**
    *   **Lunch**: Dine at **{lunch}** (est. cost: ₹ {round(daily_budget * 0.08, 0):.0f}) and enjoy the region's famous local specialty dishes.
    *   **Afternoon Attraction**: Dive into activities at **{att2_str}** (approx. visiting duration: 3 hours). Opening hours: 10:00 AM - 06:00 PM. Entry ticket: ₹ 100. Best visiting time: 02:00 PM. Local tip: Carry a camera.
    *   **Afternoon Transportation**: Use the **{transit2}** to connect between your afternoon activity and hotel.
*   **Evening (05:00 PM - 07:30 PM)**
    *   **Evening Activity**: Explore the nearby **{shopping}**. {culture}
    *   **Evening Transportation**: Walk or take a local rickshaw.
*   **Night (08:00 PM - 10:30 PM)**
    *   **Dinner**: Enjoy an elaborate traditional dinner at **{dinner}** (est. cost: ₹ {round(daily_budget * 0.12, 0):.0f}).
    *   **Wind-down Tip**: {evening}
*   **Estimated Daily Expense**: ₹ {round(daily_budget, 0):.0f} INR (comprising ₹ {round(acc_cost, 0):.0f} Accommodation, ₹ {round(food_cost, 0):.0f} Food, ₹ {round(act_cost, 0):.0f} Sightseeing, ₹ {round(trans_cost, 0):.0f} Transit).

"""
        
    content += f"""---

## 🚌 Recommended Transportation
* **Within City**: Use the local metro system networks or public bus services for cost savings.
* **Long Distance / Outskirts**: Ride-sharing services, pre-paid taxi stands, or organized tourist coach services.

---

## 🛡️ Safety Tips for {dest}
"""
    for i in range(min(5, len(safety_tips_pool))):
        content += f"{i+1}. {safety_tips_pool[i]}\n"
        
    return content

def get_fallback_recommendations(dest, budget, style):
    """Generates standard but tailored travel advice for destinations when offline."""
    return f"""### 🌟 Final AI Travel Recommendations for {dest}
* **Smart Travel Hack**: Purchase a local transit smart card at the arrival airport/station. This can save up to 40% on daily local transit fares.
* **Cultural Etiquette**: Always greet shopkeepers politely with local greetings. Avoid loud public conversations on public transport systems.
* **Visa & Entry**: Double-check passport validity; it must be valid for at least 6 months past your travel departure date. Keep digital scans of your visa easily accessible offline.
* **Emergency Advice**: Save the local tourist helpline number and address of your embassy in {dest}. Carry a small basic medical kit for minor scrapes or stomach upsets.
* **Budget Tip**: Avoid major tourist trap restaurants adjacent to primary monuments. Walk 3-4 blocks away into local neighborhoods to find authentic meals at half the price!
"""

def get_fallback_packing_list(dest, weather_desc, month, days, interests):
    """Generates standard packing items dynamically depending on inputs."""
    clothes = ["T-shirts", "Comfortable walking shoes", "Underwear and socks", "Pajamas"]
    
    # Adjust clothing quantities based on days
    qty = min(days, 8)
    clothes = [f"{qty}x {c}" if c in ["T-shirts", "Underwear and socks"] else c for c in clothes]
    
    weather_lower = weather_desc.lower()
    if any(x in weather_lower for x in ["rain", "drizzle", "shower", "thunderstorm"]):
        clothes.extend(["Waterproof jacket / windbreaker", "Compact travel umbrella"])
    elif any(x in weather_lower for x in ["snow", "cold", "winter"]):
        clothes.extend(["Heavy winter coat / parka", "Thermal base layers", "Warm gloves & woolen beanie", "Thick winter socks"])
    else:
        clothes.extend(["Polarized sunglasses", "Wide-brimmed sun hat", "Light breathable linen shirts"])
        
    # Interest-specific gear
    interest_items = []
    chosen_interests = interests if isinstance(interests, list) else [interests]
    for interest in chosen_interests:
        if interest == "Adventure":
            interest_items.extend(["Sturdy hiking boots", "Reusable insulated water bottle", "Insect repellent spray", "First-aid kit"])
        elif interest == "Nature":
            interest_items.extend(["Insect repellent", "Binoculars", "Waterproof daypack"])
        elif interest == "Beaches":
            interest_items.extend(["Swimwear", "Quick-dry beach towel", "Flip flops / sandals", "Waterproof phone pouch"])
        elif interest == "Shopping":
            interest_items.extend(["Foldable travel duffel bag", "Cash in local currency (₹)", "Reusable shopping tote bags"])
        elif interest == "Food":
            interest_items.extend(["Digestive enzymes / antacids", "Hand sanitizer / wet wipes"])
        elif interest == "Wildlife":
            interest_items.extend(["High-SPF sunscreen", "Binoculars", "Muted-color clothing", "Bug spray"])
        elif interest == "Historical Places":
            interest_items.extend(["Extremely comfortable walking shoes", "Notebook / pen", "Light scarf for temple/church visits"])
        elif interest == "Photography":
            interest_items.extend(["DSLR or mirrorless camera", "Spare batteries and battery charger", "Additional SD memory cards", "Lens cleaning cloth / blower"])
            
    content = f"""### 🎒 Smart Packing Checklist for {dest}
*Tailored for **{days} days** in **{month}** under **{weather_desc}** weather.*

#### 👕 Clothing & Footwear
"""
    for c in clothes:
        content += f"- [ ] {c}\n"
        
    content += """
#### 🪥 Toiletries & Personal Care
- [ ] Toothbrush & toothpaste
- [ ] Travel-size shampoo & body wash
- [ ] Deodorant
- [ ] High-SPF Sunscreen (SPF 30+)
- [ ] Personal medications / pain relievers

#### 🔌 Electronics
- [ ] Smartphone & charger
- [ ] Universal travel power adapter
- [ ] Portable power bank (10,000mAh+)
"""
    if interest_items:
        content += "\n#### 🧗 Activity & Interest Specifics\n"
        for item in list(dict.fromkeys(interest_items)): # remove duplicates
            content += f"- [ ] {item}\n"
            
    content += """
#### 📄 Documents & Essentials
- [ ] Government-issued ID / Passport
- [ ] Printed flight or train tickets
- [ ] Hotel reservation printouts
- [ ] Credit cards and emergency cash
- [ ] Medical insurance cards
"""
    return content

def get_fallback_chat_response(message, context_info=None):
    """Generates intelligent offline responses using heuristics for basic travel questions."""
    msg = message.lower()
    
    # 1. Custom handlers for user queries featuring specific cities/spots
    
    # A. Mysore Palace Ticket / Mysore Sights
    if "mysore" in msg:
        if "ticket" in msg or "price" in msg or "fee" in msg:
            return "🎟️ **Mysore Palace Ticket Information (Offline Fallback):**\n" \
                   "- **Adults (Indian):** ₹ 100\n" \
                   "- **Children (7-12 years):** ₹ 50\n" \
                   "- **Foreign Tourists:** ₹ 200\n" \
                   "- **Opening Hours:** 10:00 AM - 05:30 PM daily.\n" \
                   "- **Sound & Light Show:** ₹ 100 for adults, ₹ 50 for kids (held on Sundays and public holidays, 07:00 PM - 08:00 PM)."
        else:
            return "🏰 **Top Attractions in Mysore (Offline Fallback):**\n" \
                   "1. **Mysore Palace (Amba Vilas Palace):** Stately Indo-Saracenic palace, spectacularly illuminated on Sundays.\n" \
                   "2. **Chamundi Hills & Temple:** Panoramic hilltop view of the city with a historic Nandi statue.\n" \
                   "3. **Brindavan Gardens:** Famous symmetric terraced gardens with musical fountain show in evening.\n" \
                   "4. **Mysore Zoo (Sri Chamarajendra Zoological Gardens):** One of the oldest and most popular zoos in India.\n" \
                   "5. **St. Philomena's Cathedral:** A magnificent neo-Gothic church."
                   
    # B. Goa Weather / Sights
    elif "goa" in msg:
        if "weather" in msg or "temp" in msg or "forecast" in msg or "season" in msg:
            return "🌦️ **Goa Weather & Seasons (Offline Fallback):**\n" \
                   "- **Current Temp Estimate:** ~29°C (Tropical climate).\n" \
                   "- **November to February (Winter):** Best season, very pleasant, temperatures around 20°C - 30°C.\n" \
                   "- **March to May (Summer):** Hot and humid, temperatures up to 35°C.\n" \
                   "- **June to September (Monsoon):** Heavy rain showers, scenic green landscapes, but beach activities are suspended."
        else:
            return "🏖️ **Top Attractions in Goa (Offline Fallback):**\n" \
                   "- **North Goa Beaches:** Baga Beach, Calangute, Anjuna (famous for nightlife and water sports).\n" \
                   "- **South Goa Beaches:** Palolem, Colva, Butterfly Beach (peaceful and scenic).\n" \
                   "- **Historical Sites:** Basilica of Bom Jesus (UNESCO Heritage), Fort Aguada, Se Cathedral.\n" \
                   "- **Nature:** Dudhsagar Waterfalls, Spice Plantations."

    # C. Bangalore to Coorg Distance / Route
    elif "coorg" in msg or ("bangalore" in msg and "coorg" in msg):
        if "distance" in msg or "how far" in msg or "route" in msg or "time" in msg:
            return "📏 **Distance & Route: Bangalore to Coorg (Offline Fallback):**\n" \
                   "- **Distance:** Approximately **250 KM** via road.\n" \
                   "- **Travel Time:** Around **5 to 6 Hours** depending on traffic.\n" \
                   "- **Best Transport Mode:** Car or tourist bus.\n" \
                   "- **Recommended Route:** Bangalore ➔ Ramanagara ➔ Mandya ➔ Srirangapatna ➔ Hunsur ➔ Kushalnagar ➔ Madikeri (Coorg)."
        else:
            return "🌲 **Top Attractions in Coorg (Offline Fallback):**\n" \
                   "1. **Abbey Falls & Mallalli Falls:** Beautiful waterfalls nested within coffee plantations.\n" \
                   "2. **Raja's Seat:** Scenic sunset point overlooking mist-covered green valleys.\n" \
                   "3. **Dubare Elephant Camp:** Interactive elephant bathing and river rafting experiences.\n" \
                   "4. **Namdroling Monastery (Golden Temple):** A stunning Tibetan monastery in Bylakuppe.\n" \
                   "5. **Tadiandamol Peak:** The highest peak in Coorg, perfect for trekking enthusiasts."

    # D. Hyderabad Local Food
    elif "hyderabad" in msg:
        if "food" in msg or "eat" in msg or "restaurant" in msg or "cuisine" in msg or "biryani" in msg:
            return "🍽️ **Famous Local Food in Hyderabad (Offline Fallback):**\n" \
                   "1. **Hyderabadi Biryani:** Fragrant long-grain basmati rice cooked with succulent meat and spices (Try it at *Paradise*, *Bawarchi*, or *Café Bahar*).\n" \
                   "2. **Haleem:** Slow-cooked stew of meat, lentils, wheat, and ghee, extremely popular during Ramadan.\n" \
                   "3. **Double Ka Meetha (Shahi Tukda):** A rich bread pudding dessert infused with saffron and dry fruits.\n" \
                   "4. **Qubani Ka Meetha:** A traditional dessert made of dried apricots served with fresh cream.\n" \
                   "5. **Irani Chai & Osmania Biscuits:** Enjoyed daily at traditional cafes in the Old City."
        else:
            return "🕌 **Top Attractions in Hyderabad (Offline Fallback):**\n" \
                   "- **Charminar:** The iconic 16th-century mosque with four minarets.\n" \
                   "- **Golconda Fort:** Historic citadel famous for its acoustic echoes and sound show.\n" \
                   "- **Ramoji Film City:** The world's largest integrated film studio complex.\n" \
                   "- **Hussain Sagar Lake:** Scenic lake featuring a giant monolithic Buddha statue."

    # E. Ooty Best Season / Sights
    elif "ooty" in msg:
        if "season" in msg or "when to visit" in msg or "weather" in msg or "month" in msg:
            return "🍂 **Best Season to Visit Ooty (Offline Fallback):**\n" \
                   "- **Best Time:** **October to June** is highly recommended.\n" \
                   "- **Climate:** Temperatures average **15°C to 20°C** during daytime.\n" \
                   "- **Winters (November-January):** Can get quite cold, with temperatures dipping to 5°C, requiring warm jackets.\n" \
                   "- **Monsoons (July-September):** Scenic but brings heavy rains which can disrupt sightseeing trails."
        else:
            return "🚂 **Top Attractions in Ooty (Offline Fallback):**\n" \
                   "- **Nilgiri Mountain Railway (Toy Train):** A UNESCO World Heritage heritage train ride.\n" \
                   "- **Ooty Lake:** Picturesque lake ideal for boating and cycling.\n" \
                   "- **Botanical Gardens & Rose Garden:** Vast lawns with exotic flowers and fossil tree trunks.\n" \
                   "- **Doddabetta Peak:** The highest peak in the Nilgiris, offering telescope valley views."

    # F. Jaipur 3-Day Trip Itinerary
    elif "jaipur" in msg:
        if "trip" in msg or "plan" in msg or "itinerary" in msg or "day" in msg:
            return "🗺️ **Proposed 3-Day Jaipur Itinerary (Offline Fallback):**\n\n" \
                   "**Day 1: Royal Heritage Discovery**\n" \
                   "- *Morning:* Explore the spectacular **Amber Fort** (opt for an elephant ride or jeep transit up).\n" \
                   "- *Afternoon:* Visit **Jal Mahal (Water Palace)** and have lunch at a heritage cafe.\n" \
                   "- *Evening:* Experience Rajasthani dance and traditional buffet dinner at **Chokhi Dhani**.\n\n" \
                   "**Day 2: City Landmarks & Bazaars**\n" \
                   "- *Morning:* Photo-stop at **Hawa Mahal (Palace of Winds)** and visit the historic **City Palace**.\n" \
                   "- *Afternoon:* Examine astronomical instruments at **Jantar Mantar Observatory**.\n" \
                   "- *Evening:* Shop for colorful textiles, gemstones, and handicrafts at **Johari Bazaar**.\n\n" \
                   "**Day 3: Forts & Panoramic Views**\n" \
                   "- *Morning:* Explore **Albert Hall Museum**.\n" \
                   "- *Afternoon:* Hike up to **Nahargarh Fort** or **Jaigarh Fort** to view the massive Jaivana cannon.\n" \
                   "- *Evening:* Watch the sunset over the Pink City from Nahargarh and visit **Birla Temple**."
        else:
            return "🏛️ **Top Attractions in Jaipur (Offline Fallback):**\n" \
                   "- **Amber Fort:** Majestic hilltop fort with artistic carvings and Sheesh Mahal.\n" \
                   "- **Hawa Mahal:** Iconic pink sandstone palace with 953 small windows.\n" \
                   "- **City Palace:** Royal residence housing museum exhibits of costumes and weaponry.\n" \
                   "- **Jantar Mantar:** A UNESCO observatory featuring the world's largest stone sundial."

    # 2. General heuristic parse of queries (original code)
    # Parse context_info if available to customize responses
    dest = "your destination"
    start_loc = "your starting location"
    budget = "your budget"
    days = "your trip duration"
    interests = "your interests"
    
    if context_info:
        import re
        dest_match = re.search(r"Active Trip: Going from '.*?' to '(.*?)'", context_info)
        if dest_match:
            dest = dest_match.group(1)
        start_match = re.search(r"Going from '(.*?)'", context_info)
        if start_match:
            start_loc = start_match.group(1)
        budget_match = re.search(r"budget of ₹(.*?) INR", context_info)
        if budget_match:
            budget = f"₹{budget_match.group(1)}"
        days_match = re.search(r"for (\d+) days", context_info)
        if days_match:
            days = f"{days_match.group(1)} days"
        interests_match = re.search(r"interests: (.*)", context_info)
        if interests_match:
            interests = interests_match.group(1)
            
    if "places" in msg or "sights" in msg or "attraction" in msg:
        return f"🗺️ **Attractions in {dest}:**\nBased on your interest in **{interests}**, I suggest exploring:\n- **Historic landmarks** nearby to experience the local culture.\n- **Scenic spots / parks** during the daytime for photography.\n- **Local crafts markets** in the evening to shop for souvenirs.\n\n*Refer to the **Itinerary & Distance Details** tab for a detailed map of daily routes!*"
        
    elif "safety" in msg:
        return f"🛡️ **VoyaAI Local Safety Advice for {dest}:**\n- Always stay aware of your surroundings, especially in crowded tourist areas.\n- Keep your phone and wallet secured. Avoid walking in unlit or unfamiliar neighborhoods late at night.\n- Use only official, licensed taxis or ride-hailing applications.\n- Store digital backups of critical travel documents (passports, visas) in a secure cloud drive."
        
    elif "hotel" in msg or "stay" in msg or "accommodation" in msg:
        return f"🏨 **Hotel Recommendations in {dest}:**\n- **For Budget Travelers**: Look for highly-rated hostels or guesthouses slightly outside the city center near public transit.\n- **For Couples & Families**: Mid-range boutique hotels or apartments offer convenience, self-catering options, and localized comfort.\n- **For Luxury**: Five-star hotels in the historic center or beach frontages provide full-service amenities (pool, concierge, wellness center)."
        
    elif "food" in msg or "eat" in msg or "restaurant" in msg:
        return f"🍽️ **Local Food Insights in {dest}:**\n- Seek out restaurants where locals queue; this is the best indicator of freshness and authentic flavor.\n- Explore street food stalls and traditional food markets to experience cultural culinary heritage at lower prices.\n- Check review apps and filter for 'popular with locals'."
        
    elif "transport" in msg or "bus" in msg or "train" in msg or "metro" in msg:
        return f"🚇 **Transportation Guide for trip {start_loc} ➔ {dest}:**\n- Your recommended mode is listed in the dashboard.\n- Purchasing a multi-day transit pass is usually much cheaper than single-ride tickets.\n- Download the local public transport app or use Google Maps Transit layer for exact directions and timetables."
        
    elif "pack" in msg or "packing" in msg:
        return f"🎒 **VoyaAI Packing Tip for {dest}:**\n- Roll your clothes instead of folding them; it saves significant suitcase space and minimizes wrinkles.\n- Carry a lightweight daypack for daily sightseeing excursions.\n- Refer to the checklist under the **Itinerary & Distance Details** tab for your customized list!"
        
    elif "weather" in msg or "temp" in msg:
        return f"🌦️ **Weather query for {dest}:**\n- The current climate is detailed under the **Route & Weather** tab in the dashboard. Be sure to check it for clothing recommendations and rain probabilities!"
        
    elif "distance" in msg or "how far" in msg:
        return f"📏 **Distance between {start_loc} and {dest}:**\n- The travel distance is calculated to be approximately what is shown on your dashboard (around {days} duration transit). Please check the distance summary metric for exact route distances!"
        
    else:
        return f"👋 **Hello! I'm VoyaAI, your smart travel assistant.**\n\nI can answer travel questions, recommend local attractions, give food reviews, and advise on packing. (Note: Running in offline fallback mode. Configure your Google Gemini API Key in the sidebar or env variables to unlock full AI conversational capabilities!)"
