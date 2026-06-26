import streamlit as st
import pandas as pd
import requests
import re
import time
import urllib.parse
import os
from datetime import datetime
from io import BytesIO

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

DRIVE_FOLDER_ID = st.secrets["google"]["driver_id"]

# Expanded Indian States and Cities Coverage
LOCATION_MATRIX = {
    "Andhra Pradesh": ["Visakhapatnam", "Vijayawada", "Guntur", "Nellore", "Tirupati", "Kakinada"],
    "Bihar": ["Patna", "Gaya", "Muzaffarpur", "Bhagalpur", "Darbhanga", "Purnia"],
    "Delhi": ["Delhi", "New Delhi", "Dwarka", "Rohini"],
    "Gujarat": ["Ahmedabad", "Surat", "Vadodara", "Rajkot", "Bhavnagar", "Gandhinagar"],
    "Haryana": ["Gurugram", "Faridabad", "Panipat", "Ambala", "Rohtak", "Hisar", "Panchkula"],
    "Karnataka": ["Bengaluru", "Mysuru", "Hubballi", "Mangaluru", "Belagavi", "Davanagere"],
    "Kerala": ["Kochi", "Thiruvananthapuram", "Kozhikode", "Thrissur", "Kollam", "Alappuzha"],
    "Madhya Pradesh": ["Indore", "Bhopal", "Jabalpur", "Gwalior", "Ujjain", "Sagar"],
    "Maharashtra": ["Mumbai City", "Pune", "Nagpur", "Thane", "Nashik", "Aurangabad", "Navi Mumbai", "Solapur"],
    "Punjab": ["Ludhiana", "Amritsar", "Jalandhar", "Patiala", "Bathinda", "Mohali"],
    "Rajasthan": ["Jaipur", "Jodhpur", "Kota", "Bikaner", "Udaipur", "Ajmer"],
    "Tamil Nadu": ["Chennai", "Coimbatore", "Madurai", "Tiruchirappalli", "Salem", "Tirunelveli", "Erode"],
    "Telangana": ["Hyderabad", "Warangal", "Nizamabad", "Khammam", "Karimnagar", "Ramagundam"],
    "Uttar Pradesh": ["Lucknow", "Kanpur", "Noida", "Ghaziabad", "Agra", "Varanasi", "Meerut", "Prayagraj", "Bareilly"],
    "West Bengal": ["Kolkata", "Howrah", "Asansol", "Siliguri", "Durgapur", "Bardhaman"]
}
# Keep the matrix sorted cleanly
LOCATION_MATRIX = {state: sorted(cities) for state, cities in sorted(LOCATION_MATRIX.items())}

SEARCH_CATEGORIES = [
    "Restaurants", "Cafes", "Fine Dining", "Fast Food", 
    "Dhabas", "Bars and Pubs", "Hotels with restaurants"
]

# ==========================================
# STREAMLIT CONFIG & STYLES
# ==========================================
st.set_page_config(page_title="LeadsVault Google Pro", page_icon="🌍", layout="wide")

