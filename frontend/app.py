# frontend/app.py

import streamlit as st
import requests

# -----------------------
# Backend URL
# -----------------------
BACKEND_URL = "http://127.0.0.1:8000"

# -----------------------
# Sidebar menu
# -----------------------
st.sidebar.title("Drug Interaction System")
menu = st.sidebar.selectbox("Menu", ["Analyze Prescription"])

# -----------------------
# Analyze Prescription
# -----------------------
if menu == "Analyze Prescription":
    st.title("Analyze Prescription")
    user_text = st.text_area("Paste your full prescription text here:")
    patient_age = st.number_input("Patient Age (years):", min_value=0, max_value=120, value=30)
    top_k = st.number_input("Number of alternatives per drug:", min_value=1, max_value=5, value=3)

    if st.button("Analyze"):
        if not user_text.strip():
            st.warning("Please enter some text!")
        else:
            try:
                response = requests.post(
                    f"{BACKEND_URL}/nlp/analyze_prescription",
                    json={
                        "text": user_text,
                        "age": patient_age,          # <-- must be "age" to match backend
                        "top_k_alternatives": top_k
                    }
                )
                if response.ok:
                    data = response.json()
                    if "error" in data:
                        st.error(data["error"])
                    else:
                        # -----------------------
                        # Display extracted drugs
                        # -----------------------
                        st.subheader("Extracted Drugs")
                        st.write(", ".join(data["extracted_drugs"]))

                        # -----------------------
                        # Display dosages
                        # -----------------------
                        st.subheader("Dosages")
                        for drug, info in data["dosages"].items():
                            dosage_text = f"**{drug.capitalize()}**: {info['Recommended Dosage']}, {info['Frequency']}"
                            if info.get("Age Suitable") is False:
                                st.warning(f"{dosage_text} ❌ Not suitable for age {patient_age}")
                            elif info.get("Age Suitable") is True:
                                st.success(f"{dosage_text} ✅ Suitable for age {patient_age}")
                            else:
                                st.info(f"{dosage_text} ⚠ Age suitability unknown")

                        # -----------------------
                        # Display alternatives
                        # -----------------------
                        st.subheader("Alternative Drugs")
                        for drug, alts in data["alternatives"].items():
                            st.write(f"**{drug.capitalize()} Alternatives:**")
                            for alt in alts:
                                st.write(f"- {alt['drug']} (Reason: {alt['reason']}, Similarity: {alt['similarity']:.2f})")
                else:
                    st.error(f"Error: {response.text}")
            except Exception as e:
                st.error(f"Could not connect to backend: {e}")
