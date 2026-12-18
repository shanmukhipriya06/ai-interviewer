"""The single-page Streamlit user interface for AI Interviewer."""

import html
import time

import streamlit as st
import streamlit.components.v1 as components

from auth import authenticate_user, create_account
from ai_helpers import make_questions, score_interview
from avatar import create_interviewer, get_conversation_text, get_minutes_left
from landing_page import render_landing_page
from utils import clean_one_line, read_resume


# Use one portrait illustration for Priya throughout the chat experience.
PRIYA_AVATAR = """<svg viewBox="0 0 48 48" role="img" aria-label="Priya's portrait">
<circle cx="24" cy="24" r="24" fill="#dbeafe"/>
<path d="M8 45c1-8 7-13 16-13s15 5 16 13" fill="#315d91"/>
<path d="M13 21c-1-10 4-16 12-16 9 0 13 7 11 18l-3 10H15z" fill="#26364b"/>
<path d="M18 29h12v8c-3 4-9 4-12 0z" fill="#c98f70"/>
<ellipse cx="24" cy="21" rx="10" ry="12" fill="#e6b293"/>
<path d="M14 20c0-10 5-15 12-15 6 0 10 5 10 12-4-1-7-4-9-7-2 4-7 7-13 8z" fill="#26364b"/>
<path d="M19 22h2m6 0h2" stroke="#49372f" stroke-width="1.5" stroke-linecap="round"/>
<path d="M21 28c2 2 4 2 6 0" fill="none" stroke="#9c5e55" stroke-width="1.4" stroke-linecap="round"/>
</svg>"""


# Initialise all session values once and keep them only in this browser session.
def initialise_session():
    if "step" not in st.session_state:
        st.session_state.step = "landing"
        st.session_state.chat = []
        st.session_state.answers = ["", "", ""]
        st.session_state.mode = ""
        st.session_state.agent_id = ""
        st.session_state.minutes_left = None
        st.session_state.minutes_checked = False
    if "auth_user" not in st.session_state:
        st.session_state.auth_user = None
    if "demo_mode" not in st.session_state:
        st.session_state.demo_mode = False
    if "typed_messages" not in st.session_state:
        st.session_state.typed_messages = []


# Show the app title and subtitle on setup screens.
def show_heading():
    st.title("Interview practice with Priya")
    st.write("A focused, personalized practice session to help you prepare with confidence.")


# Show the earlier assistant and user chat bubbles.
def show_chat():
    for index, item in enumerate(st.session_state.chat):
        if item["who"] == "assistant":
            message_key = item.get("key", f"history_{index}")
            show_priya_message(message_key, item["text"])
        else:
            show_user_message(item["text"])


# Clear all session values and return to the welcome screen.
def start_over():
    auth_user = st.session_state.get("auth_user")
    demo_mode = st.session_state.get("demo_mode", False)
    st.session_state.clear()
    initialise_session()
    st.session_state.auth_user = auth_user
    st.session_state.demo_mode = demo_mode
    st.session_state.step = "name"


