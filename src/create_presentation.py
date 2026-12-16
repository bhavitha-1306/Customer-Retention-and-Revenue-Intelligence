"""Create the final customer retention project presentation."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt


PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPORTS_DIR = PROJECT_ROOT / "reports"
EDA_IMAGE = REPORTS_DIR / "module_4_eda_overview.png"
OUTPUT_PATH = REPORTS_DIR / "customer_retention_revenue_intelligence.pptx"


NAVY = RGBColor(31, 78, 121)
BLUE = RGBColor(68, 114, 196)
LIGHT_BLUE = RGBColor(221, 235, 247)
GREEN = RGBColor(112, 173, 71)
RED = RGBColor(192, 80, 77)
DARK = RGBColor(38, 38, 38)
WHITE = RGBColor(255, 255, 255)


def add_title(slide, title: str, subtitle: str | None = None) -> None:
    title_shape = slide.shapes.add_textbox(Inches(0.5), Inches(0.25), Inches(12.3), Inches(0.7))
    title_frame = title_shape.text_frame
    title_frame.text = title
    title_frame.paragraphs[0].font.size = Pt(28)
    title_frame.paragraphs[0].font.bold = True
    title_frame.paragraphs[0].font.color.rgb = NAVY

    if subtitle:
        subtitle_shape = slide.shapes.add_textbox(Inches(0.5), Inches(0.9), Inches(12.3), Inches(0.45))
        subtitle_frame = subtitle_shape.text_frame
        subtitle_frame.text = subtitle
        subtitle_frame.paragraphs[0].font.size = Pt(14)
        subtitle_frame.paragraphs[0].font.color.rgb = DARK


def add_bullets(slide, bullets: list[str], x: float = 0.7, y: float = 1.4, w: float = 11.8, h: float = 5.2) -> None:
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    for index, text in enumerate(bullets):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.text = text
        paragraph.level = 0
        paragraph.font.size = Pt(20)
        paragraph.font.color.rgb = DARK
        paragraph.space_after = Pt(12)


def add_metric_card(slide, x: float, y: float, value: str, label: str, color: RGBColor) -> None:
    shape = slide.shapes.add_shape(
        5,
        Inches(x),
        Inches(y),
        Inches(2.75),
        Inches(1.35),
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = LIGHT_BLUE
    shape.line.color.rgb = color
    shape.line.width = Pt(2)

    frame = shape.text_frame
    frame.clear()
    frame.vertical_anchor = 1
    value_paragraph = frame.paragraphs[0]
    value_paragraph.text = value
    value_paragraph.font.size = Pt(25)
    value_paragraph.font.bold = True
    value_paragraph.font.color.rgb = color
    value_paragraph.alignment = PP_ALIGN.CENTER
    label_paragraph = frame.add_paragraph()
    label_paragraph.text = label
    label_paragraph.font.size = Pt(14)
    label_paragraph.font.color.rgb = DARK
    label_paragraph.alignment = PP_ALIGN.CENTER


def main() -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    slide = prs.slides.add_slide(blank_layout)
    add_title(
        slide,
        "Customer Retention and Revenue Intelligence",
        "End-to-end analytics, SQL warehouse, churn modeling, and Streamlit dashboard",
    )
    add_metric_card(slide, 0.7, 2.0, "5,881", "Customers", BLUE)
    add_metric_card(slide, 3.7, 2.0, "36,975", "Orders", GREEN)
    add_metric_card(slide, 6.7, 2.0, "17.37M", "Revenue", NAVY)
    add_metric_card(slide, 9.7, 2.0, "86.61%", "ROC AUC", RED)

    slide = prs.slides.add_slide(blank_layout)
    add_title(slide, "Business problem")
    add_bullets(slide, [
        "Identify customers likely to become inactive.",
        "Measure repeat purchases and revenue concentration.",
        "Segment customers using Recency, Frequency, and Monetary value.",
        "Estimate historical revenue exposure.",
        "Provide a dashboard for retention decisions.",
    ])

    slide = prs.slides.add_slide(blank_layout)
    add_title(slide, "System architecture")
    add_bullets(slide, [
        "Online Retail II public transaction workbook",
        "Python and Pandas ETL and validation",
        "MySQL 8.4 warehouse",
        "RFM, retention, revenue, and CLV analytics",
        "Scikit-learn churn model",
        "Streamlit and Plotly dashboard",
    ])

    slide = prs.slides.add_slide(blank_layout)
    add_title(slide, "Dataset and cleaning")
    add_bullets(slide, [
        "1,067,371 source transaction rows",
        "Removed 34,335 duplicate rows",
        "Removed 235,151 rows without identified customers",
        "Separated 18,390 cancellation rows",
        "779,495 positive sales rows remain",
        "5,881 identified customers",
    ])

    slide = prs.slides.add_slide(blank_layout)
    add_title(slide, "Revenue and customer overview")
    if EDA_IMAGE.exists():
        slide.shapes.add_picture(
            str(EDA_IMAGE),
            Inches(0.7),
            Inches(1.35),
            width=Inches(12.0),
            height=Inches(5.7),
        )

    slide = prs.slides.add_slide(blank_layout)
    add_title(slide, "RFM and customer segments")
    add_metric_card(slide, 0.7, 1.5, "1,722", "Champions", GREEN)
    add_metric_card(slide, 3.7, 1.5, "1,438", "Potential Loyalists", BLUE)
    add_metric_card(slide, 6.7, 1.5, "1,413", "Needs Attention", NAVY)
    add_metric_card(slide, 9.7, 1.5, "1,308", "At Risk", RED)
    add_bullets(slide, [
        "Champions generated 14.00M historical revenue.",
        "At Risk and Needs Attention segments contain 1.24M historical revenue.",
        "Historical CLV equals total positive revenue observed for a customer.",
    ], y=3.2, h=3.2)

    slide = prs.slides.add_slide(blank_layout)
    add_title(slide, "Retention and revenue risk")
    add_bullets(slide, [
        "90-day inactivity snapshot: 2011-12-10",
        "Retained customers: 2,890",
        "Inactive or churned customers: 2,991",
        "Retention rate: 49.14%",
        "Churn rate: 50.86%",
        "Historical revenue at risk: 3.39M",
    ])

    slide = prs.slides.add_slide(blank_layout)
    add_title(slide, "Churn prediction")
    add_bullets(slide, [
        "Logistic regression with scaled numeric features",
        "Test accuracy: 78.79%",
        "ROC AUC: 86.61%",
        "Churn recall: 81.28%",
        "Churn precision: 77.95%",
        "Recency excluded from features because it defines the churn label",
    ])

    slide = prs.slides.add_slide(blank_layout)
    add_title(slide, "Dashboard and business recommendations")
    add_bullets(slide, [
        "Segment Champions with loyalty and premium outreach.",
        "Cross-sell Potential Loyalists.",
        "Re-engage Needs Attention customers with category offers.",
        "Use low-cost win-back campaigns for At Risk customers.",
        "Prioritize high churn probability and high historical revenue.",
    ])

    slide = prs.slides.add_slide(blank_layout)
    add_title(slide, "Live demo")
    add_bullets(slide, [
        "Open http://localhost:8501.",
        "Show KPI cards and segment filter.",
        "Review monthly revenue and top countries.",
        "Display RFM and churn probability charts.",
        "Download the retention target customer list.",
    ])

    slide = prs.slides.add_slide(blank_layout)
    add_title(slide, "Limitations and next steps")
    add_bullets(slide, [
        "Churn is a 90-day inactivity proxy, not guaranteed future cancellation.",
        "Historical CLV is observed revenue, not a future forecast.",
        "Revenue at risk is exposure, not guaranteed loss.",
        "Validate rules with real future purchase outcomes.",
        "Next: cohorts, forecasted CLV, A/B retention tests, and automated refresh.",
    ])

    prs.save(OUTPUT_PATH)
    print(OUTPUT_PATH)


if __name__ == "__main__":
    main()
