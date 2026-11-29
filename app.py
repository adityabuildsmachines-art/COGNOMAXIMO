"""
COGNOMAXIMO - exam prep for engineering students (Tavily only, no pandas)

Flow:
  1. Cognitive quiz        -> learner type (Visual / Auditory / Reading-Writing / Kinesthetic)
  2. Goal                  -> GATE / End-Sem / Mid-Sem / Quick Revision / PSU-ESE / Placements,
                              engineering branch, level (Beginner -> Elite)
  3. Subjects              -> strongest subject, weakest subject, weak topic
  4. Tavily builds a lesson adjusted to exam + branch + level + learner type,
     with exam-focused PYQ search, video lectures and a study plan
  5. Follow-up questions, plus one-click Easier / Harder level switch
"""

import os

import streamlit as st
from tavily import TavilyClient

APP_NAME = "COGNOMAXIMO"
st.set_page_config(page_title=APP_NAME, page_icon="🧠", layout="centered")

# --------------------------------------------------------------------------- #
# Learner types + cognitive quiz
# --------------------------------------------------------------------------- #
LEARNER_TYPES = {
    "V": {
        "name": "Visual Learner",
        "emoji": "👁️",
        "summary": "You understand best through diagrams, charts, colours and spatial layouts.",
        "search_hint": "diagram infographic visual explanation",
        "tips": [
            "Sketch a diagram or mind map of the topic from memory.",
            "Colour-code key terms and group related ideas by colour.",
            "Watch a short animated or diagram-based video, then redraw it.",
        ],
    },
    "A": {
        "name": "Auditory Learner",
        "emoji": "🎧",
        "summary": "You learn best by listening, discussing and explaining ideas out loud.",
        "search_hint": "lecture podcast explained discussion",
        "tips": [
            "Explain the topic out loud as if teaching a friend.",
            "Listen to a lecture or podcast on it, then summarise it aloud.",
            "Study with a partner and quiz each other.",
        ],
    },
    "R": {
        "name": "Reading/Writing Learner",
        "emoji": "📖",
        "summary": "You learn best from text, lists, definitions and writing things down.",
        "search_hint": "article guide tutorial notes",
        "tips": [
            "Write a one-page summary in your own words.",
            "Make a glossary of the key terms and definitions.",
            "Turn the notes into flashcards and write practice answers.",
        ],
    },
    "K": {
        "name": "Kinesthetic Learner",
        "emoji": "🛠️",
        "summary": "You learn best by doing: experiments, examples, practice and real-world use.",
        "search_hint": "hands-on practical examples exercises",
        "tips": [
            "Do a worked example yourself before reading the full theory.",
            "Build or test a small real-world version of the idea.",
            "Practise with problems and check your steps after each one.",
        ],
    },
}