# Apply the landing page palette, typography and premium component styling.
def show_dashboard_styles():
    st.markdown(
        """<style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');
        :root{--ink:#111827;--navy:#0f172a;--blue:#2563eb;--blue-light:#eff6ff;--muted:#64748b;--line:#e2e8f0;--paper:#fff;--soft:#f8fafc}
        html,body,.stApp,[data-testid="stAppViewContainer"]{background:#f5f8fd!important;color:var(--ink);font-family:'DM Sans',sans-serif}
        [data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"]{display:none!important}
        header[data-testid="stHeader"]{background:transparent}
        div[data-testid="stMainBlockContainer"]{max-width:1080px;padding:24px 30px 56px}
        h1,h2,h3{font-family:'Manrope','DM Sans',sans-serif!important;color:var(--navy);letter-spacing:-.04em}
        h1{font-size:clamp(30px,4vw,42px)!important;font-weight:800!important;margin-bottom:6px!important}
        h2,h3{font-weight:750!important}
        p,[data-testid="stCaptionContainer"]{color:#5d6b7e}
        div[data-testid="stVerticalBlockBorderWrapper"]{background:#fff;border:1px solid var(--line);border-radius:16px;box-shadow:0 12px 34px rgba(15,35,70,.06)}
        .dashboard-brand{display:flex;align-items:center;gap:10px;color:var(--navy);font:800 17px 'Manrope',sans-serif;white-space:nowrap}
        .dashboard-brand-mark{display:grid;place-items:center;width:34px;height:34px;border-radius:10px;background:var(--blue);color:#fff}
        .dashboard-context{text-align:center;padding-top:9px;color:#64748b;font-size:11px;font-weight:800;letter-spacing:1.15px}
        .stButton button,.stLinkButton a{border-radius:9px!important;font-family:'DM Sans',sans-serif!important;font-weight:700!important}
        .stButton button[kind="primary"]{background:var(--blue)!important;border-color:var(--blue)!important}
        .stTextInput input,.stTextArea textarea{border-radius:9px!important;border-color:#dbe3ee!important;background:#fff!important}
        [data-testid="stFileUploader"]{border:1px dashed #b6c8e2;border-radius:12px;background:#fff;padding:12px}
        [data-testid="stChatInput"]{border:1px solid #dfe7f2!important;border-radius:13px!important;background:#fff!important;box-shadow:0 8px 24px rgba(15,35,70,.06)}
        .chat-row{display:flex;align-items:flex-start;gap:11px;margin:12px 0 18px;max-width:88%}
        .chat-row.user{justify-content:flex-end;margin-left:auto}
        .priya-avatar{flex:0 0 42px;width:42px;height:42px;overflow:hidden;border:2px solid #fff;border-radius:50%;box-shadow:0 2px 9px rgba(15,35,70,.14)}
        .priya-avatar svg{display:block;width:100%;height:100%}
        .chat-content{min-width:0}
        .chat-meta{display:flex;align-items:center;gap:8px;margin:0 0 5px 2px;color:#25364d;font-size:12px;font-weight:800}
        .chat-meta span{color:#2563eb;font-size:9px;letter-spacing:.8px}
        .message-bubble{padding:12px 15px;border:1px solid #e6ecf4;border-radius:4px 14px 14px 14px;background:#fff;color:#34445a;font-size:14px;line-height:1.65;box-shadow:0 5px 16px rgba(15,35,70,.035)}
        .user-bubble{padding:11px 15px;border:1px solid #dbeafe;border-radius:14px 4px 14px 14px;background:#eaf2ff;color:#315b9b;font-size:14px;line-height:1.6}
        .typing-line{display:flex;align-items:center;gap:8px;color:#718096;font-size:13px;font-style:italic}
        .typing-dots{display:inline-flex;gap:3px}.typing-dots i{width:5px;height:5px;border-radius:50%;background:#3b82f6;animation:typingPulse .9s infinite ease-in-out}.typing-dots i:nth-child(2){animation-delay:.15s}.typing-dots i:nth-child(3){animation-delay:.3s}
        @keyframes typingPulse{0%,60%,100%{opacity:.35;transform:translateY(0)}30%{opacity:1;transform:translateY(-3px)}}
        @media(max-width:680px){div[data-testid="stMainBlockContainer"]{padding:16px 16px 42px}.dashboard-context{display:none}.chat-row{max-width:100%}}
        @media(prefers-reduced-motion:reduce){*,*::before,*::after{animation-duration:.01ms!important;transition-duration:.01ms!important}}
        </style>""",
        unsafe_allow_html=True,
    )


# Keep assistant and candidate messages consistent with Priya's visual identity.
def format_chat_message(text, assistant=False, typing=False):
    safe_text = html.escape(str(text)).replace("\n", "<br>")
    if assistant:
        message = (
            '<div class="typing-line">Priya is typing '
            '<span class="typing-dots"><i></i><i></i><i></i></span></div>'
            if typing else safe_text
        )
        return (
            f'<div class="chat-row"><div class="priya-avatar">{PRIYA_AVATAR}</div>'
            f'<div class="chat-content"><div class="chat-meta">Priya '
            f'<span>AI INTERVIEWER</span></div><div class="message-bubble">{message}</div></div></div>'
        )
    return f'<div class="chat-row user"><div class="user-bubble">{safe_text}</div></div>'


