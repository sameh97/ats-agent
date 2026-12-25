from pathlib import Path

from pydantic import BaseModel, ConfigDict


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")  # a typo in the JSON fails loudly


class Basics(Strict):
    name: str
    headline: str
    location: str
    years_experience: int
    email: str | None = None
    phone: str | None = None
    linkedin: str | None = None


class Experience(Strict):
    company: str
    title: str
    start: str
    end: str | None = None
    bullets: list[str]


class Project(Strict):
    name: str
    description: str
    tech: list[str] = []


class Education(Strict):
    institution: str
    degree: str
    start: str
    end: str
    notes: str | None = None


class Certification(Strict):
    name: str
    issuer: str
    year: int


class Language(Strict):
    name: str
    level: str


class Preferences(Strict):
    target_titles: list[str] = []
    locations: list[str] = []
    remote_ok: bool = True


class Resume(Strict):
    basics: Basics
    skills: list[str]
    experience: list[Experience]
    projects: list[Project] = []
    education: list[Education] = []
    certifications: list[Certification] = []
    languages: list[Language] = []
    preferences: Preferences = Preferences()


def load_resume(path: Path) -> Resume:
    return Resume.model_validate_json(path.read_text(encoding="utf-8"))


def citable_items(r: Resume) -> dict[str, str]:
    """Every fact the agent may cite: ref -> exact text. This dict is the
    single source of truth for both the prompt and the verifier."""
    items: dict[str, str] = {}
    items["basics.years_experience"] = f"{r.basics.years_experience} years of experience"
    for i, skill in enumerate(r.skills):
        items[f"skills[{i}]"] = skill
    for i, e in enumerate(r.experience):
        items[f"experience[{i}].title"] = (
            f"{e.title} at {e.company} ({e.start} to {e.end or 'present'})"
        )
        for j, bullet in enumerate(e.bullets):
            items[f"experience[{i}].bullets[{j}]"] = bullet
    for i, p in enumerate(r.projects):
        items[f"projects[{i}]"] = f"{p.name}: {p.description} ({', '.join(p.tech)})"
    for i, c in enumerate(r.certifications):
        items[f"certifications[{i}]"] = f"{c.name}, {c.issuer} ({c.year})"
    for i, ed in enumerate(r.education):
        items[f"education[{i}]"] = f"{ed.degree}, {ed.institution} ({ed.start}-{ed.end})"
    for i, lang in enumerate(r.languages):
        items[f"languages[{i}]"] = f"{lang.name} ({lang.level})"
    return items