QUESTIONS = [
    {"q": "You need to learn how to get to a friend's new house. You would rather:",
     "o": [("Look at a map of the route", "V"), ("Have them explain the directions over the phone", "A"),
           ("Get the directions written out step by step", "R"), ("Just drive there and figure it out as you go", "K")]},
    {"q": "When you learn something new, what helps you remember it best?",
     "o": [("Hearing it explained and repeating it aloud", "A"), ("Trying it yourself right away", "K"),
           ("Seeing a picture, chart or diagram of it", "V"), ("Reading about it and writing notes", "R")]},
    {"q": "You bought a new gadget. What do you do first?",
     "o": [("Read the manual cover to cover", "R"), ("Press buttons and experiment", "K"),
           ("Look at the diagrams or watch a tutorial video", "V"), ("Ask someone to talk you through it", "A")]},
    {"q": "In class, which type of lesson do you enjoy the most?",
     "o": [("Lab work, field trips or demonstrations", "K"), ("Class discussions and lectures", "A"),
           ("Slides with charts, maps and visuals", "V"), ("Textbook reading and written assignments", "R")]},
    {"q": "When you are trying to recall a fact, you usually:",
     "o": [("Picture where you saw it on the page or board", "V"), ("Hear the voice of the person who told you", "A"),
           ("Remember the words you wrote down", "R"), ("Remember what you were doing when you learned it", "K")]},
    {"q": "You have to explain a hard idea to a friend. You would:",
     "o": [("Draw a quick sketch or diagram", "V"), ("Talk it through using examples", "A"),
           ("Send a written summary", "R"), ("Show them by doing a live demo", "K")]},
    {"q": "While studying, you are most distracted by:",
     "o": [("Noise and people talking", "A"), ("A messy or visually cluttered desk", "V"),
           ("Having to sit still for too long", "K"), ("Unclear or badly written material", "R")]},
    {"q": "To prepare for an exam, you usually:",
     "o": [("Make flashcards and written summaries", "R"), ("Practise past questions and problems", "K"),
           ("Redraw diagrams and colour-code notes", "V"), ("Study in a group and quiz each other aloud", "A")]},
    {"q": "Which of these would you enjoy most as a hobby?",
     "o": [("Painting, photography or design", "V"), ("Music, podcasts or debating", "A"),
           ("Blogging, journaling or reading novels", "R"), ("Sports, building things or cooking", "K")]},
    {"q": "A teacher is introducing a new topic. You get most value from:",
     "o": [("A real example you can walk through", "K"), ("A clear spoken explanation", "A"),
           ("A handout with key points", "R"), ("A visual overview or concept map", "V")]},
    {"q": "When you read a story, you tend to:",
     "o": [("See it like a movie in your head", "V"), ("Hear the characters' voices", "A"),
           ("Focus on the words and the style of writing", "R"), ("Feel restless and want to act it out", "K")]},
    {"q": "You get stuck on a problem. What helps most?",
     "o": [("Talking it through with someone", "A"), ("Drawing the problem out", "V"),
           ("Looking for a similar solved example and trying it", "K"), ("Searching for a written explanation", "R")]},
]

# --------------------------------------------------------------------------- #
# Exam goals
# --------------------------------------------------------------------------- #
EXAMS = {
    "GATE": {
        "emoji": "🎯",
        "desc": "National entrance exam: concept depth, speed and previous-year questions.",
        "learn": "GATE exam preparation",
        "pyq": "GATE previous year questions with solutions",
        "plan": [
            "Finish the concept once, then solve topic-wise PYQs (last 15-20 years).",
            "Keep a mistake log and revise it every week.",
            "Take timed topic tests, then full mock tests in the last 2 months.",
        ],
    },
    "End-Sem": {
        "emoji": "📝",
        "desc": "Semester exam: full syllabus, theory answers and numericals.",
        "learn": "semester exam preparation",
        "pyq": "university semester exam important questions previous papers",
        "plan": [
            "Go unit by unit and write short notes with key formulas and diagrams.",
            "Solve the last 5 years of university papers and note repeated questions.",
            "Practise writing full answers within the time limit.",
        ],
    },
    "Mid-Sem": {
        "emoji": "⏱️",
        "desc": "Partial syllabus, short timeline: high-yield topics first.",
        "learn": "mid semester exam preparation",
        "pyq": "mid sem exam important questions quick revision",
        "plan": [
            "List only the units in the mid-sem syllabus and rank them by weightage.",
            "Learn the definitions, formulas and standard problems of each unit.",
            "Do one timed mock paper two days before the exam.",
        ],
    },
    "Quick Revision (last night)": {
        "emoji": "⚡",
        "desc": "Very little time: formulas, shortcuts and most repeated questions.",
        "learn": "quick revision cheat sheet formulas",
        "pyq": "most repeated important questions last minute revision",
        "plan": [
            "Read your formula sheet once, then close it and write the formulas from memory.",
            "Solve only the most repeated question types.",
            "Sleep. A rested brain recalls more than an extra hour of cramming.",
        ],
    },
    "PSU / ESE": {
        "emoji": "🏛️",
        "desc": "PSU recruitment and ESE: fundamentals plus technical depth.",
        "learn": "PSU ESE technical preparation",
        "pyq": "PSU ESE IES previous year questions with solutions",
        "plan": [
            "Cover the core subjects with conventional-style numericals as well as MCQs.",
            "Practise previous-year papers of the specific PSU or ESE stage.",
            "Revise short notes of each subject in a weekly cycle.",
        ],
    },
    "Placements & Interviews": {
        "emoji": "💼",
        "desc": "Technical interviews and campus placement rounds.",
        "learn": "technical interview preparation",
        "pyq": "interview questions and answers asked in campus placements",
        "plan": [
            "Learn to explain each concept simply, with one real example.",
            "Practise the most asked questions out loud.",
            "Prepare 2-3 projects you can discuss in depth.",
        ],
    },
}

