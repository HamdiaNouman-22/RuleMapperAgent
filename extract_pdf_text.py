import sys, json, pathlib
import fitz  # PyMuPDF

def extract_pdf_text(pdf_path: str) -> dict:
    doc = fitz.open(pdf_path)
    pages = []
    for i, page in enumerate(doc):
        # get text with simple layout preservation
        text = page.get_text("text")
        pages.append({"page": i + 1, "chars": len(text), "preview": text[:400]})
    return {"file": str(pdf_path), "page_count": len(doc), "pages": pages}

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python extract_pdf_text.py <path_to_pdf>")
        sys.exit(1)

    pdf = pathlib.Path(sys.argv[1])
    if not pdf.exists():
        print(f"File not found: {pdf}")
        sys.exit(1)

    result = extract_pdf_text(str(pdf))
    # pretty-print a short summary so you can confirm
    print(json.dumps({
        "file": result["file"],
        "page_count": result["page_count"],
        "pages": [
            {"page": p["page"], "chars": p["chars"], "preview": p["preview"]}
            for p in result["pages"][:2]  # only show first 2 pages’ previews
        ]
    }, ensure_ascii=False, indent=2))
