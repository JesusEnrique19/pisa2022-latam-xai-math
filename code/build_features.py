"""Predictor definitions shared by all analysis scripts (see fase2_plan_analisis.md)."""

# Predictor blocks (labels used in figures and tables)
BLOCKS = {
    "Context": {
        "ESCS": "Socioeconomic status (ESCS)",
        "FEMALE": "Female",
        "AGE": "Age",
        "IMMIG": "Immigrant background",
        "DURECEC": "Years in early childhood education",
    },
    "Math attitudes": {
        "ANXMAT": "Mathematics anxiety",
        "MATHEFF": "Math self-efficacy (formal/applied)",
        "MATHEF21": "Math self-efficacy (reasoning)",
    },
    "Socio-emotional": {
        "CURIOAGR": "Curiosity",
        "EMOCOAGR": "Emotional control",
    },
    "Classroom practices": {
        "TEACHSUP": "Teacher support",
        "DISCLIM": "Disciplinary climate",
        "COGACRCO": "Cognitive activation: reasoning",
        "COGACMCO": "Cognitive activation: math thinking",
        "EXPOFA": "Exposure to formal/applied tasks",
        "EXPO21ST": "Exposure to reasoning tasks",
        "RELATST": "Student-teacher relationship",
    },
    "School climate": {
        "BELONG": "Sense of belonging",
        "BULLIED": "Being bullied",
        "FEELSAFE": "Feeling safe",
    },
    "Behaviours": {
        "SKIPPING": "Skipping classes",
        "TARDYSD": "Arriving late",
        "MISSSC": "Missed >3 months of school",
        "WORKPAY": "Paid work (weekly frequency)",
        "WORKHOME": "Household work (weekly frequency)",
        "STUDYHMW": "Homework (weekly frequency)",
        "EXERPRAC": "Exercise/sport (weekly frequency)",
    },
    "School": {
        "PRIVATE": "Private school",
        "COMMSIZE": "Community size",
        "SCHSIZE": "School size",
        "STRATIO": "Student-teacher ratio",
        "STAFFSHORT": "Shortage of staff",
        "EDUSHORT": "Shortage of materials",
        "SCH_ESCS": "School mean ESCS",
    },
}
FEATURES = [v for b in BLOCKS.values() for v in b]
LABELS = {v: lab for b in BLOCKS.values() for v, lab in b.items()}
BLOCK_OF = {v: name for name, b in BLOCKS.items() for v in b}
SENSITIVITY_EXTRA = ["REPEAT", "GRADE", "HOMEPOS"]
MODIFIABLE_BLOCKS = ["Math attitudes", "Socio-emotional", "Classroom practices", "School climate", "Behaviours"]
