"""Tests for Gemini emotion analyzer module"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from emotion_tool.analyzer import EmotionAnalyzer, ExpressionAnalysis
from emotion_tool.config import EXPRESSIONS


class TestEmotionAnalyzer:
    """Test suite for EmotionAnalyzer class"""
    
    def test_initialization_with_api_key(self):
        """Test analyzer initializes with explicit API key"""
        analyzer = EmotionAnalyzer(api_key="test_key_12345")
        assert analyzer.api_key == "test_key_12345"
        assert analyzer.model_name == "gemini-2.0-flash-exp"
    
    @patch.dict('os.environ', {}, clear=True)
    def test_initialization_without_api_key_raises_error(self):
        """Test analyzer raises ValueError when API key is missing"""
        with pytest.raises(ValueError, match="GEMINI_API_KEY not found"):
            EmotionAnalyzer()
    
    @patch('emotion_tool.analyzer.genai.Client')
    @patch('emotion_tool.analyzer.GEMINI_API_KEY', 'env_test_key')
    def test_initialization_uses_env_api_key(self, mock_client):
        """Test analyzer uses API key from environment"""
        analyzer = EmotionAnalyzer()
        assert analyzer.api_key == 'env_test_key'
    
    @patch('emotion_tool.analyzer.genai.Client')
    def test_analyze_emotion_returns_expression_analysis(self, mock_client):
        """Test analyze_emotion returns ExpressionAnalysis object"""
        # Mock API response
        mock_response = Mock()
        mock_response.text = '''{
            "text": "오늘 정말 기분이 좋아요!",
            "expression": "smile",
            "confidence": 0.95,
            "reasoning": "Positive emotion with exclamation mark indicates happiness"
        }'''
        
        mock_instance = mock_client.return_value
        mock_instance.models.generate_content.return_value = mock_response
        
        analyzer = EmotionAnalyzer(api_key="test_key")
        result = analyzer.analyze_emotion(
            text="오늘 정말 기분이 좋아요!",
            character="isha",
            available_expressions=EXPRESSIONS
        )
        
        assert isinstance(result, ExpressionAnalysis)
        assert result.text == "오늘 정말 기분이 좋아요!"
        assert result.expression == "smile"
        assert result.confidence == 0.95
        assert "happiness" in result.reasoning
    
    @patch('emotion_tool.analyzer.genai.Client')
    def test_analyze_emotion_with_sad_dialogue(self, mock_client):
        """Test analyze_emotion correctly identifies sad emotion"""
        mock_response = Mock()
        mock_response.text = '''{
            "text": "너무 슬퍼요 ㅠㅠ",
            "expression": "cry1",
            "confidence": 0.92,
            "reasoning": "Crying emoticon ㅠㅠ indicates sadness"
        }'''
        
        mock_instance = mock_client.return_value
        mock_instance.models.generate_content.return_value = mock_response
        
        analyzer = EmotionAnalyzer(api_key="test_key")
        result = analyzer.analyze_emotion(
            text="너무 슬퍼요 ㅠㅠ",
            character="isha",
            available_expressions=EXPRESSIONS
        )
        
        assert result.expression == "cry1"
        assert result.confidence == 0.92
    
    @patch('emotion_tool.analyzer.genai.Client')
    def test_analyze_emotion_with_shocked_dialogue(self, mock_client):
        """Test analyze_emotion correctly identifies shock emotion"""
        mock_response = Mock()
        mock_response.text = '''{
            "text": "헐! 대박!",
            "expression": "shock",
            "confidence": 0.88,
            "reasoning": "헐 and 대박 are Korean expressions of shock/surprise"
        }'''
        
        mock_instance = mock_client.return_value
        mock_instance.models.generate_content.return_value = mock_response
        
        analyzer = EmotionAnalyzer(api_key="test_key")
        result = analyzer.analyze_emotion(
            text="헐! 대박!",
            character="maria",
            available_expressions=["default", "shock", "smile"]
        )
        
        assert result.expression == "shock"
        assert result.confidence == 0.88
    
    @patch('emotion_tool.analyzer.genai.Client')
    def test_analyze_emotion_sends_correct_prompt(self, mock_client):
        """Test analyze_emotion sends properly formatted prompt to API"""
        mock_response = Mock()
        mock_response.text = '''{
            "text": "test",
            "expression": "default",
            "confidence": 0.5,
            "reasoning": "test"
        }'''
        
        mock_instance = mock_client.return_value
        mock_instance.models.generate_content.return_value = mock_response
        
        analyzer = EmotionAnalyzer(api_key="test_key")
        analyzer.analyze_emotion(
            text="테스트 대사입니다",
            character="isha",
            available_expressions=["default", "smile", "cry1"]
        )
        
        # Verify generate_content was called
        assert mock_instance.models.generate_content.called
        call_args = mock_instance.models.generate_content.call_args
        
        # Check prompt contains dialogue text
        prompt = call_args[1]['contents']
        assert "테스트 대사입니다" in prompt
        assert "isha" in prompt
        assert "default, smile, cry1" in prompt
    
    @patch('emotion_tool.analyzer.genai.Client')
    @patch('emotion_tool.analyzer.time.sleep')
    def test_exponential_backoff_on_429_error(self, mock_sleep, mock_client):
        """Test exponential backoff retries on 429 rate limit error"""
        mock_instance = mock_client.return_value
        
        # First 2 calls raise 429, third succeeds
        mock_instance.models.generate_content.side_effect = [
            Exception("429 Rate Limit Exceeded"),
            Exception("429 Rate Limit Exceeded"),
            Mock(text='{"text": "test", "expression": "default", "confidence": 0.5, "reasoning": "recovered after retry"}')
        ]
        
        analyzer = EmotionAnalyzer(api_key="test_key")
        result = analyzer.analyze_emotion("test", "isha", EXPRESSIONS)
        
        # Should have slept twice (2s, 4s)
        assert mock_sleep.call_count == 2
        assert mock_sleep.call_args_list[0][0][0] == 2  # First retry: 2s
        assert mock_sleep.call_args_list[1][0][0] == 4  # Second retry: 4s
        
        # Should eventually succeed
        assert result.expression == "default"
        assert "recovered" in result.reasoning
    
    @patch('emotion_tool.analyzer.genai.Client')
    @patch('emotion_tool.analyzer.time.sleep')
    def test_fallback_to_default_after_max_retries(self, mock_sleep, mock_client):
        """Test fallback to default expression after max retries"""
        mock_instance = mock_client.return_value
        
        # All 3 attempts fail with 429
        mock_instance.models.generate_content.side_effect = [
            Exception("429 Rate Limit Exceeded"),
            Exception("429 Rate Limit Exceeded"),
            Exception("429 Rate Limit Exceeded")
        ]
        
        analyzer = EmotionAnalyzer(api_key="test_key")
        result = analyzer.analyze_emotion("test", "isha", EXPRESSIONS)
        
        # Should have slept twice (not on final attempt)
        assert mock_sleep.call_count == 2
        
        # Should fallback to default
        assert result.expression == "default"
        assert result.confidence == 0.0
        assert "Failed after retries" in result.reasoning
    
    @patch('emotion_tool.analyzer.genai.Client')
    def test_non_429_error_raises_immediately(self, mock_client):
        """Test non-429 errors are raised immediately without retry"""
        mock_instance = mock_client.return_value
        mock_instance.models.generate_content.side_effect = Exception("500 Internal Server Error")
        
        analyzer = EmotionAnalyzer(api_key="test_key")
        
        with pytest.raises(Exception, match="500 Internal Server Error"):
            analyzer.analyze_emotion("test", "isha", EXPRESSIONS)
    
    @patch('emotion_tool.analyzer.genai.Client')
    def test_confidence_score_validation(self, mock_client):
        """Test confidence score is between 0.0 and 1.0"""
        mock_response = Mock()
        mock_response.text = '''{
            "text": "test",
            "expression": "smile",
            "confidence": 0.75,
            "reasoning": "test"
        }'''
        
        mock_instance = mock_client.return_value
        mock_instance.models.generate_content.return_value = mock_response
        
        analyzer = EmotionAnalyzer(api_key="test_key")
        result = analyzer.analyze_emotion("test", "isha", EXPRESSIONS)
        
        assert 0.0 <= result.confidence <= 1.0
    
    @patch('emotion_tool.analyzer.genai.Client')
    def test_expression_analysis_schema_validation(self, mock_client):
        """Test ExpressionAnalysis validates required fields"""
        # Test with missing field
        with pytest.raises(Exception):
            ExpressionAnalysis(
                text="test",
                expression="smile"
                # Missing confidence and reasoning
            )
        
        # Test with valid data
        analysis = ExpressionAnalysis(
            text="test",
            expression="smile",
            confidence=0.8,
            reasoning="test reasoning"
        )
        assert analysis.text == "test"
        assert analysis.expression == "smile"
        assert analysis.confidence == 0.8
        assert analysis.reasoning == "test reasoning"
    
    @patch('emotion_tool.analyzer.genai.Client')
    def test_analyze_emotion_with_limited_expressions(self, mock_client):
        """Test analyze_emotion works with limited expression set (like maria)"""
        mock_response = Mock()
        mock_response.text = '''{
            "text": "안녕하세요",
            "expression": "default",
            "confidence": 0.9,
            "reasoning": "Only default expression available for this character"
        }'''
        
        mock_instance = mock_client.return_value
        mock_instance.models.generate_content.return_value = mock_response
        
        analyzer = EmotionAnalyzer(api_key="test_key")
        result = analyzer.analyze_emotion(
            text="안녕하세요",
            character="maria",
            available_expressions=["default"]  # Maria only has default
        )
        
        assert result.expression == "default"
        assert result.confidence == 0.9
