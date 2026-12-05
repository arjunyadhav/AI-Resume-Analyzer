"""Explainable, deterministic résumé and job description analysis."""
import math
import re
import unicodedata
from collections import Counter

SKILLS = {
    "Python": ("python",), "SQL": ("sql", "structured query language"), "R": ("r programming", "r language"),
    "Java": ("java",), "JavaScript": ("javascript", "js"), "TypeScript": ("typescript",),
    "C++": ("c++",), "C#": ("c#", "c sharp"), "Go": ("golang", "go programming"), "Rust": ("rust",),
    "React": ("react", "react.js", "reactjs"), "Next.js": ("next.js", "nextjs"), "Vue": ("vue", "vue.js", "vuejs"),
    "Node.js": ("node.js", "nodejs", "node js"), "HTML": ("html", "html5"), "CSS": ("css", "css3"),
    "Tailwind CSS": ("tailwind", "tailwind css"), "FastAPI": ("fastapi", "fast api"),
    "Django": ("django",), "Flask": ("flask",), "Spring Boot": ("spring boot",),
    "REST APIs": ("rest api", "rest apis", "restful", "rest"), "GraphQL": ("graphql",),
    "Git": ("git", "version control"), "CI/CD": ("ci/cd", "continuous integration", "github actions"),
    "Docker": ("docker",), "Kubernetes": ("kubernetes", "k8s"), "Terraform": ("terraform",),
    "Linux": ("linux",), "AWS": ("aws", "amazon web services"), "Azure": ("azure",),
    "Google Cloud": ("google cloud", "gcp"), "PostgreSQL": ("postgresql", "postgres"),
    "MySQL": ("mysql",), "MongoDB": ("mongodb",), "Redis": ("redis",), "Snowflake": ("snowflake",),
    "Machine learning": ("machine learning", "ml"), "Deep learning": ("deep learning",),
    "NLP": ("natural language processing", "nlp"), "LLMs": ("large language model", "large language models", "llm", "llms"),
    "Generative AI": ("generative ai", "gen ai", "genai"), "RAG": ("retrieval augmented generation", "rag"),
    "Computer vision": ("computer vision",), "Prompt engineering": ("prompt engineering",),
    "PyTorch": ("pytorch",), "TensorFlow": ("tensorflow",), "scikit-learn": ("scikit-learn", "sklearn", "scikit learn"),
    "pandas": ("pandas",), "NumPy": ("numpy",), "Matplotlib": ("matplotlib",), "Seaborn": ("seaborn",),
    "Regression": ("regression", "regressions"), "Classification": ("classification",),
    "Model evaluation": ("model evaluation", "model performance", "cross validation"),
    "Statistics": ("statistics", "statistical analysis"), "Data analysis": ("data analysis", "data analytics", "eda", "exploratory data analysis"),
    "Data visualization": ("data visualization", "data visualisation"), "ETL": ("etl", "data pipelines"),
    "Excel": ("excel", "microsoft excel"), "Tableau": ("tableau",), "Power BI": ("power bi", "powerbi"),
    "Apache Spark": ("apache spark", "pyspark", "spark"), "Databricks": ("databricks",),
    "Airflow": ("airflow",), "Kafka": ("kafka",), "dbt": ("dbt",),
    "Automated testing": ("automated testing", "test automation", "unit testing", "pytest", "jest"),
    "Agile": ("agile", "scrum"), "Figma": ("figma",), "UX research": ("ux research", "user research"),
    "Project management": ("project management",), "Stakeholder management": ("stakeholder management",),
    "Cybersecurity": ("cybersecurity", "cyber security", "information security"),
    "Accounting": ("accounting",), "Financial modeling": ("financial modeling", "financial modelling"),
    "CRM": ("crm", "customer relationship management"), "Salesforce": ("salesforce",), "SEO": ("seo", "search engine optimization"),
}
HEADINGS = {
    "Summary": ("professional summary", "career summary", "profile", "about me", "summary", "objective"),
    "Skills": ("skills", "technical skills", "core skills", "core competencies", "technologies"),
    "Experience": ("experience", "work experience", "professional experience", "internship", "internships", "employment"),
    "Education": ("education", "academic background", "qualifications", "academic qualifications"),
    "Projects": ("projects", "technical projects", "selected projects", "academic projects"),
    "Certifications": ("certifications", "certificates", "courses & training"),
}
STOP = set("""a an and are as at be by can for from has have in is it of on or our that the their to was were
will with work working you your we they this using use role about looking ability including experience
skills required preferred strong good team responsibilities qualifications candidate years year plus""".split())
PREFERRED = re.compile(r"\b(preferred|nice to have|desirable|bonus|optional|a plus)\b")
REQUIRED = re.compile(r"\b(required|must have|minimum|essential|requirements|qualifications)\b")
EMAIL = re.compile(r"[A-Z0-9._%+\-]+@[A-Z0-9.\-]+\.[A-Z]{2,}", re.I)
PHONE = re.compile(r"(?<!\w)(?:\+?\d[\d ().\-]{7,}\d)(?!\w)")
ACTION = re.compile(r"^(?:[•●▪*\-–]\s*)?(?:built|led|implemented|designed|created|developed|delivered|managed|improved|"
                    r"reduced|increased|automated|analyzed|analysed|configured|deployed|tested|trained|launched|evaluated|"
                    r"supported|integrated|coordinated|maintained|documented|optimized|optimised|conducted)\b", re.I)
