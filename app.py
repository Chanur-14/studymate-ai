import streamlit as st 
from google import genai
from pypdf import PdfReader
from google.genai import types
import json
GOOGLE_API_KEY = st.secrets["GEMINI_API_KEY"]
client = genai.Client(api_key = GOOGLE_API_KEY)
st.set_page_config(
    page_title = "StudyMate AI",
    page_icon = "",
    layout = "wide"
)


st.title("StudyMate AI 📚")
st.write(
    "Your personal AI study assistant. "
    "Learn smarter and prepare for exams!"
)

st.divider()

# Sidebar Navigation
st.sidebar.title("Navigation")

page = st.sidebar.radio(
    "Go to",
    ["Home", "Summarize", "Ask Questions", "Generate MCQs"]
)


# Preserve uploaded notes across page navigation
if "extracted_text" not in st.session_state:
    st.session_state.extracted_text = ""

if "language" not in st.session_state:
    st.session_state.language = "English"

# Home Page
if page == "Home":
    st.header("Welcome to StudyMate AI! 📚")
    st.write("Upload your study notes to get started.")

    language = st.selectbox(
        "Choose your language",
        ["English", "Telugu", "Hindi"],
        key="language"
    )

    uploaded_file = st.file_uploader(
        "Upload your study material",
        type=["pdf", "txt"]
    )

    if uploaded_file is not None:
        try:
            extracted_text = ""

            if uploaded_file.name.lower().endswith(".pdf"):
                uploaded_file.seek(0)
                pdf_reader = PdfReader(uploaded_file, strict=False)

                for pdf_page in pdf_reader.pages:
                    extracted_text += pdf_page.extract_text() or ""

            elif uploaded_file.name.lower().endswith(".txt"):
                extracted_text = uploaded_file.getvalue().decode("utf-8")

            st.session_state.extracted_text = extracted_text

            if extracted_text.strip():
                st.success("File uploaded and read successfully!")
                st.write("File Name:", uploaded_file.name)
                st.text_area("Extracted Text", extracted_text)
            else:
                st.warning("No readable text found in this file.")

        except Exception:
            st.error("Unable to read this file. Please try another file.")

# Summarize Page
elif page == "Summarize":
    st.header("Summarize Your Notes")

    if st.button("Summarize"):
        if st.session_state.extracted_text.strip():
            try:
                with st.spinner("Generating your summary..."):
                    response = client.models.generate_content(
                        model="gemini-3.5-flash-lite",
                        contents=f"""
                        Summarize these study notes in simple
                        {st.session_state.language}.
                        Use headings and bullet points.

                        Study notes:
                        {st.session_state.extracted_text}
                        """
                    )

                st.subheader("Your Summary")
                st.write(response.text)

            except Exception:
                st.error("Sorry, something went wrong. Please try again.")
        else:
            st.warning("Please upload your study notes on the Home page first.")

# Ask Questions Page
elif page == "Ask Questions":
    st.header("Ask Questions About Your Notes")

    question = st.text_input("Ask a question about your study notes")

    if st.button("Ask AI"):
        if question.strip() and st.session_state.extracted_text.strip():
            try:
                with st.spinner("Finding your answer..."):
                    response = client.models.generate_content(
                        model="gemini-3.5-flash-lite",
                        contents=f"""
                        Answer the student's question using only
                        the study notes.
                        Explain in simple {st.session_state.language}.

                        Study notes:
                        {st.session_state.extracted_text}

                        Student's question:
                        {question}
                        """
                    )

                st.subheader("Answer")
                st.write(response.text)

            except Exception:
                st.error("Sorry, I couldn't answer your question. Please try again.")
        else:
            st.warning("Please upload notes and enter a question.")

# Generate MCQs Page
elif page == "Generate MCQs":
    st.header("Practice with MCQs")

    if st.button("Generate MCQs"):
        if st.session_state.extracted_text.strip():
            try:
                with st.spinner("Preparing your practice questions..."):
                    response = client.models.generate_content(
                        model="gemini-3.5-flash-lite",
                        contents=f"""
                        Create 5 multiple-choice questions based on
                        these study notes.
                        Give 4 options for each question.
                        Include the correct answer.
                        Return a JSON list.

                        Write all questions and options in
                        {st.session_state.language}.
                        Ensure correct_answer matches one of
                        the options exactly.

                        Study notes:
                        {st.session_state.extracted_text}
                        """,
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json"
                        )
                    )

                mcq_data = json.loads(response.text)

                st.session_state.mcq_data = mcq_data

                # Clear previous quiz answers
                for index in range(1, 6):
                    st.session_state.pop(f"question_{index}", None)

                st.session_state.pop("quiz_score", None)

            except Exception:
                st.error("Sorry, I couldn't generate MCQs. Please try again.")
        else:
            st.warning("Please upload your study notes on the Home page first.")

    # Display saved MCQs
    if "mcq_data" in st.session_state:
        st.subheader("Practice MCQs")

        for index, item in enumerate(st.session_state.mcq_data, start=1):
            st.subheader(f"Question {index}")
            st.write(item["question"])

            st.radio(
                "Choose your answer:",
                item["options"],
                key=f"question_{index}"
            )

        if st.button("Check Answers"):
            score = 0

            for index, item in enumerate(st.session_state.mcq_data, start=1):
                selected_answer = st.session_state[f"question_{index}"]

                if selected_answer == item["correct_answer"]:
                    score += 1
                    st.success(f"Question {index}: Correct!")
                else:
                    st.error(f"Question {index}: Incorrect!")

            st.session_state.quiz_score = score

        if "quiz_score" in st.session_state:
            score = st.session_state.quiz_score
            total = len(st.session_state.mcq_data)

            st.subheader("Your Quiz Result")
            st.write(f"Your Score: {score}/{total}")

            if score == total:
                st.success("Excellent! You got all answers correct! 🎉")
            elif score >= 3:
                st.info("Good job! Keep practicing! 👍")
            else:
                st.warning("Keep learning! Review your notes and try again. 💪")

        if st.button("Reset Quiz"):
            for index in range(1, 6):
                st.session_state.pop(f"question_{index}", None)

            st.session_state.pop("mcq_data", None)
            st.session_state.pop("quiz_score", None)
            st.rerun()