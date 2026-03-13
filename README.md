# Research Paper Agent

An academic paper discovery tool that searches 250M+ papers across major publishers — completely free, no API key, no sign up, no limits.

![Python](https://img.shields.io/badge/Python-3.8+-blue) ![Streamlit](https://img.shields.io/badge/Streamlit-1.35+-red) ![License](https://img.shields.io/badge/License-MIT-green) ![Cost](https://img.shields.io/badge/Cost-Free-brightgreen)

---

## What it does

Enter keywords and the agent searches academic databases independently for each keyword, then runs combination searches for every pair (and all keywords together). Results are deduplicated, sorted, and each paper shows a **"Why included"** note explaining which keyword or combination triggered it.

**Example:** searching `computational chemistry; bond length; poisson distribution` triggers:
- 3 individual searches (one per keyword)
- 3 pair combinations: `computational chemistry bond length`, `computational chemistry poisson distribution`, `bond length poisson distribution`
- 1 full combination: `computational chemistry bond length poisson distribution`

---

## Sources

| Database | Coverage | Papers |
|---|---|---|
| **Semantic Scholar** | ACS, Nature, IEEE, Springer, Elsevier, ACM and more | 200M+ |
| **OpenAlex** | All major publishers including Wiley, Taylor & Francis, SAGE | 250M+ |
| **arXiv** | Physics, math, CS, biology preprints | 2M+ |
| **PubMed** | Biomedical and life sciences | 35M+ |

Papers from ACS, Nature, Elsevier etc. are indexed via Semantic Scholar and OpenAlex — clicking "open paper" takes you directly to the publisher's page.

---

## Features

- **Individual + combination search** — finds papers matching any keyword alone or multiple keywords together
- **Why included** — every result shows which keyword or combination matched
- **Sort by** latest year, most cited, or keyword relevance
- **Toggle sources** — enable/disable any of the 4 databases from the sidebar
- **Deduplication** — same paper from multiple sources shown only once
- **No API key** — uses fully public, free academic APIs

---

## Deploy on Streamlit Cloud (free, 5 minutes)

1. **Fork or upload** this repo to your GitHub account
2. Go to **[share.streamlit.io](https://share.streamlit.io)** and sign in with GitHub
3. Click **New app** → select your repository
4. Set main file path to `app.py`
5. Click **Deploy**

You'll get a public URL like `yourname-research-agent.streamlit.app` in about 60 seconds.

No secrets or API keys needed — just two files (`app.py` + `requirements.txt`).

---

## Run locally

```bash
# Install dependencies
pip install -r requirements.txt

# Run the app
streamlit run app.py
```

Then open **http://localhost:8501** in your browser.

---

## Requirements

```
streamlit>=1.35.0
requests>=2.31.0
```

Python 3.8 or higher.

---

## How the search works

```
Input: "computational chemistry; bond length; poisson distribution"
          │
          ├── Individual searches
          │     ├── "computational chemistry"  → Semantic Scholar, OpenAlex, arXiv, PubMed
          │     ├── "bond length"              → Semantic Scholar, OpenAlex, arXiv, PubMed
          │     └── "poisson distribution"     → Semantic Scholar, OpenAlex, arXiv, PubMed
          │
          ├── Pair combinations
          │     ├── "computational chemistry bond length"
          │     ├── "computational chemistry poisson distribution"
          │     └── "bond length poisson distribution"
          │
          └── Full combination
                └── "computational chemistry bond length poisson distribution"
                          │
                          ▼
                   Deduplicate results
                          │
                          ▼
                   Sort + show "Why included"
```

---

## License

MIT — free to use, modify, and deploy.
