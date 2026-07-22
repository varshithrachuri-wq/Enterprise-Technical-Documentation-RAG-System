import io
import logging
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, KeepTogether
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

logger = logging.getLogger("ChatExporter")

class ChatExporter:
    @staticmethod
    def export_chat_to_pdf(chat_history: list[dict], username: str) -> io.BytesIO:
        """
        Generates a styled PDF document of the chat history.
        Returns: io.BytesIO stream containing the PDF binary.
        """
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=54, # 0.75 in
            leftMargin=54,
            topMargin=54,
            bottomMargin=54
        )
        
        styles = getSampleStyleSheet()
        
        # Define Custom Styles for Enterprise Aesthetic
        title_style = ParagraphStyle(
            name='DocTitle',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=22,
            leading=26,
            textColor=colors.HexColor('#0F172A'), # Slate 900
            spaceAfter=15
        )
        
        meta_style = ParagraphStyle(
            name='DocMeta',
            parent=styles['Normal'],
            fontName='Helvetica-Oblique',
            fontSize=10,
            leading=12,
            textColor=colors.HexColor('#64748B'), # Slate 500
            spaceAfter=30
        )
        
        user_header_style = ParagraphStyle(
            name='UserHeader',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=12,
            leading=14,
            textColor=colors.HexColor('#1E3A8A'), # Navy/Blue 900
            spaceAfter=4
        )
        
        user_text_style = ParagraphStyle(
            name='UserText',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=11,
            leading=15,
            textColor=colors.HexColor('#1E293B'), # Slate 800
            spaceAfter=15,
            leftIndent=10
        )
        
        assistant_header_style = ParagraphStyle(
            name='AssistantHeader',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=12,
            leading=14,
            textColor=colors.HexColor('#0D9488'), # Teal 600
            spaceAfter=4
        )
        
        assistant_text_style = ParagraphStyle(
            name='AssistantText',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=11,
            leading=15,
            textColor=colors.HexColor('#1E293B'), # Slate 800
            spaceAfter=15,
            leftIndent=10
        )
        
        story = []
        
        # 1. Header Section
        story.append(Paragraph("Enterprise Technical Documentation RAG System", title_style))
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        story.append(Paragraph(f"Chat Transcript | Exported by User: {username} | Date: {current_time}", meta_style))
        story.append(Spacer(1, 10))
        
        # 2. Add Chat History Messages
        if not chat_history:
            story.append(Paragraph("No chat history to export.", styles['Normal']))
        else:
            for idx, msg in enumerate(chat_history):
                role = msg["role"]
                content = msg["content"]
                
                # Replace Markdown newlines with HTML break tags for ReportLab Paragraph compatibility
                content_html = content.replace("\n", "<br/>")
                
                elements = []
                if role == "user":
                    elements.append(Paragraph(f"Q{idx//2 + 1}: USER", user_header_style))
                    elements.append(Paragraph(content_html, user_text_style))
                else:
                    elements.append(Paragraph(f"A{idx//2 + 1}: RAG SYSTEM ASSISTANT", assistant_header_style))
                    elements.append(Paragraph(content_html, assistant_text_style))
                    
                # Wrap each turn together to avoid orphan headings at the bottom of pages
                story.append(KeepTogether(elements))
                story.append(Spacer(1, 10))
                
        try:
            doc.build(story)
            buffer.seek(0)
            logger.info("Chat transcript successfully generated and compiled into PDF.")
            return buffer
        except Exception as e:
            logger.error(f"Error compiling chat transcript PDF: {str(e)}")
            raise e
