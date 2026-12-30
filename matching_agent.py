
from typing import TypedDict, List, Dict, Any
from langgraph.graph import StateGraph, START, END
from tools.job_matcher import (
    load_database,
    semantic_search,
    rank_candidates
)



# Agent State
class AgentState(TypedDict):
    conversation_history: List[Dict[str, str]]
    job_description: str
    job_requirements: Dict[str, Any]
    candidate_shortlist: List[Dict[str, Any]]
    ranking_reasoning: Dict[str, str]
    screening_results: Dict[str, Any]
    top_10_candidates: List[Dict[str, Any]]
    human_feedback: str
    feedback_applied: bool
    final_report: str


# LangGraph workflow
workflow = StateGraph(AgentState)


# Temporary node to test Agent State
def parse_jd(state: AgentState) -> dict:
    print("Step 1: Parsing Job Description")

    jd = state.get("job_description", "")

    return {
        "job_description": jd.strip()
    }







def extract_requirements(jd: str) -> dict:
    """
    Extract mandatory skills, preferred skills,
    and minimum experience from a job description.
    """
    import re

    known_skills = [
        "Python", "SQL", "Java", "React", "AWS",
        "Docker", "Kubernetes", "APIs", "JavaScript"
    ]

    must_have = []
    nice_to_have = []

    # Identify skills using whole-word matching
    def find_skills(text):
        return [
            skill for skill in known_skills
            if re.search(
                r"\b" + re.escape(skill) + r"\b",
                text,
                re.IGNORECASE
            )
        ]

    # Find explicit required/preferred sections
    section_pattern = (
        r"(required skills|must.have skills|preferred skills|"
        r"nice.to.have skills)\s*:"
    )

    matches = list(
        re.finditer(section_pattern, jd, re.IGNORECASE)
    )

    if matches:
        # Skills before the first section are treated as required
        must_have.extend(find_skills(jd[:matches[0].start()]))

        for index, match in enumerate(matches):
            start = match.end()

            end = (
                matches[index + 1].start()
                if index + 1 < len(matches)
                else len(jd)
            )

            section_text = jd[start:end]
            section_skills = find_skills(section_text)

            heading = match.group(1).lower()

            if "preferred" in heading or "nice" in heading:
                nice_to_have.extend(section_skills)
            else:
                must_have.extend(section_skills)

    else:
        # Backward compatibility with simple job descriptions
        must_have = find_skills(jd)

    # Remove duplicates while preserving order
    must_have = list(dict.fromkeys(must_have))
    nice_to_have = [
        skill for skill in dict.fromkeys(nice_to_have)
        if skill not in must_have
    ]

    experience_match = re.search(
        r"(\d+)\s*\+?\s*years?",
        jd,
        re.IGNORECASE
    )

    min_experience = (
        int(experience_match.group(1))
        if experience_match else 0
    )

    return {
        "must_have_skills": must_have,
        "nice_to_have_skills": nice_to_have,
        "min_experience_years": min_experience
    }








def extract_requirements_node(state: AgentState) -> dict:
    print("Step 2: Extracting Job Requirements")

    requirements = extract_requirements(
        state["job_description"]
    )

    return {
        "job_requirements": requirements
    }






def search_resumes(state: AgentState) -> dict:
    print("Step 3: Searching Resumes")

    # Connect to the existing Milestone 2 database
    collection = load_database()

    # Search using the job description
    results = semantic_search(
        collection,
        state["job_description"],
        top_k=collection.count()
    )

    # Extract results from ChromaDB
    ids = results.get("ids", [[]])[0]
    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    candidates = []

    for i, candidate_id in enumerate(ids):
        candidates.append({
            "candidate_id": candidate_id,
            "resume_text": documents[i] if i < len(documents) else "",
            "metadata": metadatas[i] if i < len(metadatas) else {},
            "distance": distances[i] if i < len(distances) else None
        })

    print("Resume chunks retrieved:", len(candidates))

    return {
        "candidate_shortlist": candidates
    }






