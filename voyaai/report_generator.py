import os
import datetime
import re
import matplotlib
matplotlib.use('Agg') # Use non-interactive backend
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, KeepTogether
from reportlab.pdfgen import canvas
from route import get_extended_route_details
import utils

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
os.makedirs(REPORTS_DIR, exist_ok=True)

class NumberedCanvas(canvas.Canvas):
    """Custom canvas to compute total page numbers and add running footers/headers."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        # Suppress header/footer on page 1 (cover page)
        if self._pageNumber == 1:
            return
            
        self.saveState()
        self.setFont("Helvetica", 9)
        self.setFillColor(colors.HexColor("#7F8C8D"))
        
        # Header
        self.drawString(54, 750, "VoyaAI – Smart AI Travel Planner")
        self.setStrokeColor(colors.HexColor("#BDC3C7"))
        self.setLineWidth(0.5)
        self.line(54, 742, 558, 742)
        
        # Footer
        page_text = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(558, 40, page_text)
        self.drawString(54, 40, "Confidential Travel Itinerary")
        self.line(54, 52, 558, 52)
        
        self.restoreState()

def generate_dashboard_charts(budget, total_spent, predictions, weather):
    """Generates dashboard charts as temp images for PDF embedding."""
    chart_paths = {}
    
    # Chart 1: Budget vs Actual Spending
    try:
        fig, ax = plt.subplots(figsize=(6, 2.2))
        categories = ["Planned Budget", "Actual Spending"]
        amounts = [float(budget), float(total_spent)]
        bars = ax.bar(categories, amounts, color=['#7EBCA3', '#FFB7B2'], width=0.4)
        ax.set_ylabel("Amount (₹)", fontsize=8, color="#2C3E50")
        ax.set_title("Budget vs Actual Spending Status", fontsize=9, fontweight="bold", color="#2C3E50")
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['left'].set_color('#BDC3C7')
        ax.spines['bottom'].set_color('#BDC3C7')
        ax.tick_params(axis='both', colors='#2C3E50', labelsize=8)
        for bar in bars:
            yval = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2.0, yval + (yval * 0.02 + 10), f"₹{yval:,.0f}", ha='center', va='bottom', fontsize=8, color='#2C3E50')
        chart_budget_path = os.path.join(REPORTS_DIR, "temp_pdf_chart_budget.png")
        plt.savefig(chart_budget_path, dpi=300, bbox_inches='tight')
        plt.close()
        chart_paths["budget"] = chart_budget_path
    except Exception as e:
        print(f"Error generating budget chart: {e}")
        
    # Chart 2: Crowd Level probabilities
    try:
        if predictions and "crowd_level_probabilities" in predictions:
            crowd_labels = ["Low", "Medium", "High"]
            probs = [p * 100.0 for p in predictions["crowd_level_probabilities"]]
            fig, ax = plt.subplots(figsize=(6, 2.2))
            bars = ax.bar(crowd_labels, probs, color=['#B5E2C4', '#FFDAC1', '#FFB7B2'], width=0.45)
            ax.set_ylabel("Probability (%)", fontsize=8, color="#2C3E50")
            ax.set_title("Predicted Tourist Crowd Level Distribution", fontsize=9, fontweight="bold", color="#2C3E50")
            ax.spines['top'].set_visible(False)
            ax.spines['right'].set_visible(False)
            ax.spines['left'].set_color('#BDC3C7')
            ax.spines['bottom'].set_color('#BDC3C7')
            ax.tick_params(axis='both', colors='#2C3E50', labelsize=8)
            for bar in bars:
                yval = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2.0, yval + 1.0, f"{yval:.1f}%", ha='center', va='bottom', fontsize=8, color='#2C3E50')
            chart_crowd_path = os.path.join(REPORTS_DIR, "temp_pdf_chart_crowd.png")
            plt.savefig(chart_crowd_path, dpi=300, bbox_inches='tight')
            plt.close()
            chart_paths["crowd"] = chart_crowd_path
    except Exception as e:
        print(f"Error generating crowd chart: {e}")

    # Chart 3: Best Season Recommendation probabilities
    try:
        if predictions and "best_season_probabilities" in predictions:
            seasons = ["Spring", "Summer", "Autumn", "Winter"]
            probs = [p * 100.0 for p in predictions["best_season_probabilities"]]
            fig, ax = plt.subplots(figsize=(6, 2.2))
            bars = ax.bar(seasons, probs, color=['#E2F0CB', '#FFDAC1', '#FFB7B2', '#C7CEEA'], width=0.45)
            ax.set_ylabel("Probability (%)", fontsize=8, color="#2C3E50")
            ax.set_title("Predicted Best Season Recommendation Distribution", fontsize=9, fontweight="bold", color="#2C3E50")
            ax.spines['top'].set_visible(False)
            ax.spines['right'].set_visible(False)
            ax.spines['left'].set_color('#BDC3C7')
            ax.spines['bottom'].set_color('#BDC3C7')
            ax.tick_params(axis='both', colors='#2C3E50', labelsize=8)
            for bar in bars:
                yval = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2.0, yval + 1.0, f"{yval:.1f}%", ha='center', va='bottom', fontsize=8, color='#2C3E50')
            chart_season_path = os.path.join(REPORTS_DIR, "temp_pdf_chart_season.png")
            plt.savefig(chart_season_path, dpi=300, bbox_inches='tight')
            plt.close()
            chart_paths["season"] = chart_season_path
    except Exception as e:
        print(f"Error generating season chart: {e}")

    # Chart 4: Weather Temperature Trend (Line Chart)
    try:
        if weather and "forecast" in weather and weather["forecast"]:
            dates = [day["date"] for day in weather["forecast"]]
            max_temps = [day["max_temp"] for day in weather["forecast"]]
            min_temps = [day["min_temp"] for day in weather["forecast"]]
            
            fig, ax = plt.subplots(figsize=(6, 2.2))
            ax.plot(dates, max_temps, marker='o', label='Max Temp', color='#FFB7B2', linewidth=2)
            ax.plot(dates, min_temps, marker='o', label='Min Temp', color='#A2C2E8', linewidth=2)
            ax.set_ylabel("Temp (°C)", fontsize=8, color="#2C3E50")
            ax.set_title("5-Day Weather Temperature Trend", fontsize=9, fontweight="bold", color="#2C3E50")
            ax.spines['top'].set_visible(False)
            ax.spines['right'].set_visible(False)
            ax.spines['left'].set_color('#BDC3C7')
            ax.spines['bottom'].set_color('#BDC3C7')
            ax.tick_params(axis='both', colors='#2C3E50', labelsize=8)
            ax.legend(fontsize=8, loc='upper right')
            
            chart_weather_path = os.path.join(REPORTS_DIR, "temp_pdf_chart_weather.png")
            plt.savefig(chart_weather_path, dpi=300, bbox_inches='tight')
            plt.close()
            chart_paths["weather"] = chart_weather_path
    except Exception as e:
        print(f"Error generating weather chart: {e}")
        
    return chart_paths

def build_pdf_report(user, trip, itinerary, weather, expenses, predictions):
    """
    Builds a beautifully styled PDF itinerary report.
    Returns:
        str: Absolute path to the generated PDF file
    """
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    pdf_filename = f"VoyaAI_Itinerary_{trip['destination'].replace(' ', '_')}_{timestamp}.pdf"
    pdf_path = os.path.join(REPORTS_DIR, pdf_filename)
    
    # Setup document
    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )
    
    # Setup Styles
    styles = getSampleStyleSheet()
    
    # Custom Palette
    c_primary = colors.HexColor("#7EBCA3") # Pastel Teal
    c_secondary = colors.HexColor("#B5E2C4") # Soft Light Green
    c_dark = colors.HexColor("#2C3E50") # Deep Charcoal
    c_neutral = colors.HexColor("#7F8C8D") # Medium Gray
    
    # Custom Typography Styles
    title_style = ParagraphStyle(
        'CoverTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=32,
        leading=38,
        textColor=c_dark,
        spaceAfter=10
    )
    
    subtitle_style = ParagraphStyle(
        'CoverSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=14,
        leading=18,
        textColor=c_neutral,
        spaceAfter=30
    )
    
    h1_style = ParagraphStyle(
        'SectionH1',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=18,
        leading=22,
        textColor=c_primary,
        spaceBefore=15,
        spaceAfter=10,
        keepWithNext=True
    )
 
    h2_style = ParagraphStyle(
        'SectionH2',
        parent=styles['Heading3'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        textColor=c_dark,
        spaceBefore=10,
        spaceAfter=6,
        keepWithNext=True
    )
    
    body_style = ParagraphStyle(
        'BodyTextCustom',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=c_dark,
        spaceAfter=8
    )
 
    table_text_style = ParagraphStyle(
        'TableText',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=11,
        textColor=c_dark
    )
 
    table_header_style = ParagraphStyle(
        'TableHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=11,
        textColor=colors.white
    )
    
    story = []
    
    # --- PAGE 1: COVER PAGE ---
    story.append(Spacer(1, 100))
    story.append(Paragraph("VoyaAI", title_style))
    story.append(Paragraph("Your Personalized Smart AI Travel Guide", subtitle_style))
    
    # Horizontal line
    cover_line = Table([[""]], colWidths=[504], rowHeights=[4])
    cover_line.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), c_primary),
        ('BOTTOMPADDING', (0,0), (-1,-1), 0),
        ('TOPPADDING', (0,0), (-1,-1), 0),
    ]))
    story.append(cover_line)
    story.append(Spacer(1, 30))
    
    # Cover Trip Highlights Box
    highlights_data = [
        [Paragraph("<b>Destination:</b>", body_style), Paragraph(trip["destination"], body_style)],
        [Paragraph("<b>Travel Dates / Duration:</b>", body_style), Paragraph(f"{trip['number_of_days']} Days ({trip['travel_month']})", body_style)],
        [Paragraph("<b>Prepared For:</b>", body_style), Paragraph(f"{user['name']} ({user['travel_style']} style)", body_style)],
        [Paragraph("<b>Generated On:</b>", body_style), Paragraph(datetime.date.today().strftime("%B %d, %Y"), body_style)]
    ]
    
    highlights_table = Table(highlights_data, colWidths=[150, 354])
    highlights_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#F8F9FA")),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#EAECEE")),
        ('PADDING', (0,0), (-1,-1), 12),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(highlights_table)
    
    story.append(Spacer(1, 150))
    story.append(Paragraph("<i>Powered by TensorFlow and Google Gemini API</i>", ParagraphStyle('CoverFoot', parent=body_style, textColor=c_neutral, alignment=1)))
    story.append(PageBreak())
    
    # --- PAGE 2: TRIP & PROFILE OVERVIEW ---
    story.append(Paragraph("Trip & Profile Overview", h1_style))
    
    # Grid of details
    details_data = [
        [Paragraph("<b>Traveler Details</b>", table_header_style), Paragraph("<b>Trip Specification</b>", table_header_style)],
        [
            Paragraph(f"<b>Name:</b> {user['name']}<br/><b>Age:</b> {user['age']}<br/><b>Origin:</b> {user['country']}<br/><b>Style:</b> {user['travel_style']}", table_text_style),
            Paragraph(f"<b>Starting Point:</b> {trip['starting_location']}<br/><b>Travel Budget:</b> ₹ {trip['budget']:,.2f}<br/><b>Travelers:</b> {trip['number_of_travelers']}<br/><b>Mode:</b> {trip['transport_mode']}", table_text_style)
        ]
    ]
    
    details_table = Table(details_data, colWidths=[250, 254])
    details_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (1,0), c_primary),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BOX', (0,0), (-1,-1), 1, c_secondary),
        ('INNERGRID', (0,0), (-1,-1), 0.5, c_secondary),
        ('PADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(details_table)
    story.append(Spacer(1, 15))
    
    story.append(Paragraph("Route Details & Summary", h2_style))
    story.append(Paragraph(f"<b>Distance:</b> {trip['travel_distance']} km | <b>Estimated Time:</b> {trip['travel_time']} hours", body_style))
    story.append(Paragraph(trip["route_summary"], body_style))
    story.append(Spacer(1, 15))
    
    # --- DEEP LEARNING PREDICTIONS ---
    if predictions:
        story.append(Paragraph("Smart Deep Learning Predictions", h1_style))
        story.append(Paragraph("Our TensorFlow-trained neural network predicted the following indices for your upcoming travel style and details:", body_style))
        
        pred_data = [
            [Paragraph("<b>Indicator</b>", table_header_style), Paragraph("<b>Predicted Value</b>", table_header_style), Paragraph("<b>Confidence</b>", table_header_style)],
            [
                Paragraph("Predicted Total Cost", table_text_style), 
                Paragraph(f"₹ {predictions['estimated_cost']:,.2f}", table_text_style), 
                Paragraph(f"{predictions.get('estimated_cost_confidence', 0.95)*100:.1f}%", table_text_style)
            ],
            [
                Paragraph("Best Season to Visit", table_text_style), 
                Paragraph(predictions["best_season"], table_text_style), 
                Paragraph(f"{predictions['best_season_confidence']*100:.1f}%", table_text_style)
            ],
            [
                Paragraph("Tourist Crowd Level", table_text_style), 
                Paragraph(predictions["crowd_level"], table_text_style), 
                Paragraph(f"{predictions['crowd_level_confidence']*100:.1f}%", table_text_style)
            ],
            [
                Paragraph("Trip Satisfaction Score", table_text_style), 
                Paragraph(f"{predictions['satisfaction_score']}/100", table_text_style), 
                Paragraph(f"{predictions.get('satisfaction_confidence', 0.92)*100:.1f}%", table_text_style)
            ],
        ]
        
        pred_table = Table(pred_data, colWidths=[200, 154, 150])
        pred_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#5DADE2")), # Darker pastel blue for predictions
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#AED6F1")),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor("#AED6F1")),
            ('PADDING', (0,0), (-1,-1), 6),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#F2F8FD")]),
        ]))
        story.append(pred_table)
        story.append(Spacer(1, 20))
        
    story.append(PageBreak())
    
    # --- PAGE 3: ROUTING & TRAVEL DISTANCES ---
    story.append(Paragraph("Travel Distance & Route Logistics", h1_style))
    story.append(Paragraph("Detailed logistics and distance analysis for the trip route and daily sightseeing activities:", body_style))
    
    ext_route = get_extended_route_details(
        start_loc=trip["starting_location"],
        dest_loc=trip["destination"],
        distance_km=trip["travel_distance"],
        duration_hours=trip["travel_time"],
        transport_mode=trip["transport_mode"],
        days=trip["number_of_days"]
    )
    
    dist_data = [
        [Paragraph("<b>Metric</b>", table_header_style), Paragraph("<b>Details / Distance</b>", table_header_style)],
        [Paragraph("One-Way Transit Distance", table_text_style), Paragraph(f"{trip['travel_distance']} km", table_text_style)],
        [Paragraph("Estimated Transit Duration", table_text_style), Paragraph(f"{trip['travel_time']} hours", table_text_style)],
        [Paragraph("Recommended Transport", table_text_style), Paragraph(trip['transport_mode'], table_text_style)],
        [Paragraph("Fastest Route Path", table_text_style), Paragraph(ext_route['fastest_route'], table_text_style)],
        [Paragraph("Estimated Fuel/Travel Cost", table_text_style), Paragraph(f"₹ {ext_route['travel_cost_inr']:,.2f} INR", table_text_style)],
        [Paragraph("Daily Sightseeing Distance", table_text_style), Paragraph(f"{ext_route['daily_local_distance_km']} km / day", table_text_style)],
        [Paragraph("Total Combined Trip Distance", table_text_style), Paragraph(f"{ext_route['total_trip_distance_km']} km (round trip + local)", table_text_style)]
    ]
    
    dist_table = Table(dist_data, colWidths=[200, 304])
    dist_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('BOX', (0,0), (-1,-1), 1, c_secondary),
        ('INNERGRID', (0,0), (-1,-1), 0.5, c_secondary),
        ('PADDING', (0,0), (-1,-1), 6),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#F9FDFB")]),
    ]))
    story.append(dist_table)
    story.append(Spacer(1, 15))
    
    # Distance between major attractions
    story.append(Paragraph("Estimated Distances Between Major Attractions:", h2_style))
    attr_data = [[Paragraph("<b>From Location</b>", table_header_style), Paragraph("<b>To Location</b>", table_header_style), Paragraph("<b>Distance</b>", table_header_style)]]
    for dist_item in ext_route["attraction_distances"]:
        attr_data.append([
            Paragraph(dist_item["from"], table_text_style),
            Paragraph(dist_item["to"], table_text_style),
            Paragraph(f"{dist_item['distance_km']} km", table_text_style)
        ])
    attr_table = Table(attr_data, colWidths=[200, 200, 104])
    attr_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#A2C2E8")),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#D5E5E0")),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor("#D5E5E0")),
        ('PADDING', (0,0), (-1,-1), 5),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#F2F6FB")]),
    ]))
    story.append(attr_table)
    story.append(PageBreak())
    
    # --- PAGE 4: DASHBOARD ANALYTICS CHARTS ---
    story.append(Paragraph("Dashboard Analytics & Predictions", h1_style))
    story.append(Paragraph("Visual analytics representation of trip budgeting, crowd levels, season suitability, and weather forecasts:", body_style))
    story.append(Spacer(1, 10))
    
    chart_paths = generate_dashboard_charts(
        budget=trip["budget"],
        total_spent=trip.get("total_spent", 0.0),
        predictions=predictions,
        weather=weather
    )
    
    # Embed budget chart
    if "budget" in chart_paths and os.path.exists(chart_paths["budget"]):
        story.append(Image(chart_paths["budget"], width=460, height=140))
        story.append(Spacer(1, 10))
        
    # Embed crowd chart
    if "crowd" in chart_paths and os.path.exists(chart_paths["crowd"]):
        story.append(Image(chart_paths["crowd"], width=460, height=140))
        story.append(Spacer(1, 10))
        
    story.append(PageBreak())
    
    # Embed season chart
    if "season" in chart_paths and os.path.exists(chart_paths["season"]):
        story.append(Image(chart_paths["season"], width=460, height=140))
        story.append(Spacer(1, 10))

    # Embed weather trend chart
    if "weather" in chart_paths and os.path.exists(chart_paths["weather"]):
        story.append(Image(chart_paths["weather"], width=460, height=140))
        
    story.append(PageBreak())
    
    # --- PAGE 5: ITINERARY ---
    story.append(Paragraph("AI-Generated Itinerary", h1_style))
    
    # Split itinerary content by lines and wrap in paragraphs
    itinerary_lines = itinerary.get("itinerary_content", "").split("\n")
    for line in itinerary_lines:
        line_stripped = line.strip()
        if not line_stripped:
            story.append(Spacer(1, 4))
            continue
            
        # Basic markdown to ReportLab conversions
        p_style = body_style
        text = line_stripped
        
        # Headers conversion
        if line_stripped.startswith("### "):
            p_style = ParagraphStyle('ItinH3', parent=h2_style, fontSize=11, spaceBefore=6)
            text = line_stripped[4:]
        elif line_stripped.startswith("## "):
            p_style = h2_style
            text = line_stripped[3:]
        elif line_stripped.startswith("# "):
            p_style = h1_style
            text = line_stripped[2:]
        elif line_stripped.startswith("- ") or line_stripped.startswith("* "):
            p_style = ParagraphStyle('BulletText', parent=body_style, leftIndent=12, bulletIndent=4)
            text = f"• {line_stripped[2:]}"
            
        # Bold replacements
        text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', text)
        
        story.append(Paragraph(text, p_style))
        
    story.append(Spacer(1, 20))
    
    # --- PAGE 6: WEATHER FORECAST SUMMARY ---
    if weather:
        story.append(PageBreak())
        story.append(Paragraph("Weather Forecast Summary", h1_style))
        story.append(Paragraph(f"Current weather details at <b>{trip['destination']}</b>:", body_style))
        
        # Current conditions table
        curr_w = weather.get("current", {})
        weather_data = [
            [Paragraph("<b>Current Temperature</b>", table_text_style), Paragraph(f"{curr_w.get('temp', 20.0)}°C", table_text_style)],
            [Paragraph("<b>Feels Like Temperature</b>", table_text_style), Paragraph(f"{curr_w.get('feels_like', curr_w.get('temp', 20.0))}°C", table_text_style)],
            [Paragraph("<b>Weather Condition</b>", table_text_style), Paragraph(f"{curr_w.get('emoji', '🌡️')} {curr_w.get('condition', 'Unknown')}", table_text_style)],
            [Paragraph("<b>Humidity</b>", table_text_style), Paragraph(f"{curr_w.get('humidity', 60)}%", table_text_style)],
            [Paragraph("<b>Wind Speed</b>", table_text_style), Paragraph(f"{curr_w.get('wind_speed', 10)} km/h", table_text_style)],
            [Paragraph("<b>Visibility</b>", table_text_style), Paragraph(f"{curr_w.get('visibility', 10.0)} km", table_text_style)],
            [Paragraph("<b>Sunrise</b>", table_text_style), Paragraph(curr_w.get('sunrise', 'N/A'), table_text_style)],
            [Paragraph("<b>Sunset</b>", table_text_style), Paragraph(curr_w.get('sunset', 'N/A'), table_text_style)],
            [Paragraph("<b>Chance of Rain</b>", table_text_style), Paragraph(f"{curr_w.get('rain_probability', 10)}%", table_text_style)],
            [Paragraph("<b>Best Season to Visit</b>", table_text_style), Paragraph(weather.get('best_season', 'Winter'), table_text_style)],
            [Paragraph("<b>Clothing Recommendation</b>", table_text_style), Paragraph(weather.get('clothing_recommendation', 'Pack standard light cottons.'), table_text_style)]
        ]
        
        w_table = Table(weather_data, colWidths=[180, 324])
        w_table.setStyle(TableStyle([
            ('BOX', (0,0), (-1,-1), 1, c_secondary),
            ('INNERGRID', (0,0), (-1,-1), 0.5, c_secondary),
            ('PADDING', (0,0), (-1,-1), 6),
            ('ROWBACKGROUNDS', (0,0), (-1,-1), [colors.HexColor("#F9FDFB"), colors.white]),
        ]))
        story.append(w_table)
        story.append(Spacer(1, 15))
        
        # Forecast table
        forecast_items = weather.get("forecast", [])
        if forecast_items:
            story.append(Paragraph("5-Day Forecast:", h2_style))
            f_data = [[
                Paragraph("<b>Date</b>", table_header_style), 
                Paragraph("<b>Max Temp</b>", table_header_style), 
                Paragraph("<b>Min Temp</b>", table_header_style), 
                Paragraph("<b>Condition</b>", table_header_style),
                Paragraph("<b>Rain Prob</b>", table_header_style)
            ]]
            
            for day_f in forecast_items:
                f_data.append([
                    Paragraph(day_f["date"], table_text_style),
                    Paragraph(f"{day_f['max_temp']}°C", table_text_style),
                    Paragraph(f"{day_f['min_temp']}°C", table_text_style),
                    Paragraph(f"{day_f['emoji']} {day_f['condition']}", table_text_style),
                    Paragraph(f"{day_f.get('rain_probability', 0)}%", table_text_style)
                ])
                
            f_table = Table(f_data, colWidths=[110, 90, 90, 154, 60])
            f_table.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), c_primary),
                ('BOX', (0,0), (-1,-1), 1, c_secondary),
                ('INNERGRID', (0,0), (-1,-1), 0.5, c_secondary),
                ('PADDING', (0,0), (-1,-1), 6),
                ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#F4FAF7")]),
            ]))
            story.append(f_table)
            story.append(Spacer(1, 20))
            
    # --- EXPENSE SUMMARY ---
    story.append(PageBreak())
    story.append(Paragraph("Expense Summary & Budgeting", h1_style))
    story.append(Paragraph("Overview of planned budget vs actual travel spending:", body_style))
    story.append(Spacer(1, 10))
    
    budget_val = float(trip["budget"])
    total_spent = float(trip.get("total_spent", 0.0) or 0.0)
    diff_val = budget_val - total_spent
    
    if diff_val >= 0:
        status_text = f"Remaining Budget: {utils.format_currency(diff_val)}"
        status_color = colors.HexColor("#2E7D32") # Dark green text
    else:
        status_text = f"Budget Exceeded by: {utils.format_currency(abs(diff_val))}"
        status_color = colors.HexColor("#C62828") # Dark red text
        
    fin_data = [
        [Paragraph("<b>Planned Budget</b>", table_header_style), Paragraph("<b>Total Amount Spent</b>", table_header_style), Paragraph("<b>Budget Status</b>", table_header_style)],
        [
            Paragraph(utils.format_currency(budget_val), table_text_style),
            Paragraph(utils.format_currency(total_spent), table_text_style),
            Paragraph(f"<font color='{status_color.hexval()}'><b>{status_text}</b></font>", table_text_style)
        ]
    ]
    fin_table = Table(fin_data, colWidths=[150, 150, 204])
    fin_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), c_primary),
        ('BOX', (0,0), (-1,-1), 1, c_secondary),
        ('INNERGRID', (0,0), (-1,-1), 0.5, c_secondary),
        ('PADDING', (0,0), (-1,-1), 10),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white]),
    ]))
    story.append(fin_table)
    story.append(Spacer(1, 20))

    # --- PAGE 7: FINAL AI RECOMMENDATIONS ---
    recs_content = itinerary.get("final_recommendations", "")
    if recs_content:
        story.append(PageBreak())
        story.append(Paragraph("Final AI Travel Recommendations", h1_style))
        story.append(Paragraph("Key travel hacks, cultural tips, visa entry guidelines, and safety warnings compiled for this trip:", body_style))
        story.append(Spacer(1, 10))
        
        recs_lines = recs_content.split("\n")
        for line in recs_lines:
            line_stripped = line.strip()
            if not line_stripped:
                continue
                
            p_style = body_style
            text = line_stripped
            
            if line_stripped.startswith("- ") or line_stripped.startswith("* "):
                p_style = ParagraphStyle('RecBullet', parent=body_style, leftIndent=12, bulletIndent=4)
                text = f"• {line_stripped[2:]}"
            elif line_stripped.startswith("### "):
                p_style = ParagraphStyle('RecH3', parent=h2_style, fontSize=11, spaceBefore=6)
                text = line_stripped[4:]
            elif line_stripped.startswith("## "):
                p_style = h2_style
                text = line_stripped[3:]
            elif line_stripped.startswith("# "):
                p_style = h1_style
                text = line_stripped[2:]
                
            text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', text)
            story.append(Paragraph(text, p_style))
            
    # Build Document
    doc.build(story, canvasmaker=NumberedCanvas)
    
    # Cleanup temp charts
    for path in chart_paths.values():
        if os.path.exists(path):
            try:
                os.remove(path)
            except:
                pass
                
    return pdf_path
