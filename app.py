import streamlit as st
import pandas as pd
import plotly.express as px
from src.notes import ingest, topics
from src.agent import run_agent, make_quiz, check_answer
from src.scores import save_score, load_scores, get_weak_topics

st.set_page_config(page_title="Study Assistant", page_icon="📚", layout="wide")
st.markdown("""
<style>
.block-container {max-width: 1250px; padding-top: 2rem;}
.hero {padding: 1.5rem 1.8rem; border-radius: 18px;
background: linear-gradient(120deg,#173451,#304779); color: #fff; margin-bottom: 1rem;}
.hero h1 {margin: 0; font-size: 2.2rem;}
.hero p {margin: .4rem 0 0; color: #d4e5ff;}
.source {border: 1px solid #8094aa66; border-radius: 10px; padding: .45rem .7rem;
margin: .25rem 0; font-size: .85rem;}
</style>
""", unsafe_allow_html=True)

def show_sources(sources):
    for s in sources:
        with st.container(border=True):
            st.caption(f"📄 {s['source']} · Page {s['page']}")

def error(exc):
    st.error(str(exc))

st.session_state.setdefault("messages", [])
st.session_state.setdefault("quiz", [])
st.session_state.setdefault("quiz_id", 0)
st.session_state.setdefault("answers", {})
st.session_state.setdefault("saved", False)

st.markdown('<div class="hero"><h1>📚 Study Assistant</h1><p>Ask your notes, practise with quizzes, and track your progress.</p></div>', unsafe_allow_html=True)

with st.expander("📤 Upload lecture notes", expanded=True):
    upload = st.file_uploader("Upload PDF or text notes", type=["pdf", "txt"])
    subject = st.selectbox("Subject for upload", [
        "Computer Architecture", "Database Systems", "Artificial Intelligence",
        "Multivariate Calculus", "Operating systems", "Other subject"
    ])
    new_topic = (st.text_input("Subject name", placeholder="Enter a subject")
                 if subject == "Other subject" else subject)
    st.caption("Choose the subject of your PDF or text file before indexing.")
    if st.button("Upload and index notes", disabled=not upload or not new_topic.strip()):
        try:
            with st.spinner("Extracting and indexing notes…"):
                count = ingest(upload.getvalue(), upload.name, new_topic)
            st.success(f"Indexed {count} chunks for {new_topic}. Open Chat or Quiz below.")
        except Exception as exc:
            error(exc)

with st.sidebar:
    st.header("📚 Note library")
    try:
        available = topics()
    except Exception as exc:
        available = []
        st.error(f"Could not open note library: {exc}")
    selected = st.selectbox("Search scope", ["All topics"] + available)
    st.divider()
    st.subheader("Weak topics")
    weak = get_weak_topics()
    if not weak:
        st.caption("No topics below 60% yet.")
    for item in weak:
        st.write(f"{item['topic']} · {item['accuracy']:.0%}")

chat, quiz, dashboard = st.tabs(["💬 Chat", "📝 Quiz", "📊 Dashboard"])

with chat:
    if st.button("Clear chat"):
        st.session_state.messages = []
        st.rerun()
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.write(message["content"])
            show_sources(message.get("sources", []))
    question = st.chat_input("Ask a question about your notes")
    if question:
        history = st.session_state.messages.copy()
        st.session_state.messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.write(question)
        with st.chat_message("assistant"):
            try:
                with st.status("Working with your notes…", expanded=False) as status:
                    result = run_agent(question, history, None if selected == "All topics" else selected,
                                       on_step=lambda name: st.write("Searching notes…" if name == "search_notes" else "Checking progress…"))
                    status.update(label="Done", state="complete")
                st.write(result["answer"])
                show_sources(result["sources"])
                st.session_state.messages.append({"role": "assistant", "content": result["answer"],
                                                  "sources": result["sources"]})
            except Exception as exc:
                error(exc)

with quiz:
    st.subheader("Practice quiz")
    if not available:
        st.info("Index notes to generate a quiz.")
    else:
        quiz_topic = st.selectbox("Quiz topic", available, key="quiz_topic")
        if st.button("Generate 5 questions"):
            try:
                with st.spinner("Generating questions from notes…"):
                    questions = make_quiz(quiz_topic)
                if questions:
                    st.session_state.quiz = questions
                    st.session_state.quiz_topic_saved = quiz_topic
                    st.session_state.quiz_id += 1
                    st.session_state.answers = {}
                    st.session_state.saved = False
                else:
                    st.warning("No relevant notes found for this topic.")
            except Exception as exc:
                error(exc)
    questions = st.session_state.quiz
    for i, q in enumerate(questions):
        st.write(f"**{i + 1}. {q['question']}**")
        choice = st.radio("Choose an answer", range(4), index=None,
                          format_func=lambda j, opts=q["options"]: opts[j],
                          key=f"q_{st.session_state.quiz_id}_{i}")
        if choice is not None:
            result = check_answer(q, choice)
            st.session_state.answers[i] = result["correct"]
            if result["correct"]:
                st.success("Correct")
            else:
                st.error("Incorrect")
            st.caption(result["explanation"])
            show_sources([q])
    if questions and len(st.session_state.answers) == len(questions):
        correct = sum(st.session_state.answers.values())
        st.write(f"Score: {correct}/{len(questions)}")
        if st.button("Save score", disabled=st.session_state.saved):
            try:
                save_score(st.session_state.quiz_topic_saved, correct, len(questions))
                st.session_state.saved = True
                st.toast("Score saved!")
                st.rerun()
            except Exception as exc:
                error(exc)

with dashboard:
    st.subheader("Study progress")
    scores = load_scores()
    if not scores:
        st.info("Complete and save a quiz to see your progress.")
    else:
        df = pd.DataFrame(scores)
        df["date"] = pd.to_datetime(df["date"], utc=True)
        df["accuracy"] = df["correct"] / df["total"] * 100
        grouped = df.groupby("topic", as_index=False)[["correct", "total"]].sum()
        grouped["accuracy"] = grouped["correct"] / grouped["total"] * 100
        st.metric("Overall accuracy", f"{df['correct'].sum() / df['total'].sum():.0%}")
        st.plotly_chart(px.bar(grouped, x="topic", y="accuracy", range_y=[0, 100],
                               title="Accuracy by topic"), use_container_width=True)
        st.plotly_chart(px.scatter(df.sort_values("date"), x="date", y="accuracy",
                                   color="topic", range_y=[0, 100], title="Quiz results over time"),
                        use_container_width=True)
        st.dataframe(df, use_container_width=True)