def rank_candidates_node(state: AgentState) -> dict:
    print("Step 4: Ranking Candidates")

    # Convert retrieved resume chunks into grouped candidates
    grouped_candidates = {}

    for candidate in state["candidate_shortlist"]:

        metadata = candidate.get("metadata") or {}
        candidate_name = metadata.get("candidate_name")

        if not candidate_name:
            continue

        if candidate_name not in grouped_candidates:
            grouped_candidates[candidate_name] = {
                "metadata": metadata,
                "distances": [],
                "chunks": []
            }

        if candidate.get("distance") is not None:
            grouped_candidates[candidate_name]["distances"].append(
                candidate["distance"]
            )

        grouped_candidates[candidate_name]["chunks"].append(
            candidate.get("resume_text", "")
        )

    # Extract job requirements
    requirements = state["job_requirements"]

    required_skills = requirements.get("must_have_skills", [])
    required_experience = requirements.get(
        "min_experience_years", 0
    )
    must_have_skills = requirements.get("must_have_skills", [])

    # Use existing Milestone 2 ranking function
    ranked_candidates = rank_candidates(
        grouped_candidates,
        required_skills,
        required_experience,
        must_have_skills
    ) if grouped_candidates else []

    # Store ranking explanations in AgentState
    reasoning = {
        candidate["candidate_name"]: candidate["reasoning"]
        for candidate in ranked_candidates
    }

    print("Candidates ranked:", len(ranked_candidates))

    return {
        "candidate_shortlist": ranked_candidates,
        "ranking_reasoning": reasoning
    }





def shortlist_top_10_node(state: AgentState) -> dict:
    print("Step 5: Selecting Top 10 Candidates")

    ranked_candidates = state.get(
        "candidate_shortlist", []
    )

    # Prioritize candidates meeting mandatory requirements
    eligible = [
        candidate for candidate in ranked_candidates
        if candidate.get("meets_must_have", False)
    ]

    needs_review = [
        candidate for candidate in ranked_candidates
        if not candidate.get("meets_must_have", False)
    ]

    # Both groups are already sorted by match score
    top_10 = (eligible + needs_review)[:10]

    print("Top 10 candidates shortlisted:", len(top_10))

    return {
        "top_10_candidates": top_10
    }






def deep_analysis_node(state: AgentState) -> dict:
    print("Step 6: Performing Second-Round Deep Analysis")

    shortlisted = state.get("top_10_candidates", [])
    requirements = state.get("job_requirements", {})

    required_experience = requirements.get(
        "min_experience_years", 0
    )

    analysis_results = []

    for candidate in shortlisted:
        name = candidate.get("candidate_name", "Unknown")
        experience = candidate.get("experience_years", 0)
        matched = candidate.get("matched_skills", [])
        missing = candidate.get("missing_skills", [])
        excerpts = candidate.get("relevant_excerpts", [])

        strengths = []

        if matched:
            strengths.append(
                "Matched technical skills: " + ", ".join(matched)
            )

        if experience >= required_experience:
            strengths.append(
                f"Meets the {required_experience}+ years "
                "experience requirement"
            )

        gaps = []

        if missing:
            gaps.append(
                "Unverified required skills: " + ", ".join(missing)
            )

        if experience < required_experience:
            gaps.append(
                f"Experience below requirement: "
                f"{experience}/{required_experience} years"
            )

        analysis_results.append({
            "candidate_name": name,
            "match_score": candidate.get("match_score", 0),
            "strengths": strengths,
            "gaps": gaps,
            "resume_evidence": excerpts[:3],
            "meets_must_have": candidate.get(
                "meets_must_have", False
            ),
            "recommendation": (
                "Proceed to human screening"
                if candidate.get("meets_must_have", False)
                else "Manual review required"
            )
        })

    screening_results = dict(
        state.get("screening_results", {})
    )

    screening_results["round_2"] = analysis_results

    print(
        "Candidates analyzed in Round 2:",
        len(analysis_results)
    )

    return {
        "screening_results": screening_results
    }






