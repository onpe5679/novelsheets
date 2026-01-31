"""Tests for Excel handler module"""
import pytest
import pandas as pd
from pathlib import Path
from emotion_tool.excel_handler import ExcelHandler


@pytest.fixture
def test_excel_path():
    """Path to test Excel file"""
    return 'fest_table.xlsx'


@pytest.fixture
def handler(test_excel_path):
    """Create ExcelHandler instance"""
    return ExcelHandler(test_excel_path)


class TestExcelHandlerInit:
    """Test ExcelHandler initialization"""
    
    def test_load_workbook(self, handler):
        """Test that workbook loads successfully"""
        assert handler.workbook is not None
        assert handler.filepath == 'fest_table.xlsx'
    
    def test_load_nonexistent_file(self):
        """Test that loading nonexistent file raises error"""
        with pytest.raises(FileNotFoundError):
            ExcelHandler('nonexistent.xlsx')


class TestGetDialogues:
    """Test dialogue extraction from ScriptTable"""
    
    def test_get_dialogues_excludes_narration(self, handler):
        """Test that narration rows (SpeakerStringID NaN) are excluded"""
        dialogues = handler.get_dialogues()
        
        # Should return only 40 dialogue rows, not 3866 total
        assert len(dialogues) == 40
        
        # All returned rows should have SpeakerStringID
        for dialogue in dialogues:
            assert 'SpeakerStringID\n//대사치는 인물' in dialogue
            assert dialogue['SpeakerStringID\n//대사치는 인물'] is not None
            assert not pd.isna(dialogue['SpeakerStringID\n//대사치는 인물'])
    
    def test_get_dialogues_returns_list_of_dicts(self, handler):
        """Test that get_dialogues returns list of dictionaries"""
        dialogues = handler.get_dialogues()
        
        assert isinstance(dialogues, list)
        assert all(isinstance(d, dict) for d in dialogues)
    
    def test_get_dialogues_contains_required_columns(self, handler):
        """Test that dialogue rows contain required columns"""
        dialogues = handler.get_dialogues()
        
        required_columns = [
            'ID',
            'String_ID\n//StringTable 확인',
            'Character_M_ID',
            'SpeakerStringID\n//대사치는 인물'
        ]
        
        for dialogue in dialogues:
            for col in required_columns:
                assert col in dialogue


class TestGetExpressionMapping:
    """Test character expression mapping extraction"""
    
    def test_get_expression_mapping_structure(self, handler):
        """Test that expression mapping has correct structure"""
        mapping = handler.get_expression_mapping()
        
        assert isinstance(mapping, dict)
        assert 'isha' in mapping
        assert 'maria' in mapping
    
    def test_isha_has_14_expressions(self, handler):
        """Test that isha has 14 expressions"""
        mapping = handler.get_expression_mapping()
        
        assert len(mapping['isha']) == 14
    
    def test_maria_has_1_expression(self, handler):
        """Test that maria has 1 expression"""
        mapping = handler.get_expression_mapping()
        
        assert len(mapping['maria']) == 1
    
    def test_expression_id_structure(self, handler):
        """Test that expression IDs follow 11XXYYZ format"""
        mapping = handler.get_expression_mapping()
        
        # Check isha smile expression (표정09 = smile, 캐릭터01 = isha)
        assert 'smile' in mapping['isha']
        assert mapping['isha']['smile'] == 1109001
        
        # Check isha default expression (표정01 = default)
        assert 'default' in mapping['isha']
        assert mapping['isha']['default'] == 1101001
    
    def test_all_expression_ids_are_integers(self, handler):
        """Test that all expression IDs are integers"""
        mapping = handler.get_expression_mapping()
        
        for character, expressions in mapping.items():
            for expr_name, expr_id in expressions.items():
                assert isinstance(expr_id, int)


class TestUpdateCharacterMID:
    """Test updating Character_M_ID in ScriptTable"""
    
    def test_update_character_m_id(self, handler, tmp_path):
        """Test updating Character_M_ID for a specific row"""
        # Get first dialogue row ID
        dialogues = handler.get_dialogues()
        first_dialogue_id = dialogues[0]['ID']
        
        # Update with test expression ID
        test_expression_id = 1109001  # isha smile
        handler.update_character_m_id(first_dialogue_id, test_expression_id)
        
        # Save to temp file
        temp_file = tmp_path / "test_output.xlsx"
        handler.save_workbook(str(temp_file))
        
        # Reload and verify
        new_handler = ExcelHandler(str(temp_file))
        new_dialogues = new_handler.get_dialogues()
        
        # Find the updated row
        updated_row = next(d for d in new_dialogues if d['ID'] == first_dialogue_id)
        assert updated_row['Character_M_ID'] == test_expression_id
    
    def test_update_preserves_other_rows(self, handler, tmp_path):
        """Test that updating one row doesn't affect others"""
        dialogues = handler.get_dialogues()
        original_count = len(dialogues)
        
        # Update first row
        first_dialogue_id = dialogues[0]['ID']
        handler.update_character_m_id(first_dialogue_id, 1109001)
        
        # Save to temp file
        temp_file = tmp_path / "test_output.xlsx"
        handler.save_workbook(str(temp_file))
        
        # Reload and verify count unchanged
        new_handler = ExcelHandler(str(temp_file))
        new_dialogues = new_handler.get_dialogues()
        
        assert len(new_dialogues) == original_count


class TestSaveWorkbook:
    """Test saving workbook with formatting preservation"""
    
    def test_save_workbook_creates_file(self, handler, tmp_path):
        """Test that save_workbook creates output file"""
        output_path = tmp_path / "output.xlsx"
        handler.save_workbook(str(output_path))
        
        assert output_path.exists()
    
    def test_save_workbook_preserves_sheets(self, handler, tmp_path):
        """Test that all sheets are preserved"""
        output_path = tmp_path / "output.xlsx"
        handler.save_workbook(str(output_path))
        
        # Reload and check sheets
        new_handler = ExcelHandler(str(output_path))
        original_sheets = handler.workbook.sheetnames
        new_sheets = new_handler.workbook.sheetnames
        
        assert original_sheets == new_sheets
    
    def test_save_workbook_preserves_dialogue_count(self, handler, tmp_path):
        """Test that dialogue count is preserved after save"""
        original_dialogues = handler.get_dialogues()
        original_count = len(original_dialogues)
        
        output_path = tmp_path / "output.xlsx"
        handler.save_workbook(str(output_path))
        
        # Reload and verify
        new_handler = ExcelHandler(str(output_path))
        new_dialogues = new_handler.get_dialogues()
        
        assert len(new_dialogues) == original_count
