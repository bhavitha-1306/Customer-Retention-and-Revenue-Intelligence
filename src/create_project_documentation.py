"""Generate the complete project documentation PDF."""

from __future__ import annotations

import io
from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch, mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether,
)
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon


PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT = PROJECT_ROOT / "reports" / "Customer_Retention_Revenue_Intelligence_Project_Documentation.pdf"

NAVY = HexColor("#17365D")
BLUE = HexColor("#2F5597")
LIGHT_BLUE = HexColor("#D9EAF7")
GREEN = HexColor("#548235")
LIGHT_GREEN = HexColor("#E2F0D9")
ORANGE = HexColor("#ED7D31")
GREY = HexColor("#666666")
LIGHT_GREY = HexColor("#F2F2F2")
RED = HexColor("#C00000")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(
    name="CoverTitle",
    parent=styles["Title"],
    fontName="Helvetica-Bold",
    fontSize=25,
    leading=31,
    alignment=TA_CENTER,
    textColor=NAVY,
    spaceAfter=18,
))
styles.add(ParagraphStyle(
    name="CoverSubtitle",
    parent=styles["Normal"],
    fontName="Helvetica",
    fontSize=12,
    leading=17,
    alignment=TA_CENTER,
    textColor=GREY,
))
styles.add(ParagraphStyle(
    name="Chapter",
    parent=styles["Heading1"],
    fontName="Helvetica-Bold",
    fontSize=18,
    leading=22,
    textColor=NAVY,
    spaceBefore=12,
    spaceAfter=10,
))
styles.add(ParagraphStyle(
    name="Section",
    parent=styles["Heading2"],
    fontName="Helvetica-Bold",
    fontSize=13,
    leading=16,
    textColor=BLUE,
    spaceBefore=9,
    spaceAfter=6,
))
styles.add(ParagraphStyle(
    name="Body",
    parent=styles["BodyText"],
    fontName="Helvetica",
    fontSize=9.2,
    leading=13,
    textColor=colors.black,
    spaceAfter=5,
))
styles.add(ParagraphStyle(
    name="Small",
    parent=styles["BodyText"],
    fontName="Helvetica",
    fontSize=7.8,
    leading=10,
))
styles.add(ParagraphStyle(
    name="ProjectCode",
    parent=styles["Code"],
    fontName="Courier",
    fontSize=7.2,
    leading=9,
    backColor=HexColor("#F5F7F9"),
    borderColor=HexColor("#D0D7DE"),
    borderWidth=0.5,
    borderPadding=6,
    spaceBefore=4,
    spaceAfter=8,
))
styles.add(ParagraphStyle(
    name="Callout",
    parent=styles["BodyText"],
    fontName="Helvetica-Bold",
    fontSize=9,
    leading=12,
    backColor=LIGHT_BLUE,
    borderColor=BLUE,
    borderWidth=0.6,
    borderPadding=8,
    spaceBefore=5,
    spaceAfter=8,
))
styles.add(ParagraphStyle(
    name="Warning",
    parent=styles["BodyText"],
    fontName="Helvetica-Bold",
    fontSize=9,
    leading=12,
    backColor=HexColor("#FFF2CC"),
    borderColor=ORANGE,
    borderWidth=0.6,
    borderPadding=8,
    spaceBefore=5,
    spaceAfter=8,
))


class ProjectDocTemplate(BaseDocTemplate):
    def __init__(self, filename):
        super().__init__(
            filename,
            pagesize=A4,
            leftMargin=17 * mm,
            rightMargin=17 * mm,
            topMargin=18 * mm,
            bottomMargin=17 * mm,
            title="Customer Retention and Revenue Intelligence",
            author="Portfolio Project Documentation",
            subject="Data Engineering, Analytics, and Machine Learning",
        )
        frame = Frame(
            self.leftMargin,
            self.bottomMargin,
            self.width,
            self.height,
            id="main",
        )
        self.addPageTemplates(PageTemplate(id="body", frames=[frame], onPage=self._page))

    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph):
            style = flowable.style.name
            if style in ("Chapter", "Section"):
                level = 0 if style == "Chapter" else 1
                text = flowable.getPlainText()
                key = f"{style}-{self.seq.nextf('heading')}"
                self.canv.bookmarkPage(key)
                self.canv.addOutlineEntry(text, key, level=level, closed=False)
                self.notify("TOCEntry", (level, text, self.page, key))

    def _page(self, canvas, doc):
        canvas.saveState()
        canvas.setFillColor(NAVY)
        canvas.rect(0, A4[1] - 9 * mm, A4[0], 9 * mm, fill=1, stroke=0)
        canvas.setFillColor(colors.white)
        canvas.setFont("Helvetica-Bold", 8)
        canvas.drawString(17 * mm, A4[1] - 6 * mm,
                          "CUSTOMER RETENTION & REVENUE INTELLIGENCE")
        canvas.setFillColor(GREY)
        canvas.setFont("Helvetica", 8)
        canvas.drawCentredString(A4[0] / 2, 9 * mm,
                                 "Project Documentation | Portfolio and Interview Guide")
        canvas.drawRightString(A4[0] - 17 * mm, 9 * mm, f"Page {doc.page}")
        canvas.restoreState()


def P(text, style="Body"):
    return Paragraph(text, styles[style])


def bullet(text):
    return Paragraph(f"• {text}", styles["Body"])


def table(headers, rows, widths=None, small=False):
    data = [[Paragraph(str(h), styles["Small" if small else "Body"]) for h in headers]]
    for row in rows:
        data.append([
            Paragraph(str(cell).replace("\n", "<br/>"),
                      styles["Small" if small else "Body"])
            for cell in row
        ])
    t = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.35, HexColor("#B7C9DA")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, HexColor("#F7F9FC")]),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t


def code(text):
    return Paragraph(text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br/>"),
                     styles["ProjectCode"])


def heading(text, level=1):
    style = "Chapter" if level == 1 else "Section"
    return Paragraph(text, styles[style])


def architecture_diagram():
    d = Drawing(500, 300)
    labels = [
        (20, 220, 100, 48, "Upload / Dataset"),
        (150, 220, 100, 48, "Data Ingestion"),
        (280, 220, 100, 48, "Pandas / Validation"),
        (410, 220, 100, 48, "Processed Tables"),
        (150, 130, 100, 48, "MySQL Warehouse"),
        (280, 130, 100, 48, "Analytics / RFM"),
        (410, 130, 100, 48, "ML Churn Model"),
        (280, 40, 100, 48, "Streamlit Dashboard"),
    ]
    for i, (x, y, w, h, label) in enumerate(labels):
        fill = LIGHT_BLUE if i < 4 else (LIGHT_GREEN if i < 7 else HexColor("#FCE4D6"))
        d.add(Rect(x, y, w, h, rx=6, ry=6, fillColor=fill,
                   strokeColor=BLUE, strokeWidth=1))
        d.add(String(x + w / 2, y + h / 2 - 3, label, textAnchor="middle",
                     fontName="Helvetica-Bold", fontSize=8, fillColor=NAVY))
    arrows = [
        (120, 244, 150, 244), (250, 244, 280, 244), (380, 244, 410, 244),
        (460, 220, 460, 178), (200, 130, 280, 154), (380, 154, 410, 154),
        (330, 130, 330, 88), (460, 130, 380, 64),
    ]
    for x1, y1, x2, y2 in arrows:
        d.add(Line(x1, y1, x2, y2, strokeColor=GREY, strokeWidth=1.2))
        d.add(Polygon([x2, y2, x2-5, y2+4, x2-5, y2-4], fillColor=GREY))
    d.add(String(250, 290, "High-level System Architecture", textAnchor="middle",
                 fontName="Helvetica-Bold", fontSize=12, fillColor=NAVY))
    return d