if "raw_df" not in st.session_state:
    st.session_state.raw_df = None

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght=300;400;500;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
    .main-title { font-size: 38px; font-weight: 700; color: #0f172a; letter-spacing: -0.04em; }
    .brand-accent { background: linear-gradient(135deg, #10b981 0%, #059669 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
    .control-card { background: white; padding: 24px; border-radius: 14px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); border: 1px solid #e2e8f0; margin-bottom: 20px; }
    .stButton>button { background: linear-gradient(135deg, #10b981 0%, #059669 100%) !important; color: white !important; font-weight: 600 !important; border-radius: 8px !important; border: none !important; padding: 10px 24px !important; }
    
    /* Tab customizations */
    .stTabs [data-baseweb="tab-list"] {
        gap: 10px;
        background-color: #0b0f19;
        padding: 8px;
        border-radius: 12px;
        border: 1px solid #1e293b;
    }
    
    .stTabs [data-baseweb="tab"] {
        font-family: 'Inter', sans-serif !important;
        font-weight: 600 !important;
        color: #94a3b8 !important;
        background-color: transparent !important;
        border: none !important;
        padding: 10px 20px !important;
        border-radius: 8px !important;
        transition: all 0.3s !important;
    }
    
    .stTabs [data-baseweb="tab"]:hover {
        color: #38bdf8 !important;
        background-color: rgba(56, 189, 248, 0.1) !important;
    }
    
    .stTabs [aria-selected="true"] {
        color: #ffffff !important;
        background: linear-gradient(135deg, #1d4ed8 0%, #3b82f6 100%) !important;
        border: 1px solid #2563eb !important;
        box-shadow: 0 0 15px rgba(37, 99, 235, 0.3) !important;
    }

    /* Style inputs & action buttons under Smart Outreach Generator */
    div[data-testid="stLinkButton"] a,
    div[data-testid="stLinkButton"] a:hover,
    div[data-testid="stLinkButton"] a:active,
    div[data-baseweb="select"] > div,
    div[data-baseweb="input"] input,
    div[data-baseweb="textarea"] textarea,
    ul[role="listbox"],
    li[role="option"] {
        background-color: #ffffff !important;
        background: #ffffff !important;
        color: #000000 !important;
        border-color: #cccccc !important;
    }

    /* Keep target details visible */
    div[data-testid="stLinkButton"] a *,
    div[data-baseweb="input"] *,
    div[data-baseweb="textarea"] *,
    ul[role="listbox"] *,
    li[role="option"] * {
        color: #000000 !important;
        fill: #000000 !important;
    }

    /* Override link buttons in Smart Outreach to look white/rounded like the image */
    div[data-testid="stLinkButton"] a {
        background-color: #ffffff !important;
        color: #000000 !important;
        border-radius: 8px !important;
        border: 1px solid #cccccc !important;
        font-weight: 600 !important;
        padding: 10px 24px !important;
        text-align: center;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        text-decoration: none !important;
    }
    
    div[data-testid="stLinkButton"] a:hover {
        background-color: #f1f5f9 !important;
        box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1), 0 2px 4px -1px rgba(0,0,0,0.06) !important;
    }
</style>
""", unsafe_allow_html=True)


# ==========================================================
# HELPER FUNCTIONS
# ==========================================
HISTORY_FILE = "outreach_history.csv"

def load_history():
    if os.path.exists(HISTORY_FILE):
        try:
            return pd.read_csv(HISTORY_FILE)
        except Exception:
            pass
    return pd.DataFrame(columns=["Timestamp", "Lead Name", "State", "City", "Channel", "Message"])

def log_outreach(channel, lead_name, state, city, message):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    new_entry = pd.DataFrame([{
        "Timestamp": now,
        "Lead Name": lead_name,
        "State": state,
        "City": city,
        "Channel": channel,
        "Message": message
    }])
    df = load_history()
    df = pd.concat([df, new_entry], ignore_index=True)
    try:
        df.to_csv(HISTORY_FILE, index=False)
    except Exception as e:
        st.error(f"Error saving history: {e}")

@st.cache_resource
def connect_google_drive():
    try:
        creds = Credentials(None, refresh_token=REFRESH_TOKEN, token_uri="https://oauth2.googleapis.com/token", client_id=CLIENT_ID, client_secret=CLIENT_SECRET)
        return build("drive", "v3", credentials=creds)
    except Exception: 
        return None

def fetch_vault_history(service, folder_id):
    try:
        query = f"'{folder_id}' in parents and trashed=false and mimeType='text/csv'"
        results = service.files().list(q=query, spaces='drive', fields='files(id, name, modifiedTime, webViewLink)', orderBy='modifiedTime desc').execute()
        return results.get('files', [])
    except Exception: 
        return []

def update_or_create_drive_file(service, new_df, city_name, folder_id):
    file_name = f"leads_{city_name}.csv" 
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
            while not done: 
                status, done = downloader.next_chunk()
            downloaded.seek(0)
            existing_df = pd.read_csv(downloaded)
            
            # Data append karke duplicates hatane ka logic
            merged_df = pd.concat([existing_df, new_df], ignore_index=True)
            merged_df.drop_duplicates(subset=["Business Name"], keep='last', inplace=True)
            
            csv_data = merged_df.to_csv(index=False).encode('utf-8')
            media = MediaIoBaseUpload(BytesIO(csv_data), mimetype='text/csv', resumable=True)
            service.files().update(fileId=file_id, media_body=media).execute()
            return f"Updated! Total leads in {city_name}: {len(merged_df)}"
        else:
            new_df.drop_duplicates(subset=["Business Name"], keep='last', inplace=True)
            csv_data = new_df.to_csv(index=False).encode('utf-8')
            media = MediaIoBaseUpload(BytesIO(csv_data), mimetype='text/csv', resumable=True)
            file_metadata = {'name': file_name, 'parents': [folder_id]}
            service.files().create(body=file_metadata, media_body=media, fields='id').execute()
            return f"Created new file for {city_name}!"
    except Exception: 
        return None

def format_whatsapp_link(phone_str):
    if phone_str == "N/A": 
        return "N/A"
    clean_num = re.sub(r'\D', '', phone_str)
    if len(clean_num) == 10: 
        clean_num = "91" + clean_num
    elif len(clean_num) > 10 and clean_num.startswith("0"): 
        clean_num = "91" + clean_num[1:]
    return f"https://wa.me/{clean_num}"

# ==========================================
# GOOGLE PLACES API ENGINE
# ==========================================
def fetch_from_google_places(city, state, selected_categories, max_leads):
    url = "https://places.googleapis.com/v1/places:searchText"
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": MAPS_API_KEY,
        "X-Goog-FieldMask": "places.displayName.text,places.formattedAddress,places.nationalPhoneNumber,places.googleMapsUri,places.primaryType,nextPageToken"
    }

    all_records = []
    progress_text = "Querying Google Places API..."
    my_bar = st.progress(0, text=progress_text)
    total_cats = len(selected_categories)

    for i, category in enumerate(selected_categories):
        if len(all_records) >= max_leads: 
            break
        
        my_bar.progress((i) / total_cats, text=f"Scanning Google for {category} in {city}...")
        search_query = f"{category} in {city}, {state}, India"
        
        payload = {
            "textQuery": search_query,
            "languageCode": "en"
        }

        page_token = ""
        while True:
            if page_token: 
                payload["pageToken"] = page_token
            
            response = requests.post(url, headers=headers, json=payload)
            if response.status_code != 200:
                break 
                
            data = response.json()
            places = data.get("places", [])
            
            for place in places:
                name = place.get("displayName", {}).get("text", "Unknown")
                phone = place.get("nationalPhoneNumber", "N/A")
                
                if phone == "N/A": 
                    continue
                
                all_records.append({
                    "Business Name": name,
                    "Category": category,
                    "Address": place.get("formattedAddress", "N/A"),
                    "Phone": phone,
                    "WhatsApp": format_whatsapp_link(phone),
                    "Google Maps": place.get("googleMapsUri", "N/A"),
                })
                
                if len(all_records) >= max_leads: 
                    break
            
            if len(all_records) >= max_leads: 
                break
            
            page_token = data.get("nextPageToken")
            if not page_token: 
                break
            time.sleep(1)

    my_bar.empty()
    return all_records

# ==========================================
# MAIN PANEL UI
# ==========================================
with st.sidebar:
    st.markdown("### 📁 Cloud Vault")
    drive_service = connect_google_drive()
    
    if drive_service: 
        st.success("✓ Connected to Vault")
        st.link_button("📂 Open Drive Folder", f"https://drive.google.com/drive/folders/13lWuf9Wls6gzQ4FRNRTJesYXaYmnu-jn", use_container_width=True)
        st.markdown("---")
        st.markdown("#### 📜 Vault History")
        
        recent_files = fetch_vault_history(drive_service, DRIVE_FOLDER_ID)
        if recent_files:
            file_dict = {f['name']: f.get('webViewLink', f"https://drive.google.com/file/d/{f['id']}/view") for f in recent_files}
            selected_file = st.selectbox("Open previous search:", ["-- Select File --"] + list(file_dict.keys()))
            
            if selected_file != "-- Select File --":
                file_url = file_dict[selected_file]
                st.link_button(label=f"👁️ Open {selected_file} in Drive", url=file_url, use_container_width=True)
        else:
            st.info("No files in the Vault yet.")
    else: 
        st.error("Vault Offline")

st.markdown("<h1 class='main-title'>🌍 LeadsVault <span class='brand-accent'>Google Pro</span></h1>", unsafe_allow_html=True)

st.markdown("<div class='control-card'>", unsafe_allow_html=True)
ctrl_c1, ctrl_c2 = st.columns([1, 1])

with ctrl_c1: 
    selected_state = st.selectbox("📍 Select State", ["Select State..."] + list(LOCATION_MATRIX.keys()))
with ctrl_c2:
    city_options = ["Select City..."] + LOCATION_MATRIX[selected_state] if selected_state != "Select State..." else ["Select City..."]
    selected_city = st.selectbox("🏙️ Target City", city_options)

selected_categories = st.multiselect("🏷️ Sub-Categories to Search", SEARCH_CATEGORIES, default=["Restaurants", "Cafes"])

st.markdown("---")
max_leads = st.slider("⚡ Target Lead Count", min_value=10, max_value=500, value=100, step=10)
st.info("💡 **Google API Loop System:** Agar aapko 100+ leads chahiye, toh upar multiple sub-categories select karein.")

if st.button("⚠️ Load Demo / Mock Leads (Offline Mode)", use_container_width=True):
    if selected_state == "Select State..." or selected_city == "Select City...":
        st.error("Please select a valid State and City first.")
    else:
        mock_data = [
            {
                "Business Name": f"Delightful Diner - {selected_city}",
                "Category": "Restaurants",
                "Address": f"123 Food Street, {selected_city}, {selected_state}",
                "Phone": "9876543210",
                "WhatsApp": format_whatsapp_link("9876543210"),
                "Google Maps": "https://maps.google.com"
            },
            {
                "Business Name": f"Brew & Bites Cafe - {selected_city}",
                "Category": "Cafes",
                "Address": f"456 Coffee Lane, {selected_city}, {selected_state}",
                "Phone": "9876543211",
                "WhatsApp": format_whatsapp_link("9876543211"),
                "Google Maps": "https://maps.google.com"
            }
        ]
        st.session_state.raw_df = pd.DataFrame(mock_data)
        st.session_state.current_city = selected_city
        st.success("Loaded demo leads for testing!")
        st.rerun()

st.markdown("</div>", unsafe_allow_html=True)

# ==========================================
# EXECUTION
# ==========================================
if st.button("🔎 Run Google Master Scraper"):
    if selected_state == "Select State..." or selected_city == "Select City...":
        st.error("Please select a valid State and City.")
    elif not selected_categories:
        st.warning("Please choose at least one category.")
    else:
        with st.spinner("Connecting to Google Maps API..."):
            all_records = fetch_from_google_places(selected_city, selected_state, selected_categories, max_leads)
            
            if all_records:
                df = pd.DataFrame(all_records)
                st.session_state.raw_df = df.drop_duplicates(subset=["Business Name"]).reset_index(drop=True)
                st.session_state.current_city = selected_city
                st.success(f"Successfully retrieved {len(st.session_state.raw_df)} high-quality leads.")
                
                # 🚀 AUTOMATIC SYNC TO CLOUD VAULT
                if drive_service:
                    with st.spinner("Automatically saving and updating file in Cloud Vault..."):
                        res = update_or_create_drive_file(drive_service, st.session_state.raw_df, selected_city, DRIVE_FOLDER_ID)
                        if res:
                            st.success(f"☁️ Vault Sync Completed: {res}")
                            st.rerun()
            else:
                st.session_state.raw_df = pd.DataFrame() 
                st.error("No results found. Check your API key billing status.")

# ==========================================
# RESULTS DISPLAY (TABS: DATA MATRIX & SMART OUTREACH)
# ==========================================
if st.session_state.raw_df is not None and not st.session_state.raw_df.empty:
    display_df = st.session_state.raw_df
    
    # Render statistical tabs
    tab1, tab2 = st.tabs(["📊 DATA MATRIX", "💬 SMART OUTREACH"])
    
    with tab1:
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("### 📋 Pro Lead Sheets")
        
        # Local download button kept for backup
        st.download_button("💾 Download Local Backup CSV", display_df.to_csv(index=False).encode('utf-8'), f"backup_{st.session_state.current_city}_{int(time.time())}.csv", "text/csv", use_container_width=True)

        st.dataframe(
            display_df, use_container_width=True, height=500, hide_index=True,
            column_config={
                "WhatsApp": st.column_config.LinkColumn("💬 WhatsApp", display_text="Message Now"),
                "Google Maps": st.column_config.LinkColumn("📍 Maps Link", display_text="Open in Maps")
            }
        )
        
    with tab2:
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("<h3 style='font-size: 28px; font-weight: 700; color: #ffffff;'>💬 SMART OUTREACH GENERATOR</h3>", unsafe_allow_html=True)
        st.markdown("<p style='color: #94a3b8; font-size: 16px;'>Generate and copy personalized messages or instantly initiate WhatsApp chats and emails with targeted clients.</p>", unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)
        
        outreach_panel1, outreach_panel2 = st.columns([1, 1])
        with outreach_panel1:
            lead_names = display_df["Business Name"].tolist()
            selected_lead = st.selectbox("Select Target Lead:", lead_names)
            
            campaign_type = st.selectbox("Select Campaign Template:", [
                "AI Chatbot Demo Pitch",
                "B2B Partnership Proposal",
                "📧 Email Introduction"
            ])
            
            sender_name = st.text_input("Your Name/Signature", value="RestaurantBot Sales Team")
            sender_email = st.text_input("Your Email (for email template)", value="sales@restaurantbot.com") if campaign_type == "📧 Email Introduction" else ""
        
        # Find lead details
        lead_row = display_df[display_df["Business Name"] == selected_lead].iloc[0]
        lead_phone = lead_row["Phone"]
        lead_category = lead_row["Category"]
        lead_address = lead_row["Address"]
        
        # Build templates based on selected category & details
        if campaign_type == "AI Chatbot Demo Pitch":
            subject = f"Proposal: Automating orders and reservations for {selected_lead}"
            message = (
                f"Hello Team {selected_lead},\n\n"
                f"I hope this message finds you well. We are reaching out to discuss a business optimization opportunity for your restaurant. "
                f"We noticed your establishment at {lead_address} and want to introduce an automated AI ordering assistant tailored for restaurants.\n\n"
                f"Our AI chatbot helps restaurants automate up to 80% of customer inquiries, orders, and table reservations, leading to increased table turnaround and higher sales.\n\n"
                f"We would love to share a short 5-minute video demo of how it works. Please let us know if you're open to a brief chat.\n\n"
                f"Best regards,\n"
                f"{sender_name}"
            )
        elif campaign_type == "B2B Partnership Proposal":
            subject = f"Collaboration Proposal: Marketing & Delivery Support for {selected_lead}"
            message = (
                f"Hello Team {selected_lead},\n\n"
                f"I hope you are doing great. I'm reaching out from our B2B services team to explore a strategic partnership with your restaurant.\n\n"
                f"We have identified your establishment at {lead_address} as a premier {lead_category} in the region. We specialize in helping popular restaurants like yours increase their local search visibility and drive more group bookings and catering orders.\n\n"
                f"Would you be open to a quick call next week to see how we can collaborate to grow your monthly revenue?\n\n"
                f"Best regards,\n"
                f"{sender_name}"
            )
        else: # 📧 Email Introduction
            subject = f"Strategic Growth Solutions for {selected_lead}"
            message = (
                f"Dear {selected_lead} Team,\n\n"
                f"I'm writing to introduce our restaurant automation and digital growth platform.\n\n"
                f"Having reviewed local dining trends, we identified your business at {lead_address} as a leading {lead_category} in the area. We help restaurants streamline operations, increase direct order revenue, and improve customer retention through smart AI tools.\n\n"
                f"Key areas we can support:\n"
                f"• Automated WhatsApp/Web Ordering & Booking assistants\n"
                f"• Dynamic local SEO & Google Maps optimization\n"
                f"• Automated customer feedback & loyalty campaigns\n\n"
                f"I would welcome the opportunity to discuss how we can add value to your restaurant. Please feel free to reply to this email or reach me at {sender_email}.\n\n"
                f"Warm regards,\n"
                f"{sender_name}\n"
                f"{sender_email}"
            )
            
        with outreach_panel2:
            st.markdown(f"**Subject:** <span style='color: #22c55e; font-weight: 600; font-family: monospace; background-color: #0b0f19; padding: 4px 8px; border-radius: 4px;'>{subject}</span>", unsafe_allow_html=True)
            st.markdown("<div style='margin-top: 10px;'>", unsafe_allow_html=True)
            st.text_area("Generated Outreach Message:", value=message, height=250)
            st.markdown("</div>", unsafe_allow_html=True)
            
            # Action Buttons
            action_col1, action_col2 = st.columns(2)
            
            # Helper to generate links
            encoded_msg = urllib.parse.quote(message)
            clean_phone = re.sub(r'\D', '', lead_phone) if lead_phone != "N/A" else ""
            if len(clean_phone) == 10:
                clean_phone = "91" + clean_phone
            elif len(clean_phone) > 10 and clean_phone.startswith("0"):
                clean_phone = "91" + clean_phone[1:]
            
            wa_url = f"https://wa.me/{clean_phone}?text={encoded_msg}" if clean_phone else ""
            encoded_subject = urllib.parse.quote(subject)
            encoded_body = urllib.parse.quote(message)
            mailto_url = f"mailto:?subject={encoded_subject}&body={encoded_body}"

            with action_col1:
                if wa_url:
                    if st.button("💬 SEND VIA WHATSAPP", use_container_width=True):
                        log_outreach("WhatsApp", selected_lead, selected_state, selected_city, message)
                        st.components.v1.html(f'<script>window.parent.open("{wa_url}", "_blank");</script>', height=0, width=0)
                else:
                    st.button("💬 WhatsApp N/A", disabled=True, use_container_width=True)
            
            with action_col2:
                if st.button("📧 COMPOSE EMAIL", use_container_width=True):
                    log_outreach("Email", selected_lead, selected_state, selected_city, message)
                    st.components.v1.html(f'<script>window.parent.open("{mailto_url}", "_blank");</script>', height=0, width=0)

        # Outreach History Section at the bottom
        st.markdown("---")
        st.markdown("<h3 style='font-size: 24px; font-weight: 700; color: #ffffff;'>📜 Outreach History Log</h3>", unsafe_allow_html=True)
        st.markdown("<p style='color: #94a3b8; font-size: 15px;'>Below is the history of all outreach actions initiated for your targets, showing communication details including locations.</p>", unsafe_allow_html=True)
        
        history_df = load_history()
        if not history_df.empty:
            # Sort descending by timestamp
            history_df_disp = history_df.iloc[::-1].reset_index(drop=True)
            
            st.dataframe(
                history_df_disp,
                use_container_width=True,
                height=250,
                hide_index=True,
                column_config={
                    "Timestamp": st.column_config.TextColumn("📅 Date & Time"),
                    "Lead Name": st.column_config.TextColumn("🏢 Business Name"),
                    "State": st.column_config.TextColumn("📍 State"),
                    "City": st.column_config.TextColumn("🏙️ City"),
                    "Channel": st.column_config.TextColumn("💬 Channel"),
                    "Message": st.column_config.TextColumn("📝 Message Preview")
                }
            )
            
            if st.button("🗑️ Clear Outreach History", use_container_width=True):
                try:
                    if os.path.exists(HISTORY_FILE):
                        os.remove(HISTORY_FILE)
                    st.success("Outreach history cleared successfully!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error clearing history: {e}")
        else:
            st.info("No outreach messages logged yet. Start connecting with leads above!")