REPORT_TYPES = {
    "Complete Blood Count (CBC)": [
        "hemoglobin",
        "rbc",
        "wbc",
        "platelet",
        "hematocrit",
        "mcv",
        "mch",
        "mchc"
    ],

    "Kidney Function Test (KFT)": [
        "creatinine",
        "urea",
        "egfr",
        "uric acid"
    ],

    "Liver Function Test (LFT)": [
        "alt",
        "ast",
        "bilirubin",
        "albumin",
        "alkaline phosphatase"
    ],

    "Lipid Profile": [
        "cholesterol",
        "hdl",
        "ldl",
        "triglycerides"
    ],

    "Diabetes": [
        "glucose",
        "blood sugar",
        "hba1c"
    ],

    "Thyroid": [
        "tsh",
        "t3",
        "t4"
    ],

    "Urine Test": [
        "protein",
        "ketone",
        "ph",
        "urine"
    ],

    "ECG": [
        "ecg",
        "heart rate",
        "rhythm"
    ],

    "X-ray": [
        "x-ray",
        "radiograph"
    ],

    "MRI": [
        "mri",
        "magnetic resonance"
    ],

    "CT Scan": [
        "ct",
        "computed tomography"
    ]
}
def detect_report_type(text):
    text = text.lower()

    scores = {}

    for report_type, keywords in REPORT_TYPES.items():
        score = 0

        for keyword in keywords:
            if keyword.lower() in text:
                score += 1

        scores[report_type] = score

    best_report = max(scores, key=scores.get)
    best_score = scores[best_report]

    if best_score == 0:
        return "Unknown Report", 0

    total_keywords = len(REPORT_TYPES[best_report])
    confidence = int((best_score / total_keywords) * 100)

    return best_report, confidence


BODY_PARTS = {
    "Chest": [
        "chest",
        "lungs",
        "lung",
        "pleural",
        "thorax"
    ],

    "Brain": [
        "brain",
        "cerebrum",
        "cerebellum",
        "skull"
    ],

    "Knee": [
        "knee",
        "patella",
        "femur",
        "tibia"
    ],

    "Spine": [
        "spine",
        "vertebra",
        "lumbar",
        "cervical",
        "thoracic"
    ],

    "Shoulder": [
        "shoulder",
        "clavicle",
        "scapula"
    ],

    "Hand": [
        "hand",
        "finger",
        "metacarpal"
    ],

    "Foot": [
        "foot",
        "ankle",
        "toe",
        "calcaneus"
    ],

    "Kidney": [
        "kidney",
        "renal",
        "ureter",
        "bladder"
    ]
}
def detect_body_part(text):
    text = text.lower()

    for body_part, keywords in BODY_PARTS.items():
        for keyword in keywords:
            if keyword in text:
                return body_part

    return "Unknown"
