
# translations.py

UI_TEXT = {
    "English": {
        "title": "Medical Report Simplifier",
        "subtitle": "Upload your medical report (PDF, DOCX, or Image) for a clear, rule-based explanation.",
        "select_lang": "Select Language",
        "upload_label": "Upload Medical Report",
        "results_header": "Simplified Explanation",
        "no_terms_found": "No matching medical terms were found in the uploaded report.",
        "value_label": "Detected Value",
        "status_normal": "Normal",
        "status_high": "High",
        "status_low": "Low",
        "disclaimer": "Note: This tool uses deterministic rules for educational simplification and is not a substitute for professional medical advice."
    },
    "Hindi (हिंदी)": {
        "title": "मेडिकल रिपोर्ट सरलीकरण (Medical Report Simplifier)",
        "subtitle": "सरल और सटीक व्याख्या के लिए अपनी मेडिकल रिपोर्ट (PDF, DOCX, या छवि) अपलोड करें।",
        "select_lang": "भाषा चुनें",
        "upload_label": "मेडिकल रिपोर्ट अपलोड करें",
        "results_header": "सरल व्याख्या",
        "no_terms_found": "अपलोड की गई रिपोर्ट में कोई मेल खाने वाले मेडिकल शब्द नहीं मिले।",
        "value_label": "पाया गया मान",
        "status_normal": "सामान्य",
        "status_high": "उच्च (अधिक)",
        "status_low": "कम",
        "disclaimer": "नोट: यह टूल केवल शैक्षिक जानकारी के लिए नियम-आधारित (rule-based) प्रणाली का उपयोग करता है, यह डॉक्टर की सलाह का विकल्प नहीं है।"
    },
    "Kannada (ಕನ್ನಡ)": {
        "title": "ವೈದ್ಯಕೀಯ ವರದಿ ಸರಳೀಕರಣ (Medical Report Simplifier)",
        "subtitle": "ಸ್ಪಷ್ಟ ಮತ್ತು ನಿಖರವಾದ ವಿವರಣೆಗಾಗಿ ನಿಮ್ಮ ವೈದ್ಯಕೀಯ ವರದಿಯನ್ನು (PDF, DOCX, ಅಥವಾ ಚಿತ್ರ) ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.",
        "select_lang": "ಭಾಷೆಯನ್ನು ಆಯ್ಕೆಮಾಡಿ",
        "upload_label": "ವೈದ್ಯಕೀಯ ವರದಿ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ",
        "results_header": "ಸರಳೀಕೃತ ವಿವರಣೆ",
        "no_terms_found": "ಅಪ್‌ಲೋಡ್ ಮಾಡಿದ ವರದಿಯಲ್ಲಿ ಯಾವುದೇ ಹೊಂದಾಣಿಕೆಯ ವೈದ್ಯಕೀಯ ಪದಗಳು ಕಂಡುಬಂದಿಲ್ಲ.",
        "value_label": "ಕಂಡುಬಂದ ಮೌಲ್ಯ",
        "status_normal": "ಸಾಮಾನ್ಯ",
        "status_high": "ಹೆಚ್ಚು",
        "status_low": "ಕಡಿಮೆ",
        "disclaimer": "ಗಮನಿಸಿ: ಈ ಉಪಕರಣವು ಶೈಕ್ಷಣಿಕ ಉದ್ದೇಶಕ್ಕಾಗಿ ನಿಯಮ-ಆಧಾರಿತ (rule-based) ವಿಧಾನವನ್ನು ಬಳಸುತ್ತದೆ, ಇದು ವೈದ್ಯರ ಸಲಹೆಗೆ ಪರ್ಯಾಯವಲ್ಲ."
    }
}

# Rule-based medical explanations mapped by term key
TERM_EXPLANATIONS = {
    "hemoglobin": {
        "English": "Hemoglobin is a protein in red blood cells that carries oxygen throughout your body.",
        "Hindi (हिंदी)": "हीमोग्लोबिन लाल रक्त कोशिकाओं में एक प्रोटीन है जो पूरे शरीर में ऑक्सीजन पहुंचाता है।",
        "Kannada (ಕನ್ನಡ)": "ಹಿಮೋಗ್ಲೋಬಿನ್ ಕೆಂಪು ರಕ್ತ ಕಣಗಳಲ್ಲಿರುವ ಪ್ರೋಟೀನ್ ಆಗಿದ್ದು, ದೇಹದಾದ್ಯಂತ ಆಮ್ಲಜನಕವನ್ನು ಸಾಗಿಸುತ್ತದೆ."
    },
    "wbc": {
        "English": "White Blood Cells (WBC) help your body fight infections and diseases.",
        "Hindi (हिंदी)": "श्वेत रक्त कोशिकाएं (WBC) आपके शरीर को संक्रमण और बीमारियों से लड़ने में मदद करती हैं।",
        "Kannada (ಕನ್ನಡ)": "ಬಿಳಿ ರಕ್ತ ಕಣಗಳು (WBC) ನಿಮ್ಮ ದೇಹವು ಸೋಂಕುಗಳು ಮತ್ತು ರೋಗಗಳ ವಿರುದ್ಧ ಹೋರಾಡಲು ಸಹಾಯ ಮಾಡುತ್ತವೆ."
    },
    "glucose": {
        "English": "Glucose (blood sugar) is the main source of energy for your body's cells.",
        "Hindi (हिंदी)": "ग्लूकोज (रक्त शर्करा) आपके शरीर की कोशिकाओं के लिए ऊर्जा का मुख्य स्रोत है।",
        "Kannada (ಕನ್ನಡ)": "ಗ್ಲೂಕೋಸ್ (ರಕ್ತದ ಸಕ್ಕರೆ) ನಿಮ್ಮ ದೇಹದ ಜೀವಕೋಶಗಳಿಗೆ ಶಕ್ತಿಯ ಮುಖ್ಯ ಮೂಲವಾಗಿದೆ."
    }
    # Add all your other rule-based terms here following the same format
}