# Show a short typing indicator once before each new assistant message.
def show_priya_message(message_key, text):
    slot = st.empty()
    if message_key not in st.session_state.typed_messages:
        slot.markdown(format_chat_message("", assistant=True, typing=True), unsafe_allow_html=True)
        time.sleep(1.35)
        st.session_state.typed_messages.append(message_key)
    slot.markdown(format_chat_message(text, assistant=True), unsafe_allow_html=True)


# Render a candidate message in the matching blue chat bubble.
def show_user_message(text):
    st.markdown(format_chat_message(text), unsafe_allow_html=True)


# Place account controls in a compact top bar instead of a sidebar.
def show_dashboard_topbar():
    with st.container(border=True):
        brand, context, account = st.columns(3)
        with brand:
            st.markdown(
                '<div class="dashboard-brand"><span class="dashboard-brand-mark">'
                '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" aria-hidden="true">'
                '<path d="M4 12h16M12 4v16M6.5 6.5l11 11m0-11-11 11" '
                'stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>'
                '</span>InterviewAI</div>',
                unsafe_allow_html=True,
            )
        with context:
            st.markdown('<div class="dashboard-context">INTERVIEW PRACTICE</div>', unsafe_allow_html=True)
        with account:
            with st.popover("Account"):
                if st.session_state.demo_mode:
                    st.caption("Demo session · no account")
                else:
                    st.caption(f"Signed in as {st.session_state.auth_user}")
                if st.button("Start a new interview", use_container_width=True, key="topbar_restart"):
                    start_over()
                    st.rerun()
                exit_label = "Exit demo" if st.session_state.demo_mode else "Log out"
                if st.button(exit_label, use_container_width=True, key="topbar_logout"):
                    st.session_state.clear()
                    initialise_session()
                    st.rerun()


# Apply the shared blue-and-white look to the authentication screens.
def show_auth_styles():
    st.markdown(
        """<style>
        div[data-testid="stAppViewContainer"]{background:#f3f7ff}
        div[data-testid="stMainBlockContainer"]{max-width:980px;padding-top:2rem}
        div[data-testid="stVerticalBlockBorderWrapper"]{background:#fff;border:1px solid #e3eaf5;border-radius:18px;box-shadow:0 20px 55px rgba(20,54,104,.10)}
        .auth-brand{display:flex;align-items:center;justify-content:center;gap:10px;margin:12px 0 24px;color:#102442;font:800 21px 'Manrope',sans-serif;letter-spacing:-.5px}
        .auth-brand-mark{display:grid;place-items:center;width:38px;height:38px;border-radius:11px;background:#2563eb;color:#fff;font-size:20px}
        .auth-caption{text-align:center;color:#64748b;font-size:14px;margin-top:-8px;margin-bottom:20px}
        div[data-testid="stFormSubmitButton"] button{background:#2563eb;color:#fff;border:0;border-radius:8px;font-weight:700;min-height:44px}
        div[data-testid="stFormSubmitButton"] button:hover{background:#1d4ed8;color:#fff}
        </style>""",
        unsafe_allow_html=True,
    )


