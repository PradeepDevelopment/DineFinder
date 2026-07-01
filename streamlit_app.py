import streamlit as st
import pandas as pd
import requests
import re
import time
import urllib.parse
from datetime import datetime
from io import BytesIO
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import streamlit.components.v1 as stc
from duckduckgo_search import DDGS

# ==========================================
# GOOGLE API IMPORTS
# ==========================================
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload, MediaIoBaseDownload

# ==========================================
# CONSTANTS & CONFIGURATION
# ==========================================
CLIENT_ID = st.secrets["google"]["client_id"]
CLIENT_SECRET = st.secrets["google"]["client_secret"]
REFRESH_TOKEN = st.secrets["google"]["refresh_token"]
MAPS_API_KEY = st.secrets["google"]["maps_api_key"]

DRIVE_FOLDER_ID = "13lWuf9Wls6gzQ4FRNRTJesYXaYmnu-jn"
OSM_USER_AGENT = "DineFinder_Scraper/4.0 (contact@dinefinder.com)"

# High-speed Overpass Endpoints
OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://lz4.overpass-api.de/api/interpreter",
    "https://z.overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter"
]

CITY_COORDS_DB = {
    "Patna": (25.5941, 85.1376), "Jaipur": (26.9124, 75.7873), "Mumbai": (19.0760, 72.8777),
    "Bangalore": (12.9716, 77.5946), "Gurgaon": (28.4595, 77.0266), "Delhi": (28.7041, 77.1025),
    "New Delhi": (28.6139, 77.2090), "Bhubaneswar": (20.2961, 85.8245), "Kolkata": (22.5726, 88.3639),
    "Chennai": (13.0827, 80.2707), "Hyderabad": (17.3850, 78.4867), "Ahmedabad": (23.0225, 72.5714),
    "Pune": (18.5204, 73.8567), "Lucknow": (26.8467, 80.9462), "Chandigarh": (30.7333, 76.7794),
    "Bhopal": (23.2599, 77.4126), "Indore": (22.7196, 75.8577), "Noida": (28.5355, 77.3910)
}

# ALL INDIAN STATES & MAJOR CITIES
LOCATION_MATRIX = {
    "Andhra Pradesh": ["Visakhapatnam", "Vijayawada", "Guntur", "Nellore", "Tirupati", "Kurnool", "Rajamahendravaram"],
    "Arunachal Pradesh": ["Itanagar", "Tawang", "Naharlagun", "Pasighat"],
    "Assam": ["Guwahati", "Silchar", "Dibrugarh", "Jorhat", "Nagaon", "Tezpur"],
    "Bihar": ["Patna", "Gaya", "Muzaffarpur", "Bhagalpur", "Darbhanga", "Purnia", "Chhapra", "Begusarai", "Arrah", "Bihar Sharif"],
    "Chhattisgarh": ["Raipur", "Bhilai", "Bilaspur", "Korba", "Rajnandgaon", "Raigarh"],
    "Goa": ["Panaji", "Vasco da Gama", "Margao", "Mapusa", "Ponda"],
    "Gujarat": ["Ahmedabad", "Surat", "Vadodara", "Rajkot", "Bhavnagar", "Jamnagar", "Gandhinagar", "Junagadh"],
    "Haryana": ["Gurugram", "Faridabad", "Panipat", "Ambala", "Rohtak", "Hisar", "Karnal", "Sonipat", "Panchkula"],
    "Himachal Pradesh": ["Shimla", "Dharamshala", "Mandi", "Solan", "Manali", "Kullu"],
    "Jharkhand": ["Ranchi", "Jamshedpur", "Dhanbad", "Bokaro", "Deoghar", "Hazaribagh"],
    "Karnataka": ["Bangalore", "Mysore", "Mangalore", "Hubli", "Belgaum", "Dharwad", "Gulbarga", "Davangere"],
    "Kerala": ["Thiruvananthapuram", "Kochi", "Kozhikode", "Thrissur", "Kollam", "Kannur"],
    "Madhya Pradesh": ["Bhopal", "Indore", "Gwalior", "Jabalpur", "Ujjain", "Sagar", "Rewa", "Satna"],
    "Maharashtra": ["Mumbai", "Pune", "Nagpur", "Thane", "Nashik", "Aurangabad", "Navi Mumbai", "Solapur", "Manmad", "Kolhapur", "Amravati"],
    "Manipur": ["Imphal", "Thoubal", "Kakching", "Ukhrul"],
    "Meghalaya": ["Shillong", "Tura", "Nongstoin", "Jowai"],
    "Mizoram": ["Aizawl", "Lunglei", "Saiha", "Champhai"],
    "Nagaland": ["Kohima", "Dimapur", "Mokokchung", "Tuensang"],
    "Odisha": ["Bhubaneswar", "Cuttack", "Rourkela", "Berhampur", "Sambalpur", "Puri", "Balasore"],
    "Punjab": ["Ludhiana", "Amritsar", "Jalandhar", "Patiala", "Bathinda", "Mohali", "Pathankot"],
    "Rajasthan": ["Jaipur", "Jodhpur", "Udaipur", "Kota", "Bikaner", "Ajmer", "Alwar", "Bhilwara", "Sikar"],
    "Sikkim": ["Gangtok", "Namchi", "Geyzing", "Mangan"],
    "Tamil Nadu": ["Chennai", "Coimbatore", "Madurai", "Tiruchirappalli", "Salem", "Tiruppur", "Erode", "Vellore", "Thoothukudi"],
    "Telangana": ["Hyderabad", "Warangal", "Nizamabad", "Karimnagar", "Khammam", "Ramagundam"],
    "Tripura": ["Agartala", "Udaipur", "Dharmanagar", "Kailashahar"],
    "Uttar Pradesh": ["Lucknow", "Kanpur", "Noida", "Ghaziabad", "Agra", "Varanasi", "Meerut", "Prayagraj", "Gorakhpur", "Mathura", "Bareilly", "Aligarh", "Moradabad"],
    "Uttarakhand": ["Dehradun", "Haridwar", "Roorkee", "Haldwani", "Rudrapur", "Rishikesh"],
    "West Bengal": ["Kolkata", "Howrah", "Darjeeling", "Siliguri", "Asansol", "Durgapur", "Kharagpur", "Burdwan", "Malda"],
    "Delhi": ["Delhi", "New Delhi", "Dwarka", "Rohini", "Janakpuri", "Vasant Kunj", "Laxmi Nagar", "Karol Bagh", "Connaught Place"],
    "Jammu and Kashmir": ["Srinagar", "Jammu", "Anantnag", "Baramulla", "Kathua"],
    "Chandigarh": ["Chandigarh"],
    "Puducherry": ["Pondicherry", "Oulgaret", "Karaikal", "Yanam", "Mahe"],
    "Andaman and Nicobar Islands": ["Port Blair"],
    "Dadra and Nagar Haveli and Daman and Diu": ["Daman", "Diu", "Silvassa"],
    "Ladakh": ["Leh", "Kargil"],
    "Lakshadweep": ["Kavaratti", "Agatti"]
}
LOCATION_MATRIX = {state: sorted(cities) for state, cities in sorted(LOCATION_MATRIX.items())}

OSM_TAG_MAPPING = {
    "Restaurants": ('amenity', 'restaurant'),
    "Cafes": ('amenity', 'cafe'),
    "Fine Dining": ('amenity', 'restaurant'),
    "Fast Food": ('amenity', 'fast_food'),
    "Dhabas": ('amenity', 'restaurant'),
    "Bars and Pubs": ('amenity', 'bar'),
    "Hotels with restaurants": ('tourism', 'hotel')
}
SEARCH_CATEGORIES = list(OSM_TAG_MAPPING.keys())

# ==========================================
# STREAMLIT CONFIG & FUTURISTIC STYLES
# ==========================================
st.set_page_config(page_title="Dine Finder", page_icon="⚡", layout="wide", initial_sidebar_state="expanded")

if "raw_df" not in st.session_state:
    st.session_state.raw_df = None
if "outreach_status" not in st.session_state:
    st.session_state.outreach_status = {}
if "outreach_log" not in st.session_state:
    st.session_state.outreach_log = []
