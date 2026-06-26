# get_token.py (Run this once on your computer terminal)
# Pehle terminal me run karein: pip install google-auth-oauthlib
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ['https://www.googleapis.com/auth/drive']

# Aapki real credentials ab ekdum sahi format me hain:
import streamlit as st
CLIENT_ID = st.secrets["google"]["client_id"]
CLIENT_SECRET = st.secrets["google"]["client_secret"]

# Flow configuration backend mapping
flow = InstalledAppFlow.from_client_config(
    {
        "installed": {
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": ["http://localhost:8501/"]
        }
    },
    scopes=SCOPES
)

# Local server authentication screen trigger
creds = flow.run_local_server(port=0)

print("\n--- COPY THIS REFRESH TOKEN ---")
print(creds.refresh_token)
print("--------------------------------")