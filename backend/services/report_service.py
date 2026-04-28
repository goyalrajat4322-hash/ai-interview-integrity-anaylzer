"""
Report Service — Session Report Generation
Generates JSON and PDF reports for interview analysis sessions.
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional
from config import REPORTS_DIR
import database

logger = logging.getLogger(__name__)


class ReportService:
    """Generates exportable reports (JSON/PDF) for interview sessions."""

    def __init__(self):
        logger.info("Report Service initialized. Reports dir: %s", REPORTS_DIR)

    def generate_json_report(self, session_id: str, score_result: dict,
                              behavior_events: list, flags: list) -> dict:
        """Generate a comprehensive JSON report."""
        session = database.get_session(session_id)
        db_events = database.get_session_events(session_id)

        report = {
            "report_metadata": {
                "generated_at": datetime.utcnow().isoformat(),
                "system_version": "1.0.0",
                "report_type": "interview_integrity_analysis",
            },
            "session": {
                "id": session_id,
                "candidate_name": session.get("candidate_name", "Unknown") if session else "Unknown",
                "start_time": session.get("start_time") if session else None,
                "end_time": session.get("end_time") if session else None,
                "status": session.get("status", "unknown") if session else "unknown",
            },
            "risk_assessment": {
                "overall_score": score_result.get("risk_score", 0),
                "risk_level": score_result.get("risk_level", "low"),
                "confidence": score_result.get("confidence", 0),
                "breakdown": score_result.get("breakdown", {}),
            },
            "flags": flags,
            "events": behavior_events or db_events,
            "summary": self._generate_summary(score_result, flags),
        }

        # Save to file
        filepath = REPORTS_DIR / f"report_{session_id}.json"
        with open(filepath, "w") as f:
            json.dump(report, f, indent=2, default=str)
        logger.info("JSON report saved: %s", filepath)

        return report

    def generate_pdf_report(self, session_id: str, score_result: dict,
                             behavior_events: list, flags: list, user: dict = None) -> Optional[str]:
        """Generate a professionally designed PDF report using fpdf2."""
        try:
            from fpdf import FPDF
        except ImportError:
            logger.warning("fpdf2 not installed. Skipping PDF generation.")
            return None

        session = database.get_session(session_id)
        filepath = REPORTS_DIR / f"report_{session_id}.pdf"

        pdf = FPDF()
        pdf.add_page()
        pdf.set_auto_page_break(auto=True, margin=15)

        # ── Header Section ──
        pdf.set_fill_color(30, 30, 40)
        pdf.rect(0, 0, 210, 40, 'F')
        
        pdf.set_font("Helvetica", "B", 24)
        pdf.set_text_color(255, 255, 255)
        pdf.set_y(15)
        pdf.cell(0, 10, "Interview Integrity Report", ln=True, align="C")
        
        # Reset colors for body
        pdf.set_text_color(0, 0, 0)
        pdf.set_y(50)

        # ── 1. Candidate Details ──
        pdf.set_font("Helvetica", "B", 14)
        pdf.set_fill_color(240, 240, 245)
        pdf.cell(0, 10, " 1. Session Overview", ln=True, fill=True)
        pdf.ln(3)
        
        pdf.set_font("Helvetica", "", 11)
        
        user_info = f"{user['name']} (ID: {user['id']})" if user else "Unknown User"
        candidate_name = session.get("candidate_name", "Unknown") if session else "Unknown"
        
        start_time = session.get('start_time', 'N/A') if session else 'N/A'
        end_time = session.get('end_time', 'N/A') if session else 'N/A'
        duration = "Unknown"
        if start_time != 'N/A' and end_time != 'N/A':
            try:
                fmt = "%Y-%m-%dT%H:%M:%S.%f"
                st = datetime.strptime(start_time, fmt)
                et = datetime.strptime(end_time, fmt)
                duration = f"{(et - st).total_seconds():.0f} seconds"
            except Exception:
                duration = "Unknown"
                
        # Use a neat two-column layout for details
        x_start = pdf.get_x()
        y_start = pdf.get_y()
        
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(40, 6, "Interviewer:")
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(60, 6, user_info)
        
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(30, 6, "Session ID:")
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(60, 6, session_id, ln=True)
        
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(40, 6, "Candidate Name:")
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(60, 6, candidate_name)
        
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(30, 6, "Date:")
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(60, 6, start_time[:10] if start_time != 'N/A' else 'N/A', ln=True)
        
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(40, 6, "Duration:")
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(60, 6, duration, ln=True)
        
        pdf.ln(8)

        # ── 2. Final Verdict & 3. Confidence Score ──
        score = score_result.get("risk_score", 0)
        level = score_result.get("risk_level", "low")
        
        is_suspicious = score >= 45
        verdict_text = "Suspicious Activity Detected" if is_suspicious else "No Cheating Detected"
        confidence_score = f"{score:.1f}%"
        
        color_map = {"low": (16, 185, 129), "medium": (245, 158, 11),
                     "high": (239, 68, 68), "critical": (220, 38, 38)}
        r, g, b = color_map.get(level, (0, 0, 0))
        
        pdf.set_font("Helvetica", "B", 14)
        pdf.set_fill_color(240, 240, 245)
        pdf.cell(0, 10, " 2. Risk Assessment", ln=True, fill=True)
        pdf.ln(4)
        
        # Big verdict box
        pdf.set_fill_color(r, g, b)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 16)
        pdf.cell(130, 15, f" Verdict: {verdict_text}", fill=True)
        
        # Big score box
        pdf.set_fill_color(r - 20 if r > 20 else 0, g - 20 if g > 20 else 0, b - 20 if b > 20 else 0)
        pdf.cell(60, 15, f" Score: {confidence_score}", fill=True, align="C", ln=True)
        
        pdf.set_text_color(0, 0, 0)
        pdf.ln(8)

        # ── 4. Risk Score Breakdown ──
        pdf.set_font("Helvetica", "B", 14)
        pdf.set_fill_color(240, 240, 245)
        pdf.cell(0, 10, " 3. Anomaly Breakdown", ln=True, fill=True)
        pdf.ln(4)
        
        pdf.set_font("Helvetica", "", 11)
        breakdown = score_result.get("breakdown", {})
        if not breakdown:
            breakdown = {
                "Gaze anomalies": 0.0,
                "Object detection": 0.0,
                "Audio anomalies": 0.0,
                "Lip sync mismatch": 0.0
            }
            
        for category, value in breakdown.items():
            label = category.replace("_", " ").title()
            # Draw a mini progress bar
            pdf.cell(60, 8, f"  {label}")
            pdf.set_fill_color(220, 220, 220)
            pdf.rect(pdf.get_x(), pdf.get_y() + 2, 100, 4, 'F')
            pdf.set_fill_color(r, g, b)
            pdf.rect(pdf.get_x(), pdf.get_y() + 2, max(1, value), 4, 'F')
            pdf.set_x(pdf.get_x() + 105)
            pdf.cell(20, 8, f"{value:.1f}%", ln=True)
            
        pdf.ln(8)

        # ── 5. Detected Events Timeline ──
        pdf.set_font("Helvetica", "B", 14)
        pdf.set_fill_color(240, 240, 245)
        pdf.cell(0, 10, " 4. Timeline of Flags", ln=True, fill=True)
        pdf.ln(4)
        
        pdf.set_font("Helvetica", "", 10)
        if behavior_events:
            # Table header
            pdf.set_font("Helvetica", "B", 10)
            pdf.cell(30, 8, "Timestamp", border="B")
            pdf.cell(40, 8, "Severity", border="B")
            pdf.cell(120, 8, "Description", border="B", ln=True)
            
            pdf.set_font("Helvetica", "", 10)
            for i, event in enumerate(behavior_events[:30]):  # Limit to 30 events for PDF
                # If event comes from DB, time is in timestamp. If from memory, it's 'time'
                time_val = event.get('timestamp') or event.get('time', 0)
                mins = int(time_val // 60)
                secs = int(time_val % 60)
                time_str = f"{mins:02d}:{secs:02d}"
                desc = event.get("description", "Unknown event")
                sev = event.get("severity", "low").title()
                
                # Stripe color
                fill = (i % 2 == 0)
                if fill:
                    pdf.set_fill_color(249, 249, 250)
                
                pdf.cell(30, 7, time_str, fill=fill)
                
                # Color code severity text
                if sev == "High" or sev == "Critical":
                    pdf.set_text_color(220, 38, 38)
                elif sev == "Medium":
                    pdf.set_text_color(245, 158, 11)
                else:
                    pdf.set_text_color(0, 0, 0)
                    
                pdf.cell(40, 7, sev, fill=fill)
                pdf.set_text_color(0, 0, 0)
                pdf.cell(120, 7, desc, fill=fill, ln=True)
        else:
            pdf.cell(0, 8, "  No notable events recorded during this session.", ln=True)
            
        pdf.ln(8)
        
        # ── 6. AI Explanation ──
        pdf.set_font("Helvetica", "B", 14)
        pdf.set_fill_color(240, 240, 245)
        pdf.cell(0, 10, " 5. AI System Explanation", ln=True, fill=True)
        pdf.ln(4)
        
        pdf.set_font("Helvetica", "", 11)
        
        if is_suspicious:
            explanation = "The AI system flagged this session because the overall risk score exceeded the normal threshold. "
            if flags:
                top_flag = flags[0].get("message", "multiple anomalies") if isinstance(flags[0], dict) else str(flags[0])
                explanation += f"The primary concern was related to: '{top_flag}'. "
            explanation += "This pattern of behavior strongly correlates with unauthorized assistance or rule violations during an interview."
        else:
            explanation = "The AI system analyzed the session and found all behavioral, visual, and auditory indicators to be within the normal, expected ranges for a standard interview. No significant anomalies were detected."
            
        pdf.multi_cell(0, 6, explanation)
        pdf.ln(8)
        
        # ── 7. Disclaimer ──
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(100, 100, 100)
        pdf.cell(0, 6, "Disclaimer", ln=True)
        pdf.set_font("Helvetica", "I", 9)
        disclaimer = "This report is generated automatically by an AI system. The system is probabilistic and not 100% accurate. These results should be used as indicators for human review rather than definitive proof of cheating."
        pdf.multi_cell(0, 5, disclaimer)
        pdf.set_text_color(0, 0, 0)

        # ── Footer ──
        pdf.set_y(-20)
        pdf.set_font("Helvetica", "I", 8)
        pdf.set_text_color(150, 150, 150)
        pdf.cell(0, 5, f"Generated: {datetime.utcnow().isoformat()} | AI Interview Integrity Analyzer v1.0",
                 ln=True, align="C")

        pdf.output(str(filepath))
        logger.info("PDF report saved: %s", filepath)
        return str(filepath)

    def _generate_summary(self, score_result: dict, flags: list) -> dict:
        """Generate a human-readable summary."""
        score = score_result.get("risk_score", 0)
        level = score_result.get("risk_level", "low")
        high_flags = [f for f in flags if f.get("severity") in ("high", "critical")]

        if score < 20:
            verdict = "No significant integrity concerns detected."
        elif score < 45:
            verdict = "Minor concerns detected. Manual review recommended."
        elif score < 70:
            verdict = "Significant integrity concerns detected. Detailed review required."
        else:
            verdict = "Critical integrity violations detected. Interview may be compromised."

        return {
            "verdict": verdict,
            "risk_level": level,
            "total_flags": len(flags),
            "high_severity_flags": len(high_flags),
            "top_concerns": [f.get("message", "") for f in high_flags[:3]],
        }
