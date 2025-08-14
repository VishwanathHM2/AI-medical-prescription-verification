# backend/routes/drugs.py

from fastapi import APIRouter
import pandas as pd
import os

router = APIRouter(prefix="/drugs")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", ".."))
DRUG_INTER_FILE = os.path.join(PROJECT_DIR, "database", "drug_interactions.xlsx")

drug_inter_df = pd.read_excel(DRUG_INTER_FILE)

@router.get("/all")
def get_all_interactions():
    return drug_inter_df.to_dict(orient="records")
