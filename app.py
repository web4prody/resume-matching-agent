
import re
import streamlit as st

from matching_agent import (
    app as matching_graph,
    compare_candidates,
    generate_interview_questions,
    explain_candidate_ranking
)

# Page configuration
st.set_page_config(
    page_title="AI Resume Matching Agent",
    page_icon="🤖",
    layout="wide"
)

st.title("AI Resume Matching Agent")
st.write("LangGraph-powered resume screening system")


# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []

if "agent_result" not in st.session_state:
    st.session_state.agent_result = None


# Display previous chat messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])


# Chat input
user_input = st.chat_input(
    "Enter a job description or ask about candidates..."
)


if user_input:

    # Save user message
    st.session_state.messages.append({
        "role": "user",
        "content": user_input
    })

    with st.chat_message("user"):
        st.write(user_input)

    command = user_input.lower().strip()

    previous_result = st.session_state.agent_result



 
    if command.startswith("compare"):

        if previous_result is None:
            response = (
                "Please enter a job description first "
                "so I can find candidates."
            )

        else:
            candidates = previous_result.get(
                "candidate_shortlist", []
            )

            match = re.search(r"top\s+(\d+)", command)
            count = int(match.group(1)) if match else 3

            selected_candidates = candidates[:count]

            candidate_ids = [
                candidate["candidate_name"]
                for candidate in selected_candidates
            ]

            response = compare_candidates(
                candidate_ids,
                candidates
            )

 
    elif (
        "interview questions" in command
        or "screening questions" in command
    ):

        if previous_result is None:
            response = (
                "Please enter a job description first "
                "so I can find candidates."
            )

        else:
            candidates = previous_result.get(
                "candidate_shortlist", []
            )

            selected_candidate = None

            for candidate in candidates:
                candidate_name = candidate.get(
                    "candidate_name", ""
                )

                if candidate_name and candidate_name.lower() in command:
                    selected_candidate = candidate_name
                    break

            if selected_candidate:
                response = generate_interview_questions(
                    selected_candidate,
                    candidates
                )

            else:
                response = (
                    "Please specify a candidate name. "
                    "Example: Generate interview questions "
                    "for Alex Johnson."
                )

    elif command.startswith("why") or "rank higher" in command:

        if previous_result is None:
            response = (
                "Please enter a job description first "
                "so I can rank candidates."
            )

        else:
            candidates = previous_result.get(
                "candidate_shortlist", []
            )

            matched_names = []

            for candidate in candidates:
                name = candidate.get("candidate_name", "")

                if name and name.lower() in command:
                    matched_names.append(name)

            if len(matched_names) >= 2:
                response = explain_candidate_ranking(
                    matched_names[0],
                    matched_names[1],
                    candidates
                )
            else:
                response = (
                    "Please mention two candidate names. "
                    "Example: Why did Alex Johnson rank "
                    "higher than Jane Smith?"
                )

    # Update Minimum Experience
    elif (
        command.startswith("change minimum experience")
        or command.startswith("set minimum experience")
        or command.startswith("update minimum experience")
    ):

        if previous_result is None:
            response = (
                "Please enter a job description first "
                "before changing requirements."
            )

        else:
            experience_match = re.search(
                r"(?:to|at least|minimum of)\s*(\d+)",
                command
            )

            if experience_match:
                new_experience = int(
                    experience_match.group(1)
                )

                # Keep the original job description
                previous_jd = previous_result.get(
                    "job_description", ""
                )

                # Replace only the experience requirement
                updated_state = {
                    **previous_result,
                    "job_description": previous_jd,
                    "human_feedback": (
                        f"Change minimum experience "
                        f"to {new_experience} years"
                    ),
                    "feedback_applied": False
                }

                with st.spinner("Updating candidate rankings..."):
                    try:
                        result = matching_graph.invoke(
                            updated_state
                        )

                        st.session_state.agent_result = result

                        response = (
                            f"Minimum experience updated to "
                            f"{new_experience} years.\n\n"
                            + result.get("final_report", "")
                        )

                    except Exception as error:
                        response = (
                            f"Requirement update failed: {error}"
                        )

            else:
                response = (
                    "Please specify the new experience. "
                    "Example: Change minimum experience "
                    "to 8 years."
                )


    else:

        initial_state = {
            "conversation_history": [],
            "job_description": user_input,
            "job_requirements": {},
            "candidate_shortlist": [],
            "ranking_reasoning": {},
            "screening_results": {},
            "human_feedback": "",
            "feedback_applied": False,
            "final_report": ""
        }

        with st.spinner("Searching and ranking resumes..."):

            try:
                result = matching_graph.invoke(
                    initial_state
                )

                st.session_state.agent_result = result

                response = result.get(
                    "final_report",
                    "No report generated."
                )

            except Exception as error:
                response = (
                    f"Agent execution failed: {error}"
                )

 
    st.session_state.messages.append({
        "role": "assistant",
        "content": response
    })

    with st.chat_message("assistant"):
        st.text(response)