LEVELS = {
    "Beginner": {
        "emoji": "🌱",
        "desc": "New to the topic. Start from scratch with simple explanations.",
        "q": "basics from scratch for beginners simple explanation with examples",
        "pyq_hint": "easy basic conceptual questions",
        "depth": "basic",
        "plan": [
            "Learn the definitions and the 'why' behind each concept.",
            "Solve 5-10 very easy problems before moving on.",
            "Re-explain the topic in your own words.",
        ],
    },
    "Intermediate": {
        "emoji": "🌿",
        "desc": "Know the basics. Need standard problems and solid concepts.",
        "q": "concepts with solved examples and standard problems",
        "pyq_hint": "standard solved problems",
        "depth": "basic",
        "plan": [
            "Master the standard formulas and derivations.",
            "Solve 15-20 mixed problems and review every mistake.",
            "Start timing yourself.",
        ],
    },
    "Advanced": {
        "emoji": "🔥",
        "desc": "Strong basics. Want derivations and difficult numericals.",
        "q": "in-depth derivations formulas and difficult numerical problems",
        "pyq_hint": "difficult numerical problems",
        "depth": "advanced",
        "plan": [
            "Derive the key results yourself instead of memorising them.",
            "Solve hard problems that combine two or more concepts.",
            "Review corner cases and common traps.",
        ],
    },
    "Elite": {
        "emoji": "👑",
        "desc": "Top-rank target. Tricky problems, shortcuts and edge cases.",
        "q": "top rank tricky problems shortcuts edge cases beyond textbook level",
        "pyq_hint": "toughest tricky problems top rank",
        "depth": "advanced",
        "plan": [
            "Solve the toughest PYQs and re-solve each with a faster method.",
            "Build a personal list of tricks, traps and shortcuts.",
            "Do full-length timed tests and analyse where marks are lost.",
        ],
    },
}

# --------------------------------------------------------------------------- #
# Branches and subjects
# --------------------------------------------------------------------------- #
COMMON_FIRST_YEAR = [
    "Engineering Mathematics (Calculus & Linear Algebra)",
    "Engineering Physics",
    "Engineering Chemistry",
    "Basic Electrical Engineering",
    "Basic Electronics",
    "Programming for Problem Solving (C)",
    "Engineering Mechanics",
    "Engineering Graphics",
    "Environmental Science",
    "Communication Skills",
]