def final_screening_node(state: AgentState) -> dict:
    print("Step 7: Generating Final Screening Recommendations")

    screening_results = dict(
        state.get("screening_results", {})
    )

    round_2 = screening_results.get("round_2", [])

    final_recommendations = []

    for candidate in round_2:
        eligible = candidate.get("meets_must_have", False)

        if eligible:
            recommendation = "Recommend for interview"
            reason = (
                "The candidate meets the recorded mandatory "
                "skills and experience requirements. "
                "Technical proficiency should be verified "
                "during the interview."
            )
        else:
            recommendation = "Hold for manual review"
            reason = (
                "One or more mandatory requirements are "
                "missing or unverified. A recruiter should "
                "review the resume and confirm eligibility."
            )

        final_recommendations.append({
            "candidate_name": candidate["candidate_name"],
            "match_score": candidate["match_score"],
            "recommendation": recommendation,
            "reason": reason,
            "strengths": candidate.get("strengths", []),
            "gaps": candidate.get("gaps", []),
            "resume_evidence": candidate.get("resume_evidence", [])
        })

    screening_results["round_3"] = final_recommendations

    print(
        "Final recommendations generated:",
        len(final_recommendations)
    )

    return {
        "screening_results": screening_results
    }








def generate_report_node(state: AgentState) -> dict:
    print("Step 8: Generating Candidate Report")

    candidates = state.get("candidate_shortlist", [])
    requirements = state.get("job_requirements", {})

    lines = [
        "CANDIDATE MATCHING REPORT",
        "=" * 50,
        "",
        "Job Description:",
        state.get("job_description", ""),
        "",
        "Required Skills: " + ", ".join(
            requirements.get("must_have_skills", [])
        ),
        "Minimum Experience: " + str(
            requirements.get("min_experience_years", 0)
        ) + " years",
        "",
        "Total Candidates Ranked: " + str(len(candidates)),
        "=" * 50
    ]

    if not candidates:
        lines.append("No candidates found.")

    for index, candidate in enumerate(candidates, start=1):

        matched = candidate.get("matched_skills", [])
        missing = candidate.get("missing_skills", [])
        eligible = candidate.get("meets_must_have", False)

        lines.extend([
            "",
            f"RANK {index}: {candidate.get('candidate_name', 'Unknown')}",
            "-" * 50,
            f"Match Score: {candidate.get('match_score', 0):.2f}/100",
            f"Experience: {candidate.get('experience_years', 0)} years",
            "Matched Skills: " + (
                ", ".join(matched) if matched else "None"
            ),
            "Missing Skills: " + (
                ", ".join(missing) if missing else "None"
            ),
            "Meets Must-Have Requirements: " + (
                "Yes" if eligible else "No"
            ),
            "Reasoning: " + candidate.get("reasoning", ""),
        ])

        if eligible:
            recommendation = "Eligible for further screening"
        else:
            recommendation = (
                "Requires manual review due to missing "
                "or unverified requirements"
            )

        lines.append("Recommendation: " + recommendation)

    report = "\n".join(lines)

    print("Report generated successfully!")

    return {
        "final_report": report
    }









def human_feedback_node(state: AgentState) -> dict:
    import re

    print("Step 9: Processing Human Feedback")

    feedback = state.get("human_feedback", "").strip()

    if not feedback:
        print("No human feedback provided.")
        return {"feedback_applied": False}

    print("Human Feedback:", feedback)

    requirements = state.get("job_requirements", {}).copy()

    # Detect experience changes
    experience_match = re.search(
        r"(?:change|set|increase|update).*?"
        r"(?:experience).*?"
        r"(?:to|at least|minimum of)\s*(\d+)",
        feedback,
        re.IGNORECASE
    )

    if experience_match:
        new_experience = int(experience_match.group(1))

        requirements["min_experience_years"] = new_experience

        print(
            "Updated Minimum Experience:",
            new_experience
        )

    history = state.get("conversation_history", []) + [
        {"role": "user", "content": feedback}
    ]

    return {
    "job_requirements": requirements,
    "conversation_history": history,
    "human_feedback": "",
    "feedback_applied": bool(experience_match)
}





def route_after_feedback(state: AgentState) -> str:
    if state.get("feedback_applied", False):
        return "rerank"

    return "end"






