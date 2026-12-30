
# AI Resume Matching Agent

## Airtribe Milestone 3 — LangGraph + Streamlit

An AI-powered resume screening application that uses LangGraph, Retrieval-Augmented Generation (RAG), ChromaDB, and Streamlit to match job descriptions with candidate resumes.

The application supports candidate ranking, conversational requirement refinement, candidate comparisons, interview-question generation, ranking explanations, and multi-round screening.

## 1. Project Objective

Build a LangGraph-based resume matching agent that:

- Understands job descriptions.
- Extracts mandatory and preferred skills.
- Searches indexed resumes using semantic similarity.
- Ranks candidates based on skills, experience, and semantic relevance.
- Supports conversational queries and human feedback.
- Generates screening reports and interview questions.
- Performs three rounds of candidate screening.

The system assists recruiters with candidate evaluation. Its recommendations require human review and are not automatic hiring decisions.

## 2. Technologies Used

- Python
- LangGraph
- LangChain
- Streamlit
- ChromaDB
- Sentence Transformers
- Hugging Face embeddings
- Retrieval-Augmented Generation (RAG)

Embedding model: `all-MiniLM-L6-v2`

## 3. Project Structure

```text
resume-matching-agent/
├── app.py
├── matching_agent.py
├── requirements.txt
├── README.md
├── .gitignore
├── .env
├── chroma_db/
├── data/
├── tests/
├── docs/
│   ├── langgraph_state_machine.png
│   └── langgraph_state_machine.pdf
└── tools/
    ├── __init__.py
    ├── fs_tools.py
    ├── resume_rag.py
    └── job_matcher.py
```

The `.env`, `.venv`, and `chroma_db` directories are excluded from Git where applicable.

## 4. LangGraph Agent Architecture

The agent uses a state-based workflow:

START
→ Parse Job Description
→ Extract Requirements
→ Search Resumes
→ Rank Candidates
→ Shortlist Top 10
→ Second-Round Deep Analysis
→ Final Screening Recommendations
→ Generate Report
→ Human Feedback

If feedback changes the requirements, the workflow returns to Search Resumes, recalculates rankings, and regenerates the report.

Otherwise, execution ends.

### State-Machine Diagram

![LangGraph State Machine](docs/langgraph_state_machine.png)

The PDF version is available at:

`docs/langgraph_state_machine.pdf`

## 5. Agent State

The LangGraph `AgentState` tracks:

- Conversation history
- Job description
- Extracted job requirements
- Ranked candidates
- Top-10 shortlist
- Ranking explanations
- Screening results
- Human feedback
- Final report

## 6. Main Features

### Job Description Understanding

Extracts:

- Must-have skills
- Nice-to-have skills
- Minimum experience

Example:

```text
Looking for a Python Developer with 5+ years of experience.
Required Skills: Python, SQL, APIs.
Preferred Skills: AWS, Docker.
```

### Semantic Resume Search

Uses Sentence Transformers to generate embeddings and ChromaDB to retrieve relevant resume chunks.

### Candidate Ranking

Candidates are scored using:

- Semantic similarity: 60%
- Skill matching: 25%
- Experience matching: 15%

Candidates are ranked by their final weighted score.

Mandatory requirement eligibility is tracked separately.

### Skill Normalization

Supports selected related skill terms, including recognizing FastAPI as evidence of API-related development.

### Candidate Comparison

Users can compare candidates using:

- Match scores
- Experience
- Matched skills
- Missing skills
- Requirement eligibility
- Ranking explanations

### Interview Question Generation

Generates rule-based screening questions using candidate skills, experience, and identified gaps.

### Explainable Rankings

Provides candidate score comparisons, skill matches, experience comparisons, and ranking reasoning.

### Conversational Requirement Refinement

Users can change the minimum experience requirement.

The agent preserves the original job description, updates the experience requirement, searches again, and recalculates rankings.

## 7. Multi-Round Screening

### Round 1 — Initial Screening

Ranks candidates and creates a shortlist of up to 10 unique candidates.

Candidates meeting mandatory requirements are prioritized.

### Round 2 — Deep Candidate Analysis

