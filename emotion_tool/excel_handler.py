"""Excel file handling with openpyxl"""
import openpyxl
import pandas as pd
from typing import Dict, List
from pathlib import Path


class ExcelHandler:
    """Handle Excel workbook operations for VN dialogue tables"""
    
    def __init__(self, filepath: str):
        """
        Load Excel workbook with openpyxl.
        
        Args:
            filepath: Path to Excel file
            
        Raises:
            FileNotFoundError: If file doesn't exist
        """
        self.filepath = filepath
        
        # Check file exists
        if not Path(filepath).exists():
            raise FileNotFoundError(f"Excel file not found: {filepath}")
        
        # Load workbook with openpyxl (preserves formatting)
        self.workbook = openpyxl.load_workbook(filepath)
    
    def get_dialogues(self) -> List[Dict]:
        """
        Extract dialogue rows from ScriptTable.
        Returns only rows where SpeakerStringID is not NaN (excludes narration).
        
        Returns:
            List of dictionaries, each representing a dialogue row
        """
        # Use pandas to read ScriptTable for easier filtering
        df = pd.read_excel(self.filepath, sheet_name='ScriptTable')
        
        # Filter: SpeakerStringID not NaN (exclude narration rows)
        # Column name includes Korean text and newline
        speaker_col = 'SpeakerStringID\n//대사치는 인물'
        dialogues = df[df[speaker_col].notna()]
        
        return dialogues.to_dict('records')
    
    def get_expression_mapping(self) -> Dict[str, Dict[str, int]]:
        """
        Load character expression mappings from CharacterTable.
        
        Returns:
            Nested dict: {'isha': {'default': 1101001, 'smile': 1109001, ...}, ...}
            
        Example:
            {
                'isha': {
                    'default': 1101001,
                    'smile': 1109001,
                    ...
                },
                'maria': {
                    'default': 1101002
                }
            }
        """
        # Read CharacterTable
        char_df = pd.read_excel(self.filepath, sheet_name='CharacterTable')
        
        mapping = {}
        for _, row in char_df.iterrows():
            character = row['Character'].lower()  # Normalize to lowercase
            expression = row['Body']
            expr_id = int(row['ID'])  # Ensure integer
            
            if character not in mapping:
                mapping[character] = {}
            mapping[character][expression] = expr_id
        
        return mapping
    
    def update_character_m_id(self, script_id: int, expression_id: int):
        """
        Update Character_M_ID for a specific ScriptTable row.
        Uses openpyxl to preserve formatting.
        
        Args:
            script_id: ID of the script row to update
            expression_id: New Character_M_ID value
        """
        ws = self.workbook['ScriptTable']
        
        # Find column indices from header row
        header_row = next(ws.iter_rows(min_row=1, max_row=1, values_only=False))
        
        id_col_idx = None
        char_m_id_col_idx = None
        
        for idx, cell in enumerate(header_row):
            if cell.value == 'ID':
                id_col_idx = idx
            elif cell.value and 'Character_M_ID' in str(cell.value):
                char_m_id_col_idx = idx
        
        if id_col_idx is None or char_m_id_col_idx is None:
            raise ValueError("Could not find required columns in ScriptTable")
        
        # Find and update the row
        for row in ws.iter_rows(min_row=2):  # Skip header
            if row[id_col_idx].value == script_id:
                row[char_m_id_col_idx].value = expression_id
                break
    
    def save_workbook(self, output_path: str):
        """
        Save workbook preserving formatting.
        
        Args:
            output_path: Path to save the workbook
        """
        self.workbook.save(output_path)
