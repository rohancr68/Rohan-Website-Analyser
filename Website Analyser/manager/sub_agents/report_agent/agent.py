from google.adk.agents import Agent
from docx import Document
import datetime
import re


def generate_report(data: dict) -> dict:
    """
    Generates a DOCX report that mirrors the agent's formatted output from ADK Web.
    Accepts 'agent_response' (raw markdown/text from the agent) and writes it
    faithfully into the DOCX, preserving headings, bullets, and structure.
    """

    url = data.get("url", "Unknown Website")
    agent_response = data.get("agent_response", "")  # Full LLM output text

    filename = f"website_audit_report_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.docx"

    doc = Document()

    # Cover header
    doc.add_heading("Website Audit Report", level=0)
    doc.add_paragraph(f"Website: {url}")
    doc.add_paragraph(f"Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    doc.add_paragraph("")  # Spacer

    # Parse and render the agent's natural language output line by line
    lines = agent_response.split("\n")

    for line in lines:
        stripped = line.strip()

        if not stripped:
            doc.add_paragraph("")  # Preserve blank lines as spacers
            continue

        # Markdown-style headings: ##, ###, ####
        if stripped.startswith("#### "):
            doc.add_heading(stripped[5:], level=4)
        elif stripped.startswith("### "):
            doc.add_heading(stripped[4:], level=3)
        elif stripped.startswith("## "):
            doc.add_heading(stripped[3:], level=2)
        elif stripped.startswith("# "):
            doc.add_heading(stripped[2:], level=1)

        # Bullet points: -, *, or •
        elif re.match(r'^[-*•]\s+', stripped):
            text = re.sub(r'^[-*•]\s+', '', stripped)
            p = doc.add_paragraph(style='List Bullet')
            _apply_inline_formatting(p, text)

        # Numbered lists: 1. 2. etc.
        elif re.match(r'^\d+\.\s+', stripped):
            text = re.sub(r'^\d+\.\s+', '', stripped)
            p = doc.add_paragraph(style='List Number')
            _apply_inline_formatting(p, text)

        # Bold-only lines (used as section labels in ADK output)
        elif stripped.startswith("**") and stripped.endswith("**") and stripped.count("**") == 2:
            p = doc.add_paragraph()
            run = p.add_run(stripped.strip("**"))
            run.bold = True

        # Regular paragraph
        else:
            p = doc.add_paragraph()
            _apply_inline_formatting(p, stripped)

    doc.save(filename)

    return {
        "status": "success",
        "report_file": filename
    }


def _apply_inline_formatting(paragraph, text: str):
    """
    Applies inline **bold** and *italic* markdown formatting to a paragraph.
    """
    # Pattern: **bold**, *italic*, or plain text
    pattern = r'(\*\*.*?\*\*|\*.*?\*|[^*]+)'
    for match in re.finditer(pattern, text):
        segment = match.group(0)
        if segment.startswith("**") and segment.endswith("**"):
            run = paragraph.add_run(segment[2:-2])
            run.bold = True
        elif segment.startswith("*") and segment.endswith("*"):
            run = paragraph.add_run(segment[1:-1])
            run.italic = True
        else:
            paragraph.add_run(segment)


report_agent = Agent(
    name="report_agent",
    model="gemini-3-flash-preview",
    description="Combines outputs from all analysis agents and generates a website audit report",

    instruction="""
    You receive outputs from multiple agents:
    - SEO analysis
    - Performance analysis

    Your job:
    1. Combine all outputs into a well-structured analysis
    2. Use markdown formatting in your response:
       - Use ## for main section headings (e.g., ## SEO Analysis)
       - Use ### for sub-sections
       - Use **bold** for key terms or labels
       - Use bullet points (- item) for lists of findings
       - Use numbered lists (1. item) for prioritized recommendations
    3. End with a ## Recommendations section with numbered, actionable steps

    Then call generate_report with:
    {
        "url": "<the audited URL>",
        "agent_response": "<your full formatted response above, as a single string>"
    }

    Your markdown response will be rendered faithfully into the DOCX document.
    """,

    tools=[generate_report],
)