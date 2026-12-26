"""Names of the AI doctors, as the app shows them.

Mirrors frontend/components/landing/data.ts (the 22 listed specialists) and
JUNIOR_DOCTOR in frontend/lib/consultations.ts. Specialties without a listed
doctor are introduced by their field only.
"""

from agents.app.specialists.profiles import PROFILES

GENERAL_PHYSICIAN = "Dr. Ayesha Khan"

DOCTOR_NAMES = {
    "cardiology": "Dr. Alex",
    "dermatology": "Dr. Mira",
    "neurology": "Dr. Kenji",
    "pediatrics": "Dr. Lena",
    "pulmonology": "Dr. Omar",
    "psychiatry": "Dr. Sofia",
    "orthopedics": "Dr. Theo",
    "endocrinology": "Dr. Ava",
    "gastroenterology": "Dr. Hassan",
    "nephrology": "Dr. Noor",
    "urology": "Dr. Bilal",
    "rheumatology": "Dr. Elif",
    "ophthalmology": "Dr. Rhea",
    "ent": "Dr. Sami",
    "gynecology": "Dr. Zara",
    "hematology": "Dr. Ivan",
    "oncology": "Dr. Grace",
    "hepatology": "Dr. Yusuf",
    "vascular_surgery": "Dr. Dimitri",
    "neurosurgery": "Dr. Leo",
    "allergy_immunology": "Dr. Hina",
    "infectious_disease": "Dr. Faisal",
}


def field_of(specialty: str) -> str:
    if specialty == "general":
        return "General Physician"
    profile = PROFILES.get(specialty)
    return profile.title if profile else specialty.replace("_", " ").title()


def doctor_name(specialty: str) -> str | None:
    """The doctor's name, or None for a specialty with no listed doctor."""
    if specialty == "general":
        return GENERAL_PHYSICIAN
    return DOCTOR_NAMES.get(specialty)
