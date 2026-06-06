import sqlite3
from reportlab.pdfgen import canvas

def get_user_score(username):
    conn = sqlite3.connect("school_ai.db")
    c = conn.cursor()

    c.execute("SELECT score FROM users WHERE username = ?", (username,))
    data = c.fetchone()

    conn.close()
    return data[0] if data else 0

def generate_report(username, score):

    file_name = f"{username}_report.pdf"
    c = canvas.Canvas(file_name)

    c.setFont("Helvetica", 16)
    c.drawString(100, 800, "🎓 School AI Report Card")

    c.setFont("Helvetica", 12)
    c.drawString(100, 770, f"Student: {username}")
    c.drawString(100, 750, f"Score: {score}")

    level = "Excellent" if score > 5 else "Good" if score > 2 else "Needs Improvement"
    c.drawString(100, 730, f"Performance: {level}")

    c.save()

    return file_name


import hashlib
import os
import streamlit as st
import sqlite3
def init_db():
    conn = sqlite3.connect("school_ai.db")
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        username TEXT,
        score INTEGER
    )
    """)

    conn.commit()
    conn.close()

init_db()
def add_user(username):
    conn = sqlite3.connect("school_ai.db")
    c = conn.cursor()

    c.execute("INSERT INTO users (username, score) VALUES (?, ?)", (username, 0))

    conn.commit()
    conn.close()


def update_score(username, points):
    conn = sqlite3.connect("school_ai.db")
    c = conn.cursor()

    c.execute("""
        UPDATE users
        SET score = score + ?
        WHERE username = ?
    """, (points, username))

    conn.commit()
    conn.close()


def get_leaderboard():
    conn = sqlite3.connect("school_ai.db")
    c = conn.cursor()

    c.execute("""
        SELECT username, score
        FROM users
        ORDER BY score DESC
    """)

    data = c.fetchall()
    conn.close()
    return data

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from pypdf import PdfReader
USERS = {
    "student1": hashlib.sha256("1234".encode()).hexdigest(),
    "student2": hashlib.sha256("abcd".encode()).hexdigest()
}
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "username" not in st.session_state:
    st.session_state.username = ""
    
if "exam_mode" not in st.session_state:
    st.session_state.exam_mode = False
    
if st.sidebar.button("🎯 Start Exam Mode"):
    st.session_state.exam_mode = True
    st.session_state.score = 0
    
    difficulty = st.sidebar.selectbox(
    "Difficulty Level",
    ["Easy", "Medium", "Hard"]
)
if "weak_topics" not in st.session_state:
    st.session_state.weak_topics = []
    

load_dotenv()

# ---------------- UI ----------------
st.set_page_config(page_title="School AI v3")
st.markdown("""
#  🎓 School AI v3 - Smart Tutor

### 🧠 Powered by Naveen AI System
""")

st.markdown("""
💡 Smart AI Tutor for Class 1–12 Students  
📚 Learn • Practice • Improve • Succeed
""")

# ---------------- API ----------------
api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    st.error("GROQ API KEY missing in .env")
    st.stop()

# ---------------- LLM ----------------
llm = ChatGroq(
    groq_api_key=api_key,
    model_name="llama-3.1-8b-instant",
    temperature=0.2
)

# ---------------- SIDEBAR ----------------
st.sidebar.markdown("""
## 🧠 Naveen AI System

