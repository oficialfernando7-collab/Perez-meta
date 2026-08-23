from fpdf import FPDF

from .. import config


def build_quote_pdf(quote, lead) -> bytes:
    pdf = FPDF(unit="mm", format="A4")
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 10, config.COMPANY_NAME, ln=1)
    pdf.set_font("Helvetica", "", 10)
    contact_line = " | ".join(filter(None, [config.COMPANY_EMAIL, config.COMPANY_PHONE, config.COMPANY_WEBSITE]))
    if contact_line:
        pdf.cell(0, 6, contact_line, ln=1)
    pdf.ln(4)

    kind_label = "PROPOSAL" if quote.kind == "proposal" else "QUOTE"
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 8, f"{kind_label} #{quote.id} - {quote.title or ''}", ln=1)

    pdf.set_font("Helvetica", "", 10)
    if lead is not None:
        pdf.cell(0, 6, f"Prepared for: {lead.name or ''} ({lead.company or lead.email or ''})", ln=1)
    if quote.valid_until:
        pdf.cell(0, 6, f"Valid until: {quote.valid_until.strftime('%b %d, %Y')}", ln=1)
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 10)
    pdf.set_fill_color(240, 240, 240)
    pdf.cell(90, 8, "Item", border=1, fill=True)
    pdf.cell(25, 8, "Qty", border=1, fill=True, align="R")
    pdf.cell(35, 8, "Unit Price", border=1, fill=True, align="R")
    pdf.cell(30, 8, "Total", border=1, fill=True, align="R")
    pdf.ln()

    pdf.set_font("Helvetica", "", 10)
    for item in quote.items or []:
        name = str(item.get("name", ""))[:45]
        qty = float(item.get("qty", 1))
        unit_price = float(item.get("unit_price", 0))
        line_total = qty * unit_price

        pdf.cell(90, 8, name, border=1)
        pdf.cell(25, 8, f"{qty:g}", border=1, align="R")
        pdf.cell(35, 8, f"${unit_price:,.2f}", border=1, align="R")
        pdf.cell(30, 8, f"${line_total:,.2f}", border=1, align="R")
        pdf.ln()

        description = item.get("description", "")
        if description:
            pdf.set_font("Helvetica", "I", 8)
            pdf.multi_cell(0, 5, f"   {description}")
            pdf.set_font("Helvetica", "", 10)

    pdf.ln(2)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(150, 7, "Subtotal", align="R")
    pdf.cell(30, 7, f"${quote.subtotal:,.2f}", align="R", ln=1)
    if quote.tax_rate:
        pdf.cell(150, 7, f"Tax ({quote.tax_rate:g}%)", align="R")
        pdf.cell(30, 7, f"${(quote.subtotal * quote.tax_rate / 100):,.2f}", align="R", ln=1)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(150, 8, "Total", align="R")
    pdf.cell(30, 8, f"${quote.total:,.2f}", align="R", ln=1)

    if quote.notes:
        pdf.ln(6)
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(0, 6, "Notes", ln=1)
        pdf.set_font("Helvetica", "", 9)
        pdf.multi_cell(0, 5, quote.notes)

    return bytes(pdf.output())