def compare_candidates(candidate_ids: list, candidates: list) -> str:
    """
    Compare selected candidates using their ranking results.
    candidate_ids can contain candidate names or resume paths.
    """

    selected = []

    for candidate in candidates:
        if (
            candidate.get("candidate_name") in candidate_ids
            or candidate.get("resume_path") in candidate_ids
        ):
            selected.append(candidate)

    if not selected:
        return "No matching candidates found for comparison."

    lines = [
        "CANDIDATE COMPARISON REPORT",
        "=" * 60
    ]

    for candidate in selected:
        lines.extend([
            "",
            f"Candidate: {candidate['candidate_name']}",
            f"Match Score: {candidate['match_score']:.2f}/100",
            f"Experience: {candidate['experience_years']} years",
            "Matched Skills: " + ", ".join(
                candidate.get("matched_skills", [])
            ),
            "Missing Skills: " + ", ".join(
                candidate.get("missing_skills", [])
            ),
            "Meets Must-Have: " + str(
                candidate.get("meets_must_have", False)
            ),
            "Reasoning: " + candidate.get("reasoning", ""),
            "-" * 60
        ])

    return "\n".join(lines)







def generate_interview_questions(candidate_id: str, candidates: list) -> str:
    """
    Generate screening questions for a selected candidate.
    candidate_id can be a candidate name or resume path.
    """

    candidate = next(
        (
            c for c in candidates
            if c.get("candidate_name") == candidate_id
            or c.get("resume_path") == candidate_id
        ),
        None
    )

    if candidate is None:
        return f"Candidate not found: {candidate_id}"

    matched_skills = candidate.get("matched_skills", [])
    missing_skills = candidate.get("missing_skills", [])
    experience = candidate.get("experience_years", 0)

    questions = [
        f"INTERVIEW QUESTIONS FOR {candidate['candidate_name']}",
        "=" * 60,
        "",
        "1. Can you describe your most relevant recent project?",
        (
            "2. Can you explain your responsibilities "
            f"during your {experience} years of experience?"
        )
    ]

    question_number = 3

    for skill in matched_skills:
        questions.append(
            f"{question_number}. Describe a project where "
            f"you used {skill}. What challenges did you face?"
        )
        question_number += 1

    for skill in missing_skills:
        questions.append(
            f"{question_number}. Your resume does not clearly "
            f"demonstrate {skill}. Do you have experience "
            f"with it? Please provide an example."
        )
        question_number += 1

    questions.append(
        f"{question_number}. What technical skills "
        "would you like to improve?"
    )

    return "\n".join(questions)




def explain_candidate_ranking(
    candidate_name_1: str,
    candidate_name_2: str,
    candidates: list
) -> str:
    """
    Explain the ranking difference between two candidates.
    """

    candidate_1 = next(
        (
            c for c in candidates
            if c["candidate_name"].lower()
            == candidate_name_1.lower()
        ),
        None
    )

    candidate_2 = next(
        (
            c for c in candidates
            if c["candidate_name"].lower()
            == candidate_name_2.lower()
        ),
        None
    )

    if candidate_1 is None or candidate_2 is None:
        return "One or both candidates were not found."

    score_1 = candidate_1["match_score"]
    score_2 = candidate_2["match_score"]

    if score_1 >= score_2:
        higher = candidate_1
        lower = candidate_2
    else:
        higher = candidate_2
        lower = candidate_1

    score_difference = (
        higher["match_score"] - lower["match_score"]
    )

    lines = [
        "CANDIDATE RANKING EXPLANATION",
        "=" * 55,
        "",
        f"Higher Ranked: {higher['candidate_name']}",
        f"Match Score: {higher['match_score']:.2f}/100",
        "",
        f"Lower Ranked: {lower['candidate_name']}",
        f"Match Score: {lower['match_score']:.2f}/100",
        "",
        f"Score Difference: {score_difference:.2f} points",
        "",
        "EXPERIENCE COMPARISON",
        f"{higher['candidate_name']}: "
        f"{higher['experience_years']} years",
        f"{lower['candidate_name']}: "
        f"{lower['experience_years']} years",
        "",
        "MATCHED SKILLS",
        f"{higher['candidate_name']}: "
        + ", ".join(higher.get("matched_skills", [])),
        f"{lower['candidate_name']}: "
        + ", ".join(lower.get("matched_skills", [])),
        "",
        "MUST-HAVE REQUIREMENTS",
        f"{higher['candidate_name']}: "
        f"{higher['meets_must_have']}",
        f"{lower['candidate_name']}: "
        f"{lower['meets_must_have']}",
        "",
        "RANKING REASONING",
        higher.get("reasoning", ""),
        "",
        "OTHER CANDIDATE REASONING",
        lower.get("reasoning", "")
    ]

    return "\n".join(lines)











