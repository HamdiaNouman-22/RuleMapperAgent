import streamlit as st
import os
from graph import build_graph
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

# === Streamlit Page Setup ===
st.set_page_config(page_title="PDF → Activities and Departments", layout="wide")
st.title("Activities and Departments Generator")
st.markdown("""
Upload a **policy or circular PDF**, and this app will:
1. Extract rules or requirements,  
2. Generate actionable activities, and  
3. Map each activity to the relevant department in your organization.
""")

# === Utility: Generate PDF Output ===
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


# === Inputs ===
uploaded_file = st.file_uploader("📎 Upload a PDF file", type=["pdf"])

# === Run the Workflow ===
if uploaded_file:
    if st.button(" Generate Activities and Department Mapping"):
        pdf_path = f"temp_{uploaded_file.name}"
        with open(pdf_path, "wb") as f:
            f.write(uploaded_file.getbuffer())

        st.info("Processing the PDF... Please wait ⏳")

        try:
            workflow = build_graph()
            result = workflow.invoke({
                "pdf_path": pdf_path
            })

            activities = result["activities"]

            st.success("✅ Activities and Departments Generated!")

            output_pdf_path = f"activities_report.pdf"
            create_pdf(activities, output_pdf_path)



            st.markdown("### 📋 Generated Activities")
            for activity in activities:
                st.write(f"**Activity:** {activity['activity']}  \n**Department:** {activity['department']}")

            st.download_button(
             "📥 Download Activities Report",
             data=open(output_pdf_path, "rb").read(),
             file_name=os.path.basename(output_pdf_path),
             mime="application/pdf")
        except Exception as e:
            st.error(f"❌ An error occurred: {e}")

else:
    st.info("⬆️ Please upload a PDF to continue.")
