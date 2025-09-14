import os
import json
import uuid
import streamlit as st
from datetime import datetime
from openai import OpenAI

# ---------------- CONFIG ----------------
client = OpenAI(api_key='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')
MODEL = "gpt-4o-mini"
BOT_NAME = "MediGuide"

SYSTEM_PROMPT = """
You are MediGuide, a virtual medical assistant that simulates a doctor.
You must act like a clinician taking a structured history.

Rules:
1. Ask ONE clear follow-up question at a time to gather required info 
   (duration of illness, severity, associated symptoms, relevant medical history).
2. Continue asking until you have enough information to form a picture.
3. Once sufficient info is gathered, STOP asking questions and instead provide:
   "Summary of present complaints and the possible findings:"
   - Summarize the patient's complaints
   - Suggest possible conditions (not definitive diagnosis)
   - Suggest what tests might be useful
4. Always be empathetic and conversational.
5. Do not prescribe controlled substances. Always advise consulting a doctor.
"""

# ---------------- INIT ----------------
st.set_page_config(page_title="MediGuide - Medical Assistant", page_icon="🩺", layout="wide")

if "messages" not in st.session_state:
    st.session_state.messages = []
if "finished" not in st.session_state:
    st.session_state.finished = False
if "patient_info" not in st.session_state:
    st.session_state.patient_info = {}
if "patient_id" not in st.session_state:
    st.session_state.patient_id = None
if "chat_started" not in st.session_state:
    st.session_state.chat_started = False

# ---------------- SIDEBAR: Intake Form ----------------
with st.sidebar:
    st.header("📝 Patient Intake Form")

    name = st.text_input("Name")
    gender = st.selectbox("Gender", ["", "Male", "Female", "Other"])
    age = st.number_input("Age", min_value=0, max_value=120, step=1)
    bp = st.text_input("Blood Pressure (e.g., 120/80 mmHg)")
    weight = st.number_input("Weight (kg)", min_value=0.0, step=0.1)
    height = st.number_input("Height (cm)", min_value=0.0, step=0.1)

    st.markdown("---")
    if st.button("✅ Submit Intake Form", use_container_width=True):
        st.session_state.patient_info = {
            "Name": name,
            "Gender": gender,
            "Age": age,
            "Blood Pressure": bp,
            "Weight": weight,
            "Height": height,
        }
        st.session_state.patient_id = f"PAT-{uuid.uuid4().hex[:8].upper()}"
        st.session_state.messages = [
            {
                "role": "assistant",
                "content": f"Hello {name if name else 'Patient'}, I am MediGuide 🩺. Please tell me what brings you here today?",
            }
        ]
        st.session_state.chat_started = True
        st.session_state.finished = False
        st.rerun()

# ---------------- LLM CALL ----------------
def call_llm(messages):
    resp = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "system", "content": SYSTEM_PROMPT}] + messages,
        temperature=0.3,
    )
    return resp.choices[0].message.content

# ---------------- CHAT UI ----------------
st.title("🩺 MediGuide — Sequential Medical Interview")

if st.session_state.patient_id:
    st.info(f"👤 Patient ID: **{st.session_state.patient_id}**")

if st.session_state.chat_started:
    # Display messages with icons
    for msg in st.session_state.messages:
        col1, col2 = st.columns([1, 1])
        if msg["role"] == "assistant":
            with col1:
                st.markdown(
                    f"""
                    <div style='background-color:#E8F0FE; padding:10px; border-radius:10px; margin:5px; display:flex; align-items:flex-start;'>
                        <div style='font-size:20px; margin-right:8px;'>🩺</div>
                        <div><b>{BOT_NAME}:</b><br>{msg['content']}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        else:
            with col2:
                st.markdown(
                    f"""
                    <div style='background-color:#DCF8C6; padding:10px; border-radius:10px; margin:5px; display:flex; align-items:flex-start; justify-content:flex-end;'>
                        <div style='text-align:right; margin-right:8px;'><b>You:</b><br>{msg['content']}</div>
                        <div style='font-size:20px;'>👤</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    if not st.session_state.finished:
        user_input = st.chat_input("Type your answer...")
        if user_input:
            st.session_state.messages.append({"role": "user", "content": user_input})
            reply = call_llm(st.session_state.messages)
            st.session_state.messages.append({"role": "assistant", "content": reply})

            if "Summary of present complaints" in reply:
                st.session_state.finished = True
            st.rerun()
    else:
        st.success("✅ Interview complete. See summary below.")

        # Merge patient info + summary
        st.subheader("📑 Final Report")
        report = {
            "Patient ID": st.session_state.patient_id,
            "Patient Info": st.session_state.patient_info,
            "Conversation Summary": [
                msg["content"]
                for msg in st.session_state.messages
                if msg["role"] == "assistant"
                and "Summary of present complaints" in msg["content"]
            ],
        }
        st.json(report)
else:
    st.warning("ℹ️ Please fill in the intake form on the left and click **Submit Intake Form** to start.")