BRANCHES = {
    "Computer Science & Engineering (CSE)": {
        "short": "computer science", "gate": "CS", "cs_like": True,
        "subjects": [
            "Discrete Mathematics", "Probability & Statistics", "Linear Algebra",
            "Digital Logic", "Computer Organization & Architecture",
            "Programming & Data Structures", "Algorithms",
            "Theory of Computation", "Compiler Design", "Operating Systems",
            "Databases (DBMS)", "Computer Networks", "Software Engineering",
            "Artificial Intelligence", "Machine Learning",
        ],
    },
    "Information Technology (IT)": {
        "short": "information technology", "gate": "CS", "cs_like": True,
        "subjects": [
            "Data Structures", "Algorithms", "Operating Systems", "Databases (DBMS)",
            "Computer Networks", "Web Technologies", "Information Security",
            "Data Mining", "Software Engineering", "Discrete Mathematics",
            "Object-Oriented Programming",
        ],
    },
    "AI / ML / Data Science": {
        "short": "artificial intelligence data science", "gate": "DA", "cs_like": True,
        "subjects": [
            "Python Programming", "Probability & Statistics", "Linear Algebra",
            "Machine Learning", "Deep Learning", "Data Mining",
            "Natural Language Processing", "Computer Vision", "Big Data",
            "Database Management & Warehousing", "AI Search & Reasoning",
        ],
    },
    "Electronics & Communication (ECE)": {
        "short": "electronics and communication", "gate": "EC", "cs_like": False,
        "subjects": [
            "Engineering Mathematics", "Networks & Circuit Analysis",
            "Signals & Systems", "Electronic Devices", "Analog Circuits",
            "Digital Circuits", "Control Systems", "Communication Systems",
            "Electromagnetics", "Microprocessors & Microcontrollers",
            "VLSI Design", "Digital Signal Processing", "Embedded Systems",
            "Antenna & Wave Propagation",
        ],
    },
    "Electrical & Electronics (EEE / EE)": {
        "short": "electrical", "gate": "EE", "cs_like": False,
        "subjects": [
            "Engineering Mathematics", "Electric Circuits", "Electromagnetic Fields",
            "Signals & Systems", "Electrical Machines", "Power Systems",
            "Control Systems", "Electrical & Electronic Measurements",
            "Analog & Digital Electronics", "Power Electronics",
            "Microprocessors", "Utilization of Electrical Energy",
        ],
    },
    "Mechanical Engineering (ME)": {
        "short": "mechanical", "gate": "ME", "cs_like": False,
        "subjects": [
            "Engineering Mathematics", "Engineering Mechanics", "Strength of Materials",
            "Theory of Machines", "Machine Design", "Fluid Mechanics & Machines",
            "Heat Transfer", "Thermodynamics", "Applied Thermodynamics & IC Engines",
            "Manufacturing Engineering", "Industrial Engineering", "Material Science",
            "Refrigeration & Air Conditioning",
        ],
    },
    "Civil Engineering (CE)": {
        "short": "civil", "gate": "CE", "cs_like": False,
        "subjects": [
            "Engineering Mathematics", "Engineering Mechanics", "Structural Analysis",
            "Reinforced Concrete Design", "Steel Structures", "Geotechnical Engineering",
            "Fluid Mechanics & Hydraulics", "Hydrology", "Irrigation Engineering",
            "Environmental Engineering", "Transportation Engineering",
            "Surveying", "Construction Materials & Management",
        ],
    },
    "Chemical Engineering (CH)": {
        "short": "chemical", "gate": "CH", "cs_like": False,
        "subjects": [
            "Engineering Mathematics", "Process Calculations", "Chemical Engineering Thermodynamics",
            "Fluid Mechanics", "Heat Transfer", "Mass Transfer",
            "Chemical Reaction Engineering", "Instrumentation & Process Control",
            "Plant Design & Economics", "Chemical Technology",
        ],
    },
    "Instrumentation Engineering (IN)": {
        "short": "instrumentation", "gate": "IN", "cs_like": False,
        "subjects": [
            "Engineering Mathematics", "Electrical Circuits", "Signals & Systems",
            "Analog Electronics", "Digital Electronics", "Control Systems",
            "Measurements", "Sensors & Transducers", "Industrial Instrumentation",
            "Communication Systems", "Optical Instrumentation",
        ],
    },
    "Production / Industrial Engineering (PI)": {
        "short": "production and industrial", "gate": "PI", "cs_like": False,
        "subjects": [
            "Engineering Mathematics", "Manufacturing Processes", "Machine Tools",
            "Metrology & Inspection", "Operations Research",
            "Production Planning & Control", "Quality & Reliability",
            "Industrial Engineering", "Engineering Materials",
        ],
    },
    "Metallurgical & Materials (MT)": {
        "short": "metallurgical", "gate": "MT", "cs_like": False,
        "subjects": [
            "Engineering Mathematics", "Thermodynamics & Rate Processes",
            "Physical Metallurgy", "Mechanical Metallurgy", "Extractive Metallurgy",
            "Transport Phenomena", "Manufacturing Processes", "Materials Characterization",
        ],
    },
    "Aerospace Engineering (AE)": {
        "short": "aerospace", "gate": "AE", "cs_like": False,
        "subjects": [
            "Engineering Mathematics", "Aerodynamics", "Flight Mechanics",
            "Propulsion", "Aircraft Structures", "Space Dynamics",
            "Control Systems", "Gas Dynamics",
        ],
    },
    "Biotechnology (BT)": {
        "short": "biotechnology", "gate": "BT", "cs_like": False,
        "subjects": [
            "Engineering Mathematics", "Biochemistry", "Molecular Biology",
            "Genetics", "Cell Biology", "Microbiology", "Immunology",
            "Bioprocess Engineering", "Bioinformatics", "Recombinant DNA Technology",
        ],
    },
    "Mining Engineering (MN)": {
        "short": "mining", "gate": "MN", "cs_like": False,
        "subjects": [
            "Engineering Mathematics", "Mining Geology", "Mine Development & Surveying",
            "Rock Mechanics", "Mine Ventilation", "Mine Machinery",
            "Mine Environment & Safety",
        ],
    },
    "Textile Engineering (TF)": {
        "short": "textile", "gate": "TF", "cs_like": False,
        "subjects": [
            "Engineering Mathematics", "Textile Fibres", "Yarn Manufacturing",
            "Fabric Manufacturing", "Textile Chemical Processing", "Textile Testing",
        ],
    },
    "Agricultural Engineering (AG)": {
        "short": "agricultural", "gate": "AG", "cs_like": False,
        "subjects": [
            "Engineering Mathematics", "Farm Machinery & Power",
            "Soil & Water Conservation", "Irrigation & Drainage",
            "Agricultural Processing", "Renewable Energy in Agriculture",
        ],
    },
    "Petroleum Engineering (PE)": {
        "short": "petroleum", "gate": "PE", "cs_like": False,
        "subjects": [
            "Engineering Mathematics", "Petroleum Geology", "Drilling Engineering",
            "Reservoir Engineering", "Production Engineering", "Well Logging",
        ],
    },
    "Environmental Engineering (ES)": {
        "short": "environmental", "gate": "ES", "cs_like": False,
        "subjects": [
            "Engineering Mathematics", "Environmental Chemistry", "Water Treatment",
            "Wastewater Engineering", "Air Pollution Control", "Solid Waste Management",
            "Environmental Impact Assessment",
        ],
    },
    "Other branch": {
        "short": "", "gate": None, "cs_like": False, "subjects": [],
    },
}

