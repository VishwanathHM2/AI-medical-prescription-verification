import pandas as pd

# Load Excel files
drug_info_df = pd.read_excel("database/drug_info.xlsx")
interaction_df = pd.read_excel("database/drug_interactions.xlsx")
alternatives_df = pd.read_excel("database/drug_alternatives.xlsx")

# Dosage by age
def get_dosage(drug_name, age):
    df = drug_info_df[drug_info_df['Drug Name'].str.lower() == drug_name.lower()]
    if df.empty:
        return None
    if age < 18:
        return df['Child Dosage'].values[0]
    else:
        return df['Adult Dosage'].values[0]

# Check interactions
def check_interactions(drug_list):
    results = []
    for i in range(len(drug_list)):
        for j in range(i+1, len(drug_list)):
            d1 = drug_list[i]
            d2 = drug_list[j]
            match = interaction_df[((interaction_df['Drug 1'].str.lower() == d1.lower()) &
                                    (interaction_df['Drug 2'].str.lower() == d2.lower())) |
                                   ((interaction_df['Drug 1'].str.lower() == d2.lower()) &
                                    (interaction_df['Drug 2'].str.lower() == d1.lower()))]
            if not match.empty:
                row = match.iloc[0]
                results.append({"drug1": row['Drug 1'], "drug2": row['Drug 2'], 
                                "severity": row['Severity'], "description": row['Description']})
    return results

# Suggest alternatives
def suggest_alternatives(drug_name):
    df = alternatives_df[alternatives_df['Drug Name'].str.lower() == drug_name.lower()]
    suggestions = []
    for _, row in df.iterrows():
        suggestions.append({"alternative": row['Alternative'], "reason": row['Reason']})
    return suggestions
