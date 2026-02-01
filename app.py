"""Streamlit Web Excel Editor for Visual Novel Script"""

import streamlit as st
import pandas as pd
import tempfile
import os
from pathlib import Path
from st_aggrid import AgGrid, GridOptionsBuilder, GridUpdateMode, DataReturnMode  # type: ignore
from emotion_tool.excel_handler import ExcelHandler
from emotion_tool.analyzer import EmotionAnalyzer
from emotion_tool.config import EXPRESSIONS

# Page config
st.set_page_config(
    page_title="Visual Novel Script Editor",
    page_icon="🎭",
    layout="wide",
    initial_sidebar_state="expanded"
)


def load_excel_to_session(file_path: str):
    """Load Excel file and store DataFrames in session state."""
    handler = ExcelHandler(file_path)
    
    # Load all sheets as DataFrames
    st.session_state['script_df'] = pd.read_excel(file_path, sheet_name='ScriptTable')
    st.session_state['string_df'] = pd.read_excel(file_path, sheet_name='StringTable')
    st.session_state['character_df'] = pd.read_excel(file_path, sheet_name='CharacterTable')
    
    # Store handler and file path
    st.session_state['handler'] = handler
    st.session_state['file_path'] = file_path
    st.session_state['file_loaded'] = True
    
    # Build expression mapping
    st.session_state['expression_mapping'] = handler.get_expression_mapping()


def save_changes_to_excel(output_path: str):
    """Save modified DataFrames back to Excel while preserving formatting."""
    if 'handler' not in st.session_state:
        return False
    
    handler = st.session_state['handler']
    wb = handler.workbook
    
    # Update ScriptTable
    if 'script_df' in st.session_state:
        ws = wb['ScriptTable']
        df = st.session_state['script_df']
        
        # Get header row to find column positions
        headers = [cell.value for cell in ws[1]]
        
        # Update each cell (skip header row)
        for row_idx, row_data in df.iterrows():
            excel_row = row_idx + 2  # Excel is 1-indexed, skip header
            for col_idx, col_name in enumerate(df.columns):
                value = row_data[col_name]
                # Handle NaN
                if pd.isna(value):
                    value = None
                ws.cell(row=excel_row, column=col_idx + 1, value=value)
    
    # Save workbook
    handler.save_workbook(output_path)
    return True


def create_aggrid(df: pd.DataFrame, key: str, editable_columns: list | None = None, height: int = 600):
    """Create an editable AgGrid with row selection."""
    gb = GridOptionsBuilder.from_dataframe(df)
    
    # Default column config
    gb.configure_default_column(
        resizable=True,
        filterable=True,
        sortable=True,
        editable=False,
        wrapText=True,
        autoHeight=True
    )
    
    # Make specific columns editable
    if editable_columns:
        for col in editable_columns:
            if col in df.columns:
                gb.configure_column(col, editable=True)
    
    # Configure selection
    gb.configure_selection(
        selection_mode='multiple',
        use_checkbox=True,
        header_checkbox=True,
        suppressRowClickSelection=True
    )
    
    # Pagination for large datasets
    gb.configure_pagination(paginationAutoPageSize=False, paginationPageSize=50)
    
    # Grid options
    grid_options = gb.build()
    
    # Custom CSS for better visibility
    custom_css = {
        ".ag-row-selected": {"background-color": "#e3f2fd !important"},
        ".ag-header-cell-label": {"font-weight": "bold"},
    }
    
    response = AgGrid(
        df,
        gridOptions=grid_options,
        update_mode=GridUpdateMode.MODEL_CHANGED,
        data_return_mode=DataReturnMode.FILTERED_AND_SORTED,
        fit_columns_on_grid_load=False,
        height=height,
        allow_unsafe_jscode=True,
        enable_enterprise_modules=False,
        key=key,
        custom_css=custom_css
    )
    
    return response


