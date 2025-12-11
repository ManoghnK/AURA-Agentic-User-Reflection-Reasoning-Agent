"""
AURA Backend API (FastAPI)
Provides endpoints expected by the Next.js frontend.

Endpoints:
 - GET  /health
 - POST /process-topic      -> { summary: str, questions: str[] }
 - POST /answer-question    -> { answer: str }
 - POST /generate-draft     -> { draft: str }
 - POST /refine-draft       -> { draft: str }

Notes:
 - NewsAPI and GitHub credentials can be passed via headers:
     X-NEWSAPI-KEY, X-GITHUB-TOKEN
 - This implementation is lightweight and avoids heavy model loads.
   It uses simple retrieval (when keys available) and templated questions.
"""

from typing import List, Optional
import logging
from fastapi import FastAPI, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import config
from modules.module2_content_retriever import ContentRetrieverEnhanced
from utils.colab_api_client import get_client
from modules.module1_topic_initializer import TopicInitializer
from modules.module3_semantic_analyzer import SemanticComplexityAnalyzerEnhanced
from modules.module4_reflection_generator import AdaptiveReflectionGeneratorEnhanced
from modules.module5_draft_generator import DraftPostGeneratorEnhanced
from modules.module6_refinement_engine import IterativeRefinementEngine


# ----------------------------------------------------------------------------
# Models
# ----------------------------------------------------------------------------

class ProcessTopicRequest(BaseModel):
    topic: str
    type: Optional[str] = None  # Post type
    session_id: Optional[str] = None
    url: Optional[str] = None
    github_repo: Optional[str] = None


class AnswerQuestionRequest(BaseModel):
    question: str


class FollowUpItem(BaseModel):
    question: str
    answer: str


class ReflectionItem(BaseModel):
    question: str
    answer: str
    follow_ups: List[FollowUpItem] = []


class GenerateDraftRequest(BaseModel):
    topic: str
    type: str
    reflections: Optional[List[ReflectionItem]] = None
    session_id: Optional[str] = None


class RefineDraftRequest(BaseModel):
    draft: str
    feedback: str


class SourceSummary(BaseModel):
    source: str
    title: Optional[str] = None
    url: Optional[str] = None
    summary: str


class ProcessTopicResponse(BaseModel):
    summary: str
    questions: List[str]
    session_id: Optional[str] = None
    source_summaries: Optional[List[SourceSummary]] = None


class AnswerResponse(BaseModel):
    answer: str


class DraftResponse(BaseModel):
    draft: str


# ----------------------------------------------------------------------------
# App
# ----------------------------------------------------------------------------

