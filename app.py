import streamlit as st
import requests
import json
import re
from datetime import date
from pathlib import Path

st.set_page_config(page_title="Research Agent", page_icon="[R]", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
  html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
  .stApp { background-color: #08080f; color: #e8e4d9; }
  section[data-testid="stSidebar"] { background-color: #0b0b18 !important; border-right: 1px solid #1a1a2e !important; }
  section[data-testid="stSidebar"] * { color: #e8e4d9 !important; }
  .paper-card { background:#0f0f1e; border:1px solid #1c1c30; border-radius:12px; padding:20px; margin-bottom:12px; }
  .paper-card:hover { border-color:#6c63ff44; }
  .paper-title { font-size:15px; font-weight:600; color:#edeaff; margin-bottom:4px; line-height:1.45; }
  .paper-authors { font-size:12px; color:#524e6a; margin-bottom:8px; }
  .paper-abstract { font-size:12px; color:#4e4a62; line-height:1.65; margin-bottom:12px; }
  .badge { display:inline-block; padding:2px 10px; border-radius:20px; font-size:10px; margin-right:5px; margin-bottom:4px; }
  .badge-year   { background:#13132a; border:1px solid #20204a; color:#a78bfa; }
  .badge-venue  { background:#13132a; border:1px solid #20204a; color:#6a6690; }
  .badge-source { background:#0c1a10; border:1px solid #182e1e; color:#52a870; }
  .badge-cite   { background:#1a1608; border:1px solid #302a0e; color:#b09030; }
  .badge-topic  { background:#1a0e2a; border:1px solid #2e1a45; color:#c084fc; }
  .badge-link   { background:#0c1420; border:1px solid #162030; color:#4878a0; }
  .source-pill  { display:inline-block; padding:3px 12px; background:#0b1810; border:1px solid #1a3020; border-radius:20px; font-size:12px; color:#5aaa7a; margin-right:6px; margin-bottom:6px; }
  .info-box     { background:#0f0f1e; border:1px solid #1c1c30; border-radius:10px; padding:14px 18px; margin-bottom:16px; font-size:13px; }
  h1,h2,h3 { color:#f0ecff !important; }
  .stTextInput>div>div>input { background-color:#0b0b18 !important; border:1px solid #252540 !important; color:#e8e4d9 !important; border-radius:8px !important; }
  .stButton>button { background:linear-gradient(135deg,#6c63ff,#8b7cf6) !important; color:white !important; border:none !important; border-radius:8px !important; font-weight:600 !important; }
  hr { border-color:#1a1a2e !important; }
  .stProgress > div > div { background-color: #6c63ff !important; }
</style>
""", unsafe_allow_html=True)

# ── API functions ──────────────────────────────────────────────────────────────

def search_semantic_scholar(query: str, limit: int = 8) -> list:
    """Search Semantic Scholar — covers ACS, Nature, IEEE, Springer, Elsevier, etc."""
    try:
        url = "https://api.semanticscholar.org/graph/v1/paper/search"
        params = {
            "query": query,
            "limit": limit,
            "fields": "title,authors,year,abstract,citationCount,externalIds,venue,openAccessPdf,url"
        }
        r = requests.get(url, params=params, timeout=10)
        r.raise_for_status()
        papers = []
        for p in r.json().get("data", []):
            authors = [a.get("name", "") for a in (p.get("authors") or [])[:4]]
            doi = (p.get("externalIds") or {}).get("DOI")
            url_out = f"https://doi.org/{doi}" if doi else p.get("url", "")
            papers.append({
                "title":     p.get("title", ""),
                "authors":   authors,
                "year":      p.get("year"),
                "abstract":  p.get("abstract", ""),
                "url":       url_out,
                "source":    "Semantic Scholar",
                "venue":     p.get("venue", ""),
                "citations": p.get("citationCount"),
                "relevantTo": query,
            })
        return papers
    except Exception as e:
        return []


def search_openalex(query: str, limit: int = 8) -> list:
    """Search OpenAlex — 250M+ papers from all major publishers."""
    try:
        url = "https://api.openalex.org/works"
        params = {
            "search": query,
            "per-page": limit,
            "select": "title,authorships,publication_year,abstract_inverted_index,cited_by_count,primary_location,doi,id",
            "mailto": "research-agent@app.com",  # polite pool = faster responses
        }
        r = requests.get(url, params=params, timeout=10)
        r.raise_for_status()
        papers = []
        for p in r.json().get("results", []):
            # Reconstruct abstract from inverted index
            abstract = ""
            inv = p.get("abstract_inverted_index") or {}
            if inv:
                words = [""] * (max(max(v) for v in inv.values()) + 1)
                for word, positions in inv.items():
                    for pos in positions:
                        words[pos] = word
                abstract = " ".join(words)

            authors = []
            for a in (p.get("authorships") or [])[:4]:
                name = (a.get("author") or {}).get("display_name", "")
                if name: authors.append(name)

            doi   = p.get("doi", "")
            venue = ((p.get("primary_location") or {}).get("source") or {}).get("display_name", "")
            url_out = f"https://doi.org/{doi.replace('https://doi.org/','')}" if doi else p.get("id", "")

            papers.append({
                "title":     p.get("title", ""),
                "authors":   authors,
                "year":      p.get("publication_year"),
                "abstract":  abstract[:500] if abstract else "",
                "url":       url_out,
                "source":    "OpenAlex",
                "venue":     venue,
                "citations": p.get("cited_by_count"),
                "relevantTo": query,
            })
        return papers
    except Exception as e:
        return []


def search_arxiv(query: str, limit: int = 6) -> list:
    """Search arXiv directly."""
    try:
        url = "http://export.arxiv.org/api/query"
        params = {
            "search_query": f"all:{query}",
            "max_results": limit,
            "sortBy": "relevance",
        }
        r = requests.get(url, params=params, timeout=10)
        r.raise_for_status()

        import xml.etree.ElementTree as ET
        ns = "{http://www.w3.org/2005/Atom}"
        root = ET.fromstring(r.text)
        papers = []
        for entry in root.findall(f"{ns}entry"):
            title   = (entry.find(f"{ns}title") or {}).text or ""
            title   = re.sub(r"\s+", " ", title).strip()
            abstract= (entry.find(f"{ns}summary") or {}).text or ""
            abstract= re.sub(r"\s+", " ", abstract).strip()[:500]
            link    = (entry.find(f"{ns}id") or {}).text or ""
            year    = None
            published = entry.find(f"{ns}published")
            if published is not None and published.text:
                year = int(published.text[:4])
            authors = []
            for author in entry.findall(f"{ns}author")[:4]:
                name = (author.find(f"{ns}name") or {}).text
                if name: authors.append(name)
            papers.append({
                "title":     title,
                "authors":   authors,
                "year":      year,
                "abstract":  abstract,
                "url":       link,
                "source":    "arXiv",
                "venue":     "arXiv preprint",
                "citations": None,
                "relevantTo": query,
            })
        return papers
    except Exception as e:
        return []


def search_pubmed(query: str, limit: int = 6) -> list:
    """Search PubMed (biomedical papers)."""
    try:
        # Step 1: get IDs
        search_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
        params = {"db": "pubmed", "term": query, "retmax": limit, "retmode": "json"}
        r = requests.get(search_url, params=params, timeout=10)
        r.raise_for_status()
        ids = r.json().get("esearchresult", {}).get("idlist", [])
        if not ids: return []

        # Step 2: fetch details
        fetch_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
        params2 = {"db": "pubmed", "id": ",".join(ids), "retmode": "json"}
        r2 = requests.get(fetch_url, params=params2, timeout=10)
        r2.raise_for_status()
        result = r2.json().get("result", {})

        papers = []
        for pid in ids:
            p = result.get(pid, {})
            title   = p.get("title", "")
            authors = [a.get("name","") for a in (p.get("authors") or [])[:4]]
            year    = None
            pubdate = p.get("pubdate","")
            if pubdate: 
                m = re.search(r"\d{4}", pubdate)
                if m: year = int(m.group())
            venue = p.get("source","")
            papers.append({
                "title":     title,
                "authors":   authors,
                "year":      year,
                "abstract":  "",
                "url":       f"https://pubmed.ncbi.nlm.nih.gov/{pid}/",
                "source":    "PubMed",
                "venue":     venue,
                "citations": None,
                "relevantTo": query,
            })
        return papers
    except Exception as e:
        return []


def deduplicate(papers: list) -> list:
    """Remove duplicate papers by normalising titles."""
    seen, out = set(), []
    for p in papers:
        key = re.sub(r"[^a-z0-9]", "", (p.get("title") or "").lower())[:60]
        if key and key not in seen:
            seen.add(key)
            out.append(p)
    return out


# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## Research Agent")
    st.markdown("*100% free — no API key needed*")
    st.markdown("---")

    sort_by = st.radio("Sort results by", ["Latest (year)", "Most cited", "Keyword relevance"])
    st.markdown("---")

    sources = st.multiselect(
        "Search sources",
        ["Semantic Scholar", "OpenAlex", "arXiv", "PubMed"],
        default=["Semantic Scholar", "OpenAlex", "arXiv", "PubMed"],
    )
    st.markdown("---")
    st.markdown("""
**Coverage includes:**
ACS, Nature, Science, IEEE,
Springer, Elsevier, Wiley,
Taylor & Francis, PubMed,
arXiv, ACM, SAGE and more

**Completely free:**
- No API key needed
- No daily limits
- No sign up required
    """)

# ── Main ───────────────────────────────────────────────────────────────────────
st.markdown("# Research Paper Agent")
st.markdown("Search 250M+ papers across ACS, Nature, IEEE, Springer, Elsevier, PubMed, arXiv and more — **completely free, no API key.**")
st.markdown("---")

col1, col2 = st.columns([4, 1])
with col1:
    keywords = st.text_input("Keywords", placeholder="e.g. computational chemistry; bond length; bifurcation diagram", label_visibility="collapsed")
with col2:
    search_btn = st.button("Search Papers", use_container_width=True)

if search_btn:
    if not keywords.strip():
        st.warning("Please enter at least one keyword.")
        st.stop()

    if not sources:
        st.warning("Please select at least one source.")
        st.stop()

    kw_list = [k.strip() for k in re.split(r"[;,]", keywords) if k.strip()]

    # Build combination queries (pairs + all together if 3+ keywords)
    from itertools import combinations
    combo_list = []
    if len(kw_list) >= 2:
        for a, b in combinations(kw_list, 2):
            combo_list.append(f"{a} {b}")
    if len(kw_list) >= 3:
        combo_list.append(" ".join(kw_list))  # all keywords together

    all_queries = [(kw, "individual") for kw in kw_list] + [(c, "combination") for c in combo_list]

    st.markdown(f"Searching **{len(kw_list)} keywords** individually + **{len(combo_list)} combinations** across {len(sources)} source(s)")

    all_papers = []
    progress   = st.progress(0)
    status_box = st.empty()

    total_steps = len(all_queries) * len(sources)
    step = 0

    for (kw, qtype) in all_queries:
        label = f'combo: "<b>{kw}</b>"' if qtype == "combination" else f'"<b>{kw}</b>"'
        for source in sources:
            step += 1
            progress.progress(step / total_steps)
            status_box.markdown(f'<div class="info-box">Searching <b>{source}</b> for {label}</div>', unsafe_allow_html=True)

            if source == "Semantic Scholar":
                results = search_semantic_scholar(kw, limit=6 if qtype == "combination" else 8)
            elif source == "OpenAlex":
                results = search_openalex(kw, limit=6 if qtype == "combination" else 8)
            elif source == "arXiv":
                results = search_arxiv(kw, limit=4 if qtype == "combination" else 6)
            elif source == "PubMed":
                results = search_pubmed(kw, limit=4 if qtype == "combination" else 6)
            else:
                results = []

            # Tag combination results so relevance note is informative
            for r in results:
                if qtype == "combination":
                    r["relevantTo"] = kw  # the combined query string
                    r["matchType"]  = "combination"

            all_papers.extend(results)

    progress.empty()
    status_box.empty()

    # Deduplicate
    all_papers = deduplicate(all_papers)

    if not all_papers:
        st.error("No papers found. Try different keywords.")
        st.stop()

    # Sort
    if sort_by == "Latest (year)":
        all_papers.sort(key=lambda p: p.get("year") or 0, reverse=True)
    elif sort_by == "Most cited":
        all_papers.sort(key=lambda p: p.get("citations") or 0, reverse=True)
    # "Keyword relevance" = keep original order from APIs

    # Sources found
    sites = sorted(set(p["source"] for p in all_papers))
    st.markdown("### Sources Searched")
    st.markdown("".join(f'<span class="source-pill">{s}</span>' for s in sites), unsafe_allow_html=True)
    st.markdown("---")
    st.markdown(f"### {len(all_papers)} Papers Found")

    for i, p in enumerate(all_papers, 1):
        title    = p.get("title", "Untitled")
        authors  = ", ".join(p.get("authors") or [])
        abstract = (p.get("abstract") or "")[:280]
        if len(p.get("abstract") or "") > 280: abstract += "..."
        year, venue, source = p.get("year"), p.get("venue"), p.get("source")
        cites, url, topic   = p.get("citations"), p.get("url"), p.get("relevantTo")

        # Build relevance reason by checking which keywords appear in title/abstract
        matched_keywords = []
        combined_text = (title + " " + (p.get("abstract") or "")).lower()
        for kw in kw_list:
            if any(word.lower() in combined_text for word in kw.split()):
                matched_keywords.append(kw)

        match_type = p.get("matchType", "individual")
        if match_type == "combination":
            combo_query = topic or ""
            if matched_keywords:
                relevance_note = f'Combination search "{combo_query}" — matched: {", ".join(f"{k}" for k in matched_keywords)}'
            else:
                relevance_note = f'Combination search: "{combo_query}"'
        elif matched_keywords:
            relevance_note = "Matched keyword: " + ", ".join(f'"{k}"' for k in matched_keywords)
        else:
            relevance_note = f'Returned by API for "{topic}"'

        badges = ""
        if year:              badges += f'<span class="badge badge-year">{year}</span>'
        if venue:             badges += f'<span class="badge badge-venue">{venue[:40]}</span>'
        if source:            badges += f'<span class="badge badge-source">{source}</span>'
        if cites is not None: badges += f'<span class="badge badge-cite">{cites} citations</span>'
        if url:               badges += f'<a href="{url}" target="_blank"><span class="badge badge-link">open paper</span></a>'

        authors_html  = f'<div class="paper-authors">{authors}</div>' if authors else ""
        abstract_html = f'<div class="paper-abstract">{abstract}</div>' if abstract else ""
        relevance_html = f'<div style="font-size:11px;color:#6c63ff;margin-bottom:8px;padding:4px 8px;background:#0d0d20;border-radius:6px;display:inline-block;">Why included: {relevance_note}</div>'

        st.markdown(
            f'<div class="paper-card">'
            f'<div class="paper-title">{i}. {title}</div>'
            f'{authors_html}'
            f'{abstract_html}'
            f'{relevance_html}'
            f'<div>{badges}</div>'
            f'</div>',
            unsafe_allow_html=True
        )