MEASURABLE = re.compile(r"\b\d+(?:[.,]\d+)?\s*(?:%|x\b|hours?\b|minutes?\b|users?\b|projects?\b|rows?\b|"
                        r"developers?\b|people\b|clients?\b|samples?\b|records?\b|models?\b|seconds?\b|tasks?\b)"
                        r"|\b(?:two|three|four|five|six|seven|eight|nine|ten)[ -](?:person|member)\b", re.I)


def normalize(text):
    return unicodedata.normalize("NFKC", text).lower().translate(str.maketrans("–—‑", "---"))


PATTERNS = {
    skill: re.compile(r"(?<![\w+#])(?:" + "|".join(re.escape(term) for term in aliases) + r")(?![\w+#])")
    for skill, aliases in SKILLS.items()
}


def detect_skills(text):
    normalized = normalize(text)
    return [skill for skill, pattern in PATTERNS.items() if pattern.search(normalized)]


def tokenize(text):
    text = EMAIL.sub(" ", normalize(text))
    result = []
    for token in re.findall(r"[a-z][a-z0-9+#.-]*", text):
        token = token.strip(".-")
        if len(token) > 2 and token not in STOP:
            if len(token) > 4 and token.endswith("s") and not token.endswith(("ss", "us", "is")):
                token = token[:-1]
            result.append(token)
    return result


def text_similarity(resume, description):
    left, right = Counter(tokenize(resume)), Counter(tokenize(description))
    weighted_left = {word: 1 + math.log(count) for word, count in left.items()}
    weighted_right = {word: 1 + math.log(count) for word, count in right.items()}
    dot = sum(value * weighted_right.get(word, 0) for word, value in weighted_left.items())
    norms = math.sqrt(sum(x*x for x in weighted_left.values()) * sum(x*x for x in weighted_right.values()))
    return round(100 * dot / norms) if norms else 0


def job_profile(description):
    levels = {}
    preferred_block = False
    for line in normalize(description).splitlines():
        preferred = bool(PREFERRED.search(line))
        required = bool(REQUIRED.search(line))
        if len(line.strip()) <= 65 and (line.rstrip().endswith(":") or not detect_skills(line)):
            if preferred or required:
                preferred_block = preferred and not required
        for clause in re.split(r"[;|]|(?<=[.!?])\s+", line):
            is_preferred = bool(PREFERRED.search(clause)) or (preferred_block and not REQUIRED.search(clause))
            weight = 1 if is_preferred else 2
            for skill in detect_skills(clause):
                levels[skill] = max(levels.get(skill, 0), weight)
    return levels