OTHER_LABEL = "Other (type it)"


def subject_options(branch_key: str, exam: str):
    opts = list(BRANCHES[branch_key]["subjects"])
    if exam == "GATE":
        opts.append("General Aptitude (GATE)")
    for s in COMMON_FIRST_YEAR:
        if s not in opts:
            opts.append(s)
    opts.append(OTHER_LABEL)
    return opts


# --------------------------------------------------------------------------- #
# Tavily
# --------------------------------------------------------------------------- #
def get_tavily_key():
    try:
        if "TAVILY_API_KEY" in st.secrets:
            return st.secrets["TAVILY_API_KEY"]
    except Exception:
        pass
    return os.getenv("TAVILY_API_KEY") or st.session_state.get("_input_tavily") or None


def ts(query: str, max_results: int = 5, depth: str = "basic", domains=None) -> dict:
    """One Tavily search. Falls back to an unrestricted search if domain filter returns nothing."""
    client = TavilyClient(api_key=get_tavily_key())
    kwargs = dict(
        query=query[:390],
        search_depth=depth,
        max_results=max_results,
        include_answer=True,
    )
    if domains:
        res = client.search(include_domains=domains, **kwargs)
        if res.get("results"):
            return res
    return client.search(**kwargs)


def build_lesson(ctx: dict) -> dict:
    lt = LEARNER_TYPES[ctx["learner"]]
    lv = LEVELS[ctx["level"]]
    ex = EXAMS[ctx["exam"]]
    branch = BRANCHES[ctx["branch_key"]]

    base = f"{ctx['topic']} {ctx['weak']} {ctx['branch_short']} engineering".strip()
    gate_tag = f"GATE {branch['gate']} " if ctx["exam"] == "GATE" and branch["gate"] else ""

    main = ts(f"{gate_tag}{base} {lv['q']} {lt['search_hint']}", depth=lv["depth"])
    exam_res = ts(f"{gate_tag}{base} {ex['pyq']} {lv['pyq_hint']}", depth=lv["depth"])
    analogy = ts(f"{ctx['topic']} {ctx['weak']} explained using {ctx['strong']} analogy example", max_results=3)

    gs = "Gate Smashers " if branch["cs_like"] else ""
    videos = ts(
        f"{gs}{ctx['topic']} {ctx['weak']} lecture",
        max_results=5,
        domains=["youtube.com", "nptel.ac.in"],
    )
    return {"main": main, "exam": exam_res, "analogy": analogy, "videos": videos}


def links(results, limit=5, show_snippet=False):
    for r in results[:limit]:
        title = r.get("title") or r.get("url")
        st.markdown(f"- [{title}]({r.get('url')})")
        if show_snippet and r.get("content"):
            st.caption(r["content"][:220] + "...")


