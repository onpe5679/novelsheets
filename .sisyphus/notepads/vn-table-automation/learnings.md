## Task 2: Excel Handler Module - Learnings

### TDD Implementation Success
- Followed strict TDD: wrote 15 comprehensive tests FIRST, then implemented
- All tests passed on first full run after fixing column name mismatches
- Test coverage includes: initialization, dialogue filtering, expression mapping, updates, and save operations

### Excel Column Name Discovery
**Critical Finding**: Actual column names differ from task description
- Task spec said: `String_ID\n//대사 스트링 ID`
- Actual column: `String_ID\n//StringTable 확인`
- Task spec said: `Character_M_ID\n//캐릭터 모델 ID`
- Actual column: `Character_M_ID` (no Korean suffix)

**Lesson**: Always verify actual Excel structure before writing tests. Used pandas to inspect:
```python
df = pd.read_excel('fest_table.xlsx', sheet_name='ScriptTable', nrows=1)
for col in df.columns:
    print(repr(col))
```

### Hybrid Approach: openpyxl + pandas
**Why both libraries?**
- **pandas**: Excellent for reading/filtering data (get_dialogues, get_expression_mapping)
- **openpyxl**: Required for writing to preserve Excel formatting (update_character_m_id, save_workbook)

**Key insight**: pandas `to_excel()` destroys formatting. Must use openpyxl for saves.

### Dialogue Filtering Implementation
- ScriptTable has 3,866 total rows
- Only 40 rows have `SpeakerStringID` (dialogue rows)
- 3,826 rows are narration (SpeakerStringID is NaN)
- Filter: `df[df['SpeakerStringID\n//대사치는 인물'].notna()]`

### Expression Mapping Structure
Successfully parsed CharacterTable into nested dict:
```python
{
    'isha': {
        'default': 1101001,
        'smile': 1109001,
        # ... 14 total expressions
    },
    'maria': {
        'default': 1101002  # Only 1 expression
    }
}
```

**ID Format Validation**: 11XXYYZ
- XX = 표정 번호 (01-14)
- YY = 캐릭터 번호 (01=isha, 02=maria)
- Z = 1 (constant)

### Update Strategy with openpyxl
To preserve formatting when updating Character_M_ID:
1. Load workbook with openpyxl (not pandas)
2. Find column indices dynamically from header row
3. Iterate rows to find matching ID
4. Update cell value directly
5. Save with openpyxl (preserves all formatting, formulas, styles)

### Test Organization
Organized tests into logical classes:
- `TestExcelHandlerInit`: Initialization and file loading
- `TestGetDialogues`: Dialogue extraction and filtering
- `TestGetExpressionMapping`: Character expression parsing
- `TestUpdateCharacterMID`: Row updates
- `TestSaveWorkbook`: File saving and preservation

### Performance Notes
- Loading fest_table.xlsx: ~1-2 seconds
- 15 tests complete in ~5.5 seconds
- openpyxl warnings about "Data Validation extension" are harmless

### Dependencies Confirmed
- openpyxl 3.1.5: Excel read/write with formatting preservation
- pandas 3.0.0: Data filtering and manipulation
- pytest 9.0.2: Test framework

### Next Steps for Integration
ExcelHandler is ready for:
- Task 3: Emotion Analyzer (will use get_dialogues() and get_expression_mapping())
- Task 4: GUI (will use update_character_m_id() and save_workbook())

## Task 3: Gemini Analyzer Module - Learnings

### TDD Success with Mocked API
- Followed strict TDD: wrote 13 comprehensive tests FIRST with mocked API calls
- All tests passed after fixing import paths and API usage
- Test coverage: initialization, emotion analysis, exponential backoff, error handling, schema validation
- **Critical**: Used `unittest.mock` to avoid real API calls in tests

### Google Gemini SDK API Discovery
**Key Finding**: `google-genai` SDK structure differs from initial assumptions
- Correct import: `from google.genai import types`
- Config class: `types.GenerateContentConfig` (NOT `genai.GenerateContentConfig`)
- Client initialization: `genai.Client(api_key=api_key)`
- Model name: `"gemini-2.0-flash-exp"` (latest flash model)

