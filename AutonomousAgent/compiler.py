from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from .state import DocumentContent

class DocxCompiler:
    @staticmethod
    def compile(content: DocumentContent, filepath: str) -> None:
        doc = Document()
        for section in doc.sections:
            section.top_margin = Inches(1)
            section.bottom_margin = Inches(1)
            section.left_margin = Inches(1)
            section.right_margin = Inches(1)

        t_p = doc.add_paragraph()
        t_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        t_run = t_p.add_run(content.title)
        t_run.font.name = 'Arial'
        t_run.font.size = Pt(24)
        t_run.font.bold = True

        if content.subtitle:
            s_p = doc.add_paragraph()
            s_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            s_run = s_p.add_run(content.subtitle)
            s_run.font.name = 'Arial'
            s_run.font.size = Pt(12)
            s_run.font.italic = True
            s_p.paragraph_format.space_after = Pt(20)

        doc.add_paragraph("—" * 60).alignment = WD_ALIGN_PARAGRAPH.CENTER

        for block in content.sections:
            h_p = doc.add_paragraph()
            h_run = h_p.add_run(block.heading)
            h_run.font.name = 'Arial'
            h_run.font.size = Pt(14)
            h_run.font.bold = True
            h_p.paragraph_format.space_before = Pt(16)
            
            for p_text in block.paragraphs:
                p = doc.add_paragraph()
                p_run = p.add_run(p_text)
                p_run.font.name = 'Calibri'
                p_run.font.size = Pt(11)
                p.paragraph_format.line_spacing = 1.15
                p.paragraph_format.space_after = Pt(6)
                
        doc.save(filepath)