# --------------------------------------------------------------------------- #
# Session state
# --------------------------------------------------------------------------- #
def fresh_state():
    return {
        "step": "welcome", "scores": {"V": 0, "A": 0, "R": 0, "K": 0},
        "learner": None, "secondary": None,
        "exam": None, "branch_key": None, "branch_name": None, "level": "Intermediate",
        "strong": None, "weak": None, "topic": None,
        "lesson": None, "chat": [],
    }


for k, v in fresh_state().items():
    st.session_state.setdefault(k, v)


def go(step):
    st.session_state.step = step
    st.rerun()


def reset_all():
    for k, v in fresh_state().items():
        st.session_state[k] = v
    st.rerun()


# --------------------------------------------------------------------------- #
# Sidebar
# --------------------------------------------------------------------------- #
with st.sidebar:
    st.title(f"🧠 {APP_NAME}")
    st.caption("Exam prep that adapts to how you learn.")

    has_key = False
    try:
        has_key = "TAVILY_API_KEY" in st.secrets
    except Exception:
        pass
    if not (has_key or os.getenv("TAVILY_API_KEY")):
        with st.expander("🔑 Tavily API key", expanded=True):
            st.text_input("TAVILY_API_KEY", type="password", key="_input_tavily")

    s = st.session_state
    if s.learner:
        st.divider()
        lt = LEARNER_TYPES[s.learner]
        st.markdown(f"**Learner type:** {lt['emoji']} {lt['name']}")
        if s.exam:
            st.markdown(f"**Goal:** {EXAMS[s.exam]['emoji']} {s.exam}")
        if s.branch_name:
            st.markdown(f"**Branch:** {s.branch_name}")
        if s.exam:
            st.markdown(f"**Level:** {LEVELS[s.level]['emoji']} {s.level}")
        if s.strong:
            st.markdown(f"**Strongest:** {s.strong}")
        if s.weak:
            st.markdown(f"**Weakest:** {s.weak}")
        if s.topic:
            st.markdown(f"**Topic:** {s.topic}")

    st.divider()
    if st.button("🔄 Start over", width="stretch"):
        reset_all()

# --------------------------------------------------------------------------- #
# Welcome
# --------------------------------------------------------------------------- #
if st.session_state.step == "welcome":
    st.title(f"🧠 {APP_NAME}")
    st.subheader("Crack GATE, End-Sem and Mid-Sem the way your brain learns.")
    st.write(
        "1. Answer 12 quick questions to find your learner type.\n"
        "2. Pick your exam, engineering branch and level (Beginner → Elite).\n"
        "3. Tell us your strongest and weakest subject and the topic you are stuck on.\n"
        "4. Get a lesson, exam-focused questions, video lectures and a study plan."
    )
    if st.button("Begin ➜", type="primary"):
        go("quiz")

# --------------------------------------------------------------------------- #
# Quiz
# --------------------------------------------------------------------------- #
elif st.session_state.step == "quiz":
    st.header("Step 1 · How do you learn?")
    st.caption("There are no right or wrong answers. Pick what feels most like you.")

    with st.form("quiz_form"):
        answers = []
        for i, item in enumerate(QUESTIONS):
            answers.append(st.radio(f"**{i + 1}. {item['q']}**",
                                    [t for t, _ in item["o"]], index=None, key=f"q_{i}"))
        submitted = st.form_submit_button("See my learner type", type="primary")

    if submitted:
        if any(a is None for a in answers):
            st.warning("Please answer every question.")
        else:
            scores = {"V": 0, "A": 0, "R": 0, "K": 0}
            for item, ans in zip(QUESTIONS, answers):
                for text, key in item["o"]:
                    if text == ans:
                        scores[key] += 1
            ranked = sorted(scores, key=scores.get, reverse=True)
            st.session_state.scores = scores
            st.session_state.learner = ranked[0]
            st.session_state.secondary = ranked[1] if scores[ranked[1]] > 0 else None
            go("result")