**Lesson**: Always verify SDK structure before implementation. Used Python introspection:
```python
from google import genai
print([m for m in dir(genai.types) if 'GenerateContent' in m])
# Found: GenerateContentConfig, GenerateContentResponse, etc.
```

### Structured Output with Pydantic
Successfully integrated Pydantic schema with Gemini API:
```python
class ExpressionAnalysis(BaseModel):
    text: str
    expression: str
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str

# Pass to API
config=types.GenerateContentConfig(
    response_mime_type="application/json",
    response_schema=ExpressionAnalysis
)
```

**Benefit**: Type-safe responses with automatic validation

### Exponential Backoff Implementation
Implemented robust retry logic for rate limiting:
- Max retries: 3 attempts
- Wait times: 2s, 4s, 8s (exponential: `base_wait * (2 ** attempt)`)
- Only retry on 429 errors (rate limit)
- Non-429 errors raise immediately
- Fallback to "default" expression after all retries fail

**Test verification**: Mocked `time.sleep` to verify backoff timing without delays

### Configuration Management
- Used `python-dotenv` to load `.env` file
- `GEMINI_API_KEY` loaded from environment (not hardcoded)
- Config module can be imported without API key (for constants)
- 14 expressions defined in `EXPRESSIONS` constant
- System instruction optimized for Korean emotion analysis

### Test Organization
Organized 13 tests into logical groups:
- **Initialization**: API key handling (explicit, env, missing)
- **Emotion Analysis**: Various Korean dialogues (happy, sad, shocked)
- **Prompt Verification**: Correct API call structure
- **Error Handling**: Exponential backoff, fallback, non-429 errors
- **Schema Validation**: Pydantic model validation, confidence bounds
- **Edge Cases**: Limited expressions (maria character)

### Mock Patterns for API Testing
**Pattern for mocking Gemini API**:
```python
@patch('emotion_tool.analyzer.genai.Client')
def test_analyze_emotion(self, mock_client):
    mock_response = Mock()
    mock_response.text = '{"text": "...", "expression": "smile", ...}'
    
    mock_instance = mock_client.return_value
    mock_instance.models.generate_content.return_value = mock_response
    
    analyzer = EmotionAnalyzer(api_key="test_key")
    result = analyzer.analyze_emotion(...)
```

**Key insight**: Mock the Client class, then set return values on the instance

### Korean Emotion Analysis Strategy
System instruction considers:
- **정, 한, 눈치**: Korean emotional concepts
- **존댓말/반말**: Formality levels affect emotion perception
- **Emotional markers**: ㅠㅠ (crying), ㅋㅋ (laughing), 대박 (wow), 헐 (shock)

**Direct expression selection**: AI selects expression name directly from available list (no intermediate emotion classification)

### Performance Notes
- 13 tests complete in ~0.76 seconds
- All tests use mocked API (no network calls)
- Config verification: 14 expressions, 370-char system instruction
- No real API key needed for tests

### Dependencies Confirmed
- google-genai 1.61.0: Gemini API client
- pydantic 2.10.6: Schema validation
- python-dotenv 1.2.1: Environment variable loading
- pytest 9.0.2: Test framework with mocking

### Type Hints and Optional Parameters
Fixed type hint issue:
- Changed `api_key: str = None` to `api_key: Optional[str] = None`
- Prevents LSP errors about None not assignable to str
- Imported `Optional` from `typing`

### Next Steps for Integration
EmotionAnalyzer is ready for:
- Task 4: GUI integration (will call `analyze_emotion()` for each dialogue)
- Integration with ExcelHandler (get available expressions per character)
- Batch processing optimization (optional future enhancement)

### Rate Limiting Considerations
- Free tier: 15 RPM, 1,500 RPD
- Exponential backoff handles temporary rate limits
- Fallback ensures graceful degradation
- Consider batch API for production (future optimization)
