#!/usr/bin/env python3
"""
PDF Report Generator

Generates professional takeoff reports for construction estimates.
"""

from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import (
        SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer,
        PageBreak, Image, KeepTogether
    )
    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False


class PDFReportGenerator:
    """
    Generates professional PDF takeoff reports.

    Features:
    - Professional formatting
    - Itemized material lists
    - Labor hour summaries
    - Cost breakdowns
    - Company branding
    """

    def __init__(self):
        if not HAS_REPORTLAB:
            raise ImportError(
                "reportlab required for PDF generation. "
                "Install: pip install reportlab"
            )

        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()

    def _setup_custom_styles(self):
        """Setup custom paragraph styles."""
        self.styles.add(ParagraphStyle(
            name='Title',
            parent=self.styles['Heading1'],
            fontSize=24,
            spaceAfter=30,
            alignment=1,  # Center
        ))

        self.styles.add(ParagraphStyle(
            name='TradeHeader',
            parent=self.styles['Heading2'],
            fontSize=18,
            spaceAfter=12,
            textColor=colors.HexColor('#1f4788'),
        ))

        self.styles.add(ParagraphStyle(
            name='SectionHeader',
            parent=self.styles['Heading3'],
            fontSize=14,
            spaceAfter=10,
            textColor=colors.HexColor('#333333'),
        ))

        self.styles.add(ParagraphStyle(
            name='CostTotal',
            parent=self.styles['Normal'],
            fontSize=16,
            fontName='Helvetica-Bold',
            textColor=colors.HexColor('#1f4788'),
        ))

    def generate(
        self,
        result: Any,  # AnalysisResult
        tenant_name: str,
        output_path: Path,
    ):
        """
        Generate PDF report.

        Args:
            result: AnalysisResult to report on
            tenant_name: Company name
            output_path: Where to save PDF
        """
        doc = SimpleDocTemplate(
            str(output_path),
            pagesize=letter,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=18,
        )

        story = []

        # Header
        self._add_header(story, tenant_name, result)

        # Project Information
        self._add_project_info(story, result)

        # Materials Table
        self._add_materials(story, result)

        # Labor Section
        self._add_labor(story, result)

        # Cost Summary
        self._add_cost_summary(story, result)

        # Notes and Warnings
        self._add_notes(story, result)

        # Footer
        self._add_footer(story)

        # Build PDF
        doc.build(story)

    def _add_header(self, story: List, tenant_name: str, result: Any):
        """Add report header."""
        # Title
        story.append(Paragraph("MATERIAL TAKEOFF REPORT", self.styles['Title']))

        # Company info
        if tenant_name:
            story.append(Paragraph(tenant_name, self.styles['Heading2']))

        # Trade type and date
        trade_name = result.trade_type.title()
        date_str = datetime.now().strftime("%B %d, %Y")
        story.append(Paragraph(f"{trade_name} | {date_str}", self.styles['Normal']))

        story.append(Spacer(1, 0.2 * inch))

    def _add_project_info(self, story: List, result: Any):
        """Add project information section."""
        story.append(Paragraph("PROJECT INFORMATION", self.styles['SectionHeader']))

        info_data = []

        # Square footage
        sqft = result.project_info.get('square_footage', 'N/A')
        info_data.append(['Total Square Footage:', f"{sqft:,}" if isinstance(sqft, (int, float)) else sqft])

        # Scale
        scale = result.scale_detected or "Not detected"
        info_data.append(['Scale:', scale])

        # Confidence
        info_data.append(['Analysis Confidence:', result.confidence.title()])

        # Processing time
        if result.processing_time:
            info_data.append(['Processing Time:', f"{result.processing_time:.1f} seconds"])

        # Room count
        rooms = result.project_info.get('rooms', [])
        info_data.append(['Rooms Detected:', str(len(rooms))])

        table = Table(info_data, colWidths=[2.5 * inch, 4 * inch])
        table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))

        story.append(table)
        story.append(Spacer(1, 0.2 * inch))

    def _add_materials(self, story: List, result: Any):
        """Add materials table."""
        story.append(Paragraph("MATERIALS", self.styles['SectionHeader']))

        if not result.materials:
            story.append(Paragraph("No materials calculated.", self.styles['Normal']))
            return

        # Table header
        headers = ['Item', 'Qty', 'Unit', 'Unit Cost', 'Total']
        data = [headers]

        # Group by category
        categories = {}
        for material in result.materials:
            cat = material.get('category', 'general').title()
            if cat not in categories:
                categories[cat] = []
            categories[cat].append(material)

        total_materials = 0

        for category, items in sorted(categories.items()):
            # Category header row
            data.append([f"{category}", '', '', '', ''])

            for item in items:
                qty = item.get('quantity', 0)
                unit_cost = item.get('unit_cost', 0)
                total = item.get('total_cost', qty * unit_cost)

                data.append([
                    item.get('name', 'Unknown'),
                    f"{qty:.0f}" if qty == int(qty) else f"{qty:.2f}",
                    item.get('unit', 'ea'),
                    f"${unit_cost:.2f}",
                    f"${total:.2f}",
                ])

                total_materials += total

        # Create table
        table = Table(data, colWidths=[3 * inch, 0.8 * inch, 0.7 * inch, 1 * inch, 1 * inch])

        # Style
        style_commands = [
            # Header
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1f4788')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),

            # Category headers
            ('BACKGROUND', (0, 1), (-1, 1), colors.HexColor('#e8e8e8')),
            ('FONTNAME', (0, 1), (0, 1), 'Helvetica-Bold'),
            ('SPAN', (0, 1), (-1, 1)),

            # Alignment
            ('ALIGN', (1, 0), (1, -1), 'CENTER'),
            ('ALIGN', (2, 0), (2, -1), 'CENTER'),
            ('ALIGN', (3, 0), (4, -1), 'RIGHT'),

            # Grid
            ('LINEBELOW', (0, 0), (-1, 0), 1, colors.HexColor('#1f4788')),
            ('LINEBELOW', (0, -1), (-1, -1), 1, colors.HexColor('#1f4788')),

            # Padding
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]

        # Add alternating row colors
        for i in range(2, len(data)):
            if i % 2 == 0:
                style_commands.append(('BACKGROUND', (0, i), (-1, i), colors.HexColor('#f5f5f5')))

        table.setStyle(TableStyle(style_commands))

        story.append(table)
        story.append(Spacer(1, 0.1 * inch))

        # Materials total
        story.append(Paragraph(
            f"Materials Total (with waste): ${total_materials:.2f}",
            self.styles['CostTotal']
        ))
        story.append(Spacer(1, 0.2 * inch))

    def _add_labor(self, story: List, result: Any):
        """Add labor section."""
        story.append(Paragraph("LABOR ESTIMATE", self.styles['SectionHeader']))

        if not result.labor_tasks:
            story.append(Paragraph("No labor tasks calculated.", self.styles['Normal']))
            return

        headers = ['Task', 'Hours (Low)', 'Hours (High)', 'Skill Level']
        data = [headers]

        total_low = 0
        total_high = 0

        for task in result.labor_tasks:
            hours_low = task.get('hours_low', 0)
            hours_high = task.get('hours_high', 0)

            data.append([
                task.get('task', 'Unknown'),
                f"{hours_low:.1f}",
                f"{hours_high:.1f}",
                task.get('skill_level', 'N/A').title(),
            ])

            total_low += hours_low
            total_high += hours_high

        # Add totals row
        data.append(['TOTAL', f"{total_low:.1f}", f"{total_high:.1f}", ''])

        table = Table(data, colWidths=[3.5 * inch, 1.2 * inch, 1.2 * inch, 1 * inch])

        style_commands = [
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1f4788')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),

            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#e8e8e8')),

            ('ALIGN', (1, 0), (2, -1), 'CENTER'),
            ('ALIGN', (3, 0), (3, -1), 'CENTER'),

            ('LINEBELOW', (0, 0), (-1, 0), 1, colors.HexColor('#1f4788')),
            ('LINEBELOW', (0, -2), (-1, -2), 1, colors.black),
        ]

        for i in range(1, len(data) - 1):
            if i % 2 == 0:
                style_commands.append(('BACKGROUND', (0, i), (-1, i), colors.HexColor('#f5f5f5')))

        table.setStyle(TableStyle(style_commands))

        story.append(table)
        story.append(Spacer(1, 0.2 * inch))

    def _add_cost_summary(self, story: List, result: Any):
        """Add cost summary section."""
        story.append(Paragraph("COST SUMMARY", self.styles['SectionHeader']))

        costs = result.costs

        summary_data = [
            ['Materials:', f"${costs.get('materials', 0):,.2f}"],
            ['Labor (Low Estimate):', f"${costs.get('labor_low', 0):,.2f}"],
            ['Labor (High Estimate):', f"${costs.get('labor_high', 0):,.2f}"],
            ['', ''],
            ['TOTAL (Low):', f"${costs.get('total_low', 0):,.2f}"],
            ['TOTAL (High):', f"${costs.get('total_high', 0):,.2f}"],
        ]

        table = Table(summary_data, colWidths=[3 * inch, 3.5 * inch])

        style_commands = [
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('FONTSIZE', (0, 0), (-1, -1), 11),

            # Total rows
            ('FONTNAME', (0, -2), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, -2), (-1, -1), 14),
            ('TEXTCOLOR', (0, -2), (-1, -1), colors.HexColor('#1f4788')),
            ('LINEABOVE', (0, -2), (-1, -2), 1, colors.black),
        ]

        table.setStyle(TableStyle(style_commands))

        story.append(table)
        story.append(Spacer(1, 0.3 * inch))

    def _add_notes(self, story: List, result: Any):
        """Add notes and warnings section."""
        has_content = False

        # Warnings
        if result.warnings:
            has_content = True
            story.append(Paragraph("WARNINGS", self.styles['SectionHeader']))
            for warning in result.warnings:
                story.append(Paragraph(f"⚠ {warning}", self.styles['Normal']))
            story.append(Spacer(1, 0.1 * inch))

        # Notes
        if result.notes:
            has_content = True
            story.append(Paragraph("NOTES", self.styles['SectionHeader']))
            for note in result.notes:
                story.append(Paragraph(f"• {note}", self.styles['Normal']))
            story.append(Spacer(1, 0.1 * inch))

        # Confidence disclaimer
        if result.confidence == "low":
            has_content = True
            story.append(Paragraph("DISCLAIMER", self.styles['SectionHeader']))
            story.append(Paragraph(
                "This estimate has low confidence due to unclear blueprint information. "
                "Please verify all quantities with a site visit.",
                self.styles['Normal']
            ))

        if has_content:
            story.append(Spacer(1, 0.2 * inch))

    def _add_footer(self, story: List):
        """Add footer with disclaimers."""
        story.append(Spacer(1, 0.3 * inch))

        disclaimer = """
        <i>This material takeoff is based on the information provided in the blueprint and is
        intended for estimation purposes only. Actual quantities may vary based on field conditions,
        local building codes, and specific project requirements. Botwave recommends verifying
        all quantities with a qualified professional before ordering materials.</i>
        """

        story.append(Paragraph(disclaimer, self.styles['Normal']))