if st.session_state.agent_result:

    candidates = st.session_state.agent_result.get(
        "candidate_shortlist", []
    )

    if candidates:

        st.subheader("Candidate Rankings")

        table_data = []

        for candidate in candidates:

            table_data.append({
                "Candidate": candidate.get(
                    "candidate_name", "Unknown"
                ),
                "Match Score": candidate.get(
                    "match_score", 0
                ),
                "Experience": candidate.get(
                    "experience_years", 0
                ),
                "Meets Must-Have": candidate.get(
                    "meets_must_have", False
                )
            })

        st.dataframe(
            table_data,
            use_container_width=True
        )



# -----------------------------------
# Multi-Round Screening Results
# -----------------------------------
if st.session_state.agent_result:

    result = st.session_state.agent_result

    # ROUND 1 - TOP 10 SHORTLIST
    st.subheader("Round 1 - Top 10 Shortlisted Candidates")

    top_10 = result.get("top_10_candidates", [])

    if top_10:
        shortlist_data = []

        for candidate in top_10:
            shortlist_data.append({
                "Candidate": candidate.get("candidate_name", ""),
                "Match Score": candidate.get("match_score", 0),
                "Experience": candidate.get("experience_years", 0),
                "Meets Must-Have": candidate.get(
                    "meets_must_have", False
                )
            })

        st.dataframe(
            shortlist_data,
            use_container_width=True
        )
    else:
        st.info("No shortlisted candidates available.")

    screening_results = result.get("screening_results", {})

    # ROUND 2 - DEEP ANALYSIS
    st.subheader("Round 2 - Deep Candidate Analysis")

    round_2 = screening_results.get("round_2", [])

    if round_2:
        for candidate in round_2:

            with st.expander(
                candidate.get("candidate_name", "Unknown")
            ):
                st.write(
                    "**Match Score:**",
                    candidate.get("match_score", 0)
                )

                st.write(
                    "**Strengths:**",
                    candidate.get("strengths", [])
                )

                st.write(
                    "**Gaps:**",
                    candidate.get("gaps", [])
                )

                st.write("**Resume Evidence:**")

                for excerpt in candidate.get(
                    "resume_evidence", []
                ):
                    st.write(excerpt)
    else:
        st.info("No second-round analysis available.")

    # ROUND 3 - FINAL RECOMMENDATIONS
    st.subheader("Round 3 - Screening Recommendations")

    round_3 = screening_results.get("round_3", [])

    if round_3:
        recommendation_data = []

        for candidate in round_3:
            recommendation_data.append({
                "Candidate": candidate.get("candidate_name", ""),
                "Match Score": candidate.get("match_score", 0),
                "Recommendation": candidate.get(
                    "recommendation", ""
                ),
                "Reason": candidate.get("reason", "")
            })

        st.dataframe(
            recommendation_data,
            use_container_width=True
        )
    else:
        st.info("No final screening recommendations available.")
