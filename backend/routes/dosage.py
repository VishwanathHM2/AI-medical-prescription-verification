# backend/routes/dosage.py

from fastapi import APIRouter
import pandas as pd
import os

router = APIRouter(prefix="/dosage")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", ".."))
DRUG_INFO_FILE = os.path.join(PROJECT_DIR, "database", "drug_info.xlsx")

drug_info_df = pd.read_excel(DRUG_INFO_FILE)

@router.get("/{drug_name}")
def get_dosage(drug_name: str):
    df = drug_info_df[drug_info_df["Drug Name"].str.lower() == drug_name.lower()]
    if df.empty:
        return {"error": "Drug not found"}
    return df.to_dict(orient="records")[0]
