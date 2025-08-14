# backend/routes/nlp.py

import os
import pandas as pd
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict

from transformers import AutoTokenizer, AutoModelForQuestionAnswering
from sentence_transformers import SentenceTransformer, util

# -----------------------
# Absolute paths
# -----------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", ".."))

DRUG_INFO_FILE = os.path.join(PROJECT_DIR, "database", "drug_info.xlsx")
DRUG_ALT_FILE = os.path.join(PROJECT_DIR, "database", "drug_alternatives.xlsx")
DRUG_INTER_FILE = os.path.join(PROJECT_DIR, "database", "drug_interactions.xlsx")

# -----------------------
# Load Excel files
# -----------------------
drug_info_df = pd.read_excel(DRUG_INFO_FILE)
drug_alt_df = pd.read_excel(DRUG_ALT_FILE)
drug_inter_df = pd.read_excel(DRUG_INTER_FILE)

# -----------------------
# Load NLP models
# -----------------------
tokenizer = AutoTokenizer.from_pretrained("mrm8488/bert-medium-finetuned-squadv2")
qa_model = AutoModelForQuestionAnswering.from_pretrained("mrm8488/bert-medium-finetuned-squadv2")
alt_model = SentenceTransformer('all-MiniLM-L6-v2')

# -----------------------
# FastAPI Router
# -----------------------
router = APIRouter(prefix="/nlp")

# -----------------------
# Request Models
# -----------------------
class TextRequest(BaseModel):
    text: str

class QARequest(BaseModel):
    question: str
    context: str

class AlternativesRequest(BaseModel):
    drug_name: str
    top_k: int = 3

class AnalyzePrescriptionRequest(BaseModel):
    text: str
    age: int
    top_k_alternatives: int = 3

# -----------------------
# Extract Drugs (plain text)
# -----------------------
@router.post("/extract_drugs")
def extract_drugs(request: TextRequest):
    text = request.text.lower()
    extracted = [drug for drug in drug_info_df["Drug Name"].str.lower() if drug in text]
    extracted_text = ", ".join(extracted) if extracted else "No drugs found."
    return {"extracted_drugs": extracted_text}

# -----------------------
# QA endpoint
# -----------------------
@router.post("/qa")
def answer_question(request: QARequest):
    inputs = tokenizer(request.question, request.context, return_tensors="pt")
    outputs = qa_model(**inputs)
    answer_start = outputs.start_logits.argmax()
    answer_end = outputs.end_logits.argmax() + 1
    answer = tokenizer.convert_tokens_to_string(
        tokenizer.convert_ids_to_tokens(inputs["input_ids"][0][answer_start:answer_end])
    )
    return {"answer": answer, "score": float(outputs.start_logits.max())}

# -----------------------
# Alternatives endpoint
# -----------------------
@router.post("/alternatives")
def get_alternatives(request: AlternativesRequest):
    try:
        drug_name = request.drug_name.lower()
        top_k = request.top_k

        if drug_alt_df.empty:
            return {"error": "No drugs found in database"}

        drug_embeddings = alt_model.encode(drug_alt_df["Drug Name"].tolist(), convert_to_tensor=True)
        query_embedding = alt_model.encode([drug_name], convert_to_tensor=True)
        cos_scores = util.cos_sim(query_embedding, drug_embeddings)[0]
        top_values, top_indices = cos_scores.topk(top_k)

        alternatives = []
        for idx_tensor, score_tensor in zip(top_indices, top_values):
            idx = idx_tensor.item()
            score = score_tensor.item()
            alt_row = drug_alt_df.iloc[idx]
            alternatives.append({
                "drug": alt_row["Alternative"],
                "reason": alt_row["Reason"],
                "similarity": score
            })
        return {"alternatives": alternatives}

    except Exception as e:
        return {"error": str(e)}

# -----------------------
# All-in-one prescription analysis
# -----------------------
@router.post("/analyze_prescription")
def analyze_prescription(request: AnalyzePrescriptionRequest):
    try:
        text = request.text.lower()
        patient_age = request.age
        top_k = request.top_k_alternatives

        # 1. Extract drugs
        extracted = [drug for drug in drug_info_df["Drug Name"].str.lower() if drug in text]
        if not extracted:
            return {"error": "No drugs found in prescription."}

        # 2. Get dosage and check age suitability
        dosage_results = {}
        alternatives_results = {}
        drug_embeddings = alt_model.encode(drug_alt_df["Drug Name"].tolist(), convert_to_tensor=True)

        for drug in extracted:
            row = drug_info_df[drug_info_df["Drug Name"].str.lower() == drug]
            if not row.empty:
                recommended_dosage = row["Dosage"].values[0]
                frequency = row["Frequency"].values[0]
                min_age = row["Min Age"].values[0] if "Min Age" in row.columns else 0
                max_age = row["Max Age"].values[0] if "Max Age" in row.columns else 120

                # Check if age is within safe range
                suitable = min_age <= patient_age <= max_age
                dosage_results[drug] = {
                    "Recommended Dosage": recommended_dosage,
                    "Frequency": frequency,
                    "Age Suitable": suitable
                }

                # If not suitable, get alternatives
                if not suitable:
                    query_embedding = alt_model.encode([drug], convert_to_tensor=True)
                    cos_scores = util.cos_sim(query_embedding, drug_embeddings)[0]
                    top_values, top_indices = cos_scores.topk(top_k)
                    alts = []
                    for idx_tensor, score_tensor in zip(top_indices, top_values):
                        idx = idx_tensor.item()
                        score = score_tensor.item()
                        alt_row = drug_alt_df.iloc[idx]
                        alts.append({
                            "drug": alt_row["Alternative"],
                            "reason": alt_row["Reason"],
                            "similarity": score
                        })
                    alternatives_results[drug] = alts

            else:
                dosage_results[drug] = {"Recommended Dosage": "Not found", "Frequency": "Not found", "Age Suitable": "Unknown"}

        return {
            "extracted_drugs": extracted,
            "dosages": dosage_results,
            "alternatives": alternatives_results
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
