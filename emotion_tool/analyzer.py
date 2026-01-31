"""Emotion analysis using Gemini API"""

from google import genai
from google.genai import types
from pydantic import BaseModel, Field
import time
from typing import List, Optional
from .config import GEMINI_API_KEY, SYSTEM_INSTRUCTION


class ExpressionAnalysis(BaseModel):
    """Pydantic schema for structured emotion analysis output"""
    text: str = Field(description="Original Korean dialogue text")
    expression: str = Field(description="Selected expression name from available list")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence score between 0.0 and 1.0")
    reasoning: str = Field(description="Brief explanation for expression selection")


class EmotionAnalyzer:
    """Analyzes Korean dialogue emotion using Google Gemini API"""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize EmotionAnalyzer with Gemini API client.
        
        Args:
            api_key: Gemini API key (defaults to GEMINI_API_KEY from environment)
        
        Raises:
            ValueError: If API key is not provided and not found in environment
        """
        self.api_key = api_key or GEMINI_API_KEY
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY not found in environment")
        
        self.client = genai.Client(api_key=self.api_key)
        self.model_name = "gemini-2.0-flash-exp"
    
    def analyze_emotion(
        self, 
        text: str, 
        character: str, 
        available_expressions: List[str]
    ) -> ExpressionAnalysis:
        """
        Analyze Korean dialogue and select appropriate expression.
        
        Uses Gemini API with structured output to directly select the best
        expression from available options. Implements exponential backoff
        for rate limiting (429 errors).
        
        Args:
            text: Korean dialogue text to analyze
            character: Character name (e.g., "isha", "maria")
            available_expressions: List of expression names available for this character
        
        Returns:
            ExpressionAnalysis with selected expression, confidence, and reasoning
        
        Raises:
            Exception: For non-429 API errors (raised immediately without retry)
        """
        prompt = f"""
Analyze this Korean dialogue and select the most appropriate expression.

Dialogue: "{text}"
Character: {character}
Available expressions: {', '.join(available_expressions)}

Select ONE expression from the available list that best matches the emotion/tone.
"""
        
        # Exponential backoff for rate limiting
        max_retries = 3
        base_wait = 2
        
        for attempt in range(max_retries):
            try:
                response = self.client.models.generate_content(
                    model=self.model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_INSTRUCTION,
                        response_mime_type="application/json",
                        response_schema=ExpressionAnalysis
                    )
                )
                
                # Parse JSON response into Pydantic model
                result = ExpressionAnalysis.model_validate_json(response.text)
                return result
                
            except Exception as e:
                # Retry only on 429 rate limit errors
                if "429" in str(e) and attempt < max_retries - 1:
                    wait_time = base_wait * (2 ** attempt)
                    time.sleep(wait_time)
                    continue
                # Non-429 errors or final retry: raise or fallback
                if attempt == max_retries - 1:
                    # Final retry failed, return fallback
                    break
                raise
        
        # Fallback if all retries fail
        return ExpressionAnalysis(
            text=text,
            expression="default",
            confidence=0.0,
            reasoning="Failed after retries, using default"
        )