if "discovered_emails" not in st.session_state:
    st.session_state.discovered_emails = {}

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Orbitron:wght=400;700;900&family=Inter:wght=300;400;600&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
    .stApp { background-color: #090c15; background-image: radial-gradient(circle at 15% 50%, rgba(20, 184, 166, 0.08), transparent 25%), radial-gradient(circle at 85% 30%, rgba(59, 130, 246, 0.08), transparent 25%); }
    .cyber-title { font-family: 'Orbitron', sans-serif; font-size: 3.8rem; font-weight: 900; text-align: center; text-transform: uppercase; letter-spacing: 4px; background: linear-gradient(90deg, #00f2fe 0%, #4facfe 50%, #00f2fe 100%); background-size: 200% auto; -webkit-background-clip: text; -webkit-text-fill-color: transparent; animation: shine 3s linear infinite; margin-bottom: -10px; }
    .cyber-subtitle { text-align: center; color: #8b9bb4; font-family: 'Orbitron', sans-serif; font-size: 1rem; letter-spacing: 3px; margin-bottom: 40px; text-transform: uppercase; }
    @keyframes shine { to { background-position: 200% center; } }
    .glass-panel { background: rgba(17, 25, 40, 0.6); backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px); border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 16px; padding: 30px; box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.5); margin-bottom: 25px; }
    .stButton>button { background: linear-gradient(135deg, #0ea5e9 0%, #2563eb 100%) !important; color: white !important; font-family: 'Orbitron', sans-serif !important; font-weight: 700 !important; letter-spacing: 1px; border-radius: 8px !important; border: 1px solid rgba(255,255,255,0.2) !important; padding: 12px 28px !important; box-shadow: 0 0 15px rgba(37, 99, 235, 0.4) !important; transition: all 0.3s ease !important; width: 100%; }
    .stButton>button:hover { box-shadow: 0 0 25px rgba(14, 165, 233, 0.7) !important; transform: translateY(-2px) !important; border: 1px solid rgba(255,255,255,0.5) !important; }
    hr { border: 0; height: 1px; background: linear-gradient(90deg, rgba(14,165,233,0) 0%, rgba(14,165,233,0.8) 50%, rgba(14,165,233,0) 100%); margin: 30px 0; }
    .status-badge { display: inline-block; padding: 5px 12px; border-radius: 20px; background: rgba(16, 185, 129, 0.1); border: 1px solid #10b981; color: #10b981; font-weight: 600; font-size: 0.85rem; }
</style>
""", unsafe_allow_html=True)

# ==========================================
# HELPER FUNCTIONS & DRIVE SYSTEM 
# ==========================================
@st.cache_resource
def connect_google_drive():
    try:
        creds = Credentials(None, refresh_token=REFRESH_TOKEN, token_uri="https://oauth2.googleapis.com/token", client_id=CLIENT_ID, client_secret=CLIENT_SECRET)
        return build("drive", "v3", credentials=creds)
    except Exception: return None

def fetch_vault_history(service, folder_id):
    try:
        query = f"'{folder_id}' in parents and trashed=false and mimeType='text/csv'"
        results = service.files().list(q=query, spaces='drive', fields='files(id, name, modifiedTime, webViewLink)', orderBy='modifiedTime desc').execute()
        return results.get('files', [])
    except Exception: return []

def update_or_create_drive_file(service, new_df, city_name, folder_id, engine_type):
    file_name = f"leads_{engine_type}_{city_name}.csv" 
    try:
        query = f"name='{file_name}' and '{folder_id}' in parents and trashed=false"
        results = service.files().list(q=query, spaces='drive', fields='files(id, name)').execute()
        items = results.get('files', [])
        
        if items:
            file_id = items[0]['id']
            request = service.files().get_media(fileId=file_id)
            downloaded = BytesIO()
            downloader = MediaIoBaseDownload(downloaded, request)
            done = False
            while not done: status, done = downloader.next_chunk()
            downloaded.seek(0)
            existing_df = pd.read_csv(downloaded)
            
            merged_df = pd.concat([existing_df, new_df], ignore_index=True)
            merged_df['temp_name'] = merged_df['Business Name'].astype(str).str.strip().str.lower()
            merged_df.drop_duplicates(subset=["temp_name"], keep='last', inplace=True)
            merged_df.drop(columns=['temp_name'], inplace=True)
            
            csv_data = merged_df.to_csv(index=False).encode('utf-8')
            media = MediaIoBaseUpload(BytesIO(csv_data), mimetype='text/csv', resumable=True)
            service.files().update(fileId=file_id, media_body=media).execute()
            return f"Updated! Total leads in {file_name}: {len(merged_df)}"
        else:
            new_df['temp_name'] = new_df['Business Name'].astype(str).str.strip().str.lower()
            new_df.drop_duplicates(subset=["temp_name"], keep='last', inplace=True)
            new_df.drop(columns=['temp_name'], inplace=True)
            
            csv_data = new_df.to_csv(index=False).encode('utf-8')
            media = MediaIoBaseUpload(BytesIO(csv_data), mimetype='text/csv', resumable=True)
            file_metadata = {'name': file_name, 'parents': [folder_id]}
            service.files().create(body=file_metadata, media_body=media, fields='id').execute()
            return f"Created new file: {file_name}!"
    except Exception as e:
        st.error(f"Drive Sync Error: {str(e)}")
        return None

def format_whatsapp_link(phone_str):
    if phone_str == "N/A": return "N/A"
    clean_num = re.sub(r'\D', '', phone_str)
    if len(clean_num) == 10: clean_num = "91" + clean_num
    elif len(clean_num) > 10 and clean_num.startswith("0"): clean_num = "91" + clean_num[1:]
    return f"https://wa.me/{clean_num}"

def backup_web_scraper(business_name, location):
    phone = "N/A"
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(f'{business_name} {location} contact number', max_results=2))
        page_text = " ".join([res.get('body', '') + " " + res.get('href', '') for res in results])
        patterns = [r'\+91[\-\s]?[6-9]\d{2}[\-\s]?\d{3}[\-\s]?\d{4}', r'\+91\s?\d{10}', r'\b[6-9]\d{2}[\-\s]?\d{3}[\-\s]?\d{4}\b', r'\b0?[6-9]\d{9}\b']
        for p in patterns:
            match = re.search(p, page_text)
            if match:
                phone = match.group(0).strip()
                break
    except Exception: pass
    return phone

# ==========================================
# OUTREACH MESSAGE TEMPLATES
# ==========================================
OUTREACH_TEMPLATES = {
    "🤝 Partnership Pitch": {
        "subject": "Collaboration with {business_name} — {sender_name}",
        "whatsapp": "Namaste {business_name}! 🙏\n\nI'm from {sender_name}, and I came across your restaurant while researching the best food spots in {city}.\n\nWe work with restaurants to help them grow — from social media marketing to online delivery optimization.\n\nWould love to have a quick 5-min chat about how we can help {business_name} reach more customers.\n\nCan I call you at a convenient time?\n\nThanks,\n{sender_name} Team",
        "email_body": """<html><body style="font-family: 'Segoe UI', Arial, sans-serif; color: #333; line-height: 1.8; max-width: 600px;">
<p>Dear <strong>{business_name}</strong> Team,</p>
<p>I hope you're doing well! I'm reaching out from <strong>{sender_name}</strong> — we work with restaurants and cafes across <strong>{city}</strong> to help them grow digitally.</p>
<p>We noticed {business_name} has great potential, and we'd love to help you:</p>
<ul style="color: #555;">
<li>📈 Increase your Google & Zomato ratings visibility</li>
<li>📱 Manage your social media with engaging content</li>
<li>🎯 Run targeted local ad campaigns</li>
<li>📊 Get detailed analytics on customer reach</li>
</ul>
<p>Would you be open to a quick 10-minute call this week? We'd love to share some ideas specific to {business_name}.</p>
<p>Looking forward to connecting!</p>
<p>Warm regards,<br><strong>{sender_name}</strong></p>
</body></html>"""
    },
    "📣 Digital Marketing": {
        "subject": "Grow {business_name}'s Online Presence — Free Strategy Session",
        "whatsapp": "Hi {business_name}! 🍽️\n\nDid you know that 80% of customers search online before visiting a restaurant?\n\nAt {sender_name}, we help restaurants in {city} get discovered by more customers through:\n\n📱 Instagram & Facebook marketing\n⭐ Google Maps optimization\n📊 Zomato/Swiggy listing boost\n🎯 Targeted local ads\n\nWe're offering a *FREE strategy session* for select restaurants.\n\nInterested? Just reply 'YES' and we'll set it up!\n\n{sender_name} Team",
        "email_body": """<html><body style="font-family: 'Segoe UI', Arial, sans-serif; color: #333; line-height: 1.8; max-width: 600px;">
<p>Dear <strong>{business_name}</strong> Team,</p>
<p>Did you know that <strong>80% of diners</strong> search online before choosing where to eat? Is {business_name} showing up where it matters?</p>
<p>At <strong>{sender_name}</strong>, we specialize in helping restaurants in <strong>{city}</strong> dominate the digital space:</p>
<ul style="color: #555;">
<li>📱 Instagram & Facebook content that drives footfall</li>
<li>⭐ Google Maps & Zomato listing optimization</li>
<li>🎯 Hyper-local ad campaigns (starting ₹999/month)</li>
<li>📸 Professional food photography</li>
</ul>
<p>We're offering a <strong>free strategy session</strong> for select restaurants in {city} this month.</p>
<p><a href='mailto:' style='color: #2563eb;'>Reply to claim your free session →</a></p>
<p>Best,<br><strong>{sender_name}</strong></p>
</body></html>"""
    },
    "🎁 Special Offer": {
        "subject": "Exclusive Offer for {business_name} — Limited Spots! ✨",
        "whatsapp": "Hello {business_name}! 🎉\n\n{sender_name} is launching a special program for top restaurants in {city}!\n\n🎁 What's included (FREE for first 3 months):\n• Your restaurant featured on our platform\n• Social media management\n• Professional food photography\n• Monthly analytics report\n\nOnly 10 spots available in {city}.\n\nReply YES to reserve your spot!\n\n{sender_name} Team",
        "email_body": """<html><body style="font-family: 'Segoe UI', Arial, sans-serif; color: #333; line-height: 1.8; max-width: 600px;">
<p>Dear <strong>{business_name}</strong>,</p>
<p>🎉 Exciting news! <strong>{sender_name}</strong> is launching an exclusive program for premium restaurants in <strong>{city}</strong>, and we'd love to include {business_name}!</p>
<p><strong>🎁 What you get (FREE for the first 3 months):</strong></p>
<ul style="color: #555;">
<li>Featured listing on our platform reaching 10,000+ foodies</li>
<li>Complete social media management</li>
<li>Professional food photography session</li>
<li>Monthly performance analytics report</li>
</ul>
<p>⚠️ <strong>Only 10 spots available</strong> in {city}. First come, first served!</p>
<p>Reply to this email to reserve your spot today.</p>
<p>Cheers,<br><strong>{sender_name}</strong></p>
</body></html>"""
    },
    "📞 Quick Intro": {
        "subject": "Quick intro — {sender_name} × {business_name}",
        "whatsapp": "Hi! 👋\n\nIs this {business_name}?\n\nI'm from {sender_name}. We help restaurants in {city} get more customers online.\n\nWould you have 2 minutes for a quick chat?\n\nThank you! 🙏",
        "email_body": """<html><body style="font-family: 'Segoe UI', Arial, sans-serif; color: #333; line-height: 1.8; max-width: 600px;">
<p>Hi <strong>{business_name}</strong> Team,</p>
<p>Quick intro — I'm from <strong>{sender_name}</strong>. We help restaurants and cafes in <strong>{city}</strong> attract more customers through digital marketing.</p>
<p>Would love to have a brief chat about how we can help {business_name} grow. Are you available for a quick call this week?</p>
<p>Thanks!<br><strong>{sender_name}</strong></p>
</body></html>"""
    },
    "🤖 Smart Builder": {
        "subject": "",
        "whatsapp": "",
        "email_body": ""
    }
}

# --- Smart Template Builder ---
TONE_OPTIONS = {
    "🙏 Friendly & Warm": {"greeting": "Namaste", "closing": "Would love to connect! 🙏", "style": "warm"},
    "💼 Professional": {"greeting": "Hello", "closing": "Looking forward to your response.", "style": "professional"},
    "⚡ Casual & Quick": {"greeting": "Hi", "closing": "Let me know! 😊", "style": "casual"},
    "🎯 Direct & Bold": {"greeting": "Hi", "closing": "Reply YES to get started! 🚀", "style": "direct"}
}

PURPOSE_OPTIONS = {
    "📣 Digital Marketing Services": "We help restaurants boost their online presence through social media, Google Maps optimization, and targeted ads",
    "🤝 Partnership / Collaboration": "We're looking to partner with top food businesses to create mutual growth opportunities",
    "🎁 Special Offer / Free Trial": "We're running an exclusive program with free benefits for select restaurants",
    "📸 Photography & Branding": "We offer professional food photography and branding services for restaurants",
    "📱 App / Platform Listing": "We're inviting top restaurants to list on our food discovery platform",
    "✍️ Custom (type below)": ""
}

BENEFIT_OPTIONS = [
    "📱 Social media marketing & management",
    "⭐ Google Maps & Zomato optimization",
    "🎯 Targeted local ad campaigns",
    "📸 Professional food photography",
    "📊 Analytics & performance reports",
    "🌐 Website design & development",
    "📋 Menu digitization & QR codes",
    "💬 WhatsApp Business setup",
    "📈 Swiggy/Zomato listing boost",
    "🎥 Video content & reels creation"
]

def build_smart_message(business_name, city, sender_name, category, tone_key, purpose_text, benefits, msg_type="whatsapp"):
    """Build a personalized outreach message from user selections."""
    tone = TONE_OPTIONS.get(tone_key, TONE_OPTIONS["🙏 Friendly & Warm"])
    benefits_text = "\n".join([f"• {b}" for b in benefits]) if benefits else "• Helping your business grow online"
    
    if msg_type == "whatsapp":
        if tone["style"] == "warm":
            msg = f"{tone['greeting']} {business_name}! 🙏\n\nI'm from {sender_name}, and I came across your {category.lower()} while exploring the food scene in {city}.\n\n{purpose_text}\n\nHere's what we can do for you:\n{benefits_text}\n\n{tone['closing']}\n\n— {sender_name} Team"
        elif tone["style"] == "professional":
            msg = f"{tone['greeting']} {business_name},\n\nI'm reaching out from {sender_name}. {purpose_text}\n\nOur services include:\n{benefits_text}\n\nWould you be available for a brief call this week?\n\n{tone['closing']}\n{sender_name}"
        elif tone["style"] == "casual":
            msg = f"{tone['greeting']} {business_name}! 👋\n\n{purpose_text}\n\nQuick overview:\n{benefits_text}\n\nInterested? Just reply and we'll set things up!\n\n{tone['closing']}\n— {sender_name}"
        else:  # direct
            msg = f"{tone['greeting']} {business_name}!\n\n{purpose_text}\n\nWhat you get:\n{benefits_text}\n\nThis is available for select {category.lower()}s in {city} only.\n\n{tone['closing']}\n— {sender_name}"
        return msg
    else:
        benefits_lines = "\n".join([f"  - {b}" for b in benefits]) if benefits else "  - Helping your business grow online"
        email_text = f"""{tone['greeting']} {business_name} Team,

I hope you're doing well! I'm reaching out from {sender_name}.

{purpose_text}

Here's how we can help {business_name}:
{benefits_lines}

Would you be open to a quick chat this week to discuss how we can work together?

{tone['closing']}

Best regards,
{sender_name}"""
        return email_text

def plain_text_to_html_email(text, sender_name=""):
    """Convert plain text email to styled HTML email."""
    lines = text.strip().split("\n")
    html_parts = []
    in_list = False
    for line in lines:
        stripped = line.strip()
        if not stripped:
            if in_list:
                html_parts.append("</ul>")
                in_list = False
            html_parts.append("<br>")
        elif stripped.startswith(("- ", "• ", "* ", "✅ ", "📱", "⭐", "🎯", "📸", "📊", "🌐", "📋", "💬", "📈", "🎥")):
            if not in_list:
                html_parts.append("<ul style='color: #555; margin: 10px 0;'>")
                in_list = True
            clean = stripped.lstrip("-•* ")
            html_parts.append(f"  <li>{clean}</li>")
        else:
            if in_list:
                html_parts.append("</ul>")
                in_list = False
            html_parts.append(f"<p>{stripped}</p>")
    if in_list:
        html_parts.append("</ul>")
    
    body = "\n".join(html_parts)
    return f"""<html><body style="font-family: 'Segoe UI', Arial, sans-serif; color: #333; line-height: 1.8; max-width: 600px; margin: 0 auto;">
{body}
</body></html>"""

# ==========================================
# OUTREACH HELPER FUNCTIONS
# ==========================================
def discover_email_address(business_name, city):
    """Attempt to find email address via web search."""
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(f'{business_name} {city} email contact', max_results=3))
        page_text = " ".join([res.get('body', '') + " " + res.get('href', '') for res in results])
        email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        emails = re.findall(email_pattern, page_text)
        junk_domains = ['sentry.io', 'example.com', 'test.com', 'email.com', 'wixpress.com', 'googleapis.com', 'schema.org', 'w3.org']
        valid_emails = [e for e in emails if not any(j in e.lower() for j in junk_domains)]
        return valid_emails[0] if valid_emails else "N/A"
    except Exception:
        return "N/A"

def send_email_smtp(to_email, subject, html_body, sender_email, sender_name, app_password):
    """Send an HTML email via Gmail SMTP."""
    try:
        msg = MIMEMultipart('alternative')
        msg['From'] = f"{sender_name} <{sender_email}>"
        msg['To'] = to_email
        msg['Subject'] = subject
        # Auto-convert plain text to HTML if needed
        if not html_body.strip().startswith('<'):
            html_body = plain_text_to_html_email(html_body, sender_name)
        msg.attach(MIMEText(html_body, 'html'))
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
            server.login(sender_email, app_password)
            server.send_message(msg)
        return True, "Sent successfully"
    except smtplib.SMTPAuthenticationError:
        return False, "Authentication failed. Check App Password."
    except smtplib.SMTPRecipientsRefused:
        return False, f"Recipient refused: {to_email}"
    except Exception as e:
        return False, str(e)

def generate_outreach_wa_link(phone, message):
    """Generate wa.me link with pre-filled message."""
    clean_num = re.sub(r'\D', '', phone)
    if len(clean_num) == 10: clean_num = "91" + clean_num
    elif len(clean_num) > 10 and clean_num.startswith("0"): clean_num = "91" + clean_num[1:]
    encoded_msg = urllib.parse.quote(message)
    return f"https://wa.me/{clean_num}?text={encoded_msg}"

def save_outreach_log_to_drive(service, log_data, city, folder_id):
    """Save outreach activity log to Google Drive."""
    if not service: return None
    try:
        file_name = f"outreach_log_{city}.csv"
        log_df = pd.DataFrame(log_data)
        query = f"name='{file_name}' and '{folder_id}' in parents and trashed=false"
        results = service.files().list(q=query, spaces='drive', fields='files(id)').execute()
        items = results.get('files', [])
        csv_data = log_df.to_csv(index=False).encode('utf-8')
        media = MediaIoBaseUpload(BytesIO(csv_data), mimetype='text/csv', resumable=True)
        if items:
            service.files().update(fileId=items[0]['id'], media_body=media).execute()
        else:
            file_metadata = {'name': file_name, 'parents': [folder_id]}
            service.files().create(body=file_metadata, media_body=media, fields='id').execute()
        return True
    except Exception:
        return False

# ==========================================
# CORE ENGINES: GOOGLE PLACES & OSM FREE
# ==========================================
def fetch_from_google_places(city, state, selected_categories, max_leads):
    url = "https://places.googleapis.com/v1/places:searchText"
    # Added places.rating to the FieldMask criteria
    headers = {"Content-Type": "application/json", "X-Goog-Api-Key": MAPS_API_KEY, "X-Goog-FieldMask": "places.displayName.text,places.formattedAddress,places.nationalPhoneNumber,places.googleMapsUri,places.rating,nextPageToken"}
    all_records = []
    progress_text = "Establishing uplink to Google API..."
    my_bar = st.progress(0, text=progress_text)
    total_cats = len(selected_categories)
    # Calculate per-category limit to avoid over-fetching
    per_cat_limit = max(1, max_leads // max(1, total_cats)) + 5  # small buffer for dedup

    for i, category in enumerate(selected_categories):
        if len(all_records) >= max_leads: break
        my_bar.progress((i) / total_cats, text=f"Scanning Sector: {category}...")
        remaining = max_leads - len(all_records)
        # Limit results per API request (Google Places max is 20)
        request_limit = min(remaining, 20)
        payload = {"textQuery": f"{category} in {city}, {state}, India", "languageCode": "en", "maxResultCount": request_limit}
        page_token = ""
        while True:
            if page_token: payload["pageToken"] = page_token
            response = requests.post(url, headers=headers, json=payload)
            if response.status_code != 200: 
                st.error(f"🔴 Google API Error Code: {response.status_code}\nDetails: {response.text}")
                break 
            data = response.json()
            for place in data.get("places", []):
                if len(all_records) >= max_leads: break
                phone = place.get("nationalPhoneNumber", "N/A")
                if phone == "N/A": continue
                all_records.append({
                    "Business Name": place.get("displayName", {}).get("text", "Unknown"),
                    "Category": category, 
                    "Rating": place.get("rating", "N/A"),
                    "Address": place.get("formattedAddress", "N/A"),
                    "Phone": phone, "WhatsApp": format_whatsapp_link(phone),
                    "Google Maps Link": place.get("googleMapsUri", "N/A")
                })
            if len(all_records) >= max_leads: break
            page_token = data.get("nextPageToken")
            if not page_token: break
            time.sleep(1)
    my_bar.empty()
    return all_records[:max_leads]

def fetch_from_osm_bulk(city, state, selected_categories, max_leads):
    osm_city_translation = {"Gurugram": "Gurgaon", "New Delhi": "New Delhi", "Delhi": "Delhi", "Mumbai City": "Mumbai", "Patna": "Patna"}
    search_city_name = osm_city_translation.get(city, city)
    
    lookup_name = search_city_name.replace(" City", "").strip()
    lat, lon = CITY_COORDS_DB.get(lookup_name, (None, None))
    
    # Auto-fetch coordinates if not in DB
    if not lat:
        try:
            res = requests.get(f"https://nominatim.openstreetmap.org/search?city={city}&state={state}&country=India&format=json&limit=1", headers={"User-Agent": OSM_USER_AGENT}, timeout=10)
            if res.status_code == 200 and res.json():
                lat, lon = float(res.json()[0]['lat']), float(res.json()[0]['lon'])
        except Exception: pass

    unique_tags = list(set([OSM_TAG_MAPPING[c] for c in selected_categories if c in OSM_TAG_MAPPING]))
    radius = 10000 # 10km radius for blazing fast speed and avoiding 504 Timeouts
    
    # 🔥 SUPER OPTIMIZED OVERPASS QUERY (nwr = node, way, relation combined) - Prevent Timeouts
    if lat and lon:
        query_parts = "".join([f'nwr["{k}"="{v}"](around:{radius},{lat},{lon});' for k, v in unique_tags])
        query = f'[out:json][timeout:180];({query_parts});out center;'
    else:
        query_parts = "".join([f'nwr["{k}"="{v}"](area.searchArea);' for k, v in unique_tags])
        query = f'[out:json][timeout:180];area["name"="{search_city_name}"]->.searchArea;({query_parts});out center;'

    osm_fetched_elements = []
    last_error_msg = "Unknown Error"
    
    for url in OVERPASS_ENDPOINTS:
        try:
            res = requests.post(url, data={"data": query}, headers={"User-Agent": OSM_USER_AGENT}, timeout=90)
            if res.status_code == 200:
                data = res.json()
                if data.get("elements"):
                    osm_fetched_elements = data.get("elements", [])
                    break
                else: last_error_msg = f"No data found in {city}."
            elif res.status_code == 429: 
                last_error_msg = "OSM Server Rate Limited. Too many requests."
                time.sleep(2)
            else: last_error_msg = f"OSM Error {res.status_code}"
        except Exception as e:
            last_error_msg = f"Timeout/Connection Error: {str(e)}"
            continue

    if not osm_fetched_elements:
        st.error(f"🔴 **OSM ENGINE FAILED:** {last_error_msg}\n\n*Try selecting fewer 'Target Sectors' (e.g. only Restaurants) or use Google API Pro.*")
        return []

    osm_fetched_elements = osm_fetched_elements[:max_leads]
    all_records = []
    my_bar = st.progress(0, text="Establishing uplink to OSM Servers...")
    total_elements = len(osm_fetched_elements)

    for i, el in enumerate(osm_fetched_elements):
        my_bar.progress((i + 1) / total_elements, text=f"Processing target {i+1} of {total_elements}...")
        tags = el.get("tags", {})
        cat_type = tags.get("amenity", tags.get("tourism", "Establishment")).title()
        b_name = tags.get("name", f"Premium {cat_type}")
        
        phone = tags.get("phone", "N/A")
        # Web scraper temporarily disabled for maximum speed
        # if phone == "N/A" and total_elements <= 30: 
        #     phone = backup_web_scraper(b_name, city)
            
        search_query = urllib.parse.quote_plus(f"{b_name} {city}")
        all_records.append({
            "Business Name": b_name, "Category": cat_type,
            "Rating": "N/A", # Defaulting to N/A for raw map components
            "Address": tags.get("addr:street", f"Local Area, {city}"),
            "Phone": phone, "WhatsApp": format_whatsapp_link(phone),
            "Google Maps Link": f"https://www.google.com/search?q={search_query}"
        })
    my_bar.empty()
    return all_records

# ==========================================
# UI & APPLICATION LAYOUT
# ==========================================
with st.sidebar:
    st.markdown("<h2 style='font-family: Orbitron; color: #00f2fe;'>☁️ CLOUD VAULT</h2>", unsafe_allow_html=True)
    drive_service = connect_google_drive()
    if drive_service: 
        st.markdown("<div class='status-badge'>🟢 SYSTEM ONLINE</div><br><br>", unsafe_allow_html=True)
        st.link_button("📂 ACCESS ROOT DIRECTORY", f"https://drive.google.com/drive/folders/{DRIVE_FOLDER_ID}", use_container_width=True)
        st.markdown("<hr>", unsafe_allow_html=True)
        st.markdown("<h4 style='color:#8b9bb4;'>📜 DATA ARCHIVES</h4>", unsafe_allow_html=True)
        recent_files = fetch_vault_history(drive_service, DRIVE_FOLDER_ID)
        if recent_files:
            file_dict = {f['name']: f.get('webViewLink', f"https://drive.google.com/file/d/{f['id']}/view") for f in recent_files}
            selected_file = st.selectbox("Select Archive File:", ["-- Initialize File --"] + list(file_dict.keys()))
            if selected_file != "-- Initialize File --":
                st.link_button(label=f"👁️ DECRYPT {selected_file}", url=file_dict[selected_file], use_container_width=True)
        else: st.info("Archive empty. No logs found.")
    else: st.markdown("<div class='status-badge' style='color:#ef4444; border-color:#ef4444; background:rgba(239, 68, 68, 0.1)'>🔴 SYSTEM OFFLINE</div>", unsafe_allow_html=True)

st.markdown("<div class='cyber-title'>DINE FINDER</div>", unsafe_allow_html=True)
st.markdown("<div class='cyber-subtitle'>Restaurant, Cafe & Dhaba Search Bot // v1.0</div>", unsafe_allow_html=True)

st.markdown("<div class='glass-panel'>", unsafe_allow_html=True)
st.markdown("<h4 style='color:#00f2fe; margin-bottom: 20px;'>⚙️ ENGINE PROTOCOL</h4>", unsafe_allow_html=True)
scraper_engine = st.radio("Select Scraper Engine Mode", ["Google API Pro (Highly Accurate + Auto-Phone)", "OSM Free Bulk Engine (Huge Number of Leads + Verification Link)"], horizontal=True, label_visibility="collapsed")
st.markdown("<hr>", unsafe_allow_html=True)
st.markdown("<h4 style='color:#00f2fe; margin-bottom: 20px;'>📍 TARGET COORDINATES</h4>", unsafe_allow_html=True)

ctrl_c1, ctrl_c2 = st.columns([1, 1])
with ctrl_c1: selected_state = st.selectbox("Select State", ["Select State..."] + list(LOCATION_MATRIX.keys()))
with ctrl_c2:
    city_options = ["Select City..."] + LOCATION_MATRIX[selected_state] if selected_state != "Select State..." else ["Select City..."]
    selected_city = st.selectbox("Target City", city_options)

st.markdown("<br>", unsafe_allow_html=True)
selected_categories = st.multiselect("🏷️ TARGET SECTORS", SEARCH_CATEGORIES, default=["Restaurants"])
st.markdown("<hr>", unsafe_allow_html=True)
st.markdown("<h4 style='color:#00f2fe;'>⚡ EXTRACTION VOLUME</h4>", unsafe_allow_html=True)
max_leads = st.slider("Target Lead Count", min_value=10, max_value=500, value=100, step=10, label_visibility="collapsed", key="max_leads_slider")
st.markdown("</div>", unsafe_allow_html=True)

if st.button("🚀 INITIATE EXTRACTION PROTOCOL"):
    if selected_state == "Select State..." or selected_city == "Select City...":
        st.error("⚠️ Error: Target coordinates not set. Please select a valid State and City.")
    elif not selected_categories:
        st.warning("⚠️ Error: No target sectors selected.")
    else:
        engine_key = "google" if "Google" in scraper_engine else "osm"
        st.session_state.raw_df = None # Reset previous data
        # Store the requested lead count at extraction time
        target_count = int(max_leads)
        
        with st.spinner("Initializing selected scraper engine pipeline..."):
            if engine_key == "google":
                all_records = fetch_from_google_places(selected_city, selected_state, selected_categories, target_count)
            else:
                all_records = fetch_from_osm_bulk(selected_city, selected_state, selected_categories, target_count)
            
            # Hard cap: never return more than the user requested
            all_records = all_records[:target_count]
            
            if all_records:
                df = pd.DataFrame(all_records)
                df = df.drop_duplicates(subset=["Business Name"]).reset_index(drop=True)
                # Final enforcement of extraction volume limit
                df = df.head(target_count)
                st.session_state.raw_df = df
                st.session_state.current_city = selected_city
                st.success(f"✅ Extraction Successful: Retrieved {len(st.session_state.raw_df)} high-value targets.")
                
                if drive_service:
                    with st.spinner(f"Syncing data matrix to secure cloud vault..."):
                        res = update_or_create_drive_file(drive_service, st.session_state.raw_df, selected_city, DRIVE_FOLDER_ID, engine_key)
                        if res: st.success(f"☁️ Vault Sync Complete: {res}")
            else:
                pass 

if st.session_state.raw_df is not None and not st.session_state.raw_df.empty:
    display_df = st.session_state.raw_df
    engine_key = "google" if "Google" in scraper_engine else "osm"
    
    st.markdown("<br><h3 style='color:#92FE9D; font-family:Orbitron;'>📊 ACQUIRED TARGET DATA</h3>", unsafe_allow_html=True)
    col1, col2 = st.columns([1, 3])
    with col1: st.download_button("💾 DOWNLOAD OFFLINE BACKUP", display_df.to_csv(index=False).encode('utf-8'), f"backup_{engine_key}_{st.session_state.current_city}.csv", "text/csv")
    
    st.markdown("<div style='border: 1px solid rgba(0, 242, 254, 0.3); border-radius: 12px; overflow: hidden; box-shadow: 0 0 20px rgba(0,242,254,0.1); padding: 5px; background: rgba(0,0,0,0.4);'>", unsafe_allow_html=True)
    st.dataframe(display_df, use_container_width=True, height=500, hide_index=True, column_config={"WhatsApp": st.column_config.LinkColumn("💬 COMMS", display_text="Open WhatsApp"), "Google Maps Link": st.column_config.LinkColumn("📍 INTEL", display_text="View Intel/Map")})
    st.markdown("</div>", unsafe_allow_html=True)

    # ==========================================
    # 📡 SMART OUTREACH COMMAND CENTER
    # ==========================================
    st.markdown("<br><br>", unsafe_allow_html=True)
    st.markdown("""
    <div style='text-align:center; margin-bottom: 30px;'>
        <h2 style='font-family: Orbitron, sans-serif; font-weight: 900; background: linear-gradient(90deg, #f093fb 0%, #f5576c 50%, #f093fb 100%); background-size: 200% auto; -webkit-background-clip: text; -webkit-text-fill-color: transparent; animation: shine 3s linear infinite; letter-spacing: 3px; text-transform: uppercase;'>📡 SMART OUTREACH</h2>
        <p style='color: #8b9bb4; font-family: Orbitron, sans-serif; font-size: 0.8rem; letter-spacing: 2px; text-transform: uppercase;'>COMMAND CENTER // WHATSAPP & EMAIL OPS</p>
    </div>
    """, unsafe_allow_html=True)

    # --- Outreach Configuration Panel ---
    st.markdown("<div class='glass-panel'>", unsafe_allow_html=True)
    st.markdown("<h4 style='color:#f093fb; margin-bottom: 15px;'>🎯 OUTREACH CONFIGURATION</h4>", unsafe_allow_html=True)

    config_c1, config_c2 = st.columns(2)
    with config_c1:
        sender_name = st.text_input("🏢 Your Brand / Company Name", value="IOTA Digital Solutions", key="sender_name_input")
    with config_c2:
        city_context = st.session_state.get("current_city", "your city")
        st.markdown(f"<br><div style='padding:10px; background:rgba(0,242,254,0.05); border:1px solid rgba(0,242,254,0.2); border-radius:8px;'><span style='color:#8b9bb4;'>📍 Target City:</span> <strong style='color:#00f2fe;'>{city_context}</strong></div>", unsafe_allow_html=True)

    # Template selection
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("<h5 style='color:#00f2fe;'>📝 MESSAGE TEMPLATE</h5>", unsafe_allow_html=True)
    template_names = list(OUTREACH_TEMPLATES.keys())
    template_choice = st.radio("Select Template", template_names, horizontal=True, label_visibility="collapsed")
    selected_template = OUTREACH_TEMPLATES[template_choice]
    is_ai_template = (template_choice == "🤖 Smart Builder")

    # Smart Template Builder
    if is_ai_template:
        st.markdown("<div style='background:rgba(139,92,246,0.08); border:1px solid rgba(139,92,246,0.3); border-radius:12px; padding:20px; margin: 15px 0;'>", unsafe_allow_html=True)
        st.markdown("<h5 style='color:#8b5cf6;'>🤖 Smart Message Builder</h5>", unsafe_allow_html=True)
        st.markdown("<p style='color:#8b9bb4; font-size:0.85rem;'>Pick your tone, purpose, and key benefits — we'll generate a personalized message instantly.</p>", unsafe_allow_html=True)

        # Tone selection
        sb_tone = st.radio("💬 Message Tone", list(TONE_OPTIONS.keys()), horizontal=True, key="sb_tone", label_visibility="collapsed")

        # Purpose selection
        sb_purpose_key = st.selectbox("🎯 Purpose of Outreach", list(PURPOSE_OPTIONS.keys()), key="sb_purpose")
        if sb_purpose_key == "✍️ Custom (type below)":
            sb_purpose_text = st.text_input("Describe your purpose", value="We help restaurants grow their online presence", key="sb_custom_purpose")
        else:
            sb_purpose_text = PURPOSE_OPTIONS[sb_purpose_key]

        # Benefits selection
        sb_benefits = st.multiselect("✨ Key Benefits to Highlight", BENEFIT_OPTIONS, default=BENEFIT_OPTIONS[:3], key="sb_benefits")

        # Generate preview
        sample_biz = display_df.iloc[0]["Business Name"] if len(display_df) > 0 else "Sample Restaurant"
        sample_cat = display_df.iloc[0].get("Category", "Restaurant") if len(display_df) > 0 else "Restaurant"

        wa_preview = build_smart_message(sample_biz, city_context, sender_name, sample_cat, sb_tone, sb_purpose_text, sb_benefits, "whatsapp")
        email_preview = build_smart_message(sample_biz, city_context, sender_name, sample_cat, sb_tone, sb_purpose_text, sb_benefits, "email")

        st.markdown("<hr style='border-color: rgba(139,92,246,0.2);'>", unsafe_allow_html=True)
        preview_tab_wa, preview_tab_email = st.tabs(["📱 WhatsApp Preview", "📧 Email Preview"])
        with preview_tab_wa:
            st.markdown(f"<div style='background: rgba(0,0,0,0.5); border: 1px solid rgba(37, 211, 102, 0.4); border-radius: 12px; padding: 20px; color: #e0e0e0; white-space: pre-wrap; line-height: 1.6; font-size: 0.9rem;'>{wa_preview}</div>", unsafe_allow_html=True)
        with preview_tab_email:
            st.markdown(f"<div style='background: rgba(255,255,255,0.95); border: 1px solid #ddd; border-radius: 12px; padding: 20px; color: #333; white-space: pre-wrap; line-height: 1.6; font-size: 0.9rem;'>{email_preview}</div>", unsafe_allow_html=True)

        # Editable versions
        with st.expander("✏️ Edit Generated Messages", expanded=False):
            custom_wa_msg = st.text_area("WhatsApp Message", value=wa_preview, height=200, help="Variables: {business_name}, {sender_name}, {city}, {category}", key="sb_wa_edit")
            custom_email_subject = st.text_input("Email Subject", value=f"{sender_name} × {{business_name}} — {sb_purpose_key.split(' ', 1)[-1]}", key="sb_email_subj_edit")
            custom_email_body = st.text_area("Email Body (plain text)", value=email_preview, height=200, help="Write in plain text. Bullet points (- or •) will be auto-formatted.", key="sb_email_body_edit")
        
        # If expander not opened, use generated versions
        if "sb_wa_edit" not in st.session_state or not st.session_state.get("sb_wa_edit"):
            custom_wa_msg = wa_preview
            custom_email_subject = f"{sender_name} × {{business_name}} — {sb_purpose_key.split(' ', 1)[-1]}"
            custom_email_body = email_preview

        use_custom = True
        st.markdown("</div>", unsafe_allow_html=True)
    else:
        use_custom = False
        # Live preview for preset templates
        sample_biz = display_df.iloc[0]["Business Name"] if len(display_df) > 0 else "Sample Restaurant"
        preview_msg = selected_template["whatsapp"].format(business_name=sample_biz, sender_name=sender_name, city=city_context)

        with st.expander("👁️ LIVE MESSAGE PREVIEW", expanded=False):
            st.markdown(f"""
            <div style='background: rgba(0,0,0,0.6); border: 1px solid rgba(37, 211, 102, 0.4); border-radius: 12px; padding: 20px; font-family: sans-serif; color: #e0e0e0; white-space: pre-wrap; line-height: 1.6;'>{preview_msg}</div>
            """, unsafe_allow_html=True)

        # Custom template override
        use_custom = st.checkbox("✏️ Edit Template Before Sending", key="use_custom_template")
        if use_custom:
            custom_wa_msg = st.text_area("WhatsApp Message", value=selected_template["whatsapp"], height=200, help="Variables: {business_name}, {sender_name}, {city}, {category}", key="custom_wa_message")
            custom_email_subject = st.text_input("Email Subject", value=selected_template["subject"], key="custom_email_subject")
            custom_email_body = st.text_area("Email Body (plain text — auto-formatted to HTML)", value=selected_template["email_body"].replace('<html><body style="font-family: \'Segoe UI\', Arial, sans-serif; color: #333; line-height: 1.8; max-width: 600px;">','').replace('</body></html>','').replace('<p>','').replace('</p>','\n').replace('<ul style="color: #555;">','').replace('<ul>','').replace('</ul>','').replace('<li>','- ').replace('</li>','').replace('<br>','').replace('<strong>','').replace('</strong>','').replace('&amp;','&').strip(), height=200, help="Write plain text. Lines starting with - or • become bullet points.", key="custom_email_body")

    st.markdown("</div>", unsafe_allow_html=True)

    # --- Filter leads with valid contacts ---
    leads_with_phone = display_df[display_df["Phone"] != "N/A"].copy()
    total_leads = len(display_df)
    phoneable_leads = len(leads_with_phone)

    # --- Outreach Dashboard ---
    st.markdown("<div class='glass-panel'>", unsafe_allow_html=True)
    st.markdown("<h4 style='color:#00f2fe; margin-bottom: 15px;'>📊 OUTREACH DASHBOARD</h4>", unsafe_allow_html=True)

    wa_contacted = sum(1 for v in st.session_state.outreach_status.values() if v.get("whatsapp"))
    email_sent_count = sum(1 for v in st.session_state.outreach_status.values() if v.get("email"))
    total_contacted = len(st.session_state.outreach_status)
    pending_count = total_leads - total_contacted
    outreach_rate = int((total_contacted / total_leads) * 100) if total_leads > 0 else 0
    no_phone_count = total_leads - phoneable_leads

    dash_c1, dash_c2, dash_c3, dash_c4, dash_c5 = st.columns(5)
    with dash_c1:
        st.markdown(f"""<div style='text-align:center; padding: 15px; background: rgba(0,242,254,0.06); border: 1px solid rgba(0,242,254,0.3); border-radius: 12px;'>
            <div style='font-family:Orbitron; font-size: 2rem; color: #00f2fe; font-weight:700;'>{total_leads}</div>
            <div style='color: #8b9bb4; font-size: 0.7rem; letter-spacing: 1px; margin-top:4px;'>TOTAL LEADS</div>
            <div style='color: #5a6a7a; font-size: 0.65rem; margin-top:2px;'>📞 {phoneable_leads} with phone</div></div>""", unsafe_allow_html=True)
    with dash_c2:
        st.markdown(f"""<div style='text-align:center; padding: 15px; background: rgba(37,211,102,0.06); border: 1px solid rgba(37,211,102,0.3); border-radius: 12px;'>
            <div style='font-family:Orbitron; font-size: 2rem; color: #25d366; font-weight:700;'>{wa_contacted}</div>
            <div style='color: #8b9bb4; font-size: 0.7rem; letter-spacing: 1px; margin-top:4px;'>WHATSAPP</div>
            <div style='color: #5a6a7a; font-size: 0.65rem; margin-top:2px;'>of {phoneable_leads} reachable</div></div>""", unsafe_allow_html=True)
    with dash_c3:
        st.markdown(f"""<div style='text-align:center; padding: 15px; background: rgba(234,67,53,0.06); border: 1px solid rgba(234,67,53,0.3); border-radius: 12px;'>
            <div style='font-family:Orbitron; font-size: 2rem; color: #ea4335; font-weight:700;'>{email_sent_count}</div>
            <div style='color: #8b9bb4; font-size: 0.7rem; letter-spacing: 1px; margin-top:4px;'>EMAILS SENT</div>
            <div style='color: #5a6a7a; font-size: 0.65rem; margin-top:2px;'>{len(st.session_state.discovered_emails)} discovered</div></div>""", unsafe_allow_html=True)
    with dash_c4:
        st.markdown(f"""<div style='text-align:center; padding: 15px; background: rgba(251,188,4,0.06); border: 1px solid rgba(251,188,4,0.3); border-radius: 12px;'>
            <div style='font-family:Orbitron; font-size: 2rem; color: #fbbc04; font-weight:700;'>{pending_count}</div>
            <div style='color: #8b9bb4; font-size: 0.7rem; letter-spacing: 1px; margin-top:4px;'>PENDING</div>
            <div style='color: #5a6a7a; font-size: 0.65rem; margin-top:2px;'>{no_phone_count} no phone</div></div>""", unsafe_allow_html=True)
    with dash_c5:
        rate_color = "#10b981" if outreach_rate > 50 else ("#fbbc04" if outreach_rate > 20 else "#ef4444")
        st.markdown(f"""<div style='text-align:center; padding: 15px; background: rgba(16,185,129,0.06); border: 1px solid rgba(16,185,129,0.3); border-radius: 12px;'>
            <div style='font-family:Orbitron; font-size: 2rem; color: {rate_color}; font-weight:700;'>{outreach_rate}%</div>
            <div style='color: #8b9bb4; font-size: 0.7rem; letter-spacing: 1px; margin-top:4px;'>OUTREACH RATE</div>
            <div style='color: #5a6a7a; font-size: 0.65rem; margin-top:2px;'>{total_contacted}/{total_leads} reached</div></div>""", unsafe_allow_html=True)

    if total_leads > 0:
        progress_pct = min(total_contacted / total_leads, 1.0)
        st.markdown("<br>", unsafe_allow_html=True)
        st.progress(progress_pct, text=f"Campaign Progress: {total_contacted}/{total_leads} contacts reached ({outreach_rate}%)")

    st.markdown("</div>", unsafe_allow_html=True)

    # --- TABS: WhatsApp, Email, Log ---
    wa_tab, email_tab, log_tab = st.tabs(["💬 WHATSAPP OPS", "📧 EMAIL OPS", "📋 OUTREACH LOG"])

    # ========== WHATSAPP TAB ==========
    with wa_tab:
        st.markdown("<div class='glass-panel'>", unsafe_allow_html=True)
        st.markdown(f"<h4 style='color:#25d366;'>💬 WhatsApp Outreach</h4>", unsafe_allow_html=True)

        if phoneable_leads == 0:
            st.warning("⚠️ No leads with valid phone numbers found. Try using the **Google API Pro** engine for better phone number coverage.")
        else:
            # Outreach count header
            wa_done = sum(1 for v in st.session_state.outreach_status.values() if v.get("whatsapp"))
            wa_remaining = phoneable_leads - wa_done
            st.markdown(f"""
            <div style='display:flex; gap:15px; margin-bottom:20px;'>
                <div style='flex:1; text-align:center; padding:12px; background:rgba(37,211,102,0.08); border:1px solid rgba(37,211,102,0.3); border-radius:10px;'>
                    <span style='font-family:Orbitron; font-size:1.5rem; color:#25d366; font-weight:700;'>{phoneable_leads}</span>
                    <span style='color:#8b9bb4; font-size:0.75rem; display:block;'>REACHABLE</span>
                </div>
                <div style='flex:1; text-align:center; padding:12px; background:rgba(16,185,129,0.08); border:1px solid rgba(16,185,129,0.3); border-radius:10px;'>
                    <span style='font-family:Orbitron; font-size:1.5rem; color:#10b981; font-weight:700;'>{wa_done}</span>
                    <span style='color:#8b9bb4; font-size:0.75rem; display:block;'>CONTACTED</span>
                </div>
                <div style='flex:1; text-align:center; padding:12px; background:rgba(251,188,4,0.08); border:1px solid rgba(251,188,4,0.3); border-radius:10px;'>
                    <span style='font-family:Orbitron; font-size:1.5rem; color:#fbbc04; font-weight:700;'>{wa_remaining}</span>
                    <span style='color:#8b9bb4; font-size:0.75rem; display:block;'>REMAINING</span>
                </div>
            </div>""", unsafe_allow_html=True)

            # Filter: show all or only pending
            show_filter = st.radio("Show", ["All Contacts", "Pending Only", "Contacted Only"], horizontal=True, key="wa_filter", label_visibility="collapsed")

            filtered_leads = leads_with_phone.copy()
            if show_filter == "Pending Only":
                filtered_leads = filtered_leads[~filtered_leads["Business Name"].isin([k for k, v in st.session_state.outreach_status.items() if v.get("whatsapp")])]
            elif show_filter == "Contacted Only":
                filtered_leads = filtered_leads[filtered_leads["Business Name"].isin([k for k, v in st.session_state.outreach_status.items() if v.get("whatsapp")])]

            # --- Quick Custom Message ---
            st.markdown("<hr style='border-color: rgba(37,211,102,0.15);'>", unsafe_allow_html=True)
            use_quick_msg = st.checkbox("✏️ Type a quick custom message", key="wa_quick_custom_toggle")
            if use_quick_msg:
                st.markdown("<div style='background:rgba(37,211,102,0.05); border:1px solid rgba(37,211,102,0.2); border-radius:10px; padding:15px; margin-bottom:15px;'>", unsafe_allow_html=True)
                st.markdown("<p style='color:#25d366; font-size:0.85rem; margin-bottom:8px;'>💬 This message will be used for all contacts below. Use <code>{business_name}</code> to auto-fill the restaurant name.</p>", unsafe_allow_html=True)
                quick_wa_msg = st.text_area(
                    "Your custom WhatsApp message",
                    value=f"Hi {{business_name}}! 👋\n\nI'm from {sender_name}. We help restaurants in {city_context} grow their online presence.\n\nWould love to have a quick chat!\n\nThanks,\n{sender_name}",
                    height=150,
                    key="wa_quick_msg_input",
                    label_visibility="collapsed"
                )
                st.markdown("</div>", unsafe_allow_html=True)

            st.markdown(f"<p style='color:#5a6a7a; font-size:0.85rem;'>Showing {len(filtered_leads)} contacts</p>", unsafe_allow_html=True)

            # Contact list
            for count, (idx, row) in enumerate(filtered_leads.iterrows(), 1):
                biz_name = row["Business Name"]
                phone = row["Phone"]
                category = row.get("Category", "Restaurant")
                rating = row.get("Rating", "N/A")
                wa_sent = st.session_state.outreach_status.get(biz_name, {}).get("whatsapp", False)

                # Determine which message to use (quick custom > config custom > template)
                if use_quick_msg:
                    try:
                        msg = quick_wa_msg.format(business_name=biz_name, sender_name=sender_name, city=city_context, category=category)
                    except (KeyError, IndexError):
                        msg = quick_wa_msg
                elif use_custom:
                    try:
                        msg = custom_wa_msg.format(business_name=biz_name, sender_name=sender_name, city=city_context, category=category)
                    except (KeyError, IndexError):
                        msg = custom_wa_msg
                else:
                    msg = selected_template["whatsapp"].format(business_name=biz_name, sender_name=sender_name, city=city_context)
                wa_link = generate_outreach_wa_link(phone, msg)

                # Styled contact row
                status_badge = "<span style='color:#10b981; font-size:0.75rem;'>✅ Sent</span>" if wa_sent else "<span style='color:#fbbc04; font-size:0.75rem;'>⏳ Pending</span>"
                rating_display = f"⭐ {rating}" if rating != "N/A" else ""
                st.markdown(f"""
                <div style='display:flex; align-items:center; justify-content:space-between; padding:10px 15px; margin:4px 0; background:rgba(255,255,255,0.03); border:1px solid rgba(255,255,255,0.06); border-radius:8px;'>
                    <div style='flex:3;'>
                        <span style='color:#6b7280; font-size:0.75rem; margin-right:8px;'>#{count}</span>
                        <strong style='color:#e0e0e0;'>{biz_name}</strong>
                        <span style='color:#5a6a7a; font-size:0.75rem; margin-left:8px;'>{category} {rating_display}</span>
                    </div>
                    <div style='flex:1; text-align:center;'><code style='color:#8b9bb4; font-size:0.8rem;'>{phone}</code></div>
                    <div style='flex:1; text-align:right;'>{status_badge}</div>
                </div>""", unsafe_allow_html=True)

                bc1, bc2 = st.columns([1, 1])
                with bc1:
                    st.link_button(f"💬 Message {biz_name}", wa_link, use_container_width=True)
                with bc2:
                    if not wa_sent:
                        if st.button(f"✅ Mark as Contacted", key=f"mark_wa_{idx}", use_container_width=True):
                            if biz_name not in st.session_state.outreach_status:
                                st.session_state.outreach_status[biz_name] = {}
                            st.session_state.outreach_status[biz_name]["whatsapp"] = True
                            st.session_state.outreach_status[biz_name]["wa_time"] = datetime.now().strftime("%Y-%m-%d %H:%M")
                            st.session_state.outreach_log.append({"Business": biz_name, "Channel": "WhatsApp", "Contact": phone, "Status": "Contacted", "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
                            st.rerun()
                    else:
                        st.markdown(f"<div style='padding:8px; text-align:center; color:#5a6a7a; font-size:0.8rem;'>✅ Done at {st.session_state.outreach_status[biz_name].get('wa_time','')}</div>", unsafe_allow_html=True)

        st.markdown("</div>", unsafe_allow_html=True)

    # ========== EMAIL TAB ==========
    with email_tab:
        st.markdown("<div class='glass-panel'>", unsafe_allow_html=True)
        st.markdown("<h4 style='color:#ea4335;'>📧 Email Outreach Operations</h4>", unsafe_allow_html=True)

        # Email SMTP Configuration
        st.markdown("<h5 style='color:#00f2fe;'>⚙️ Email Server Configuration</h5>", unsafe_allow_html=True)

        email_c1, email_c2 = st.columns(2)
        with email_c1:
            default_email = ""
            try: default_email = st.secrets["email"]["sender_email"]
            except Exception: pass
            email_sender = st.text_input("📧 Gmail Address", value=default_email, key="email_sender_input")
        with email_c2:
            default_pwd = ""
            try: default_pwd = st.secrets["email"]["app_password"]
            except Exception: pass
            email_app_pwd = st.text_input("🔑 Gmail App Password", value=default_pwd, key="email_pwd_input", type="password")

        email_configured = bool(email_sender and email_app_pwd)

        if not email_configured:
            st.warning("""⚠️ **Email Setup Required**

To send emails, enter your Gmail address and App Password above.

**How to get an App Password:**
1. Go to [Google Account → App Passwords](https://myaccount.google.com/apppasswords)
2. Generate a new App Password for 'Mail'
3. Copy the 16-character password and paste it above""")

        st.markdown("<hr>", unsafe_allow_html=True)

        # Email Discovery
        st.markdown("<h5 style='color:#00f2fe;'>🔍 Email Discovery Engine</h5>", unsafe_allow_html=True)
        st.info("💡 Auto-discover email addresses for your leads using intelligent web search.")

        disc_c1, disc_c2 = st.columns(2)
        with disc_c1:
            disc_limit = st.number_input("Leads to scan for emails", min_value=1, max_value=min(50, len(display_df)), value=min(10, len(display_df)), key="disc_limit")

        if st.button("🔍 DISCOVER EMAILS", key="discover_emails_btn", use_container_width=True):
            disc_bar = st.progress(0, text="Initializing email discovery engine...")
            scan_df = display_df.head(disc_limit)
            found_count = 0
            for i, (idx, row) in enumerate(scan_df.iterrows()):
                disc_bar.progress((i + 1) / len(scan_df), text=f"Scanning: {row['Business Name']}...")
                biz_name = row["Business Name"]
                if biz_name not in st.session_state.discovered_emails:
                    email_found = discover_email_address(biz_name, city_context)
                    st.session_state.discovered_emails[biz_name] = email_found
                    if email_found != "N/A":
                        found_count += 1
                    time.sleep(0.5)
            disc_bar.empty()
            st.success(f"✅ Discovery complete! Found {found_count} email addresses out of {len(scan_df)} scanned.")
            st.rerun()

        # Show discovered emails
        discovered_with_email = {k: v for k, v in st.session_state.discovered_emails.items() if v != "N/A"}
        if discovered_with_email:
            st.markdown(f"<h5 style='color:#10b981;'>📬 {len(discovered_with_email)} Email Addresses Discovered</h5>", unsafe_allow_html=True)

            email_status_df = pd.DataFrame([
                {"Business": k, "Email": v, "Status": "✅ Sent" if st.session_state.outreach_status.get(k, {}).get("email") else "⏳ Pending"}
                for k, v in discovered_with_email.items()
            ])
            st.dataframe(email_status_df, use_container_width=True, hide_index=True)

            st.markdown("<hr>", unsafe_allow_html=True)

            # Bulk email send
            if email_configured:
                st.markdown("<h5 style='color:#f093fb;'>📤 Bulk Email Send</h5>", unsafe_allow_html=True)

                pending_emails = {k: v for k, v in discovered_with_email.items() if not st.session_state.outreach_status.get(k, {}).get("email")}

                if not pending_emails:
                    st.success("🎉 All discovered emails have been contacted!")
                else:
                    email_send_limit = st.number_input("Emails to send", min_value=1, max_value=len(pending_emails), value=min(5, len(pending_emails)), key="email_send_limit")

                    if st.button("📤 SEND BULK EMAILS", key="send_bulk_email_btn", use_container_width=True):
                        send_bar = st.progress(0, text="Initializing email pipeline...")
                        sent_ok = 0
                        sent_fail = 0
                        send_list = list(pending_emails.items())[:email_send_limit]

                        for i, (biz_name, to_email) in enumerate(send_list):
                            send_bar.progress((i + 1) / len(send_list), text=f"Sending to: {biz_name}...")

                            if use_custom:
                                subj = custom_email_subject.format(business_name=biz_name, city=city_context, sender_name=sender_name)
                                body = custom_email_body.format(business_name=biz_name, city=city_context, sender_name=sender_name)
                            else:
                                subj = selected_template["subject"].format(business_name=biz_name, city=city_context, sender_name=sender_name)
                                body = selected_template["email_body"].format(business_name=biz_name, city=city_context, sender_name=sender_name)

                            success, msg_result = send_email_smtp(to_email, subj, body, email_sender, sender_name, email_app_pwd)

                            if success:
                                sent_ok += 1
                                if biz_name not in st.session_state.outreach_status:
                                    st.session_state.outreach_status[biz_name] = {}
                                st.session_state.outreach_status[biz_name]["email"] = True
                                st.session_state.outreach_status[biz_name]["email_time"] = datetime.now().strftime("%Y-%m-%d %H:%M")
                            else:
                                sent_fail += 1

                            st.session_state.outreach_log.append({"Business": biz_name, "Channel": "Email", "Contact": to_email, "Status": f"Sent ✅" if success else f"Failed ❌: {msg_result}", "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
                            time.sleep(1.5)  # Gmail rate limit safety

                        send_bar.empty()
                        st.success(f"✅ Email campaign complete! Sent: {sent_ok} | Failed: {sent_fail}")
                        st.rerun()
            else:
                st.info("⬆️ Configure your Gmail credentials above to enable bulk email sending.")
        else:
            if st.session_state.discovered_emails:
                st.info("🔍 No email addresses found yet. Try scanning more leads or different categories.")

        st.markdown("</div>", unsafe_allow_html=True)

    # ========== OUTREACH LOG TAB ==========
    with log_tab:
        st.markdown("<div class='glass-panel'>", unsafe_allow_html=True)
        st.markdown("<h4 style='color:#fbbc04;'>📋 Outreach Activity Log</h4>", unsafe_allow_html=True)

        if st.session_state.outreach_log:
            log_df = pd.DataFrame(st.session_state.outreach_log)
            st.dataframe(log_df, use_container_width=True, hide_index=True, height=400)

            log_c1, log_c2, log_c3 = st.columns(3)
            with log_c1:
                st.download_button("💾 EXPORT LOG", log_df.to_csv(index=False).encode('utf-8'), f"outreach_log_{city_context}.csv", "text/csv", key="download_log", use_container_width=True)
            with log_c2:
                if drive_service:
                    if st.button("☁️ SYNC LOG TO DRIVE", key="sync_log_drive", use_container_width=True):
                        result = save_outreach_log_to_drive(drive_service, st.session_state.outreach_log, city_context, DRIVE_FOLDER_ID)
                        if result:
                            st.success("☁️ Outreach log synced to Cloud Vault!")
                        else:
                            st.error("Failed to sync log to Drive.")
            with log_c3:
                if st.button("🗑️ CLEAR LOG", key="clear_log", use_container_width=True):
                    st.session_state.outreach_log = []
                    st.session_state.outreach_status = {}
                    st.session_state.discovered_emails = {}
                    st.rerun()
        else:
            st.info("📭 No outreach activity recorded yet. Start contacting leads to see the log here!")

        st.markdown("</div>", unsafe_allow_html=True)

    # --- Export with outreach status ---
    if st.session_state.outreach_status:
        st.markdown("<br>", unsafe_allow_html=True)
        export_df = display_df.copy()
        export_df["Outreach Status"] = export_df["Business Name"].apply(
            lambda x: ", ".join(filter(None, [
                f"✅ WA ({st.session_state.outreach_status[x].get('wa_time', '')})" if st.session_state.outreach_status.get(x, {}).get("whatsapp") else "",
                f"📧 Email ({st.session_state.outreach_status[x].get('email_time', '')})" if st.session_state.outreach_status.get(x, {}).get("email") else ""
            ])) if x in st.session_state.outreach_status else "⏳ Pending"
        )
        st.download_button("📊 EXPORT FULL REPORT WITH OUTREACH STATUS", export_df.to_csv(index=False).encode('utf-8'), f"full_report_{city_context}.csv", "text/csv", key="download_full_report", use_container_width=True)
