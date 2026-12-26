from agents.app.schemas.state import MedicalState


# Specialty name (as returned by symptom extraction) -> graph node name.
SPECIALTY_NODES = {
    "general": "general_agent",
    "addiction_medicine": "addiction_medicine_agent",
    "allergy_immunology": "allergy_immunology_agent",
    "andrology": "andrology_agent",
    "cardiology": "cardiology_agent",
    "clinical_pharmacy": "clinical_pharmacy_agent",
    "clinical_psychology": "clinical_psychology_agent",
    "dentist": "dentist_agent",
    "dermatology": "dermatology_agent",
    "emergency_medicine": "emergency_medicine_agent",
    "endocrinology": "endocrinology_agent",
    "ent": "ent_agent",
    "gastroenterology": "gastroenterology_agent",
    "general_surgery": "general_surgery_agent",
    "geriatrics": "geriatrics_agent",
    "gynecology": "gynecology_agent",
    "hematology": "hematology_agent",
    "hepatology": "hepatology_agent",
    "infectious_disease": "infectious_disease_agent",
    "neonatology": "neonatology_agent",
    "nephrology": "nephrology_agent",
    "neurology": "neurology_agent",
    "neurosurgery": "neurosurgery_agent",
    "nutrition": "nutrition_agent",
    "obstetrics": "obstetrics_agent",
    "oncology": "oncology_agent",
    "ophthalmology": "ophthalmology_agent",
    "orthopedics": "orthopedics_agent",
    "pain_medicine": "pain_medicine_agent",
    "pediatrics": "pediatrics_agent",
    "psychiatry": "psychiatry_agent",
    "pulmonology": "pulmonology_agent",
    "rehabilitation": "rehabilitation_agent",
    "rheumatology": "rheumatology_agent",
    "sleep_medicine": "sleep_medicine_agent",
    "toxicology": "toxicology_agent",
    "urology": "urology_agent",
    "vascular_surgery": "vascular_surgery_agent",
}


def specialty_router(state: MedicalState) -> str:
    if state.get("is_emergency", False):
        return "emergency_medicine_agent"

    specialty = state.get("specialty") or "general"
    return SPECIALTY_NODES.get(specialty, "general_agent")