def get_string_text(script_df: pd.DataFrame, string_df: pd.DataFrame) -> pd.DataFrame:
    """Join ScriptTable with StringTable to get dialogue text."""
    # Find String_ID column (may have comment suffix)
    string_id_col = [c for c in script_df.columns if 'String_ID' in c][0]
    
    # Get string texts
    string_dict = dict(zip(string_df['ID'], string_df['String_Text_kr']))
    
    # Add text column to script_df view
    script_df['_DialogueText'] = script_df[string_id_col].map(lambda x: string_dict.get(x, ''))
    
    return script_df


def main():
    st.title("🎭 Visual Novel Script Editor")
    st.markdown("비주얼 노벨 스크립트 테이블 편집 도구 (Excel 기반)")
    
    # Sidebar - File management & Tools
    with st.sidebar:
        st.header("📂 파일 관리")
        
        # File upload
        uploaded_file = st.file_uploader(
            "Excel 파일 업로드",
            type=["xlsx"],
            help="ScriptTable, StringTable, CharacterTable 시트 포함 파일"
        )
        
        if uploaded_file:
            # Save to temp file
            with tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx") as tmp:
                tmp.write(uploaded_file.getvalue())
                tmp_path = tmp.name
            
            if st.button("📥 파일 불러오기", type="primary", use_container_width=True):
                try:
                    load_excel_to_session(tmp_path)
                    st.success("파일 로드 완료!")
                    st.rerun()
                except Exception as e:
                    st.error(f"로드 실패: {e}")
        
        # Or use default file
        default_file = Path("fest_table.xlsx")
        if default_file.exists():
            if st.button("📄 기본 파일 사용 (fest_table.xlsx)", use_container_width=True):
                try:
                    load_excel_to_session(str(default_file))
                    st.success("기본 파일 로드 완료!")
                    st.rerun()
                except Exception as e:
                    st.error(f"로드 실패: {e}")
        
        st.divider()
        
        # Save button
        if st.session_state.get('file_loaded'):
            st.header("💾 저장")
            
            if st.button("💾 변경사항 저장", type="primary", use_container_width=True):
                with tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx") as tmp:
                    if save_changes_to_excel(tmp.name):
                        st.session_state['download_path'] = tmp.name
                        st.success("저장 완료! 아래에서 다운로드하세요.")
            
            if st.session_state.get('download_path'):
                with open(st.session_state['download_path'], 'rb') as f:
                    st.download_button(
                        "📥 Excel 다운로드",
                        data=f.read(),
                        file_name="script_table_edited.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True
                    )
            
            st.divider()
            
            # AI Tools section
            st.header("🛠️ AI 도구")
            
            # API Key
            api_key = st.text_input(
                "Gemini API Key",
                type="password",
                help="Google Gemini API 키 (표정 추천 기능에 필요)"
            )
            if api_key:
                st.session_state['api_key'] = api_key
            
            st.markdown("**선택한 행에 적용:**")
            
            col1, col2 = st.columns(2)
            with col1:
                if st.button("🎭 표정 추천", use_container_width=True, help="선택한 행의 대사를 분석하여 표정 추천"):
                    st.session_state['tool_action'] = 'expression'
            with col2:
                if st.button("🎵 BGM 적용", use_container_width=True, help="선택한 행에 BGM 일괄 적용"):
                    st.session_state['tool_action'] = 'bgm'
            
            if st.button("🎤 더빙 매칭", use_container_width=True, help="파일명 규칙에 따라 더빙 매칭"):
                st.session_state['tool_action'] = 'dubbing'
            
            st.divider()
            
            # Expression list reference
            st.subheader("📋 표정 목록")
            expr_data = {
                "코드": EXPRESSIONS,
                "설명": ["기본", "황당", "눈물1", "눈물2", "의문", "그림자", "충격", "한숨", "웃음", "불편", "멍", "고민", "피로", "혼란"]
            }
            st.dataframe(pd.DataFrame(expr_data), hide_index=True, use_container_width=True)
    
    # Main content area
    if not st.session_state.get('file_loaded'):
        st.info("👈 사이드바에서 Excel 파일을 업로드하거나 기본 파일을 불러오세요.")
        return
    
    # Sheet tabs
    tab_script, tab_string, tab_character = st.tabs([
        "📜 ScriptTable",
        "💬 StringTable", 
        "👤 CharacterTable"
    ])
    
    # ScriptTable tab
    with tab_script:
        st.subheader("ScriptTable 편집")
        
        script_df = st.session_state['script_df'].copy()
        string_df = st.session_state['string_df']
        
        # Add dialogue text for reference
        script_df = get_string_text(script_df, string_df)
        
        # Show row count
        st.caption(f"총 {len(script_df)} 행")
        
        # Editable columns for ScriptTable
        editable_cols = [
            c for c in script_df.columns 
            if any(x in c for x in ['Character_M_ID', 'BGM', 'Dubbing', 'SpeakerStringID'])
        ]
        
        # Create grid
        grid_response = create_aggrid(script_df, key='script_grid', editable_columns=editable_cols)
        
        # Update session state with edited data
        if grid_response['data'] is not None:
            updated_df = pd.DataFrame(grid_response['data'])
            # Remove the helper column before saving
            if '_DialogueText' in updated_df.columns:
                updated_df = updated_df.drop(columns=['_DialogueText'])
            st.session_state['script_df'] = updated_df
        
        # Handle selected rows for AI tools
        selected_rows = grid_response.get('selected_rows')
        if selected_rows is not None and len(selected_rows) > 0:
            st.success(f"✅ {len(selected_rows)}개 행 선택됨")
            st.session_state['selected_rows'] = selected_rows
        else:
            if 'selected_rows' in st.session_state:
                del st.session_state['selected_rows']
        
        # AI Tool execution area
        tool_action = st.session_state.get('tool_action')
        
        if tool_action == 'expression':
            st.divider()
            st.subheader("🎭 표정 자동 추천")
            
            if 'selected_rows' not in st.session_state:
                st.warning("먼저 행을 선택하세요 (체크박스 클릭)")
            elif not st.session_state.get('api_key'):
                st.warning("사이드바에서 Gemini API Key를 입력하세요")
            else:
                selected = st.session_state['selected_rows']
                st.info(f"선택된 {len(selected)}개 행에 대해 표정 추천을 실행합니다.")
                
                if st.button("🚀 추천 실행", type="primary"):
                    try:
                        analyzer = EmotionAnalyzer(api_key=st.session_state['api_key'])
                        mapping = st.session_state['expression_mapping']
                        
                        progress = st.progress(0)
                        results = []
                        
                        for idx, row in enumerate(selected):
                            progress.progress((idx + 1) / len(selected))
                            
                            # Get dialogue text
                            text = row.get('_DialogueText', '')
                            if not text or pd.isna(text):
                                continue
                            
                            # Analyze
                            character = 'isha'  # Default
                            available_expr = list(mapping.get(character, {}).keys())
                            
                            result = analyzer.analyze_emotion(str(text), character, available_expr)
                            expr_id = mapping.get(character, {}).get(result.expression)
                            
                            results.append({
                                'ID': row['ID'],
                                '대사': str(text)[:40] + '...' if len(str(text)) > 40 else text,
                                '추천 표정': result.expression,
                                '표정 ID': expr_id,
                                '신뢰도': f"{result.confidence:.2f}",
                                '이유': result.reasoning[:30] + '...'
                            })
                            
                            # Update DataFrame
                            if expr_id:
                                char_m_id_col = [c for c in st.session_state['script_df'].columns if 'Character_M_ID' in c][0]
                                mask = st.session_state['script_df']['ID'] == row['ID']
                                st.session_state['script_df'].loc[mask, char_m_id_col] = expr_id
                        
                        st.success(f"✅ {len(results)}개 행 처리 완료!")
                        st.dataframe(pd.DataFrame(results), use_container_width=True)
                        
                        # Clear action
                        st.session_state['tool_action'] = None
                        st.rerun()
                        
                    except Exception as e:
                        st.error(f"오류: {e}")
        
        elif tool_action == 'bgm':
            st.divider()
            st.subheader("🎵 BGM 일괄 적용")
            
            if 'selected_rows' not in st.session_state:
                st.warning("먼저 행을 선택하세요")
            else:
                selected = st.session_state['selected_rows']
                st.info(f"선택된 {len(selected)}개 행에 BGM을 적용합니다.")
                
                bgm_value = st.text_input("BGM 값 입력", placeholder="예: bgm_001")
                
                if bgm_value and st.button("적용", type="primary"):
                    bgm_col = [c for c in st.session_state['script_df'].columns if 'BGM' in c]
                    if bgm_col:
                        bgm_col = bgm_col[0]
                        for row in selected:
                            mask = st.session_state['script_df']['ID'] == row['ID']
                            st.session_state['script_df'].loc[mask, bgm_col] = bgm_value
                        
                        st.success(f"✅ {len(selected)}개 행에 BGM '{bgm_value}' 적용됨")
                        st.session_state['tool_action'] = None
                        st.rerun()
        
        elif tool_action == 'dubbing':
            st.divider()
            st.subheader("🎤 더빙 매칭")
            
            st.info("""
            **더빙 파일명 규칙:**
            - 형식: `{scene_id}_{line_number}.wav`
            - 예: `scene01_001.wav`, `scene01_002.wav`
            
            ScriptTable의 ID를 기반으로 더빙 파일명을 자동 생성합니다.
            """)
            
            prefix = st.text_input("파일명 접두어", value="scene01", placeholder="예: scene01")
            
            if 'selected_rows' not in st.session_state:
                st.warning("먼저 행을 선택하세요")
            else:
                selected = st.session_state['selected_rows']
                
                if st.button("더빙 매칭 실행", type="primary"):
                    dubbing_col = [c for c in st.session_state['script_df'].columns if 'Dubbing' in c]
                    if dubbing_col:
                        dubbing_col = dubbing_col[0]
                        
                        for idx, row in enumerate(selected, 1):
                            dubbing_name = f"{prefix}_{idx:03d}"
                            mask = st.session_state['script_df']['ID'] == row['ID']
                            st.session_state['script_df'].loc[mask, dubbing_col] = dubbing_name
                        
                        st.success(f"✅ {len(selected)}개 행에 더빙 파일명 매칭됨")
                        st.session_state['tool_action'] = None
                        st.rerun()
    
    # StringTable tab
    with tab_string:
        st.subheader("StringTable 편집")
        
        string_df = st.session_state['string_df'].copy()
        st.caption(f"총 {len(string_df)} 행")
        
        # Editable columns
        editable_cols = ['String_Text_kr', 'String_Text_en', 'String_Text_jp']
        editable_cols = [c for c in editable_cols if c in string_df.columns]
        
        grid_response = create_aggrid(string_df, key='string_grid', editable_columns=editable_cols)
        
        if grid_response['data'] is not None:
            st.session_state['string_df'] = pd.DataFrame(grid_response['data'])
    
    # CharacterTable tab
    with tab_character:
        st.subheader("CharacterTable (읽기 전용)")
        
        char_df = st.session_state['character_df'].copy()
        st.caption(f"총 {len(char_df)} 행")
        
        # Read-only grid
        grid_response = create_aggrid(char_df, key='char_grid', editable_columns=[], height=400)
        
        # Show expression mapping
        st.divider()
        st.subheader("📊 표정 매핑 요약")
        
        mapping = st.session_state.get('expression_mapping', {})
        for char, expressions in mapping.items():
            with st.expander(f"**{char.upper()}** ({len(expressions)}개 표정)"):
                mapping_df = pd.DataFrame([
                    {"표정": expr, "ID": expr_id}
                    for expr, expr_id in expressions.items()
                ])
                st.dataframe(mapping_df, hide_index=True, use_container_width=True)


if __name__ == "__main__":
    main()