Analyzes shortlisted candidates using existing ranking data and retrieved resume excerpts.

Produces:

- Technical strengths
- Missing or unverified skills
- Experience gaps
- Supporting resume excerpts

### Round 3 — Screening Recommendations

Generates preliminary recommendations:

- Recommend for interview
- Hold for manual review

Final hiring decisions remain with human reviewers.

## 8. Dataset

The current demonstration dataset contains:

- 30 unique candidates
- 150 indexed resume chunks

The assignment specifies an initial pool of 100 resumes. The implemented workflow has been tested on 30 candidates, not 100.

## 9. Installation and Setup

### Prerequisites

- Python
- VS Code or another Python IDE
- Existing indexed resume database, or resumes to index

### Step 1 — Open the Project

```powershell
cd resume-matching-agent
```

### Step 2 — Create a Virtual Environment

```powershell
python -m venv .venv
```

### Step 3 — Activate the Environment

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

If script execution is blocked, a process-scoped execution policy adjustment may be required.

### Step 4 — Install Dependencies

```powershell
python -m pip install -r requirements.txt
```

### Step 5 — Prepare ChromaDB

Place the existing `chroma_db` directory in the project root.

The expected collection is:

`resume_collection`

If the database is unavailable, resumes must be indexed using the Milestone 2 RAG implementation before searching.

### Step 6 — Run the LangGraph Agent

```powershell
python matching_agent.py
```

### Step 7 — Run Streamlit

```powershell
python -m streamlit run app.py
```

Open:

http://localhost:8501

## 10. Conversation Test Scenarios

Five end-to-end conversation flows were tested successfully.

### Test 1 — Search Candidates

```text
Looking for a Python Developer with 5+ years of experience.
Required Skills: Python, SQL, APIs.
Preferred Skills: AWS, Docker.
```

Expected: Candidate rankings and three screening rounds.

### Test 2 — Compare Candidates

```text
Compare the top 3 candidates
```

Expected: Comparison report for the top three candidates.

### Test 3 — Explain Ranking

```text
Why did John Doe rank higher than Alex Johnson?
```

Expected: Explanation of score difference, experience, skills, and eligibility.

### Test 4 — Generate Interview Questions

```text
Generate interview questions for John Doe
```

Expected: Candidate-specific screening questions.

### Test 5 — Refine Requirements

```text
Change minimum experience to 8 years
```

Expected: Preserve the original skills, update minimum experience, and re-rank candidates.

All five scenarios were verified using the Streamlit interface.

## 11. Known Limitations

- The demonstration dataset contains 30 candidates rather than 100 resumes.
- Requirement extraction is rule-based and supports a defined set of skills.
- Preferred skills are extracted but are not separately weighted in the current ranking formula.
- The second-round analysis uses retrieved resume excerpts rather than independently reading complete resumes.
- Skill aliases are limited and do not establish proficiency.
- Conversation commands support specific patterns rather than unrestricted natural-language understanding.
- Recommendations are preliminary and require human review.
- ChromaDB is excluded from Git, so the database must be supplied or rebuilt separately.

## 12. Future Improvements

- Expand testing to at least 100 unique resumes.
- Improve natural-language requirement extraction.
- Add persistent conversation memory.
- Evaluate preferred skills separately.
- Perform full-resume analysis in Round 2.
- Add recruiter feedback and candidate review controls.
- Improve embedding-model caching and error handling.
- Add automated regression tests.

## 13. Assignment Deliverables

- LangGraph-based agent: `matching_agent.py`
- Streamlit chat interface: `app.py`
- Milestone 1 file tools: `tools/fs_tools.py`
- Milestone 2 RAG tools: `tools/resume_rag.py`
- Candidate matching: `tools/job_matcher.py`
- State-machine diagram: `docs/`
- Five conversation test scenarios
- Demo video: 5–6 minutes

## 14. Conclusion

This project demonstrates a LangGraph-powered AI Resume Matching Agent integrating file-system utilities, semantic resume retrieval, candidate ranking, conversational interactions, and three-round screening.

The system provides explainable preliminary screening recommendations to assist human recruiters.