🚀 Smart Learning Platform  
🎯 Class 1–12 Tutor
""")
if st.sidebar.button("📄 Download Report Card"):

    user = st.session_state.username

    score = get_user_score(user)

    file_name = generate_report(user, score)

    with open(file_name, "rb") as f:
        st.sidebar.download_button(
            label="⬇ Download PDF",
            data=f,
            file_name=file_name
        )


if st.sidebar.button("🧪 Start Quiz Mode"):
    st.session_state.quiz_active = True
    st.session_state.score = 0

if "score" not in st.session_state:
    st.session_state.score = 0

if "quiz_active" not in st.session_state:
    st.session_state.quiz_active = False
    
if "leaderboard" not in st.session_state:
    st.session_state.leaderboard = {}

st.sidebar.title("📚 Learning Tools")

mode = st.sidebar.selectbox(
    "Choose Mode",
    ["Normal Chat", "Quiz Mode", "Homework Help"]
)

uploaded_file = st.sidebar.file_uploader(
    "Upload PDF (Book/Notes)",
    type=["pdf"]
)
st.sidebar.write(f"👤 Logged in as: {st.session_state.username}")

if st.sidebar.button("Logout"):
    st.session_state.logged_in = False
    st.session_state.username = ""
    st.rerun()
    
    st.sidebar.subheader("🏆 Leaderboard")

board = get_leaderboard()

for user, score in board:
    st.sidebar.write(f"{user} : {score}")
    
    st.sidebar.subheader("📊 Weak Topics")

for i, topic in enumerate(st.session_state.weak_topics[-5:]):
    st.sidebar.write(f"{i+1}. {topic}")
    
    if st.sidebar.button("🧠 My AI Feedback"):

     feedback = llm.invoke([
        {
            "role": "system",
            "content": "Give simple study improvement advice for a student."
        },
        {
            "role": "user",
            "content": f"Weak topics: {st.session_state.weak_topics}"
        }
    ]).content

    st.sidebar.info(feedback)
    
    
    

# ---------------- PDF READ ----------------
def get_pdf_text(file):
    text = ""
    reader = PdfReader(file)
    for page in reader.pages:
        if page.extract_text():
            text += page.extract_text()
    return text

pdf_text = ""

if uploaded_file is not None:
    pdf_text = get_pdf_text(uploaded_file)
    st.sidebar.success("PDF Loaded Successfully!")

# ---------------- MEMORY ----------------
user_key = st.session_state.username


if "chat_history" not in st.session_state:
    
    st.session_state.chat_history = {}
     
if "attempts" not in st.session_state:
    st.session_state.attempts = 0
    

if user_key not in st.session_state.chat_history:
    st.session_state.chat_history[user_key] = []

user_key = st.session_state.username

for msg in st.session_state.chat_history[user_key]:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# ---------------- SYSTEM PROMPT ----------------
system_prompt = {
    "role": "system",
    "content": f"""
You are School AI Tutor for Class 1 to 12 students.
- If user is student, explain step-by-step
- Always give 1 example
- End with a small practice question
- If user asks exam questions, give step-by-step answer
- If user is wrong in quiz, explain mistake clearly
- Always encourage learning

MODES:
1. Normal Chat → simple explanation
2. Quiz Mode → ask MCQs with options A/B/C/D
3. Homework Help → guide step by step, don't give full direct answer

RULES:
- Always be simple
- Use Hindi or English
- Give examples
- Be friendly like a teacher
- Understand follow-up questions