app = FastAPI(title="AURA API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------

def detect_followup_mode(text: str) -> bool:
    """Heuristic: detect if the provided text is likely a user answer instead of a topic.
    Do NOT treat URLs as answers.
    """
    t = (text or "").strip()
    # If it looks like a URL, it's a topic/link, not an answer
    import re
    if re.match(r"^(https?://)[^\s]+$", t, flags=re.I):
        return False

    words = t.split()
    # Long free-form text is more likely to be an answer
    if len(words) >= 25:
        return True
    lowered = t.lower()
    if any(p in lowered for p in [" i ", " we ", " my ", " our ", " because ", " for example ", " when i ", " in my "]):
        return True
    return False


# ----------------------------------------------------------------------------
# Logging setup
# ----------------------------------------------------------------------------

logger = logging.getLogger("aura.api")
if not logger.handlers:
    level = getattr(logging, (getattr(config, "LOG_LEVEL", "INFO") or "INFO").upper(), logging.INFO)
    logging.basicConfig(level=level, format="%(asctime)s %(levelname)s [%(name)s] %(message)s")
logger.info("AURA API initialized")


# ----------------------------------------------------------------------------
# In-memory session store (simple)
# ----------------------------------------------------------------------------

from uuid import uuid4

class Session:
    def __init__(self, topic: str, post_type: str):
        self.id = str(uuid4())
        self.topic = topic
        self.post_type = post_type
        self.summary: str = ""
        self.retrieved = None
        self.analysis = None
        self.rg = AdaptiveReflectionGeneratorEnhanced()  # uses Colab for compute if enabled
        self.current_index = 0
        self.followup_index = 0  # 0,1 per main question


SESSIONS: dict[str, Session] = {}


def generate_initial_questions(topic: str, post_type: str, count: int = 3) -> List[str]:
    pt = post_type or "AI Trend / News"
    base = []
    if pt == "AI Trend / News":
        base = [
            f"What aspect of '{topic}' are you most curious or excited about right now?",
            f"How do you see '{topic}' impacting people or teams in the next 6–12 months?",
            f"What’s one concern or misconception about '{topic}' you think is worth clarifying?",
        ]
    elif pt == "Career Learning":
        base = [
            f"What drew you to learn about '{topic}', and what was your goal?",
            f"What are 1–2 concrete takeaways from '{topic}' you can apply soon?",
            f"How did '{topic}' change the way you think or work?",
        ]
    elif pt == "Project Update":
        base = [
            f"What problem is your project around '{topic}' solving, and for whom?",
            f"What’s a technical or strategic decision you made and why?",
            f"What result, milestone, or next step are you most proud of?",
        ]
    else:  # Personal Insight or default
        base = [
            f"What recent moment or observation sparked your thoughts on '{topic}'?",
            f"What did you learn about yourself or others through this?",
            f"What’s one practical takeaway you’d share with your network?",
        ]
    return base[:count]


def _parse_questions(text: str, expected_count: int) -> List[str]:
    """Parse numbered questions from a generated block of text."""
    import re
    questions: List[str] = []
    lines = text.split('\n')
    current: List[str] = []
    for line in lines:
        line = line.strip()
        if re.match(r'^\d+[\.\)]\s+', line):
            if current:
                q = ' '.join(current).strip()
                if len(q) > 10:
                    questions.append(q)
            current = [re.sub(r'^\d+[\.\)]\s+', '', line)]
        elif line and current:
            current.append(line)
    if current:
        q = ' '.join(current).strip()
        if len(q) > 10:
            questions.append(q)
    return questions[:expected_count]


def _model_generate(prompt: str, task_type: str, fallback: List[str], expected_count: int) -> List[str]:
    """Try Colab model generation; fallback to provided list on failure."""
    try:
        if getattr(config, "USE_COLAB_API", False):
            client = get_client()
            logger.info(f"[model] Generating task=%s via Colab", task_type)
            text = client.generate(prompt, task_type=task_type)
            qs = _parse_questions(text, expected_count=expected_count)
            if qs:
                # Top-up if fewer than expected
                if len(qs) < expected_count:
                    logger.warning("[model] Returned %d < %d; topping up with fallback", len(qs), expected_count)
                    qs += fallback[len(qs):expected_count]
                logger.info("[model] Generation OK: %d items", len(qs))
                return qs[:expected_count]
            logger.warning("[model] Empty parse; using fallback")
    except Exception as e:
        logger.exception("[model] Generation failed; using fallback: %s", e)
    logger.info("[fallback] Using template generation for task=%s", task_type)
    return fallback[:expected_count]


def model_questions_for_topic(topic: str, post_type: str) -> List[str]:
    """Use model to generate initial questions; fallback to templates."""
    prompt = f"""<s>[INST] You are an expert at creating thoughtful reflection questions for LinkedIn posts.\n\nTASK: Generate 3 reflection questions about \"{topic}\" for a {post_type} post.\n\nREQUIREMENTS:\n1. Questions should be personalized and context-aware\n2. Elicit authentic opinions and experiences\n3. Be conversational and natural\n4. Number each question (1., 2., 3.)\n5. Generate EXACTLY 3 questions\n\nDO NOT include any preamble. ONLY output the numbered questions.\n\nGenerate 3 questions: [/INST]\n"""
    base = generate_initial_questions(topic, post_type, 3)
    return _model_generate(prompt, 'questions', base, expected_count=3)


def model_followups_for_answer(answer: str) -> List[str]:
    """Use model to generate 2 follow-up questions based on a user's answer; fallback to static prompts."""
    prompt = f"""<s>[INST] You are an expert at asking insightful follow-up questions.\n\nUSER'S ANSWER:\n{answer}\n\nTASK: Generate 2 follow-up questions that:\n1. Build on specific points in the answer\n2. Encourage deeper thinking\n3. Help clarify or expand interesting ideas\n4. Are natural and conversational\n5. Are numbered (1., 2.)\n\nDO NOT include any preamble. ONLY output the numbered questions.\n\nGenerate exactly 2 follow-up questions: [/INST]\n"""
    fallback = [
        "Can you share a quick example or moment that illustrates that?",
        "What influenced that perspective, and how might it change over time?",
    ]
    return _model_generate(prompt, 'followups', fallback, expected_count=2)


def build_summary(topic: str, post_type: str, news_key: str, gh_token: str) -> str:
    pt = post_type or "AI Trend / News"
    # Try light retrieval for AI Trend / News; otherwise return a generic summary
    if pt == "AI Trend / News":
        try:
            retriever = ContentRetrieverEnhanced(newsapi_key=news_key or config.NEWSAPI_KEY, github_token=gh_token or config.GITHUB_TOKEN)
            data = retriever.retrieve_for_topic(topic=topic, post_type=pt, max_per_source=2)
            ctx = data.get("context_summary") or "No external context retrieved"
            return f"Summary for '{topic}':\n{ctx}"
        except Exception:
            pass

    if pt == "Career Learning":
        return f"Summary for '{topic}': We'll capture your key takeaways and lessons learned, then shape a practical, reflective post."
    if pt == "Project Update":
        return f"Summary for '{topic}': We'll outline the problem, decisions, and impact, with a concise update your network can follow."
    if pt == "Personal Insight":
        return f"Summary for '{topic}': We'll turn your raw thoughts into a clear, authentic insight with one actionable takeaway."
    return f"Summary for '{topic}'."


# ----------------------------------------------------------------------------
# Routes
# ----------------------------------------------------------------------------

@app.get("/health")
def health():
    status = {
        "status": "ok",
        "host": config.HOST,
        "port": config.PORT,
        "use_colab_api": getattr(config, "USE_COLAB_API", False),
    }
    logger.info("/health -> %s", status)
    return status


@app.post("/process-topic", response_model=ProcessTopicResponse)
def process_topic(
    payload: ProcessTopicRequest,
    x_newsapi_key: Optional[str] = Header(default=None, alias="X-NEWSAPI-KEY"),
    x_github_token: Optional[str] = Header(default=None, alias="X-GITHUB-TOKEN"),
):
    topic = (payload.topic or "").strip()
    post_type = (payload.type or "").strip() or "AI Trend / News"
    sess_id = (payload.session_id or "").strip() or None
    url = (payload.url or "").strip() or None
    github_repo = (payload.github_repo or "").strip() or None

    if not topic:
        return ProcessTopicResponse(summary="", questions=[], session_id=sess_id)

    # If this looks like an answer and we have a session, use Module 4 statefully for follow-ups
    if detect_followup_mode(topic) and sess_id and sess_id in SESSIONS:
        sess = SESSIONS[sess_id]
        logger.info("/process-topic: (session=%s) answer-like -> follow-ups for q=%d fu=%d", sess_id, sess.current_index + 1, sess.followup_index)

        # If first answer to a main question
        if sess.followup_index == 0 and sess.current_index < len(sess.rg.reflection_history):
            sess.rg.add_answer(sess.current_index, topic)
            fqs = sess.rg.generate_follow_up_questions(sess.current_index, num_follow_ups=2)
            # Ask follow-up 1
            if fqs:
                sess.followup_index = 1
                return ProcessTopicResponse(summary="", questions=[fqs[0]], session_id=sess.id)

        # If answering follow-up 1
        if sess.followup_index == 1:
            sess.rg.add_followup_answer(sess.current_index, 0, topic)
            # Ask follow-up 2
            fu_list = sess.rg.reflection_history[sess.current_index].get('follow_ups', [])
            if fu_list and len(fu_list) >= 2 and fu_list[1].get('question'):
                sess.followup_index = 2
                return ProcessTopicResponse(summary="", questions=[fu_list[1]['question']], session_id=sess.id)

        # If answering follow-up 2 -> move to next main question or finish
        if sess.followup_index == 2:
            sess.rg.add_followup_answer(sess.current_index, 1, topic)
            sess.current_index += 1
            sess.followup_index = 0
            if sess.current_index < len(sess.rg.reflection_history):
                next_q = sess.rg.reflection_history[sess.current_index]['question']
                return ProcessTopicResponse(summary="", questions=[next_q], session_id=sess.id)
            # No more questions
            return ProcessTopicResponse(summary="", questions=[], session_id=sess.id)

        # Fallback if something out of sync
        logger.warning("/process-topic: (session=%s) out-of-sync; falling back follow-ups", sess_id)
        fqs = model_followups_for_answer(topic)
        return ProcessTopicResponse(summary="", questions=fqs[:1], session_id=sess.id)

    # Initial topic -> create session and run modules 1-4
    if not sess_id:
        ti = TopicInitializer()
        try:
            ti.initialize(post_type=post_type, topic=topic)
        except Exception as e:
            logger.exception("/process-topic: topic initialization failed: %s", e)
            return ProcessTopicResponse(summary="", questions=[])

        sess = Session(topic=topic, post_type=post_type)
        SESSIONS[sess.id] = sess
        sess_id = sess.id

        # Module 2: retrieve context (with safe fallback)
        sess.retrieved = ContentRetrieverEnhanced(
            newsapi_key=x_newsapi_key or config.NEWSAPI_KEY,
            github_token=x_github_token or config.GITHUB_TOKEN,
            use_abstractive=True,
        )
        try:
            retrieved = sess.retrieved.retrieve_for_topic(
                topic=topic,
                post_type=post_type,
                max_per_source=2,
                url=url if post_type in ("Career Learning", "Project Update") else None,
                github_repo=github_repo if post_type == "Project Update" else None,
            )
        except Exception as e:
            logger.exception("/process-topic: retrieval failed: %s", e)
            retrieved = {}
        # Ensure a non-empty summary for the UI
        sess.summary = (
            (retrieved.get('context_summary') if isinstance(retrieved, dict) else None)
            or build_summary(topic, post_type, x_newsapi_key or "", x_github_token or "")
        )

        # Module 3: analysis (retained logic; still returns 3)
        analyzer = SemanticComplexityAnalyzerEnhanced()
        sess.analysis = analyzer.calculate_complexity_score(topic=topic, post_type=post_type, retrieved_content=retrieved)

        # Module 4: generate initial questions (compute offloaded via Colab inside the module)
        initial_qs = sess.rg.generate_initial_questions(
            topic=topic,
            post_type=post_type,
            complexity_analysis=sess.analysis or {},
            retrieved_content=retrieved
        )
        # Enforce exactly 3
        if len(initial_qs) < 3:
            logger.warning("/process-topic: model returned %d initial; topping to 3", len(initial_qs))
            initial_qs += generate_initial_questions(topic, post_type, 3)[len(initial_qs):]
        initial_qs = initial_qs[:3]

        logger.info("/process-topic (initial): session=%s questions=%d", sess.id, len(initial_qs))
        source_summaries = []
        try:
            source_summaries = retrieved.get('item_summaries', []) if isinstance(retrieved, dict) else []
        except Exception:
            source_summaries = []
        return ProcessTopicResponse(summary=sess.summary, questions=initial_qs, session_id=sess.id, source_summaries=source_summaries)

    # If answer-like but no session -> stateless follow-ups (legacy flow)
    if detect_followup_mode(topic):
        logger.info("/process-topic: stateless follow-ups (no session)")
        fqs = model_followups_for_answer(topic)
        return ProcessTopicResponse(summary="", questions=fqs[:1], session_id=None)

    # If topic with provided session_id (rare), just return initial questions using module 4 again
    logger.info("/process-topic: topic with session provided; generating questions statelessly")
    qs = model_questions_for_topic(topic, post_type)
    return ProcessTopicResponse(summary=build_summary(topic, post_type, x_newsapi_key or "", x_github_token or ""), questions=qs, session_id=sess_id)


@app.post("/answer-question", response_model=AnswerResponse)
def answer_question(payload: AnswerQuestionRequest):
    # Minimal echo/acknowledgment for free-form chat path
    q = (payload.question or "").strip()
    if not q:
        return AnswerResponse(answer="Could you share a bit more?")
    logger.info("/answer-question: echo path used")
    return AnswerResponse(
        answer=(
            "Thanks for the prompt. I can help explore angles, outline ideas, or craft a post when you're ready."
        )
    )


@app.post("/generate-draft", response_model=DraftResponse)
def generate_draft(payload: GenerateDraftRequest):
    topic = payload.topic.strip()
    post_type = payload.type.strip() if payload.type else "AI Trend / News"
    reflections = payload.reflections or []

    # Build reflection context for prompts
    reflection_text = ""
    total_fu = 0
    if reflections:
        lines = []
        for i, item in enumerate(reflections, 1):
            q = item.question.strip() if item.question else ""
            a = item.answer.strip() if item.answer else ""
            lines.append(f"Q{i}: {q}")
            if a:
                lines.append(f"A: {a}")
            for j, fu in enumerate(item.follow_ups or [], 1):
                fq = (fu.question or "").strip()
                fa = (fu.answer or "").strip()
                lines.append(f"  Follow-up {i}.{j}: {fq}")
                if fa:
                    lines.append(f"  Answer: {fa}")
                total_fu += 1
        reflection_text = "\n".join(lines)

    logger.info("/generate-draft: topic=%s type=%s reflections=%d followups=%d", topic, post_type, len(reflections), total_fu)

    # Try Module 5 (finetuned via Colab) for draft generation; fallback to template
    if getattr(config, "USE_COLAB_API", False):
        try:
            # Prefer session reflections if available
            rh_struct = []
            if payload.session_id and payload.session_id in SESSIONS:
                sess = SESSIONS[payload.session_id]
                rh_struct = sess.rg.get_all_answers()
            elif reflections:
                # Map Pydantic items to dicts expected by Module 5
                rh_struct = [
                    {
                        'question': r.question,
                        'answer': r.answer,
                        'follow_ups': [{'question': fu.question, 'answer': fu.answer} for fu in (r.follow_ups or [])]
                    }
                    for r in reflections
                ]

            gen = DraftPostGeneratorEnhanced(use_finetuned=True)
            generated = gen.generate_draft(
                topic=topic,
                post_type=post_type,
                reflection_history=rh_struct,
                retrieved_content=None,
                user_background=None,
                target_length="medium"
            )
            limited = _limit_hashtags(generated, max_tags=5)
            logger.info("/generate-draft: Module 5 (Colab finetuned) path used")
            return DraftResponse(draft=limited)
        except Exception:
            logger.exception("/generate-draft: Module 5 failed; using fallback")

    # Fallback template
    intro = {
        "AI Trend / News": f"Here are some reflections on {topic}—why it matters now, and how it might evolve soon.",
        "Career Learning": f"Recently, I spent time learning about {topic}. A few practical takeaways stood out:",
        "Project Update": f"Quick update on my project around {topic}: progress, decisions, and next steps.",
        "Personal Insight": f"A personal reflection on {topic}: what it revealed and how I'm acting on it.",
    }.get(post_type, f"Thoughts on {topic}.")
    bullets = [
        "• One key idea I’m exploring and why it matters",
        "• A concrete example or decision point that shaped my view",
        "• What I’m trying next—and an invitation to share your perspective",
    ]
    outro = {
        "AI Trend / News": "Curious how others see this trend unfolding—what are you watching?",
        "Career Learning": "If you've studied this too, what helped your learning curve the most?",
        "Project Update": "Open to feedback—what would you prioritize next?",
        "Personal Insight": "Would love to hear if this resonates or challenges your experience.",
    }.get(post_type, "What would you add or challenge?")
    # Lightly incorporate reflections if available (fallback)
    extra = ""
    if reflections:
        main_answers = [r.answer for r in reflections if getattr(r, 'answer', None)]
        if main_answers:
            extra = "\n\nBased on my reflections: " + "; ".join([a.strip()[:120] for a in main_answers[:2]])

    draft = f"{intro}\n\n{bullets[0]}\n{bullets[1]}\n{bullets[2]}{extra}\n\n{outro}\n\n#LinkedIn #Learning #AI #Reflection"
    limited = _limit_hashtags(draft, max_tags=5)
    logger.info("/generate-draft: fallback path used")
    return DraftResponse(draft=limited)


@app.post("/refine-draft", response_model=DraftResponse)
def refine_draft(payload: RefineDraftRequest):
    draft = (payload.draft or "").strip()
    feedback = (payload.feedback or "").lower().strip()

    if not draft:
        return DraftResponse(draft="")

    # Try Module 6 (finetuned via Colab) for refinement; fallback to simple transforms
    if getattr(config, "USE_COLAB_API", False):
        try:
            refiner = IterativeRefinementEngine(use_finetuned=True)
            refined_out = refiner.refine_draft(draft, payload.feedback)
            limited = _limit_hashtags(refined_out, max_tags=5)
            logger.info("/refine-draft: Module 6 (Colab finetuned) path used")
            return DraftResponse(draft=limited)
        except Exception:
            logger.exception("/refine-draft: Module 6 failed; using fallback")

    # Fallback simple transforms
    refined = draft
    if "shorter" in feedback:
        lines = [l for l in draft.splitlines() if l.strip()]
        refined = "\n".join(lines[:3])
    elif "longer" in feedback:
        refined = draft + "\n\n(Added detail) A bit more context on the decisions and trade-offs behind this."
    elif "professional" in feedback:
        refined = draft.replace("I'm", "I am").replace("It's", "It is").replace("don’t", "do not")
    elif "casual" in feedback:
        refined = draft.replace("It is", "It's").replace("do not", "don't") + "\n\nThanks for reading!"
    else:
        refined = draft + f"\n\n(Refined) Addressed feedback: {payload.feedback}"

    refined = refined.strip()
    limited = _limit_hashtags(refined, max_tags=5)
    logger.info("/refine-draft: fallback path used")
    return DraftResponse(draft=limited)


# ----------------------------------------------------------------------------
# Utilities
# ----------------------------------------------------------------------------

def _limit_hashtags(text: str, max_tags: int = 5) -> str:
    """Limit number of hashtags in the output to max_tags (keeps first found)."""
    import re
    tags = re.findall(r"#[A-Za-z0-9_]+", text)
    if len(tags) <= max_tags:
        return text
    # Keep first max_tags unique in order; remove others
    seen = set()
    kept = []
    for t in tags:
        if t.lower() not in seen:
            kept.append(t)
            seen.add(t.lower())
        if len(kept) >= max_tags:
            break
    # Replace all hashtags section at the end if present, else remove extras from body
    # Simple approach: strip all hashtags then append the kept ones as a single line
    stripped = re.sub(r"\s*#[A-Za-z0-9_]+", "", text)
    kept_line = " ".join(kept)
    return stripped.strip() + "\n\n" + kept_line


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=config.HOST, port=config.PORT)
