# AI Literacy & Fact-Checking Toolkit

An educational Streamlit web application designed to help undergraduate and postgraduate students, educators, and researchers critically evaluate AI-generated information.

> **Project Philosophy:** *AI should support human thinking, not replace it. The objective of this toolkit is not to tell students what to believe, but to teach them how to question, investigate, and verify what AI tells them.*

---

## Overview

Generative AI tools can produce fluent, convincing responses that nonetheless contain fabricated statistics, misattributed quotes, outdated facts, or invented citations. This toolkit provides a structured 5-step workflow to break down AI-generated text into individual factual claims, evaluate supporting sources using a credibility checklist, and export a transparent verification report.

### Core Workflow

1. **Input** — Paste an AI-generated response (or load the included sample) and review word count.
2. **Extract** — Automatically split multi-paragraph responses into numbered claims; edit, add, or remove claims as needed.
3. **Review & Verify** — Assign each claim a verification status (`Verified`, `Unverified`, or `Misleading / Incorrect`), attach supporting source URLs, and record verification notes.
4. **Source Credibility Checklist** — Evaluate every source against five criteria: **Authority**, **Accuracy**, **Currency**, **Relevance**, and **Purpose**.
5. **Results Dashboard & Report** — Inspect summary metrics and charts, review pending claims, and download a complete CSV or TXT verification report.

---

## Repository Structure

```text
ai-literacy-verification-toolkit/
├── app.py
├── modules/
│   ├── __init__.py
│   ├── claim_extractor.py
│   ├── verification.py
│   ├── source_credibility.py
│   └── report_generator.py
├── assets/
│   └── logo.png
├── sample_data/
│   └── sample_response.txt
├── tests/
│   ├── __init__.py
│   ├── test_claim_extractor.py
│   ├── test_verification.py
│   ├── test_source_credibility.py
│   └── test_report_generator.py
├── .streamlit/
│   └── config.toml
├── requirements.txt
├── README.md
└── LICENSE
```

---

## Getting Started

### Prerequisites

- Python 3.9+
- `pip`

### Installation

```bash
git clone https://github.com/deepshikhaaggarwal/ai-literacy-verification-toolkit.git
cd ai-literacy-verification-toolkit
pip install -r requirements.txt
```

### Run the Application

```bash
streamlit run app.py
```

### Run Tests

```bash
pytest
```

---

## Transparency & Limitations

- Automated extraction uses deterministic sentence-based parsing (with optional user-supplied LLM enhancement if configured) and may occasionally split or merge complex sentences; users can edit or delete any extracted claim.
- Verification statuses, source checklists, and summary metrics reflect **human evaluation** — this application never labels claims as true or false automatically and does not guarantee factual accuracy.
- Submitted responses are kept only in Streamlit session state and are not persistently stored on any server.

---

## License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.