workflow.add_node("parse_jd", parse_jd)
workflow.add_node("extract_requirements", extract_requirements_node)
workflow.add_node("search_resumes", search_resumes)
workflow.add_node("rank_candidates", rank_candidates_node)
workflow.add_node("shortlist_top_10", shortlist_top_10_node)
workflow.add_node("deep_analysis", deep_analysis_node)
workflow.add_node("final_screening", final_screening_node)
workflow.add_node("generate_report", generate_report_node)
workflow.add_node("human_feedback", human_feedback_node)

workflow.add_edge(START, "parse_jd")
workflow.add_edge("parse_jd", "extract_requirements")
workflow.add_edge("extract_requirements", "search_resumes")
workflow.add_edge("search_resumes", "rank_candidates")
workflow.add_edge("rank_candidates", "shortlist_top_10")
workflow.add_edge("shortlist_top_10", "deep_analysis")
workflow.add_edge("deep_analysis", "final_screening")
workflow.add_edge("final_screening", "generate_report")
workflow.add_edge("generate_report", "human_feedback")

workflow.add_conditional_edges(
    "human_feedback",
    route_after_feedback,
    {
        "rerank": "search_resumes",
        "end": END
    }
)






# Compile
app = workflow.compile()


if __name__ == "__main__":

    initial_state = {
        "conversation_history": [],
        "job_description": (
            "Looking for a Python Developer with 3+ years "
            "of experience in Python, SQL and APIs."
        ),
        "job_requirements": {},
        "candidate_shortlist": [],
        "top_10_candidates": [],
        "ranking_reasoning": {},
        "screening_results": {},
        "human_feedback": "Change minimum experience to 5 years",
        "feedback_applied": False,
        "final_report": ""
             
    }

    result = app.invoke(initial_state)


    print("\nTOP 10 SHORTLISTED CANDIDATES")
    print("=" * 50)

    for index, candidate in enumerate(
        result["top_10_candidates"], start=1
    ):
        print(
            f"{index}. {candidate['candidate_name']} | "
            f"Score: {candidate['match_score']} | "
            f"Eligible: {candidate['meets_must_have']}"
            )



    print("\n" + "=" * 60)
    print("TESTING CANDIDATE COMPARISON")
    print("=" * 60)

    top_candidates = result["candidate_shortlist"][:3]
    candidate_ids = [
        candidate["candidate_name"]
        for candidate in top_candidates
    ]
    comparison_report = compare_candidates(
        candidate_ids,
        result["candidate_shortlist"]
    )
    print(comparison_report)



    print("\n" + "=" * 60)
    print("TESTING INTERVIEW QUESTION GENERATION")
    print("=" * 60)

    ranked_candidates = result["candidate_shortlist"]

    if ranked_candidates:
        selected_candidate = ranked_candidates[0]["candidate_name"]

        interview_questions = generate_interview_questions(
            selected_candidate,
            ranked_candidates
        )

        print(interview_questions)
    else:
        print("No candidates available for interview questions.")

    print("\nAgent execution completed!")
    print("Job Description:", result["job_description"])
    print("Extracted Requirements:", result["job_requirements"])
    
    
    print("\nRanked Candidates:")

    for index, candidate in enumerate(
        result["candidate_shortlist"], start=1
    ):
        print(f"\nRank {index}: {candidate['candidate_name']}")
        print("Match Score:", candidate["match_score"])
        print("Matched Skills:", candidate["matched_skills"])
        print("Experience:", candidate["experience_years"])
        print("Meets Must-Have:", candidate["meets_must_have"])
        print("Missing Skills:", candidate["missing_skills"])
        print("Reasoning:", candidate["reasoning"])

    # Print report once, after the loop
    print("\n" + result["final_report"])

    # Print conversation history once
    print("\nConversation History:")
    print(result["conversation_history"])
