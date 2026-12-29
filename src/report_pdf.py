
from fpdf import FPDF


def make_pdf(data):
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    width = pdf.epw

    def safe(value):
        return str(value).encode("latin-1", "replace").decode("latin-1")

    pdf.set_font("Helvetica", "B", 20)
    pdf.multi_cell(width, 12, safe("AGESENSE AI - Health Report"))

    pdf.set_font("Helvetica", "", 12)
    pdf.multi_cell(width, 9, safe(f"Name: {data.get('name', 'User')}"))

    pdf.ln(5)

    sections = data.get("sections", {})

    for heading, items in sections.items():
        pdf.set_font("Helvetica", "B", 14)
        pdf.multi_cell(width, 9, safe(heading))

        pdf.set_font("Helvetica", "", 11)

        if isinstance(items, (str, int, float)):
            items = [items]

        for item in items:
            pdf.multi_cell(width, 7, safe(f"- {item}"))

        pdf.ln(3)

    pdf.set_font("Helvetica", "I", 9)
    pdf.multi_cell(
        width,
        6,
        safe("Disclaimer: This report provides automated wellness estimates and is not a medical diagnosis.")
    )

    return bytes(pdf.output())
