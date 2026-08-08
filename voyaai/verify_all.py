import os
import sys

# Ensure current folder is in python path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.append(BASE_DIR)

import database as db
import route as rt
import weather as wt
import chatbot as cb
import model as md
import report_generator as rg

def run_tests():
    print("==================================================")
    print("VoyaAI - Starting Core Verification Suite")
    print("==================================================")
    
    # 1. Test Database Layer
    print("\n1. Testing Database Layer...")
    try:
        db.init_db()
        db.save_user_profile("Test User", 25, "Canada", "Solo")
        profile = db.get_user_profile()
        assert profile is not None, "Profile should not be None"
        assert profile["name"] == "Test User", "Profile name mismatch"
        print("[SUCCESS] Database Profile creation and retrieval successful.")
        
        trip_id = db.save_trip(
            starting_location="New York",
            destination="London",
            budget=2500,
            number_of_days=5,
            number_of_travelers=2,
            travel_month="July",
            interests="Food, History",
            travel_distance=5570.0,
            travel_time=8.5,
            transport_mode="Flight",
            route_summary="Direct trans-atlantic flight route."
        )
        assert trip_id is not None, "Trip ID should not be None"
        print("[SUCCESS] Database Trip creation successful.")
        
        db.add_expense(trip_id, 150.0, "Food", "Dinner", "2026-07-10")
        expenses = db.get_expenses(trip_id)
        assert len(expenses) == 1, "Should have 1 expense"
        assert expenses[0]["amount"] == 150.0, "Expense amount mismatch"
        print("[SUCCESS] Database Expense tracking successful.")
    except Exception as e:
        print(f"[FAILED] Database layer failed: {e}")
        return False
        
    # 2. Test Geocoding & Routing
    print("\n2. Testing Geocoding & Routing...")
    try:
        details = rt.fetch_route_details("New York, USA", "Washington DC, USA")
        print(f"   Distance: {details['distance_km']} km")
        print(f"   Time: {details['duration_hours']} hours")
        print(f"   Mode: {details['transport_mode']}")
        print(f"   Source: {details['route_source']}")
        assert details["distance_km"] > 0, "Distance must be greater than 0"
        print("[SUCCESS] Route and geocoding fetch successful.")
    except Exception as e:
        print(f"[FAILED] Geocoding or routing failed: {e}")
        return False
        
    # 3. Test Weather Layer
    print("\n3. Testing Weather Layer...")
    try:
        # Use Washington DC coordinates roughly: 38.9, -77.0
        w_data = wt.fetch_weather(38.9, -77.0)
        assert "current" in w_data, "Should contain current weather"
        assert "forecast" in w_data, "Should contain forecast list"
        print(f"   Current Temp: {w_data['current']['temp']}C ({w_data['current']['condition']})")
        print(f"   5-Day items fetched: {len(w_data['forecast'])}")
        print("[SUCCESS] Weather retrieval successful.")
    except Exception as e:
        print(f"[FAILED] Weather layer failed: {e}")
        return False
        
    # 4. Test Chatbot Fallbacks
    print("\n4. Testing AI Chatbot & Fallbacks...")
    try:
        itin = cb.generate_itinerary("London", 1000, 3, ["Food", "Nature"], "Solo", 1)
        assert "itinerary" in itin.lower() or "day" in itin.lower(), "Should contain day schedules"
        
        pack = cb.generate_packing_checklist("London", "Light Rain", 3, "Food")
        assert "packing" in pack.lower() or "[ ]" in pack, "Should contain packing checkboxes"
        
        chat = cb.ask_chatbot("What is local safety?", [])
        assert len(chat) > 0, "Chat response should not be empty"
        print("[SUCCESS] AI Generator & Fallbacks verified successfully.")
    except Exception as e:
        print(f"[FAILED] Chatbot/AI failed: {e}")
        return False
        
    # 5. Test Deep Learning Prediction Fallbacks & Formats
    print("\n5. Testing Deep Learning Inference...")
    try:
        preds = md.predict_trip(
            age=25,
            country="Canada",
            travel_style="Solo",
            budget=2500,
            days=5,
            travelers=2,
            month=7,
            interests=["Food", "History"]
        )
        assert "estimated_cost" in preds, "Prediction missing estimated_cost"
        assert "best_season" in preds, "Prediction missing best_season"
        assert "crowd_level" in preds, "Prediction missing crowd_level"
        assert "satisfaction_score" in preds, "Prediction missing satisfaction_score"
        print(f"   Predicted Cost: ${preds['estimated_cost']:.2f}")
        print(f"   Best Season: {preds['best_season']} ({preds['best_season_confidence']*100:.1f}%)")
        print(f"   Crowd Level: {preds['crowd_level']} ({preds['crowd_level_confidence']*100:.1f}%)")
        print(f"   Satisfaction: {preds['satisfaction_score']}/100")
        print("[SUCCESS] Deep learning predictions inference engine validated.")
    except Exception as e:
        print(f"[FAILED] Deep learning prediction failed: {e}")
        return False
        
    # 6. Test PDF Layout Compilation
    print("\n6. Testing PDF Layout Compilation...")
    try:
        t_user = db.get_user_profile()
        t_trip = db.get_trip(trip_id)
        # Fetch expenses
        t_exp = db.get_expenses(trip_id)
        # Mock itin and checklist
        t_itin = {
            "itinerary_content": itin,
            "packing_checklist": pack
        }
        
        pdf_path = rg.build_pdf_report(
            user=t_user,
            trip=t_trip,
            itinerary=t_itin,
            weather=w_data,
            expenses=t_exp,
            predictions=preds
        )
        assert os.path.exists(pdf_path), f"PDF file does not exist at {pdf_path}"
        print(f"[SUCCESS] PDF successfully generated at: {pdf_path}")
        # Clean up test pdf
        try:
            os.remove(pdf_path)
        except:
            pass
    except Exception as e:
        print(f"[FAILED] PDF Report compilation failed: {e}")
        return False
        
    print("\n==================================================")
    print("[SUCCESS] All VoyaAI core modules verified successfully!")
    print("==================================================")
    return True

if __name__ == "__main__":
    run_tests()
