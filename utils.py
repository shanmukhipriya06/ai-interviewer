"""Small helper functions for the AI Interviewer app."""

import os

from dotenv import load_dotenv
import streamlit as st
from pypdf import PdfReader


# Load local secret keys once when the app starts.
load_dotenv()


# Find a key in the local environment or Streamlit deployment secrets.
def get_key(name):
    value = os.getenv(name)
    if value:
        return value
    try:
        value = st.secrets[name]
        if value:
            return value
    except Exception:
        pass
    raise Exception(f"A required API key is missing. Open your .env file, add {name}, and restart the app.")


# Read a PDF in memory and return clean, limited resume text.
def read_resume(uploaded_file):
    try:
        if not uploaded_file.name.lower().endswith(".pdf"):
            raise Exception("That file is not a PDF. Please upload your resume as a .pdf file.")
        reader = PdfReader(uploaded_file)
        if reader.is_encrypted:
            raise Exception("I couldn't open this PDF. It may be damaged or password-protected. Please try another file.")
        parts = []
        for page in reader.pages:
            parts.append(page.extract_text() or "")
        text = "\n".join(parts).strip()
        if len(text) < 100:
            raise Exception("I couldn't find any text in this PDF. It may be a scanned picture. Please upload a PDF where you can select and copy the text.")
        return text[:6000]
    except Exception as error:
        message = str(error)
        if message.startswith("That file is not a PDF"):
            raise
        if message.startswith("I couldn't open") or message.startswith("I couldn't find"):
            raise
        raise Exception("I couldn't open this PDF. It may be damaged or password-protected. Please try another file.")


# Remove line breaks and extra spaces, then limit text length.
def clean_one_line(text, max_length):
    if text is None:
        return ""
    one_line = " ".join(str(text).replace("\r", " ").replace("\n", " ").split())
    return one_line[:max_length]