# --------------------------------------------------------------------------- #
# Result
# --------------------------------------------------------------------------- #
elif st.session_state.step == "result":
    lt = LEARNER_TYPES[st.session_state.learner]
    st.header(f"{lt['emoji']} You are a {lt['name']}")
    st.write(lt["summary"])
    if st.session_state.secondary:
        sec = LEARNER_TYPES[st.session_state.secondary]
        st.info(f"Your second strongest style is **{sec['name']}** {sec['emoji']}.")
    st.subheader("Your profile")
    for k in "VARK":
        score = st.session_state.scores[k]
        info = LEARNER_TYPES[k]
        st.write(f"{info['emoji']} **{info['name']}**: {score}/{len(QUESTIONS)}")
        st.progress(score / len(QUESTIONS))
    if st.button("Continue ➜", type="primary"):
        go("goal")

# --------------------------------------------------------------------------- #
# Goal: exam, branch, level
# --------------------------------------------------------------------------- #
elif st.session_state.step == "goal":
    st.header("Step 2 · Your goal")

    with st.form("goal_form"):
        exam = st.radio(
            "What are you preparing for?",
            list(EXAMS),
            index=None,
            captions=[f"{EXAMS[e]['emoji']} {EXAMS[e]['desc']}" for e in EXAMS],
        )
        branch_key = st.selectbox("Your engineering branch", list(BRANCHES), index=None,
                                  placeholder="Choose your branch")
        branch_other = st.text_input("If 'Other branch', type it here")
        level = st.radio(
            "Your level for the topic you are studying",
            list(LEVELS),
            index=1,
            captions=[f"{LEVELS[l]['emoji']} {LEVELS[l]['desc']}" for l in LEVELS],
        )
        ok = st.form_submit_button("Continue ➜", type="primary")

    if ok:
        if not exam or not branch_key:
            st.warning("Please choose your exam and branch.")
        elif branch_key == "Other branch" and not branch_other.strip():
            st.warning("Please type your branch name.")
        else:
            st.session_state.exam = exam
            st.session_state.branch_key = branch_key
            st.session_state.branch_name = (
                branch_other.strip() if branch_key == "Other branch" else branch_key
            )
            st.session_state.level = level
            go("subjects")

# --------------------------------------------------------------------------- #
# Subjects
# --------------------------------------------------------------------------- #
elif st.session_state.step == "subjects":
    st.header("Step 3 · Your subjects")
    opts = subject_options(st.session_state.branch_key, st.session_state.exam)

    with st.form("subject_form"):
        strong = st.selectbox("Your **strongest** subject", opts, index=None, placeholder="Choose one")
        strong_other = st.text_input("If 'Other', type it here", key="strong_other")
        weak = st.selectbox("Your **weakest** subject", opts, index=None, placeholder="Choose one")
        weak_other = st.text_input("If 'Other', type it here", key="weak_other")
        topic = st.text_input(
            "Which topic in your weakest subject do you want to understand?",
            placeholder="e.g. Deadlocks, Laplace transform, Bending moment diagrams",
        )
        go_btn = st.form_submit_button("Build my lesson ✨", type="primary")

    if go_btn:
        strong_final = strong_other.strip() if strong == OTHER_LABEL else strong
        weak_final = weak_other.strip() if weak == OTHER_LABEL else weak
        if not (strong_final and weak_final and topic.strip()):
            st.warning("Please fill in your strongest subject, weakest subject and topic.")
        elif strong_final == weak_final:
            st.warning("Strongest and weakest subject should be different.")
        elif not get_tavily_key():
            st.error("Missing Tavily API key. Add it in the sidebar or in secrets.")
        else:
            st.session_state.strong = strong_final
            st.session_state.weak = weak_final
            st.session_state.topic = topic.strip()
            st.session_state.lesson = None
            st.session_state.chat = []
            go("learn")