def analyze(text, meta, job_description):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    section_names = {
        alias: section for section, aliases in HEADINGS.items() for alias in aliases
    }
    sections = set()
    for line in lines:
        heading = normalize(line).strip(" •:-–")
        candidate = heading.split(":", 1)[0].strip()
        if candidate in section_names:
            sections.add(section_names[candidate])
    skills = detect_skills(text)
    actions = sum(bool(ACTION.search(line)) for line in lines)
    metrics = sum(bool(MEASURABLE.search(line)) for line in lines)
    contact_lines = "\n".join(lines[:12])
    email = bool(EMAIL.search(contact_lines))
    phone = any(10 <= len(re.sub(r"\D", "", match.group())) <= 15 for match in PHONE.finditer(contact_lines))
    link = bool(re.search(r"(?:linkedin\.com|github\.com|https?://)", contact_lines, re.I))
    words = len(text.split())
    density = sum(str.isalpha(char) for char in text) / max(1, len(text))
    long_lines = sum(len(line) > 220 for line in lines)
    readable = int(100 * density >= 45)
    length_fit = int(140 <= words <= 1200)

    def check(name, points, maximum, detail):
        return {"name": name, "points": points, "maximum": maximum, "detail": detail}

    checks = [
        check("Standard sections", sum(5 for name in ("Education", "Skills", "Summary") if name in sections)
              + 10 * int(bool({"Experience", "Projects"} & sections)), 25,
              ", ".join(sorted(sections)) or "No conventional headings recognized"),
        check("Contact information", 8*email + 5*phone + 2*link, 15,
              ", ".join(label for found, label in [(email, "Email"), (phone, "Phone"), (link, "Professional link")] if found)
              or "No contact markers detected near the top"),
        check("Skills evidence", min(20, len(skills)*4), 20, f"{len(skills)} recognizable skills found"),
        check("Achievement detail", min(10, 2*actions) + min(10, 5*metrics), 20,
              f"{actions} action-led lines and {metrics} lines with measurable evidence"),
        check("Text and layout", 8*readable + 6*length_fit + 3*int(long_lines <= max(2, len(lines)//5))
              + 3*int(not meta["has_tables"]), 20, f"{words} words extracted in {len(lines)} lines"),
    ]

    recommendations = []
    def recommend(priority, title, detail):
        recommendations.append({"priority": priority, "title": title, "detail": detail})

    job = None
    if job_description.strip():
        levels = job_profile(job_description)
        found = [skill for skill in levels if skill in skills]
        gaps = sorted((skill for skill in levels if skill not in skills), key=lambda s: (-levels[s], s.lower()))
        lexical = text_similarity(text, job_description)
        coverage = round(100 * sum(levels[skill] for skill in found) / sum(levels.values())) if levels else None
        job = {
            "score": round(0.8*coverage + 0.2*lexical) if coverage is not None else lexical,
            "skill_coverage": coverage, "language_overlap": lexical, "matched_skills": sorted(found),
            "gaps": [{"skill": skill, "importance": "Core" if levels[skill] == 2 else "Preferred"} for skill in gaps],
        }
        core_gaps = [skill for skill in gaps if levels[skill] == 2]
        if core_gaps:
            recommend("High", "Address core skill gaps", "Review " + ", ".join(core_gaps[:5]) +
                      ". Add real examples where you have experience, or build a project to learn a missing skill.")
        if found:
            recommend("Medium", "Show matched skills in context", "Use a project or experience bullet to show how you applied " +
                      ", ".join(found[:4]) + " and what you accomplished.")

    if not email or not phone:
        recommend("High", "Make contact details easy to find", "Place a professional email and phone number in the main text near your name.")
    missing = [section for section in ("Skills", "Education") if section not in sections]
    if not {"Experience", "Projects"} & sections:
        missing.append("Experience or Projects")
    if missing:
        recommend("High", "Use standard section headings", "Add clear headings for " + ", ".join(missing) + ".")
    if metrics < 2:
        recommend("High", "Describe measurable outcomes", "Add results you can verify, such as test-set recall, dataset size, team size, or time saved.")
    if actions < 5:
        recommend("Medium", "Lead bullets with actions", "Begin relevant bullets with verbs such as Built, Evaluated, or Improved, followed by the method and result.")
    if not length_fit:
        recommend("Medium", "Review résumé length", "Add detail about relevant work if the résumé is sparse. Trim older or repetitive content if it is long.")
    if meta["has_tables"] or long_lines > max(2, len(lines)//5):
        recommend("Medium", "Check the extracted reading order", "Use a single-column layout with clear headings and short bullets, then re-export and check the extracted text.")
    if not link:
        recommend("Low", "Add a professional link", "Include an accessible portfolio, LinkedIn profile, or GitHub profile when it helps demonstrate your work.")
    if not recommendations:
        recommend("Low", "Prioritize the strongest evidence", "Keep your most relevant accomplishment near the top and verify that links open before applying.")

    rank = {"High": 0, "Medium": 1, "Low": 2}
    return {"ats_score": sum(check["points"] for check in checks), "checks": checks, "skills": sorted(skills),
            "job": job, "recommendations": sorted(recommendations, key=lambda item: rank[item["priority"]]),
            "document": {**meta, "words": words}}

