"""CustomTkinter GUI for Visual Novel Expression Assigner"""

import customtkinter as ctk
from tkinter import filedialog, messagebox
import threading
import pandas as pd
from typing import Optional
from .excel_handler import ExcelHandler
from .analyzer import EmotionAnalyzer


class EmotionAssignerApp(ctk.CTk):
    """Main GUI application for emotion-based expression assignment"""
    
    def __init__(self):
        super().__init__()
        
        # Window setup
        self.title("Visual Novel Expression Assigner")
        self.geometry("700x600")
        
        # Variables
        self.input_file = ctk.StringVar()
        self.mode = ctk.StringVar(value="unassigned")
        self.handler: Optional[ExcelHandler] = None
        self.analyzer: Optional[EmotionAnalyzer] = None
        
        # Build UI
        self._create_widgets()
    
    def _create_widgets(self):
        """Create all GUI widgets"""
        # File selection frame
        file_frame = ctk.CTkFrame(self)
        file_frame.pack(pady=10, padx=20, fill="x")
        
        ctk.CTkLabel(file_frame, text="입력 파일:").pack(side="left", padx=5)
        ctk.CTkEntry(file_frame, textvariable=self.input_file, width=400).pack(side="left", padx=5)
        ctk.CTkButton(file_frame, text="찾아보기", command=self._browse_file).pack(side="left", padx=5)
        
        # Mode selection frame
        mode_frame = ctk.CTkFrame(self)
        mode_frame.pack(pady=10, padx=20, fill="x")
        
        ctk.CTkLabel(mode_frame, text="모드:").pack(side="left", padx=5)
        ctk.CTkRadioButton(
            mode_frame, 
            text="미배정만 처리", 
            variable=self.mode, 
            value="unassigned"
        ).pack(side="left", padx=10)
        ctk.CTkRadioButton(
            mode_frame, 
            text="전체 재처리", 
            variable=self.mode, 
            value="all"
        ).pack(side="left", padx=10)
        
        # Progress bar
        self.progress = ctk.CTkProgressBar(self)
        self.progress.pack(pady=10, padx=20, fill="x")
        self.progress.set(0)
        
        # Log text area frame
        log_frame = ctk.CTkFrame(self)
        log_frame.pack(pady=10, padx=20, fill="both", expand=True)
        
        ctk.CTkLabel(log_frame, text="처리 로그").pack(anchor="w", padx=5, pady=5)
        self.log_text = ctk.CTkTextbox(log_frame, height=300)
        self.log_text.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Button frame
        button_frame = ctk.CTkFrame(self)
        button_frame.pack(pady=10, padx=20, fill="x")
        
        self.process_btn = ctk.CTkButton(
            button_frame, 
            text="처리 시작", 
            command=self._start_processing
        )
        self.process_btn.pack(side="left", padx=5)
        
        self.save_btn = ctk.CTkButton(
            button_frame, 
            text="결과 저장", 
            command=self._save_result, 
            state="disabled"
        )
        self.save_btn.pack(side="right", padx=5)
    
    def _browse_file(self):
        """Open file dialog to select input Excel file"""
        filename = filedialog.askopenfilename(
            title="Excel 파일 선택",
            filetypes=[("Excel files", "*.xlsx"), ("All files", "*.*")]
        )
        if filename:
            self.input_file.set(filename)
    
    def _log(self, message: str):
        """Add message to log text area"""
        self.log_text.insert("end", f"{message}\n")
        self.log_text.see("end")
        self.update_idletasks()  # Force UI update
    
    def _start_processing(self):
        """Start processing in background thread"""
        if not self.input_file.get():
            messagebox.showerror("오류", "입력 파일을 선택해주세요.")
            return
        
        # Disable buttons during processing
        self.process_btn.configure(state="disabled")
        self.save_btn.configure(state="disabled")
        
        # Clear log
        self.log_text.delete("1.0", "end")
        self.progress.set(0)
        
        # Start processing thread
        thread = threading.Thread(target=self._process_dialogues, daemon=True)
        thread.start()
    
    def _process_dialogues(self):
        """Process dialogues (runs in background thread)"""
        try:
            # Load Excel
            self._log("[INFO] 파일 로드 중...")
            self.handler = ExcelHandler(self.input_file.get())
            
            dialogues = self.handler.get_dialogues()
            self._log(f"[INFO] 파일 로드 완료: {len(dialogues)}개 대사")
            
            # Get expression mapping
            mapping = self.handler.get_expression_mapping()
            self._log(f"[INFO] 표정 매핑 로드 완료")
            
            # Initialize analyzer
            try:
                self.analyzer = EmotionAnalyzer()
                self._log("[INFO] Gemini API 초기화 완료")
            except ValueError as e:
                self._log(f"[ERROR] API 키 오류: {str(e)}")
                self._log("[INFO] .env 파일에 GEMINI_API_KEY를 설정해주세요.")
                messagebox.showerror("API 키 오류", "GEMINI_API_KEY가 설정되지 않았습니다.\n.env 파일을 확인해주세요.")
                return
            
            # Filter dialogues based on mode
            mode = self.mode.get()
            if mode == "unassigned":
                # Only process rows with Character_M_ID == 0.0 or NaN
                dialogues_to_process = [
                    d for d in dialogues 
                    if d.get('Character_M_ID') == 0.0 or pd.isna(d.get('Character_M_ID'))
                ]
                self._log(f"[INFO] 미배정 대사: {len(dialogues_to_process)}개")
            else:
                dialogues_to_process = dialogues
                self._log(f"[INFO] 전체 재처리: {len(dialogues_to_process)}개")
            
            # Process each dialogue
            total = len(dialogues_to_process)
            success_count = 0
            
            for idx, dialogue in enumerate(dialogues_to_process):
                # Update progress
                progress = (idx + 1) / total
                self.progress.set(progress)
                
                # Get dialogue info
                script_id = dialogue['ID']
                
                # Get text (truncate for display)
                text = str(dialogue.get('String_Text_kr', ''))[:50]
                
                # Determine character (simplified - assume isha for now)
                # In production, would map SpeakerStringID to character name
                character = "isha"
                available_expressions = list(mapping.get(character, {}).keys())
                
                if not available_expressions:
                    self._log(f"[WARN] 캐릭터 '{character}' 표정 없음")
                    continue
                
                try:
                    # Analyze emotion
                    result = self.analyzer.analyze_emotion(text, character, available_expressions)
                    
                    # Get expression ID
                    expression_id = mapping.get(character, {}).get(result.expression)
                    
                    if expression_id:
                        # Update Excel
                        self.handler.update_character_m_id(script_id, expression_id)
                        self._log(f"[INFO] 처리 완료: \"{text}...\" → {result.expression} (신뢰도: {result.confidence:.2f})")
                        success_count += 1
                    else:
                        self._log(f"[WARN] 표정 ID 없음: {result.expression}")
                
                except Exception as e:
                    self._log(f"[ERROR] 처리 실패 (ID: {script_id}): {str(e)}")
                    continue
            
            self._log(f"[SUCCESS] 처리 완료! ({success_count}/{total}개 성공)")
            self.save_btn.configure(state="normal")
            
        except Exception as e:
            self._log(f"[ERROR] 처리 실패: {str(e)}")
            messagebox.showerror("오류", f"처리 중 오류 발생:\n{str(e)}")
        
        finally:
            self.process_btn.configure(state="normal")
    
    def _save_result(self):
        """Save processed workbook"""
        if not self.handler:
            messagebox.showerror("오류", "처리된 데이터가 없습니다.")
            return
        
        filename = filedialog.asksaveasfilename(
            title="결과 저장",
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx"), ("All files", "*.*")]
        )
        
        if filename:
            try:
                self.handler.save_workbook(filename)
                self._log(f"[SUCCESS] 저장 완료: {filename}")
                messagebox.showinfo("완료", "결과가 저장되었습니다.")
            except Exception as e:
                self._log(f"[ERROR] 저장 실패: {str(e)}")
                messagebox.showerror("오류", f"저장 중 오류 발생:\n{str(e)}")