# Show the login or account-creation form and route successful users to the interview.
def show_auth_page(mode):
    show_auth_styles()
    auth_columns = st.columns(3)
    center = auth_columns[1]
    with center:
        st.markdown(
            '<div class="auth-brand"><span class="auth-brand-mark">✦</span>InterviewAI</div>',
            unsafe_allow_html=True,
        )
        with st.container(border=True):
            if mode == "signup":
                st.title("Create your account")
                st.markdown('<p class="auth-caption">Create an account to start your personalized interview practice.</p>', unsafe_allow_html=True)
                with st.form("signup_form"):
                    email = st.text_input("Email address", placeholder="you@example.com")
                    password = st.text_input("Password", type="password", placeholder="At least 8 characters")
                    confirm = st.text_input("Confirm password", type="password")
                    submitted = st.form_submit_button("Create account", use_container_width=True)
                if submitted:
                    if password != confirm:
                        st.error("Your passwords do not match.")
                    else:
                        try:
                            st.session_state.auth_user = create_account(email, password)
                            st.session_state.demo_mode = False
                            st.session_state.step = "name"
                            st.rerun()
                        except ValueError as error:
                            st.error(str(error))
                        except Exception:
                            st.error("We couldn't create your account right now. Please try again.")
                st.markdown("Already have an account?")
                st.link_button("Log in", "?auth=login", use_container_width=True)
            else:
                st.title("Welcome back")
                st.markdown('<p class="auth-caption">Log in to continue your interview practice.</p>', unsafe_allow_html=True)
                with st.form("login_form"):
                    email = st.text_input("Email address", placeholder="you@example.com")
                    password = st.text_input("Password", type="password")
                    submitted = st.form_submit_button("Log in", use_container_width=True)
                if submitted:
                    try:
                        if authenticate_user(email, password):
                            st.session_state.auth_user = email.strip().lower()
                            st.session_state.demo_mode = False
                            st.session_state.step = "name"
                            st.rerun()
                        st.error("Email or password is incorrect.")
                    except Exception:
                        st.error("We couldn't log you in right now. Please try again.")
                st.markdown("New to InterviewAI?")
                st.link_button("Create an account", "?auth=signup", use_container_width=True)
            st.divider()
            st.link_button("Try Demo — no account needed", "?demo=1", use_container_width=True)
            st.link_button("Back to home", "?home=1", use_container_width=True)


# Catch a simple text error and prevent Python traceback details from appearing.
def show_error(error):
    message = str(error)
    if message:
        st.error(message)
    else:
        st.error("Something went wrong. Use the Account menu to start a new interview and try again.")


# Show the first welcome and name screen.
def show_name_screen():
    show_heading()
    if not st.session_state.minutes_checked:
        with st.spinner("Checking free avatar minutes..."):
            st.session_state.minutes_left = get_minutes_left()
        st.session_state.minutes_checked = True
    if st.session_state.minutes_left is None:
        st.write("Free avatar minutes left this month: unknown")
    else:
        st.write(f"Free avatar minutes left this month: {int(st.session_state.minutes_left)}")
        if int(st.session_state.minutes_left) < 2:
            st.warning("The free avatar minutes for this month are used up. You can still practise in Text mode.")
    show_priya_message("name_prompt", "Hi! I'm Priya, your AI interview coach. What's your name?")
    name = st.chat_input("Type your name and press Enter")
    if name is not None:
        if not name.strip():
            st.error("Please type your name so I know what to call you.")
        else:
            st.session_state.name = clean_one_line(name, 40)
            st.session_state.chat.append({"who": "user", "text": st.session_state.name})
            st.session_state.step = "role"
            st.rerun()


# Show the role screen and remember the user's role.
def show_role_screen():
    show_heading()
    show_chat()
    show_priya_message(
        "role_prompt",
        f"Nice to meet you, {st.session_state.name}! Which role are you applying for?",
    )
    st.caption("For example: AI Engineer, Software Developer")
    role = st.chat_input("Type the role, for example AI Engineer")
    if role is not None:
        if not role.strip():
            st.error("Please type the role you are applying for.")
        else:
            st.session_state.role = clean_one_line(role, 60)
            st.session_state.chat.append({"who": "user", "text": st.session_state.role})
            st.session_state.step = "resume"
            st.rerun()


# Show the resume upload and run the two resume preparation steps.
def show_resume_screen():
    show_heading()
    show_chat()
    show_priya_message("resume_prompt", "Great. Please upload your resume as a PDF.")
    uploaded = st.file_uploader("Upload your resume (PDF only, up to 5 MB)", type=["pdf"])
    if st.button("Continue", disabled=uploaded is None):
        try:
            with st.spinner("Reading your resume..."):
                resume_text = read_resume(uploaded)
        except Exception as error:
            show_error(error)
            return
        try:
            with st.spinner("Writing your interview questions..."):
                questions = make_questions(st.session_state.role, resume_text)
            st.session_state.resume_text = resume_text
            st.session_state.questions = questions
            st.session_state.chat.append({
                "who": "assistant",
                "key": "questions_ready",
                "text": f"Your 3 questions are ready, {st.session_state.name}.",
            })
            st.session_state.pop("resume_for_retry", None)
            st.session_state.step = "choose"
            st.rerun()
        except Exception as error:
            show_error(error)
            st.session_state.resume_for_retry = resume_text
    if st.session_state.get("resume_for_retry"):
        if st.button("Try again"):
            try:
                with st.spinner("Writing your interview questions..."):
                    questions = make_questions(st.session_state.role, st.session_state.resume_for_retry)
                st.session_state.resume_text = st.session_state.resume_for_retry
                st.session_state.questions = questions
                st.session_state.chat.append({
                    "who": "assistant",
                    "key": "questions_ready",
                    "text": f"Your 3 questions are ready, {st.session_state.name}.",
                })
                st.session_state.pop("resume_for_retry", None)
                st.session_state.step = "choose"
                st.rerun()
            except Exception as error:
                show_error(error)
    st.caption("Your resume text is sent to an AI service to write your questions. This app does not store it anywhere.")


