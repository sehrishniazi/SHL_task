"""Build a curated catalog of the most important SHL assessments for the system prompt.

This module selects the ~100 most relevant assessments to include directly
in the LLM system prompt, keeping within token limits while covering the
most common use cases seen in the sample conversations.
"""

from .catalog import get_catalog

# Assessments that appear in sample conversations or are commonly needed
CURATED_NAMES = {
    # Personality
    "Occupational Personality Questionnaire OPQ32r",
    "OPQ Universal Competency Report 2.0",
    "OPQ Leadership Report",
    "OPQ MQ Sales Report",
    "OPQ Team Types & Leadership Styles Profile",
    "OPQ Team Types and Leadership Styles Report",
    "OPQ32r Sales Report",
    "Sales Transformation 2.0 - Individual Contributor",
    "Enterprise Leadership Report 1.0",
    "Enterprise Leadership Report 2.0",

    # Cognitive / Ability
    "SHL Verify Interactive G+",
    "SHL Verify Interactive – Numerical Reasoning",
    "SHL Verify Interactive – Verbal Reasoning",
    "SHL Verify Interactive – Inductive Reasoning",
    "Verify Numeracy",
    "Verify Verbal",
    "Verify Inductive",
    "Verify Deductive",
    "Verify Mechanical Comprehension",
    "Verify Physical Ability",

    # Knowledge & Skills - Programming
    "Core Java (Advanced Level) (New)",
    "Core Java (New)",
    "Java 8 (New)",
    "Spring (New)",
    "Python (New)",
    "C# Programming (New)",
    "C++ Programming (New)",
    "JavaScript (New)",
    "TypeScript (New)",
    "SQL (New)",
    "RESTful Web Services (New)",
    "Amazon Web Services (AWS) Development (New)",
    "Docker (New)",
    "Kubernetes (New)",
    "Angular 6 (New)",
    "React JS (New)",
    "Node.js (New)",
    "HTML5 (New)",
    "CSS3 (New)",
    "MongoDB (New)",
    "Microservices (New)",
    "Git (New)",
    "Jenkins (New)",
    "Terraform (New)",

    # Knowledge & Skills - Business
    "Financial Accounting (New)",
    "Basic Statistics (New)",
    "Business Communication (adaptive)",
    "Business Communications",
    "MS Excel (New)",
    "MS Word (New)",
    "Microsoft Excel 365 (New)",
    "Microsoft Word 365 (New)",
    "Microsoft Word 365 - Essentials (New)",
    "Microsoft PowerPoint 365 (New)",
    "Microsoft Outlook 365 (New)",

    # Knowledge & Skills - Domain
    "Medical Terminology (New)",
    "HIPAA (Security)",
    "Workplace Health and Safety (New)",
    "Linux Programming (General)",
    "Networking and Implementation (New)",

    # Simulations
    "Smart Interview Live Coding",
    "Contact Center Call Simulation (New)",
    "Customer Service Phone Simulation",
    "SVAR Spoken English (US) (New)",
    "SVAR Spoken English (UK) (New)",
    "Automata (New)",
    "Automata Pro (New)",
    "Automata - SQL (New)",

    # Personality & Safety
    "Dependability and Safety Instrument (DSI)",
    "Manufac. & Indust. - Safety & Dependability 8.0",
    "Entry Level Customer Serv - Retail & Contact Center",
    "Entry Level Customer Service (General) Solution",
    "Entry Level Cashier Solution",
    "Entry Level Sales Solution",
    "Entry Level Technical Support Solution",
    "Entry Level Hotel Front Desk Solution",

    # Competencies & SJT
    "Global Skills Assessment",
    "Global Skills Development Report",
    "Graduate Scenarios",
    "Assessment and Development Center Exercises",
    "Retail Sales and Service Simulation",

    # Common Reports
    "OPQ Personality Report",
    "OPQ 32r Individual Report",
    "OPQ 32r Manager Report",
    "Verify G+ Report",
    "Verify Numerical Reasoning Report",
    "Verify Verbal Reasoning Report",
    "Verify Inductive Reasoning Report",
}


def get_curated_catalog() -> list[dict]:
    """Return the curated list of important assessments."""
    catalog = get_catalog()
    curated = []
    seen_names = set()

    for item in catalog:
        if item["name"] in CURATED_NAMES and item["name"] not in seen_names:
            curated.append(item)
            seen_names.add(item["name"])

    return curated


def format_curated_for_prompt() -> str:
    """Format the curated catalog as a compact string for the system prompt."""
    items = get_curated_catalog()
    lines = []
    for item in items:
        codes = item.get("test_type_codes", [])
        duration = item.get("duration") or "N/A"
        lines.append(
            f"[{item['entity_id']}] {item['name']} | "
            f"Type: {'+'.join(codes)} | Duration: {duration} | "
            f"URL: {item['link']}"
        )
    return "\n".join(lines)
