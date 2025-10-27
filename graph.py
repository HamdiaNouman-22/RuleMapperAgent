import json
import os
from typing import TypedDict
from langgraph.graph import StateGraph, END
from extract_pdf_text import extract_pdf_text
from groq import Groq
from dotenv import load_dotenv
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

class PDFState(TypedDict):
    pdf_path: str
    extracted: dict
    activities: list


# Default Departments (common baseline list)
DEFAULT_DEPARTMENTS = [
    {"name": "Human Resources", "responsibilities": ["Hiring", "Training", "Compliance", "Employee welfare"]},
    {"name": "Finance", "responsibilities": ["Budgeting", "Accounting", "Expense management", "Payroll"]},
    {"name": "Information Technology", "responsibilities": ["Systems management", "Cybersecurity", "Software support"]},
    {"name": "Operations", "responsibilities": ["Logistics", "Process optimization", "Facilities management"]},
    {"name": "Marketing", "responsibilities": ["Branding", "Social media", "Customer engagement"]},
    {"name": "Legal & Compliance", "responsibilities": ["Regulatory adherence", "Contracts", "Policy management"]},
]


def format_departments_for_prompt(departments: list) -> str:
    formatted = "\n".join(
        [f"- {d['name']}: {', '.join(d.get('responsibilities', []))}" for d in departments]
    )
    return formatted


def extract_pdf_node(state: PDFState) -> PDFState:
    result = extract_pdf_text(state["pdf_path"])
    state["extracted"] = result
    return state


def generate_activities_node(state: PDFState) -> PDFState:
    text = "\n".join(p["preview"] for p in state["extracted"]["pages"])

    activity_prompt = f"""
    You are an expert compliance analyst. Read the text below and extract **only the concrete, actionable activities** 
    that an organization must perform — without guessing or making assumptions.

    The extracted activities should:
    - Be concise and task-like (e.g., "Implement a monitoring system", "Review compliance policy")
    - Skip vague, irrelevant, or speculative content

    Respond ONLY with a JSON array of strings, e.g.:
    ["Activity 1", "Activity 2", "Activity 3"]

    Text:
    ---
    {text}
    ---
    """

    activity_response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[{"role": "user", "content": activity_prompt}]
    )

    try:
        activities = json.loads(activity_response.choices[0].message.content.strip())
        if not isinstance(activities, list):
            raise ValueError
    except Exception:
        activities = [
            a.strip("-• ") for a in activity_response.choices[0].message.content.strip().split("\n") if a.strip()
        ]

    # Rule-based Department Mapping
    department_keywords = {
        "Human Resources": ["training", "employee", "welfare", "onboarding", "recruitment", "compliance"],
        "Finance": ["budget", "expense", "accounting", "payroll", "financial", "audit"],
        "IT": ["system", "security", "software", "infrastructure", "technology", "database", "reporting"],
        "Operations": ["logistics", "facilities", "supply chain", "production", "warehouse", "maintenance"],
        "Legal & Compliance": ["compliance", "legal", "policy", "confidentiality", "contract", "investigation"],
        "Marketing": ["branding", "advertising", "social media", "promotion", "campaign", "customer engagement"]
    }

    mapped_activities = []
    for activity in activities:
        assigned_department = None
        for department, keywords in department_keywords.items():
            if any(keyword in activity.lower() for keyword in keywords):
                assigned_department = department
                break

        if not assigned_department:
            assigned_department = "General"

        mapped_activities.append({"activity": activity, "department": assigned_department})

    # Using LLM to Double-Check Department Mapping
    dept_prompt = f"""
    You are assigning each activity to the most appropriate department based on the organization and the content of the activity.

    Activities (with pre-mapped departments):
    {json.dumps(mapped_activities, indent=2)}

    Please confirm the department assignments or suggest corrections if necessary. Respond ONLY with valid JSON in this format:
    [
      {{ "activity": "Activity text", "department": "Department name" }},
      ...
    ]
    """

    dept_response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[{"role": "user", "content": dept_prompt}]
    )

    try:
        final_mapped_activities = json.loads(dept_response.choices[0].message.content.strip())
    except Exception:
        final_mapped_activities = mapped_activities

    state["activities"] = final_mapped_activities
    return state

def create_pdf(activities: list, output_path: str):
    c = canvas.Canvas(output_path, pagesize=letter)
    width, height = letter

    c.setFont("Helvetica-Bold", 16)
    c.drawString(100, height - 40, "Activities and Department Assignments")

    y_position = height - 60
    for activity in activities:
        c.setFont("Helvetica", 12)
        text = f"Activity: {activity['activity']} | Department: {activity['department']}"
        c.drawString(100, y_position, text)
        y_position -= 20

        if y_position < 40:
            c.showPage()
            c.setFont("Helvetica-Bold", 16)
            c.drawString(100, height - 40, "Activities and Department Assignments")
            y_position = height - 60

    c.save()


def build_graph():
    graph = StateGraph(PDFState)
    graph.add_node("extract_pdf", extract_pdf_node)
    graph.add_node("generate_activities", generate_activities_node)

    graph.set_entry_point("extract_pdf")
    graph.add_edge("extract_pdf", "generate_activities")
    graph.add_edge("generate_activities", END)

    return graph.compile()


if __name__ == "__main__":
    pdf_path = input("Enter PDF path: ").strip() or "E:\\Downloads\\Whistleblower-Policy-2024.pdf"
    workflow = build_graph()
    result = workflow.invoke({
        "pdf_path": pdf_path
    })

    print("\n=== Generated Activities ===")
    for a in result["activities"]:
        print(f"- {a['activity']} -> {a['department']}")

    output_pdf_path = f"activities_report.pdf"
    create_pdf(result["activities"], output_pdf_path)

    print(f"\n✅ PDF Report generated: {output_pdf_path}")