# Let the user choose a video or text interview.
def show_choose_screen():
    show_heading()
    show_chat()
    show_priya_message("choose_prompt", "How would you like to take the interview?")
    left, right = st.columns(2)
    minutes = st.session_state.minutes_left
    low_minutes = isinstance(minutes, int) and minutes < 2
    with left:
        if st.button("Start video interview", disabled=low_minutes, type="primary", use_container_width=True):
            try:
                with st.spinner("Getting your video interviewer ready..."):
                    agent_id = create_interviewer(
                        st.session_state.name,
                        st.session_state.role,
                        st.session_state.questions,
                    )
                st.session_state.agent_id = agent_id
                st.session_state.mode = "video"
                st.session_state.step = "video"
                st.rerun()
            except Exception as error:
                show_error(error)
        st.caption("Uses up to 2 free avatar minutes. Allow your microphone when the browser asks.")
        if low_minutes:
            st.warning("The free avatar minutes for this month are used up. You can still practise in Text mode.")
    with right:
        if st.button("Use text mode", use_container_width=True):
            st.session_state.mode = "text"
            st.session_state.step = "text"
            st.rerun()
        st.caption("Same 3 questions, but you type your answers.")


# Embed the Beyond Presence interviewer page.
def show_video_screen():
    st.header(f"Your interview, {st.session_state.name}")
    st.write("Allow your microphone when your browser asks. The interviewer will greet you and ask 3 short questions, one at a time. Speak your answer, then wait for the next question. The interview lasts about 90 seconds and ends by itself after at most 2 minutes.")
    frame = (
        f'<iframe src="https://bey.chat/{st.session_state.agent_id}" '
        'allow="camera; microphone; fullscreen" allowfullscreen '
        'style="width:100%; height:600px; border:none; border-radius:12px;"></iframe>'
    )
    components.html(frame, height=620)
    st.link_button("Video not showing? Open it in a new tab", f"https://bey.chat/{st.session_state.agent_id}")
    if st.button("I finished the interview", use_container_width=True):
        st.session_state.step = "scoring"
        st.rerun()


# Show three text boxes for the text interview.
def show_text_screen():
    st.header(f"Text interview for {st.session_state.role}")
    st.write("Answer each question in a few sentences.")
    for index, question in enumerate(st.session_state.questions):
        st.markdown(f"**Question {index + 1} of 3: {question}**")
        st.session_state.answers[index] = st.text_area(
            f"Answer {index + 1}",
            value=st.session_state.answers[index],
            height=150,
            placeholder="Type your answer here",
            label_visibility="collapsed",
            key=f"answer_{index}",
        )
    if st.button("Submit my answers", use_container_width=True):
        if not any(answer.strip() for answer in st.session_state.answers):
            st.error("Please answer at least one question before submitting.")
        else:
            st.session_state.step = "scoring"
            st.rerun()


