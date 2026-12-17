"""Read-only PHR research snapshot. No changes to market, FA or TA engines."""
from pathlib import Path
ROOT = Path(__file__).resolve().parent / "research_phr_snapshot"

def render(st, code, part):
    if str(code).strip().upper() != "PHR":
        return False
    if part not in ("summary", "detail"):
        raise ValueError("Unknown PHR research section")
    st.html((ROOT / (part + ".html")).read_text(encoding="utf-8"))
    return True