def dfd_diagram(level=0):
    d = Drawing(500, 300)
    d.add(Rect(20, 120, 100, 55, rx=6, ry=6, fillColor=LIGHT_BLUE,
               strokeColor=BLUE))
    d.add(String(70, 147, "Users / Uploaded", textAnchor="middle",
                 fontName="Helvetica-Bold", fontSize=9))
    d.add(Rect(200, 120, 100, 55, rx=6, ry=6, fillColor=LIGHT_GREEN,
               strokeColor=GREEN))
    process_label = "Customer Intelligence\nSystem" if level == 0 else "1 Validate  2 Transform\n3 Analyze  4 Model"
    d.add(String(250, 150, process_label.split("\n")[0], textAnchor="middle",
                 fontName="Helvetica-Bold", fontSize=8))
    if "\n" in process_label:
        d.add(String(250, 138, process_label.split("\n")[1], textAnchor="middle",
                     fontName="Helvetica-Bold", fontSize=8))
    d.add(Rect(380, 120, 100, 55, rx=6, ry=6, fillColor=HexColor("#FCE4D6"),
               strokeColor=ORANGE))
    d.add(String(430, 147, "Reports / Dashboard", textAnchor="middle",
                 fontName="Helvetica-Bold", fontSize=8))
    d.add(Line(120, 148, 200, 148, strokeColor=GREY, strokeWidth=1.5))
    d.add(Polygon([200,148,195,152,195,144], fillColor=GREY))
    d.add(Line(300, 148, 380, 148, strokeColor=GREY, strokeWidth=1.5))
    d.add(Polygon([380,148,375,152,375,144], fillColor=GREY))
    d.add(String(250, 265, f"Data Flow Diagram — Level {level}", textAnchor="middle",
                 fontName="Helvetica-Bold", fontSize=12, fillColor=NAVY))
    d.add(String(160, 100, "transaction data", fontName="Helvetica", fontSize=8))
    d.add(String(315, 100, "insights / downloads", fontName="Helvetica", fontSize=8))
    return d


def etl_diagram():
    d = Drawing(500, 190)
    items = [
        (15, "Extract", "CSV, XLSX, XLS"),
        (135, "Validate", "types, required fields"),
        (255, "Transform", "clean, derive revenue"),
        (375, "Load", "SQL + analytics tables"),
    ]
    for x, title, sub in items:
        d.add(Rect(x, 70, 105, 60, rx=6, ry=6, fillColor=LIGHT_BLUE,
                   strokeColor=BLUE))
        d.add(String(x+52, 105, title, textAnchor="middle",
                     fontName="Helvetica-Bold", fontSize=9, fillColor=NAVY))
        d.add(String(x+52, 90, sub, textAnchor="middle",
                     fontName="Helvetica", fontSize=7, fillColor=GREY))
    for x1 in [120, 240, 360]:
        d.add(Line(x1, 100, x1+15, 100, strokeColor=GREY, strokeWidth=1.5))
        d.add(Polygon([x1+15,100,x1+10,104,x1+10,96], fillColor=GREY))
    d.add(String(250, 155, "ETL Pipeline", textAnchor="middle",
                 fontName="Helvetica-Bold", fontSize=12, fillColor=NAVY))
    return d