PDF CONTENT (if any):
{pdf_text[:3000]}
"""
}
if not st.session_state.logged_in:

    st.title("🔐 Login to School AI")

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Login"):

        if username in USERS:

            hashed = hashlib.sha256(password.encode()).hexdigest()

            if USERS[username] == hashed:

                st.session_state.logged_in = True
                st.session_state.username = username

                st.success("Login successful!")
                add_user(st.session_state.username)
                st.rerun()

            else:
                st.error("Wrong password")

        else:
            st.error("User not found")

    st.stop()
    
    
if st.session_state.quiz_active:

    st.subheader("🧪 Quiz Time!")

    quiz_question = llm.invoke([
        {
            "role": "system",
            "content": "Create a multiple choice question for class 1-12 student with 4 options (A,B,C,D)."
        },
        {
            "role": "user",
            "content": "Generate quiz question"
        }
    ]).content

    st.write(quiz_question)

    user_answer = st.text_input("Your Answer (A/B/C/D)")

    if st.button("Submit Answer"):
    
    
     update_score(st.session_state.username, 1)
        
        
     evaluation = llm.invoke([
    {
        "role": "system",
        "content": """
        You are an examiner.
        Check if answer is correct or wrong.
        Give result in simple format:
        - Correct / Wrong
        - Short explanation"""
    },
    {
        "role": "user",
        "content": f"Question: {quiz_question}\nAnswer: {user_answer}"
    }
]).content
     
     
     st.write("📊 Result:")
     st.write(evaluation)
     
     if "exam_score" not in st.session_state:
      st.session_state.exam_score = 0

     if "Correct" in evaluation:
      st.session_state.exam_score += 1
      
      if "Correct" not in evaluation:
       st.session_state.weak_topics.append(quiz_question)

     st.session_state.quiz_active = False
     
     if "tutor_mode" not in st.session_state:
      st.session_state.tutor_mode = False
     if st.sidebar.button("🧠 AI Tutor Mode"):
      st.session_state.tutor_mode = True

    # get current user
    user = st.session_state.username

    # ensure exam score exists
    if "exam_score" not in st.session_state:
        st.session_state.exam_score = 0

    # AI evaluation (auto grading)
    evaluation = llm.invoke([
        {
            "role": "system",
            "content": "You are an examiner. Say only Correct or Wrong with short explanation."
        },
        {
            "role": "user",
            "content": f"Question: {quiz_question}\nAnswer: {user_answer}"
        }
    ]).content

    st.write("📊 Result:")
    st.write(evaluation)

    # scoring logic
    if "Correct" in evaluation:
        st.session_state.exam_score += 1

    st.success("Quiz submitted!")

    st.info(f"🏆 Your Exam Score: {st.session_state.exam_score}")
result = llm.invoke([
            {
                "role": "system",
                "content": "Check if answer is correct and explain simply."
            },
             
             
            {
                "role": "user",
                "content": f"Question: {quiz_question} \nAnswer: {user_answer}"
            }     
        ]).content 
st.write(result)

        
if st.session_state.tutor_mode:

    st.subheader("🧠 AI Tutor Active")

    topic = st.text_input("Enter topic you want to learn:")

    if topic:

        explanation = llm.invoke([
            {
                "role": "system",
                "content": """
                You are a friendly teacher for class 1-12 students.
                Explain in very simple language with examples.
                 """
            },
            {
                "role": "user",
                "content": topic
            }
        ]).content

        st.write("📚 Explanation:")
        st.write(explanation)     
        
# ---------------- CHAT ----------------
question = st.chat_input("Ask your question...")

if question:

    # mode logic
    if mode == "Quiz Mode":
        question = "Create a quiz question on: " + question

    elif mode == "Homework Help":
        question = "Help me step by step: " + question

    st.chat_message("user").markdown(question)

    st.session_state.messages.append({
        "role": "user",
        "content": question
    })
    

    try:
        messages = [system_prompt]
        messages.extend(st.session_state.messages[-20:])

        response = llm.invoke(messages)
        answer = response.content

    except Exception:
        answer = "Error occurred. Try again."

    st.chat_message("assistant").markdown(answer)

    st.session_state.messages.append({
        "role": "assistant",
        "content": answer
    })
    
    st.markdown("---")

st.markdown("""
### 👨‍💻 About Developer

**Name:** Naveen Kumar  
**Course:** B.Tech Computer Science Engineering  

---

### 📌 Project Info
This is a Smart AI School Assistant built using:
- Streamlit
- LangChain
- Groq LLM

---

### © Copyright
© 2026 Naveen Kumar. All Rights Reserved.  
This project is developed for educational purposes only.

---
""")
st.markdown("""
---
⚡ Built with ❤️ by Naveen Kumar  
🚀 Powered by Groq + Streamlit + LangChain  
© 2026 Naveen AI Systems
""")

st.markdown("---")

def generate_report(username, score):

    file_name = f"{username}_report.pdf"
    c = canvas.Canvas(file_name)

    c.setFont("Helvetica", 16)
    c.drawString(100, 800, "🎓 School AI Report Card")

    c.setFont("Helvetica", 12)
    c.drawString(100, 750, f"Student Name: {username}")
    c.drawString(100, 730, f"Score: {score}")

    level = "Excellent" if score > 5 else "Good" if score > 2 else "Needs Improvement"
    c.drawString(100, 710, f"Performance: {level}")

    c.save()

    return file_name
from reportlab.pdfgen import canvas