# Fetch a video transcript when needed, then score every interview mode.
def show_scoring_screen():
    conversation = ""
    if st.session_state.mode == "video":
        try:
            with st.spinner("Collecting what was said in your interview..."):
                conversation = get_conversation_text(st.session_state.agent_id)
        except Exception as error:
            show_error(error)
            left, right = st.columns(2)
            with left:
                if str(error).startswith("I didn't hear any answers"):
                    if st.button("Try the video interview again"):
                        st.session_state.step = "choose"
                        st.rerun()
                elif st.button("Try again"):
                    st.rerun()
            with right:
                if st.button("Use text mode"):
                    st.session_state.mode = "text"
                    st.session_state.step = "text"
                    st.rerun()
            return
    else:
        parts = []
        for index, answer in enumerate(st.session_state.answers):
            parts.append(f"Question {index + 1}: {st.session_state.questions[index]} Answer {index + 1}: {answer}")
        conversation = "\n".join(parts)
    try:
        with st.spinner("Scoring your answers..."):
            result = score_interview(
                st.session_state.role,
                st.session_state.resume_text,
                st.session_state.questions,
                conversation,
            )
        st.session_state.conversation_text = conversation
        st.session_state.result = result
        st.session_state.step = "scorecard"
        st.rerun()
    except Exception as error:
        show_error(error)
        if st.button("Try again"):
            st.rerun()


# Render the final interview and resume scorecard.
def show_scorecard_screen():
    st.title("Your interview scorecard")
    st.write(f"{st.session_state.name} · {st.session_state.role}")
    result = st.session_state.result
    left, right = st.columns(2)
    with left:
        st.metric("Interview score", f"{result['interview_score']} / 100")
    with right:
        st.metric("Resume fit for this role", f"{result['resume_fit_percent']}%")
    st.subheader("How you did, question by question")
    for index, answer in enumerate(result["answers"]):
        title = f"Q{index + 1}: {answer['question']}  ·  {answer['score']}/10"
        with st.expander(title):
            st.write("What you said:")
            st.write(answer["summary"])
            st.write("What was missing:")
            if answer["missing"]:
                for point in answer["missing"]:
                    st.write(f"- {point}")
            else:
                st.write("Nothing important was missing.")
    st.subheader("Skills missing from your resume")
    for skill in result["missing_skills"]:
        st.write(f"- {skill}")
    st.subheader("One project to add to your resume")
    st.info(result["project_idea"])
    if st.button("Start a new interview", use_container_width=True):
        start_over()
        st.rerun()


# Set the page theme and send control to the one matching screen function.
def main():
    st.set_page_config(page_title="AI Interviewer", layout="centered")
    initialise_session()
    if st.query_params.get("demo") == "1":
        st.session_state.clear()
        initialise_session()
        st.session_state.demo_mode = True
        st.session_state.step = "name"
        st.query_params.clear()
        st.rerun()
    auth_page = st.query_params.get("auth")
    if auth_page in ("login", "signup"):
        st.session_state.step = auth_page
        st.query_params.clear()
        st.rerun()
    if st.query_params.get("home") == "1":
        st.session_state.step = "landing"
        st.query_params.clear()
        st.rerun()
    if st.query_params.get("start") == "interview":
        st.query_params.clear()
        st.session_state.step = "name" if st.session_state.auth_user or st.session_state.demo_mode else "login"
        st.rerun()
    if st.session_state.step not in ("landing", "login", "signup") and not (
        st.session_state.auth_user or st.session_state.demo_mode
    ):
        st.session_state.step = "login"
        st.rerun()
    if st.session_state.step not in ("landing", "login", "signup"):
        show_dashboard_styles()
        show_dashboard_topbar()
    try:
        if st.session_state.step == "landing":
            render_landing_page()
        elif st.session_state.step in ("login", "signup"):
            show_auth_page(st.session_state.step)
        elif st.session_state.step == "name":
            show_name_screen()
        elif st.session_state.step == "role":
            show_role_screen()
        elif st.session_state.step == "resume":
            show_resume_screen()
        elif st.session_state.step == "choose":
            show_choose_screen()
        elif st.session_state.step == "video":
            show_video_screen()
        elif st.session_state.step == "text":
            show_text_screen()
        elif st.session_state.step == "scoring":
            show_scoring_screen()
        elif st.session_state.step == "scorecard":
            show_scorecard_screen()
        else:
            st.session_state.step = "landing"
            st.rerun()
    except Exception:
        st.error("Something went wrong. Use the Account menu to start a new interview and try again.")


if __name__ == "__main__":
    main()