def build_story():
    story = []

    story.append(Spacer(1, 38 * mm))
    story.append(P("CUSTOMER RETENTION AND<br/>REVENUE INTELLIGENCE", "CoverTitle"))
    story.append(P("A Complete Data Engineering, Analytics, Machine Learning and Dashboard Project",
                   "CoverSubtitle"))
    story.append(Spacer(1, 18 * mm))
    story.append(table(
        ["Document Property", "Details"],
        [
            ["Project type", "Final-year / Portfolio project"],
            ["Primary domain", "Retail and E-commerce Intelligence"],
            ["Version", "1.0 — Professional Project Report"],
            ["Prepared for", "College review, technical interviews and placements"],
            ["Document date", datetime.now().strftime("%d %B %Y")],
        ],
        widths=[145, 310],
    ))
    story.append(Spacer(1, 18 * mm))
    story.append(P("Prepared as an interview-ready technical report and academic project guide.",
                   "CoverSubtitle"))
    story.append(PageBreak())

    story.append(heading("TABLE OF CONTENTS"))
    toc = TableOfContents()
    toc.levelStyles = [
        ParagraphStyle(
            name="TOC0",
            fontName="Helvetica-Bold",
            fontSize=9.5,
            leading=13,
            textColor=NAVY,
            leftIndent=0,
            firstLineIndent=0,
            spaceBefore=3,
        ),
        ParagraphStyle(
            name="TOC1",
            fontName="Helvetica",
            fontSize=8.5,
            leading=11,
            textColor=GREY,
            leftIndent=14,
            firstLineIndent=-8,
            spaceBefore=1,
        ),
    ]
    story.append(toc)
    story.append(PageBreak())

    story.append(heading("DOCUMENT SCOPE AND IMPLEMENTATION STATUS"))
    story.append(P(
        "<b>Important scope statement:</b> The current uploaded dataset described in this "
        "document contains approximately 50,000 records and fields for Customer ID, Name, "
        "Surname, Gender, Birthdate, Transaction Amount, Date, Merchant Name and Category.",
        "Warning",
    ))
    story.append(P(
        "The important structural fact is that <b>each customer appears only once</b>. "
        "Therefore the one-record-per-customer dataset cannot establish repeat purchasing, "
        "customer lifetime purchasing behaviour, cohort return, or a genuine future-observed "
        "churn outcome. This report does not claim those features are validated by the current "
        "dataset. It distinguishes implemented generic dashboard capabilities from analytics "
        "that require a multi-transaction customer dataset.",
        "Warning",
    ))
    story.append(table(
        ["Feature", "Status", "Reason / requirement"],
        [
            ["CSV/XLS/XLSX upload", "Implemented in dashboard", "File reading and column mapping"],
            ["Data cleaning report", "Implemented for uploaded data", "Duplicates, missing, invalid, negative values"],
            ["RFM calculation", "Available with repeated customer transactions", "Needs one row or multiple rows per customer"],
            ["Repeat purchase rate", "Not supported by current sample", "One row per customer gives no repeat observation"],
            ["Cohort retention", "Not supported by current sample", "Requires a first purchase and later purchase dates"],
            ["True churn prediction", "Not validated", "Requires a future churn or inactivity label"],
            ["Historical revenue", "Possible", "Sum or aggregation of available transaction amount"],
            ["Demographic/customer profile", "Possible", "Age or gender can be analysed if privacy rules permit"],
            ["Future CLV", "Planned", "Requires repeat purchase history and a forecast horizon"],
        ],
        widths=[155, 130, 170],
        small=True,
    ))
    story.append(PageBreak())

    # Chapter 1
    story.append(heading("CHAPTER 1: PROJECT INTRODUCTION"))
    story.append(heading("1.1 Project Title", 2))
    story.append(P("<b>Customer Retention and Revenue Intelligence</b>"))
    story.append(heading("1.2 Abstract", 2))
    story.append(P(
        "Customer Retention and Revenue Intelligence is an end-to-end analytical platform "
        "designed to transform retail transaction data into customer, revenue and retention "
        "insights. The system combines Python and Pandas for ingestion and cleaning, MySQL "
        "for relational storage, SQLAlchemy for database connectivity, RFM and cohort methods "
        "for customer understanding, Scikit-learn for churn modelling, and Streamlit for an "
        "interactive analytical dashboard."
    ))
    story.append(P(
        "The current 50,000-record sample can support demographic and transaction-level "
        "descriptive analysis. It cannot prove retention or behavioural churn because there "
        "is no repeated customer history. The project therefore establishes the repeat "
        "customer, cohort and true predictive modules as upgradeable components requiring "
        "multi-transaction data."
    ))
    story.append(heading("1.3 Introduction", 2))
    story.append(P(
        "Retail organisations retain customers, but raw invoices and transaction logs do not "
        "automatically show why customers leave or which customers deserve engagement. This "
        "project converts transaction records into an audit-friendly pipeline and a business "
        "view of customer value and inactivity risk."
    ))
    story.append(heading("1.4 Background", 2))
    story.append(P(
        "Digital commerce produces recurring data: customer identifiers, purchase dates, "
        "merchant names, categories and transaction amounts. When these fields are validated "
        "and connected, analysts can measure value by customer and segment. However, repeated "
        "purchases are essential for lifetime and retention metrics."
    ))
    story.append(heading("1.5 Motivation", 2))
    story.append(P(
        "The project motivated me to understand the complete analytical lifecycle: source "
        "validation, ETL, warehouse design, metrics, machine learning, dashboard delivery "
        "and interview-ready explanation."
    ))
    story.append(heading("1.6 Problem Statement", 2))
    story.append(P(
        "Companies need a repeatable way to identify high-value customers, understand "
        "repeat behaviour, quantify revenue exposure and prioritise retention. Existing ad-hoc "
        "spreadsheets usually lack consistent cleaning, metric definitions, data lineage and "
        "a practical dashboard."
    ))
    story.append(heading("1.7 Existing System", 2))
    story.append(P(
        "An existing system may export transactions to Excel and manually calculate aggregate "
        "sales or customer totals. It may not maintain a standard customer table, define an "
        "inactivity window, store model features or provide repeatable SQL queries."
    ))
    story.append(heading("1.8 Limitations of Existing Systems", 2))
    for t in [
        "Manual or inconsistent cleaning and metric calculations.",
        "No separation between raw, cleaned and analytical data.",
        "No durable relational schema or query history.",
        "No clear repeat-purchase denominator.",
        "Limited filtering and no downloadable intelligence report.",
        "Static reports cannot test the impact of retention thresholds.",
    ]:
        story.append(bullet(t))
    story.append(heading("1.9 Proposed System", 2))
    story.append(P(
        "The proposed system provides upload-to-insight processing, explicit cleaning reports, "
        "customer and revenue features, SQL analytics, optional RFM and churn modules, and "
        "downloadable dashboard reports."
    ))
    story.append(heading("1.10 Project Objectives", 2))
    for t in [
        "Ingest and validate uploaded transaction data.",
        "Create cleaned, auditable customer and sales views.",
        "Calculate transparent descriptive revenue and customer metrics.",
        "Support RFM and CLV calculations when required data exists.",
        "Train churn models only when a defensible label can be established.",
        "Present trends and customer lists in an interactive dashboard.",
        "Document limitations and distinguish implementation from planning.",
    ]:
        story.append(bullet(t))
    story.append(heading("1.11 Project Scope", 2))
    story.append(P(
        "In scope: file upload, data validation, cleaning, revenue aggregation, RFM with "
        "repeat-transaction data, SQL integration, dashboard visualisation and PDF/CSV reports."
    ))
    story.append(P(
        "Out of scope for the current sample: true repeat-purchase metrics, cohort retention "
        "without later observations, real future churn outcomes and future CLV prediction."
    ))
    story.append(heading("1.12 Expected Outcomes", 2))
    story.append(P(
        "The outcome is a demonstrable analytics workflow and interview-ready project, not "
        "unverified business improvement claims. The business can later replace derived labels "
        "with observed returns or churn events."
    ))

    # Chapter 2
    story.append(PageBreak())
    story.append(heading("CHAPTER 2: BUSINESS PROBLEM"))
    story.append(table(
        ["Real-world problem", "Project response", "Caveat"],
        [
            ["Customer churn", "Derive a configurable inactivity label and optionally predict risk", "Label requires repeat history or observed cancellation/return"],
            ["Low retention", "Calculate cohort retention and repeat purchases", "Not measurable with one row per customer"],
            ["Declining revenue", "Aggregate revenue, trend and revenue exposure", "Needs consistent period and currency"],
            ["No segmentation", "Use RFM segments or demographic groups", "RFM needs repeat purchase history"],
            ["Poor engagement", "Create downloadable priority customer lists", "Campaign outcomes should be tracked"],
            ["High-value customers", "Rank historical revenue contribution", "Possible from transaction amount"],
            ["Future behaviour", "Use ML only with a valid label", "Current sample has no future outcome"],
        ],
        widths=[115, 190, 150],
        small=True,
    ))
    story.append(P(
        "The system does not assume that a single transaction is inactivity or churn. A "
        "customer can appear once in a dataset due to extraction coverage without being "
        "churned. That is why label quality is explicit."
    ))

    # Chapter 3
    story.append(PageBreak())
    story.append(heading("CHAPTER 3: TECHNOLOGY STACK"))
    technology_rows = [
        ["Python", "Core programming", "Read, transform and orchestrate data", "Fast development and ecosystem", "Example: pandas.read_csv(...)"],
        ["Pandas", "Data manipulation", "Cleaning, aggregation and RFM", "Tabular operations", "groupby, merge, drop_duplicates"],
        ["NumPy", "Numerical arrays", "Math and vector operations", "Fast numerical computation", "np.where(...)"],
        ["SQL / MySQL", "Relational analytics", "Customers and transactions", "Integrity and joins", "GROUP BY and window queries"],
        ["SQLAlchemy", "Database abstraction", "Python to MySQL loading", "Safe connection and SQL", "create_engine(...)"],
        ["Matplotlib", "Static charts", "EDA exports", "Publication-oriented plotting", "plt.savefig(...)"],
        ["Seaborn", "Statistical charts", "EDA distribution plots", "Better default charts", "sns.histplot(...)"],
        ["Plotly", "Interactive charts", "Dashboard visualisations", "Hover and filters", "px.line(...)"],
        ["Scikit-learn", "Machine learning", "Churn modelling", "Pipelines and metrics", "LogisticRegression(...)"],
        ["Streamlit", "Dashboard framework", "Upload, map, analyse, download", "Fast interactive web UI", "st.file_uploader(...)"],
        ["Jupyter", "Notebook environment", "EDA and teaching", "Cell-by-cell evidence", "Notebooks folder"],
        ["Git", "Version control", "Track source history", "Reproducible change", "git commit"],
        ["GitHub", "Remote collaboration", "Review and portfolio", "Pull requests and issues", "Push project repository"],
    ]
    story.append(table(
        ["Technology", "Purpose", "Use here", "Advantage", "Implementation example"],
        technology_rows,
        widths=[58, 74, 105, 105, 118],
        small=True,
    ))
    story.append(heading("3.1 Technology Selection Logic", 2))
    story.append(P(
        "The stack is chosen as a consistent learning and portfolio stack rather than as a "
        "claim of enterprise scale. Python performs application logic, SQL stores structured "
        "records, the dashboard provides user interaction and the ML library trains only "
        "labelled customer features."
    ))

    # Chapter 4
    story.append(PageBreak())
    story.append(heading("CHAPTER 4: SYSTEM ARCHITECTURE"))
    story.append(architecture_diagram())
    story.append(heading("4.1 Data Flow", 2))
    story.append(P(
        "Source file → schema detection → required-field validation → duplicate removal → "
        "type conversion → revenue calculation → customer aggregation → RFM/churn analysis "
        "→ dashboard visualisation and downloadable report."
    ))
    story.append(dfd_diagram(0))
    story.append(dfd_diagram(1))
    story.append(heading("4.2 ETL Architecture", 2))
    story.append(etl_diagram())
    story.append(P(
        "<b>Extract:</b> read CSV or Excel sheets and retain source metadata. "
        "<b>Transform:</b> standardise names, validate types, remove duplicates, create "
        "line revenue and customer features. "
        "<b>Load:</b> write analytical files and optionally MySQL tables."
    ))
    story.append(heading("4.3 Database Architecture", 2))
    story.append(table(
        ["Table", "Primary key", "Main relationships", "Purpose"],
        [
            ["customers", "customer_id", "One customer to many transactions", "Customer summary"],
            ["transactions", "transaction_id", "Many transactions to customer_id", "Line-level sales"],
            ["rfm_customers", "customer_id", "Derived from transactions", "Recency, frequency, monetary"],
            ["churn_predictions", "customer_id", "Derived from customer features", "Probability and label"],
        ],
        widths=[95, 95, 145, 125],
        small=True,
    ))
    story.append(heading("4.4 Component Interaction", 2))
    story.append(P(
        "The dashboard calls the data preparation functions, feature functions and report "
        "generator. SQL remains optional for this browser workflow; in a warehouse deployment "
        "it becomes the persistent source of analytical tables."
    ))

    # Chapter 5
    story.append(PageBreak())
    story.append(heading("CHAPTER 5: DATASET DESCRIPTION"))
    story.append(heading("5.1 Current Sample", 2))
    story.append(P(
        "The current supplied sample contains approximately 50,000 records with Customer ID, "
        "Name, Surname, Gender, Birthdate, Transaction Amount, Date, Merchant Name and "
        "Category. It has approximately one record per customer. This is not enough to create "
        "a repeat-purchase or future churn dataset."
    ))
    story.append(table(
        ["Column", "Likely type", "Use", "Constraint"],
        [
            ["Customer ID", "Text / integer", "Customer grouping", "Should be unique here; validate null and format"],
            ["Name", "Text", "Identity display", "Do not expose in shared reports; consider pseudonymisation"],
            ["Surname", "Text", "Identity display", "Avoid storing or displaying unnecessarily"],
            ["Gender", "Category", "Demographic analysis", "Optional and potentially sensitive"],
            ["Birthdate", "Date", "Age bands", "Compute age consistently; do not infer diagnosis or sensitive decisions"],
            ["Transaction Amount", "Decimal", "Revenue analysis", "Validate negatives and currency"],
            ["Date", "Date / datetime", "Time trends", "Parse timezone and format correctly"],
            ["Merchant Name", "Category", "Merchant performance", "Standardise aliases"],
            ["Category", "Category", "Category revenue", "Standardise spelling and case"],
        ],
        widths=[105, 80, 125, 145],
        small=True,
    ))
    story.append(heading("5.2 Primary Keys and Relationships", 2))
    story.append(P(
        "Customer ID is the natural customer key for customer aggregation. Transaction ID "
        "must be created or sourced for a relational transaction table. In a true data model, "
        "one customer has many transactions. The current sample instead has a 1:1 customer-row "
        "relationship and cannot prove a 1:N repeat-history relationship."
    ))
    story.append(heading("5.3 Data Quality Assessment", 2))
    for t in [
        "Missing required values: Customer ID, Date and Amount.",
        "Duplicate detection: exact row duplicates and customer-level duplicate IDs.",
        "Invalid date parsing, negative or zero amount, and mixed currency.",
        "Outliers: unusually high amounts or impossible birthdates.",
        "Text issues: spaces, aliases and case differences.",
        "Privacy: names and birthdates should be minimised or pseudonymised.",
    ]:
        story.append(bullet(t))
    story.append(heading("5.4 Outlier Detection", 2))
    story.append(P(
        "Use the IQR rule or percentile inspection, but do not remove high-value transactions "
        "automatically. A high transaction can be valid. Report outliers and provide an "
        "explicit rule before filtering."
    ))
    story.append(code(
        "Q1 = amount.quantile(0.25)\n"
        "Q3 = amount.quantile(0.75)\n"
        "IQR = Q3 - Q1\n"
        "outliers = df[(amount < Q1 - 1.5*IQR) | (amount > Q3 + 1.5*IQR)]"
    ))
    story.append(heading("5.5 Suitable Repeat-Transaction Dataset", 2))
    story.append(P(
        "A suitable dataset should contain multiple rows for a customer, including customer "
        "ID, invoice or order ID, transaction date, amount or quantity and price, and ideally "
        "a later observed outcome or return/cancellation indicator."
    ))
    story.append(table(
        ["Dataset requirement", "Why it is required", "Example fields"],
        [
            ["Multiple transactions per customer", "Repeat purchase and frequency", "Customer ID, Invoice ID"],
            ["Stable customer key", "Connect transactions to person", "Pseudonymised customer UUID"],
            ["Timestamp", "Recency and cohorts", "Transaction date/time"],
            ["Revenue definition", "Monetary value", "Quantity × unit price or gross amount"],
            ["Observation period", "Prevent label leakage", "Feature window and future outcome window"],
            ["Outcome, when possible", "Train true churn", "Returned in 90 days: 0/1"],
        ],
        widths=[145, 155, 155],
        small=True,
    ))

    # Chapter 6
    story.append(PageBreak())
    story.append(heading("CHAPTER 6: MODULE-WISE IMPLEMENTATION"))
    modules = [
        ("6.1 Data Ingestion", "Objective: accept CSV, XLSX or XLS data. "
         "Input: uploaded file. Process: read Excel sheets and concatenate, or read CSV. "
         "Output: raw in-memory DataFrame. Technologies: Pandas, Streamlit."),
        ("6.2 Dataset Validation", "Objective: verify required columns and types. "
         "Input: raw schema. Process: alias matching, null/type checks and required-field validation. "
         "Output: validation or a clear user error."),
        ("6.3 Data Cleaning", "Objective: remove unusable records. "
         "Input: mapped transaction rows. Process: duplicate removal and missing/invalid filtering. "
         "Output: cleaned DataFrame and downloadable cleaning report."),
        ("6.4 Data Transformation", "Objective: standardise data. "
         "Input: cleaned columns. Process: date parsing, numeric conversion and revenue derivation. "
         "Output: analytical sales table."),
        ("6.5 Feature Engineering", "Objective: create customer variables. "
         "Input: cleaned transactions. Process: aggregate frequency and monetary value, derive tenure. "
         "Output: customer feature table."),
        ("6.6 SQL Database Integration", "Objective: persist relational data. "
         "Input: customers and transaction rows. Process: schema creation and SQLAlchemy loading. "
         "Output: MySQL tables."),
        ("6.7 Exploratory Data Analysis", "Objective: describe patterns. "
         "Input: cleaned transactions. Process: distributions, trends and outlier analysis. "
         "Output: plots and summary metrics."),
        ("6.8 Customer Segmentation", "Objective: group customers. "
         "Input: RFM or available demographic features. Process: rule-based or clustering. "
         "Output: segment labels."),
        ("6.9 RFM Analysis", "Objective: rank customers by value and activity. "
         "Input: repeated transactions. Process: recency, frequency and monetary scores. "
         "Output: RFM table and segments."),
        ("6.10 Retention Analysis", "Objective: measure continued purchasing. "
         "Input: customers and purchase dates across periods. Process: define base cohort and later period. "
         "Output: retention rate."),
        ("6.11 Cohort Analysis", "Objective: compare customer groups over time. "
         "Input: first purchase month and later activity. Process: period-number and pivot table. "
         "Output: cohort heatmap."),
        ("6.12 Churn Analysis", "Objective: identify inactivity risk. "
         "Input: purchase history or a true outcome. Process: configurable inactivity threshold or supervised label. "
         "Output: churn count, rate and customer risk."),
        ("6.13 Customer Lifetime Value", "Objective: estimate customer value. "
         "Input: repeat purchase history and margin assumptions. Process: historical or forecast CLV formula. "
         "Output: per-customer CLV."),
        ("6.14 Revenue Analysis", "Objective: explain revenue sources. "
         "Input: transaction amount. Process: trend, category, merchant and customer aggregation. "
         "Output: revenue KPIs and charts."),
        ("6.15 Machine Learning Churn Prediction", "Objective: score risk. "
         "Input: validated customer features and label. Process: split, train, evaluate and score. "
         "Output: probability and model metrics."),
        ("6.16 Interactive Streamlit Dashboard", "Objective: deliver analysis. "
         "Input: uploaded or demo data. Process: filtering and visualisation. "
         "Output: dashboard, CSV and PDF downloads."),
    ]
    for title, body in modules:
        story.append(heading(title, 2))
        story.append(P(body))

    story.append(heading("6.17 Example Cleaning Code", 2))
    story.append(code(
        "cleaned = df.copy()\n"
        "cleaned = cleaned.drop_duplicates()\n"
        "cleaned['customer_id'] = pd.to_numeric(cleaned['customer_id'], errors='coerce')\n"
        "cleaned['amount'] = pd.to_numeric(cleaned['amount'], errors='coerce')\n"
        "cleaned['date'] = pd.to_datetime(cleaned['date'], errors='coerce')\n"
        "cleaned = cleaned.dropna(subset=['customer_id', 'amount', 'date'])\n"
        "cleaned = cleaned[cleaned['amount'] >= 0]"
    ))
    story.append(heading("6.18 Example SQL Aggregation", 2))
    story.append(code(
        "SELECT customer_id,\n"
        "       COUNT(DISTINCT invoice_id) AS frequency,\n"
        "       SUM(line_revenue) AS monetary,\n"
        "       MAX(order_date) AS last_purchase\n"
        "FROM transactions\n"
        "GROUP BY customer_id;"
    ))

    # Chapter 7
    story.append(PageBreak())
    story.append(heading("CHAPTER 7: CUSTOMER ANALYTICS"))
    story.append(table(
        ["Metric", "Formula", "Interpretation"],
        [
            ["Recency", "Snapshot date − customer's last purchase date", "Lower is more recent"],
            ["Frequency", "COUNT(DISTINCT invoice_id) for customer", "Higher indicates more repeat orders"],
            ["Monetary", "SUM(line revenue) for customer", "Higher means greater historical contribution"],
            ["Repeat purchase rate", "Customers with frequency > 1 / all customers", "Undefined or zero if no repeat history"],
            ["Retention rate", "Customers active in return period / cohort base", "Period and cohort must be explicit"],
            ["Churn rate", "Inactive or observed-churn customers / eligible customers", "Only valid with a defined outcome"],
            ["AOV", "Total revenue / unique orders", "Average revenue per order"],
            ["Revenue per customer", "Customer revenue / customer count", "Can support concentration analysis"],
            ["Revenue growth", "(Period revenue − prior revenue) / prior revenue", "Useful for comparable periods"],
            ["Historical CLV", "SUM(revenue) per customer", "Observed value, not future forecast"],
        ],
        widths=[125, 205, 125],
        small=True,
    ))
    story.append(heading("7.1 RFM Scoring Example", 2))
    story.append(P(
        "Assign each R, F and M feature a score from 1 to 5 using ranked quantiles. "
        "For recency, score 5 should mean the most recent customer. For frequency and monetary "
        "value, score 5 means the highest category."
    ))
    story.append(code(
        "recency_score = 6 - pd.qcut(recency.rank(method='first'), 5,\n"
        "                            labels=[1,2,3,4,5]).astype(int)\n"
        "frequency_score = pd.qcut(frequency.rank(method='first'), 5,\n"
        "                          labels=[1,2,3,4,5]).astype(int)\n"
        "monetary_score = pd.qcut(monetary.rank(method='first'), 5,\n"
        "                         labels=[1,2,3,4,5]).astype(int)"
    ))
    story.append(heading("7.2 RFM Segment Examples", 2))
    story.append(P(
        "Champions: high recency, frequency and monetary. Potential Loyalists: improving "
        "value and repeat behaviour. Needs Attention: moderate activity. At Risk: low "
        "recency or declining engagement."
    ))
    story.append(heading("7.3 Cohort Retention Formula", 2))
    story.append(P(
        "<b>Cohort retention in period k</b> = unique customers who return in period k / "
        "unique customers in the original cohort base."
    ))
    story.append(code(
        "base = cohort_table.query('period_number == 0')['customer_id']\n"
        "retention = active_customers_in_period / base_customer_count"
    ))
    story.append(heading("7.4 Lifetime Value", 2))
    story.append(P(
        "<b>Observed historical CLV</b> = sum of customer revenue. "
        "<b>Simplified predicted CLV</b> = average purchase value × purchase frequency "
        "× relationship horizon × margin, when sufficient history exists."
    ))
    story.append(P(
        "The current one-row-per-customer sample should not be used to claim future CLV."
    ))

    # Chapter 8
    story.append(PageBreak())
    story.append(heading("CHAPTER 8: MACHINE LEARNING"))
    story.append(heading("8.1 Why Machine Learning Is Required", 2))
    story.append(P(
        "Rules can identify extreme inactivity, but a machine learning model can combine "
        "multiple customer features and estimate a probability. This should complement, not "
        "replace, clear business rules."
    ))
    story.append(heading("8.2 Problem Definition", 2))
    story.append(P(
        "Binary churn classification: each customer receives 0 or 1. A label of 1 means "
        "inactive or observed churned under a stated definition. A label of 0 means the "
        "customer was active or did not churn."
    ))
    story.append(P(
        "<b>Current sample limitation:</b> no future churn outcome and no repeated transactions "
        "are available. A model trained only from one-row records would not validate real "
        "behavioural churn."
    ))
    story.append(heading("8.3 Feature Selection", 2))
    story.append(P(
        "Suitable features include frequency, monetary value, average order value, tenure, "
        "category diversity and observed recency. Recency should not be excluded if it is "
        "used only as a feature and the label comes from a separate future outcome."
    ))
    story.append(heading("8.4 Label Creation", 2))
    story.append(code(
        "# Preferred: future observed outcome\n"
        "churn = 1 if customer had no purchase during future window\n"
        "        else 0\n\n"
        "# Derived proxy only if explicitly disclosed\n"
        "churn = 1 if days_since_last_purchase > inactivity_threshold else 0"
    ))
    story.append(heading("8.5 Train/Test and Avoiding Leakage", 2))
    story.append(P(
        "Split chronologically when time exists: earlier observation period for features and "
        "later period for labels. Random splitting can leak the future into training. Use "
        "Pipeline and StandardScaler inside cross-validation."
    ))
    story.append(heading("8.6 Logistic Regression", 2))
    story.append(P(
        "Logistic Regression is a strong interpretable baseline. It estimates probability "
        "through a weighted linear combination converted by the sigmoid function."
    ))
    story.append(code(
        "from sklearn.pipeline import Pipeline\n"
        "from sklearn.preprocessing import StandardScaler\n"
        "from sklearn.linear_model import LogisticRegression\n\n"
        "model = Pipeline([\n"
        "    ('scale', StandardScaler()),\n"
        "    ('classifier', LogisticRegression(class_weight='balanced'))\n"
        "])\n"
        "model.fit(X_train, y_train)"
    ))
    story.append(heading("8.7 Random Forest", 2))
    story.append(P(
        "Random Forest builds many decision trees and combines predictions. It can capture "
        "non-linear relationships but needs probability calibration and class imbalance review."
    ))
    story.append(heading("8.8 Evaluation Metrics", 2))
    story.append(table(
        ["Metric", "Formula", "Use"],
        [
            ["Accuracy", "(TP+TN)/(TP+TN+FP+FN)", "Overall, but misleading with imbalance"],
            ["Precision", "TP/(TP+FP)", "Of predicted churners, how many are true churners"],
            ["Recall", "TP/(TP+FN)", "How many true churners are found"],
            ["F1-score", "2×Precision×Recall/(Precision+Recall)", "Balance precision and recall"],
            ["ROC-AUC", "Area under TPR versus FPR curve", "Ranking quality across thresholds"],
            ["Confusion matrix", "Table of TP, FP, TN, FN", "Explains practical classification errors"],
        ],
        widths=[85, 220, 150],
        small=True,
    ))
    story.append(heading("8.9 Model Limitations", 2))
    for t in [
        "No future outcome in the current sample.",
        "Class imbalance can bias accuracy.",
        "Correlation is not causation.",
        "A threshold should reflect campaign cost.",
        "Performance requires an unseen time period.",
    ]:
        story.append(bullet(t))

    # Chapter 9
    story.append(PageBreak())
    story.append(heading("CHAPTER 9: DASHBOARD FEATURES"))
    story.append(table(
        ["Feature", "Status", "Implementation / requirement"],
        [
            ["Dataset upload", "Implemented", "CSV, XLSX and XLS"],
            ["Column mapping", "Implemented", "Customer, invoice, date and revenue/quantity/price"],
            ["Data quality report", "Implemented", "Duplicates, missing/invalid, negative values"],
            ["Customer and revenue KPIs", "For valid upload", "Aggregated customer and sales fields"],
            ["Category and merchant analysis", "Depends on mapping", "Optional source columns"],
            ["RFM segments", "Available for repeat data", "One or multiple transaction rows per customer"],
            ["Repeat purchase rate", "Not valid for current sample", "Requires repeated invoices"],
            ["Retention rate", "Not valid for current sample", "Requires cohort and later activity"],
            ["Churn probability", "Derived feature for suitable data", "Proxy or future observed label"],
            ["Cohort heatmap", "Planned", "Requires monthly first/return activity"],
            ["PDF executive report", "Implemented", "Answers KPIs, focus, risk and offers"],
            ["CSV retention targets", "Implemented", "Filtered by model/churn threshold"],
        ],
        widths=[125, 115, 215],
        small=True,
    ))
    story.append(P(
        "The dashboard also hides missing-country and non-data charts instead of showing "
        "empty or misleading visualisations."
    ))
    story.append(heading("9.1 Interactive Filters", 2))
    story.append(P(
        "The inactivity slider changes the churn window. The segment dropdown filters "
        "customer-level data and matching transaction records. The report uses the filtered "
        "customer set."
    ))

    # Chapter 10
    story.append(PageBreak())
    story.append(heading("CHAPTER 10: PROJECT ADVANTAGES AND IMPACT"))
    for t in [
        "Creates an auditable upload-to-insight process.",
        "Reduces spreadsheet inconsistency.",
        "Makes missing and duplicate records visible.",
        "Provides a structured view of customer and merchant value.",
        "Prioritises campaign lists instead of treating customers equally.",
        "Supports data-driven marketing and service decisions.",
        "Separates historical evidence from future predictions.",
    ]:
        story.append(bullet(t))
    story.append(P(
        "<b>Impact claim limit:</b> the project should not claim revenue improvement without "
        "an experiment or historical campaign study. It can enable such experiments."
    ))

    # Chapter 11
    story.append(PageBreak())
    story.append(heading("CHAPTER 11: TESTING AND VALIDATION"))
    story.append(table(
        ["Test area", "Test case", "Expected result"],
        [
            ["Upload", "Invalid file format", "Clear error, no crash"],
            ["Column mapping", "Missing required field", "Stop and request required mapping"],
            ["Cleaning", "Duplicate row", "Removed once and counted"],
            ["Cleaning", "Missing customer/date/amount", "Removed and counted"],
            ["Cleaning", "Negative revenue", "Removed or shown as return according to rule"],
            ["Date parsing", "Mixed date text", "Invalid dates counted or normalised"],
            ["RFM", "Repeated customers", "Valid frequency and recency"],
            ["RFM", "One row per customer", "Clearly label repeat metrics unavailable"],
            ["Churn", "No positive class", "Do not claim valid trained model"],
            ["Dashboard", "Segment selection", "Sidebar remains enabled and visuals update"],
            ["Empty chart", "No country or revenue data", "Chart hidden or explicit empty message"],
            ["PDF", "Download report", "Valid PDF file with key sections"],
        ],
        widths=[95, 175, 185],
        small=True,
    ))
    story.append(heading("11.1 Unit Testing Example", 2))
    story.append(code(
        "def test_duplicate_removal():\n"
        "    df = pd.DataFrame({'customer_id':[1,1], 'amount':[100,100]})\n"
        "    cleaned = df.drop_duplicates()\n"
        "    assert len(cleaned) == 1"
    ))
    story.append(heading("11.2 SQL Validation", 2))
    story.append(P(
        "Compare source row counts, cleaned row counts, customer totals and revenue totals "
        "between Pandas and SQL. The sum of sales line revenue should reconcile to the "
        "dashboard revenue KPI."
    ))
    story.append(heading("11.3 Model Testing", 2))
    story.append(P(
        "Use an unseen time period or stratified holdout. Report metrics together rather than "
        "accuracy alone. Validate probability calibration and threshold cost."
    ))

    # Chapter 12
    story.append(PageBreak())
    story.append(heading("CHAPTER 12: FUTURE ENHANCEMENTS"))
    for t in [
        "Real-time or scheduled transaction ingestion.",
        "Cloud object storage and managed databases.",
        "AWS or Azure deployment with secrets and monitoring.",
        "Apache Airflow or a scheduler for pipeline execution.",
        "Snowflake or Databricks for warehouse-scale analytics.",
        "True future-outcome churn labels and rolling observation windows.",
        "Random Forest, Gradient Boosting and explainable model comparison.",
        "Forecasted CLV using repeat purchase and survival methods.",
        "Email or CRM campaign integration.",
        "SHAP explanations for customer-level model reasoning.",
        "A/B tests for retention campaigns.",
        "Data quality alerts and reconciliation controls.",
    ]:
        story.append(bullet(t))

    # Chapter 13
    story.append(PageBreak())
    story.append(heading("CHAPTER 13: CONCLUSION"))
    story.append(P(
        "The project demonstrates an end-to-end customer intelligence workflow, beginning "
        "with source data and ending with charts, customer lists and reports. It teaches data "
        "quality, SQL, analytics, RFM, ML, dashboard and documentation practices."
    ))
    story.append(heading("13.1 Learning Outcomes", 2))
    for t in [
        "Defining metric formulas and observation periods.",
        "Building a repeatable ETL process.",
        "Using SQL for customer and revenue aggregation.",
        "Training and evaluating a model without overstating its validity.",
        "Separating implemented, planned and unavailable features.",
        "Communicating trade-offs to technical and business interviewers.",
    ]:
        story.append(bullet(t))
    story.append(heading("13.2 Final Conclusion", 2))
    story.append(P(
        "The current 50,000-record one-row-per-customer sample is suitable for descriptive "
        "revenue and demographic analysis, upload testing and dashboard development. It is "
        "not sufficient to establish repeat-purchase, cohort retention or true churn outcomes "
        "without a clearly supplementary or replacement multi-transaction dataset."
    ))

    # Chapter 14: Interview questions
    story.append(PageBreak())
    story.append(heading("CHAPTER 14: INTERVIEW PREPARATION"))

    interview_sections = [
        ("A. Project Overview and Architecture — 15 Questions",
         [
             ("What does this project do?", "It converts customer transaction data into customer, revenue, segmentation and risk insights through ETL, SQL, analytics and a dashboard."),
             ("What business problem does it solve?", "It helps organisations understand customer value, retention and inactivity risk instead of reviewing raw records manually."),
             ("Why is an end-to-end project valuable?", "It demonstrates ingestion, cleaning, storage, analysis, modelling and delivery as connected components."),
             ("What is the architecture?", "Uploaded or raw data goes through validation and transformation, then analytical tables, optional SQL, RFM/ML logic and Streamlit."),
             ("What is the source of truth?", "Cleaned and validated records should be the source for all downstream metrics."),
             ("What is implemented?", "Upload, mapping, cleaning, EDA, generic dashboard and report capabilities depend on the uploaded fields."),
             ("What is not implemented in the current sample?", "Repeat purchase, cohort retention and true churn prediction cannot be established with one row per customer."),
             ("How do components interact?", "Pandas prepares data, SQL stores it when enabled, analytics derives features and Streamlit presents results."),
             ("Why did you choose Streamlit?", "It enables a rapid interactive data application without a separate frontend framework."),
             ("Why did you choose SQL?", "It provides structured storage, joins, aggregation and auditability."),
             ("Why did you use Python?", "Python has mature libraries for data processing, visualisation and modelling."),
             ("What is the main challenge?", "Defining metrics carefully and preventing unsupported retention or churn claims."),
             ("How is the project scalable?", "Use persistent SQL, scheduled ETL, larger storage and cloud deployment."),
             ("How would you deploy it?", "Package dependencies, add secrets, deploy Streamlit and connect to a managed database."),
             ("What would you show first in an interview?", "The business problem, architecture, a real data-quality check and a demo dashboard."),
         ]),
        ("B. Python and Pandas — 15 Questions",
         [
             ("What is Pandas?", "Pandas is a Python library for tabular data using Series and DataFrame structures."),
             ("What is a DataFrame?", "A DataFrame is a two-dimensional labelled table with rows and columns."),
             ("How do you read CSV?", "Use pd.read_csv(file)."),
             ("How do you read Excel?", "Use pd.read_excel(file, sheet_name=...) for a specific sheet."),
             ("How do you rename columns?", "Use df.rename(columns={'old':'new'}) or standardise in a mapping dictionary."),
             ("How do you check nulls?", "Use df.isna().sum()."),
             ("How do you remove duplicates?", "Use df.drop_duplicates(), optionally using subset columns."),
             ("How do you parse dates?", "Use pd.to_datetime(column, errors='coerce')."),
             ("How do you convert numbers?", "Use pd.to_numeric(column, errors='coerce')."),
             ("What is groupby?", "It groups rows and applies aggregation such as sum or nunique."),
             ("What is merge?", "Merge joins DataFrames based on matching columns, similar to SQL joins."),
             ("What is pivot?", "Pivot reshapes rows into columns, useful for cohort tables."),
             ("What is resample?", "Resample groups time-indexed rows into periods such as month or week."),
             ("How do you handle invalid values?", "Convert with errors='coerce', count missing values and apply an explicit cleaning rule."),
             ("How do you optimise Pandas?", "Filter early, reduce columns, use suitable dtypes and avoid unnecessary loops."),
         ]),
        ("C. SQL and Database — 15 Questions",
         [
             ("What is a primary key?", "A column or column set that uniquely identifies each table row."),
             ("Why use a foreign key?", "It constrains transaction customer IDs to valid customer records."),
             ("What is the customers table?", "A one-row-per-customer summary and identifier table."),
             ("What is the transactions table?", "A line-level table for invoices or transaction records."),
             ("How is frequency calculated?", "COUNT(DISTINCT invoice_id) per customer."),
             ("How is monetary value calculated?", "SUM(line_revenue) per customer."),
             ("What is SQLAlchemy?", "It provides a Python SQL toolkit and ORM abstraction."),
             ("Why use transactions in a database?", "They allow persistent, queryable, reusable analytics."),
             ("What is an index?", "A data structure that improves searches and joins on selected columns."),
             ("What is aggregation?", "Combining many rows into measures such as sum, count or average."),
             ("What is a window function?", "A SQL function applied across a row set without collapsing it."),
             ("How do you reconcile data?", "Compare source counts and totals with loaded counts and totals."),
             ("What is an ETL batch?", "One complete extraction, transformation and load execution."),
             ("What is data validation?", "Checking completeness, uniqueness, ranges, types and relationships."),
             ("How would you load at scale?", "Use chunking, staging tables, indexes and scheduled jobs."),
         ]),
        ("D. Data Engineering and ETL — 15 Questions",
         [
             ("What is ETL?", "Extract, Transform and Load is the movement and preparation of data."),
             ("What happens during extract?", "Source files or databases are read and source metadata is captured."),
             ("What happens during transform?", "Types, names and business rules are applied."),
             ("What happens during load?", "Clean and analytical records are stored for reuse."),
             ("What is schema validation?", "Checking that required columns and types exist."),
             ("What is idempotency?", "Repeated execution produces the same result without unintended duplicates."),
             ("How do you detect duplicates?", "Compare all fields or a stable business key."),
             ("How do you handle missing values?", "Drop where required fields are essential or impute only with a documented rule."),
             ("What is a cleaning report?", "A summary of original, removed and retained records."),
             ("What is lineage?", "Tracing a final metric back to source fields and transformations."),
             ("What is a staging table?", "A temporary table for raw or validated records before warehouse transformation."),
             ("What is incremental loading?", "Loading only new or changed records."),
             ("What is data quality monitoring?", "Automated checks for nulls, ranges and reconciliation."),
             ("What is orchestration?", "Scheduling and dependency management for pipeline steps."),
             ("What tool could be used in future?", "Apache Airflow is an example workflow orchestrator."),
         ]),
        ("E. Data Analytics and Statistics — 15 Questions",
         [
             ("What is descriptive analytics?", "It describes what happened using summaries and trends."),
             ("What is diagnostic analytics?", "It investigates why an observed pattern occurred."),
             ("What is predictive analytics?", "It estimates an unknown future or outcome."),
             ("What is prescriptive analytics?", "It recommends actions based on analytics."),
             ("What is mean?", "The arithmetic average of values."),
             ("What is median?", "The middle value in ordered data."),
             ("What is standard deviation?", "A measure of spread around the mean."),
             ("What is an outlier?", "A value materially distant from the usual distribution."),
             ("Should all outliers be removed?", "No. Validate whether they are valid, invalid or represent high-value customers."),
             ("What is IQR?", "Interquartile range is Q3 minus Q1."),
             ("What is a quantile?", "A point dividing ordered values into ranked portions."),
             ("What is correlation?", "The association between variables; it is not proof of causation."),
             ("What is a cohort?", "A group sharing a common start condition, such as first purchase month."),
             ("What is seasonality?", "A recurring pattern over time, such as monthly or holiday cycles."),
             ("What is a KPI?", "A key performance indicator used to track an objective."),
         ]),
        ("F. Customer Retention, RFM and Revenue — 10 Questions",
         [
             ("What is recency?", "Time since a customer's latest purchase."),
             ("What is frequency?", "Number of distinct purchase orders."),
             ("What is monetary value?", "Revenue attributable to a customer."),
             ("What is RFM?", "A segmentation method using recency, frequency and monetary value."),
             ("What is repeat purchase rate?", "Customers with more than one purchase divided by eligible customers."),
             ("Can repeat purchase be measured in the current sample?", "No, because each customer appears only once."),
             ("What is retention rate?", "A cohort's share that remains active in a defined later period."),
             ("What is churn rate?", "Customers inactive or lost divided by eligible customers."),
             ("What is historical CLV?", "Observed revenue generated by a customer."),
             ("What is revenue at risk?", "Historical revenue associated with inactive or high-risk customers, not guaranteed loss."),
         ]),
        ("G. Machine Learning and Churn Prediction — 10 Questions",
         [
             ("What is a churn label?", "A binary indication of churn or inactivity in a stated observation rule."),
             ("What is data leakage?", "Using future or target-related information when training."),
             ("Why is a time split important?", "It prevents future labels or records leaking into training."),
             ("What is accuracy?", "The fraction of all predictions that are correct."),
             ("Why precision and recall both matter?", "Precision controls false outreach; recall controls missed churners."),
             ("What is F1-score?", "A balance between precision and recall."),
             ("What is ROC-AUC?", "A measure of probability ranking quality across thresholds."),
             ("What is Logistic Regression?", "A linear probabilistic classifier for binary outcomes."),
             ("What is Random Forest?", "An ensemble of decision trees."),
             ("Can the current sample train a true churn model?", "Not reliably, because no repeated history or future outcome is established."),
         ]),
        ("H. Dashboard and Deployment — 5 Questions",
         [
             ("How does file upload work?", "Streamlit reads CSV or Excel, then users map source columns."),
             ("How do you prevent misleading charts?", "Hide charts when required data or positive values are absent."),
             ("How do segment filters work?", "RFM and matching transaction rows are filtered before KPIs and charts."),
             ("What is a PDF report used for?", "It provides a downloadable executive summary of findings and actions."),
             ("How would you deploy the app?", "Package dependencies, deploy Streamlit, use secrets and connect to a managed database."),
         ]),
    ]

    question_number = 0
    for section_title, qa in interview_sections:
        story.append(PageBreak())
        story.append(heading(section_title))
        for question, answer in qa:
            question_number += 1
            story.append(KeepTogether([
                P(f"<b>{question_number}. {question}</b>", "Body"),
                P(answer, "Body"),
                Spacer(1, 2),
            ]))
    story.append(P(
        f"<b>Interview question check:</b> {question_number} questions are documented.",
        "Callout",
    ))

    # Chapter 15 Viva
    story.append(PageBreak())
    story.append(heading("CHAPTER 15: PROJECT DEFENCE / VIVA"))
    viva = [
        ("Why did you choose this project?", "It combines data engineering, analytics, machine learning and business communication."),
        ("What problem does it solve?", "It makes customer value and inactivity risk visible and actionable."),
        ("Why this technology stack?", "The tools are accessible, open-source and suitable for a reproducible portfolio project."),
        ("What is the biggest challenge?", "Avoiding unsupported retention and churn claims with limited data."),
        ("How does the system calculate retention?", "Only with first-period cohorts and observed later-period activity."),
        ("How do you identify churn?", "Using a true future outcome or, only if disclosed, an inactivity proxy."),
        ("How do you validate the model?", "Time or stratified holdout, confusion matrix, precision, recall, F1 and ROC-AUC."),
        ("Analytics versus intelligence?", "Analytics describes and explores; intelligence adds customer prioritisation and recommended action."),
        ("How can it help a company?", "It reduces campaign guesswork and identifies high-value customers."),
        ("What would you improve?", "True repeat history, future outcome labels, CLV forecasting and campaign experiments."),
        ("What is RFM?", "Recency, frequency and monetary segmentation."),
        ("What is CLV?", "Historical or forecasted customer revenue value."),
        ("What is AOV?", "Revenue divided by unique orders."),
        ("What is a cleaning report?", "An audit trail of removed, retained and invalid rows."),
        ("What is a primary key?", "A unique identifier for a table row."),
        ("What is a foreign key?", "A field linking a child table to a parent key."),
        ("What is data leakage?", "Future or target information entering model training."),
        ("What is overfitting?", "Learning noise or training examples instead of general patterns."),
        ("What is imbalanced data?", "A label is not represented evenly across classes."),
        ("How is recall used?", "To measure whether real churn customers are identified."),
        ("How is precision used?", "To measure whether churn predictions are trustworthy."),
        ("How is ROC-AUC used?", "To assess probability ranking independent of one threshold."),
        ("What is an API?", "A defined interface for systems to exchange data or functions."),
        ("How would you deploy it?", "Containerise or deploy Streamlit and connect through environment secrets."),
        ("What is the current dataset limitation?", "One row per customer prevents repeat and future-outcome analysis."),
        ("What is a suitable replacement?", "A customer-order dataset with stable customer IDs and timestamps."),
        ("Why is revenue at risk not guaranteed loss?", "It is historical value associated with inactive customers."),
        ("How do you handle names and birthdates?", "Minimise or pseudonymise identity fields and restrict access."),
        ("How do you make results reproducible?", "Save code, requirements, cleaning rules and SQL scripts in Git."),
        ("What would you show in a demo?", "Upload, mapping, cleaning, KPIs, charts, customer list and PDF download."),
    ]
    for i, (q, a) in enumerate(viva, 1):
        story.append(P(f"<b>{i}. {q}</b>", "Body"))
        story.append(P(a, "Body"))
        story.append(Spacer(1, 2))

    # Chapter 16
    story.append(PageBreak())
    story.append(heading("CHAPTER 16: RESUME AND INTERVIEW PRESENTATION"))
    story.append(heading("16.1 Resume Project Description", 2))
    story.append(P(
        "Built an end-to-end Customer Retention and Revenue Intelligence platform using Python, "
        "Pandas, SQL/MySQL, SQLAlchemy, Scikit-learn and Streamlit to ingest, clean and analyse "
        "customer transaction data. Implemented configurable RFM, customer revenue, data-quality "
        "and churn-risk workflows, with downloadable CSV/PDF reports."
    ))
    story.append(heading("16.2 Resume Bullets", 2))
    for t in [
        "Developed an upload-to-insight ETL workflow for CSV and Excel datasets with column mapping, validation, duplicate removal and cleaning reports.",
        "Built MySQL and SQLAlchemy customer/transaction data models with reusable customer revenue and RFM SQL/Pandas analysis.",
        "Created an interactive Streamlit dashboard with KPI cards, charts, churn-risk customer lists and downloadable executive reports.",
    ]:
        story.append(bullet(t))
    story.append(heading("16.3 30-Second Explanation", 2))
    story.append(P(
        "This project is an end-to-end customer intelligence system. It accepts retail "
        "transaction data, cleans and validates it, calculates customer and revenue metrics, "
        "supports RFM and churn features when suitable repeat data exists, and presents results "
        "in Streamlit. The important part is that I separate validated implementation from "
        "unsupported claims."
    ))
    story.append(heading("16.4 1-Minute Explanation", 2))
    story.append(P(
        "I built a portfolio-level system for customer retention and revenue analysis. Data "
        "enters through CSV or Excel, is mapped to required fields and validated. Pandas "
        "handles cleaning and feature preparation, while SQL and SQLAlchemy provide a relational "
        "warehouse option. Customer revenue, RFM, inactive segments and churn probability are "
        "generated only from fields and history that support those calculations. Streamlit "
        "shows filters and charts and downloads cleaning, target and executive PDF reports."
    ))
    story.append(heading("16.5 2-Minute Explanation", 2))
    story.append(P(
        "The project addresses three questions: what is happening in customer revenue, which "
        "customers matter, and which customers need retention attention. Raw data is parsed and "
        "audited, duplicates and missing values are counted, and positive line revenue is "
        "derived from amount or quantity and price. A customer table summarises revenue and "
        "order frequency. RFM adds recency, frequency and monetary scores when repeated invoices "
        "exist. Churn uses a future observed label when available or a clearly disclosed "
        "inactivity proxy. MySQL is available for persistent storage and SQL analytics, while "
        "Streamlit provides the interactive browser interface. The system is implemented with "
        "limits: a 50,000-row sample where one customer appears once cannot establish repeat "
        "purchase or true behavioural churn."
    ))
    story.append(heading("16.6 Difficulties and Solutions", 2))
    story.append(table(
        ["Difficulty", "Solution"],
        [
            ["Mixed source schemas", "Alias matching and explicit user column mapping"],
            ["Missing and duplicate records", "Required-field masks and downloadable cleaning counts"],
            ["Unsupported retention labels", "Clear data limitation and configurable future-outcome workflow"],
            ["Empty visualisations", "Conditional chart rendering and informational messages"],
            ["Filter reruns", "Session state cache for uploaded analysis"],
            ["PDF delivery", "ReportLab executive report generation"],
        ],
        widths=[190, 265],
        small=True,
    ))
    story.append(heading("16.7 Strong Follow-Up Answers", 2))
    for t in [
        "<b>How did you prove the model?</b> Only with a valid label and holdout metrics; no true-label claim is made for the one-row sample.",
        "<b>How do you prevent false churn predictions?</b> Use probability thresholds based on campaign cost, recall and precision.",
        "<b>How is CLV used?</b> The current implementation may show observed revenue; future CLV needs repeat history.",
        "<b>How do you handle privacy?</b> Pseudonymise IDs and exclude names or sensitive fields from analytical downloads.",
        "<b>How would this scale?</b> Batch or streaming ingestion, warehouse tables, scheduled orchestration and cloud deployment.",
    ]:
        story.append(P(t, "Body"))

    # Glossary
    story.append(PageBreak())
    story.append(heading("GLOSSARY"))
    story.append(table(
        ["Term", "Meaning"],
        [
            ["AOV", "Average Order Value: total revenue divided by unique orders."],
            ["Churn", "Customer inactivity or loss under a stated, observable definition."],
            ["CLV", "Customer Lifetime Value: observed or forecasted customer revenue."],
            ["Cohort", "Customers sharing a common start period or event."],
            ["ELT", "Extract, Load and Transform; loading raw data before warehouse transformations."],
            ["ETL", "Extract, Transform and Load."],
            ["Feature", "A model or analytics input derived from source data."],
            ["Data leakage", "Future or target information accidentally included in training."],
            ["F1-score", "Harmonic mean of precision and recall."],
            ["Frequency", "Number of unique purchases or invoices per customer."],
            ["Monetary", "Customer revenue or spend."],
            ["Recency", "Time since latest purchase."],
            ["RFM", "Recency, Frequency and Monetary customer segmentation."],
            ["ROC-AUC", "Model ranking quality across classification thresholds."],
            ["Snapshot date", "Reference date used to calculate recency and inactivity."],
            ["Revenue at risk", "Historical revenue associated with inactive or high-risk customers."],
        ],
        widths=[105, 350],
        small=True,
    ))

    # References
    story.append(PageBreak())
    story.append(heading("REFERENCES AND LEARNING RESOURCES"))
    references = [
        "Python Software Foundation. Python Documentation.",
        "Pandas Development Team. Pandas Documentation.",
        "NumPy Developers. NumPy Documentation.",
        "MySQL. MySQL 8.4 Reference Manual.",
        "SQLAlchemy Project. SQLAlchemy Documentation.",
        "Scikit-learn Developers. Scikit-learn: machine learning in Python.",
        "Streamlit. Streamlit documentation and API reference.",
        "Plotly. Plotly Python Open Source Graphing Library.",
        "Matplotlib and Seaborn Documentation.",
        "Git and GitHub documentation.",
        "Kimball and Ross. The Data Warehouse Toolkit.",
        "Farris, Bendle, Pfeifer and Reibstein. Marketing Metrics.",
    ]
    for r in references:
        story.append(bullet(r))
    story.append(Spacer(1, 8))
    story.append(P(
        "<b>Data source note:</b> The current 50,000-record sample is described from the "
        "information supplied in this project scope. It should be documented with the exact "
        "file name, source owner, collection period and licence before public distribution.",
        "Callout",
    ))

    return story


def main():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc = ProjectDocTemplate(str(OUTPUT))
    doc.multiBuild(build_story())
    print(OUTPUT)


if __name__ == "__main__":
    main()