# --------------------------------------------------------------------------- #
# Lesson
# --------------------------------------------------------------------------- #
elif st.session_state.step == "learn":
    s = st.session_state
    lt = LEARNER_TYPES[s.learner]
    lv, ex = LEVELS[s.level], EXAMS[s.exam]
    branch = BRANCHES[s.branch_key]
    branch_short = branch["short"] or s.branch_name

    st.header(f"📘 {s.topic}")
    st.caption(
        f"{s.weak} · {ex['emoji']} {s.exam} · {lv['emoji']} {s.level} · "
        f"{lt['emoji']} {lt['name']}"
    )

    # Easier / Harder level switch
    level_list = list(LEVELS)
    idx = level_list.index(s.level)
    c1, c2 = st.columns(2)
    if idx > 0 and c1.button(f"⬇ Easier ({level_list[idx - 1]})", width="stretch"):
        s.level = level_list[idx - 1]
        s.lesson = None
        s.chat = []
        go("learn")
    if idx < len(level_list) - 1 and c2.button(f"⬆ Harder ({level_list[idx + 1]})", width="stretch"):
        s.level = level_list[idx + 1]
        s.lesson = None
        s.chat = []
        go("learn")

    if s.lesson is None:
        ctx = {
            "learner": s.learner, "level": s.level, "exam": s.exam,
            "branch_key": s.branch_key, "branch_short": branch_short,
            "strong": s.strong, "weak": s.weak, "topic": s.topic,
        }
        try:
            with st.spinner("Searching the web and building your lesson..."):
                s.lesson = build_lesson(ctx)
        except Exception as e:
            st.error(f"Something went wrong: {e}")
            if st.button("⬅ Back"):
                go("subjects")
            st.stop()

    L = s.lesson
    tab1, tab2, tab3, tab4 = st.tabs(["💡 Learn", "🎯 Exam focus", "🎥 Videos", "🧭 Study plan"])

    with tab1:
        st.subheader("The big idea")
        st.write(L["main"].get("answer") or "No summary returned. See the sources below.")
        st.subheader(f"Connect it to {s.strong}")
        st.write(L["analogy"].get("answer") or f"Try linking {s.topic} to patterns you know from {s.strong}.")
        st.subheader("Key material")
        for r in L["main"].get("results", [])[:4]:
            with st.expander(r.get("title") or r.get("url")):
                st.write(r.get("content", ""))
                st.markdown(f"[Open source]({r.get('url')})")

    with tab2:
        st.subheader(f"{ex['emoji']} {s.exam}: what to practise")
        st.write(L["exam"].get("answer") or "No summary returned. See the sources below.")
        st.markdown("**Question banks and papers**")
        links(L["exam"].get("results", []), limit=5, show_snippet=True)

    with tab3:
        st.subheader("Video lectures")
        if branch["cs_like"]:
            st.caption("Search includes Gate Smashers-style lectures for CS topics.")
        vids = L["videos"].get("results", [])
        if vids:
            links(vids, limit=5, show_snippet=True)
        else:
            st.info("No videos found. Try rephrasing the topic.")

    with tab4:
        st.subheader(f"{lv['emoji']} Plan for {s.level} level")
        for t in lv["plan"]:
            st.markdown(f"- {t}")
        st.subheader(f"{ex['emoji']} Plan for {s.exam}")
        for t in ex["plan"]:
            st.markdown(f"- {t}")
        st.subheader(f"{lt['emoji']} Study tips for a {lt['name']}")
        for t in lt["tips"]:
            st.markdown(f"- {t}")
        st.subheader("Practice")
        st.markdown(
            f"1. Explain **{s.topic}** in your own words in 3 sentences.\n"
            f"2. Give one example of **{s.topic}** from {s.strong}.\n"
            f"3. Solve 3 {s.level}-level problems on **{s.topic}** and note every mistake.\n"
            f"4. Write one question you still cannot answer, and ask it below."
        )

    # Follow-up chat
    st.divider()
    st.subheader("💬 Ask a follow-up")
    for m in s.chat:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    question = st.chat_input(f"Ask anything about {s.topic}...")
    if question:
        s.chat.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            with st.spinner("Searching..."):
                try:
                    res = ts(
                        f"{question} {s.topic} {s.weak} {branch_short} engineering "
                        f"{s.level} level {ex['learn']}",
                        max_results=3,
                        depth=lv["depth"],
                    )
                    reply = res.get("answer") or "I couldn't find a direct answer. Check the sources."
                    srcs = res.get("results", [])
                    if srcs:
                        reply += "\n\n**Sources:**\n" + "\n".join(
                            f"- [{x.get('title') or x.get('url')}]({x.get('url')})" for x in srcs
                        )
                except Exception as e:
                    reply = f"Sorry, I hit an error: {e}"
            st.markdown(reply)
        s.chat.append({"role": "assistant", "content": reply})

    st.divider()
    d1, d2 = st.columns(2)
    if d1.button("📚 New topic", width="stretch"):
        s.lesson = None
        s.chat = []
        go("subjects")
    if d2.button("🎯 Change exam / branch", width="stretch"):
        s.lesson = None
        s.chat = []
        go("goal")
