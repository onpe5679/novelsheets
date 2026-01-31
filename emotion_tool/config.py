"""Configuration and environment variables"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Gemini API key from environment
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')

# System instruction for Korean emotion analysis
SYSTEM_INSTRUCTION = """
Expert Korean emotion analyzer for visual novel dialogue.
Given a dialogue line and available character expressions, select the most appropriate expression.

Consider:
- Korean emotional expressions (정, 한, 눈치)
- Formality levels (존댓말, 반말)
- Emotional markers (ㅠㅠ, ㅋㅋ, 대박, 헐)
- Context and tone of the dialogue

Return the exact expression name from the available list.
"""

# Available character expressions (14 total)
EXPRESSIONS = [
    "default",    # 기본
    "absurd",     # 황당
    "cry1",       # 눈물1
    "cry2",       # 눈물2
    "question",   # 의문
    "serious",    # 그림자
    "shock",      # 충격
    "sigh",       # 한숨
    "smile",      # 웃음
    "stress",     # 불편
    "surprised",  # 멍
    "think",      # 고민
    "tired",      # 피로
    "confusion"   # 혼란
]
