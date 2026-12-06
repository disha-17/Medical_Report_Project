import re

NORMAL_RANGES = {
    "Hemoglobin": (13.0, 17.0),
    "WBC": (4000, 11000),
    "Platelet": (150000, 450000),
    "Creatinine": (0.7, 1.3),
    "Urea": (15, 40),
    "Glucose": (70, 100),
    "Cholesterol": (0, 200),
    "TSH": (0.4, 4.0)
}
def check_report_status(text):
    results = []

    for test_name, (minimum, maximum) in NORMAL_RANGES.items():

        pattern = rf"{test_name}\s*[:\-]?\s*(\d+\.?\d*)"

        match = re.search(pattern, text, re.IGNORECASE)

        if match:
            value = float(match.group(1))

            if value < minimum:
                results.append(f"🔴 {test_name}: {value} (Low)")
            elif value > maximum:
                results.append(f"🔴 {test_name}: {value} (High)")
            else:
                results.append(f"🟢 {test_name}: {value} (Normal)")

    if not results:
        return ["⚠ No known medical values found."]

    return results
