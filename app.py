import os
from flask import Flask, render_template, request
from groq import Groq
from pypdf import PdfReader

app = Flask(__name__)
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

def extract_text_from_file(file):
    filename = file.filename.lower()

    if filename.endswith(".txt"):
        return file.read().decode("utf-8")

    elif filename.endswith(".pdf"):
        reader = PdfReader(file)
        text = ""

        for page in reader.pages:
            text += page.extract_text() or ""

        return text

    else:
        return None

@app.route("/", methods=["GET", "POST"])
def home():
    summary = ""
    key_points = []
    actions = []
    error = ""

    if request.method == "POST":
        file = request.files.get("file")

        if not file or file.filename == "":
            error = "Please upload a .txt or .pdf file first."

        else:
            content = extract_text_from_file(file)

            if content is None:
                error = "Only .txt and .pdf files are supported for now."

            elif content.strip() == "":
                error = "No readable text was found in the file."

            elif len(content) > 6000:
                error = "File is too long. Please upload a shorter document for now."

            else:
                system_prompt = """
You are a document analysis assistant.

Analyze the document and return ONLY in this exact format:

SUMMARY:
- One short summary bullet only

KEY POINTS:
- Point 1
- Point 2
- Point 3
- Point 4
- Point 5

ACTION ITEMS:
- Action 1
- Action 2
- Action 3

Rules:
- Return exactly 1 summary bullet
- Return exactly 5 key points
- Return exactly 3 action items
- Do not add extra sections
- Do not add explanations outside the format
"""

                response = client.chat.completions.create(
                    model="llama-3.1-8b-instant",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": content}
                    ]
                )

                analysis_result = response.choices[0].message.content

                current_section = None

                for line in analysis_result.split("\n"):
                    line = line.strip()

                    if "SUMMARY" in line.upper():
                        current_section = "summary"

                    elif "KEY POINTS" in line.upper():
                        current_section = "key"

                    elif "ACTION" in line.upper():
                        current_section = "action"

                    elif line.startswith("-"):
                        clean_line = line.lstrip("- ").strip()

                        if current_section == "summary" and summary == "":
                            summary = clean_line

                        elif current_section == "key":
                            key_points.append(clean_line)

                        elif current_section == "action":
                            actions.append(clean_line)

    return render_template(
        "index.html",
        summary=summary,
        key_points=key_points,
        actions=actions,
        error=error
    )

if __name__ == "__main__":
    app.run(debug=True)