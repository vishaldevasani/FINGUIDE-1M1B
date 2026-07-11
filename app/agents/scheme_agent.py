"""
Government Scheme Agent.

Maintains a small curated lookup of well-known Indian government
financial-inclusion schemes, filtered by user profile. In production
this lookup would be refreshed from official portals (myscheme.gov.in,
RBI, NPCI) and merged with the RAG knowledge base for citations — the
structure here is built so that swap-in is a data change, not a code
change.
"""

_SCHEME_CATALOG = [
    {
        "name": "Pradhan Mantri Jan Dhan Yojana (PMJDY)",
        "for": ["student", "farmer", "women", "senior_citizen", "general"],
        "summary": "Zero-balance bank account with RuPay debit card, accident insurance, and overdraft facility.",
    },
    {
        "name": "Sukanya Samriddhi Yojana",
        "for": ["women"],
        "summary": "High-interest savings scheme for a girl child's education and marriage expenses.",
    },
    {
        "name": "Pradhan Mantri Mudra Yojana (MUDRA)",
        "for": ["small_business", "msme"],
        "summary": "Collateral-free loans up to ₹10 lakh for micro and small business owners.",
    },
    {
        "name": "Atal Pension Yojana",
        "for": ["general", "senior_citizen"],
        "summary": "Guaranteed monthly pension scheme for unorganised-sector workers.",
    },
    {
        "name": "PM Kisan Samman Nidhi",
        "for": ["farmer"],
        "summary": "Direct income support of ₹6,000/year paid in installments to eligible farmer families.",
    },
    {
        "name": "Stand-Up India Scheme",
        "for": ["women", "msme", "small_business"],
        "summary": "Bank loans between ₹10 lakh and ₹1 crore for SC/ST and women entrepreneurs.",
    },
    {
        "name": "National Pension System (NPS) - Senior Citizen top-up",
        "for": ["senior_citizen"],
        "summary": "Voluntary, market-linked retirement savings with tax benefits under Section 80CCD.",
    },
    {
        "name": "PM Vidyalaxmi / Education Loan Interest Subsidy",
        "for": ["student"],
        "summary": "Interest subsidy on education loans for students from economically weaker sections.",
    },
]


def get_schemes_for_profile(profile: str) -> list[dict]:
    """Return schemes relevant to a given profile tag (student, farmer, women, etc.)."""
    profile = profile.lower().strip()
    matches = [s for s in _SCHEME_CATALOG if profile in s["for"]]
    return matches or [s for s in _SCHEME_CATALOG if "general" in s["for"]]
