import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from engine import analyze


st.set_page_config(page_title="BriefReady", page_icon="BR", layout="wide")

st.title("BriefReady")
st.caption("Evidence-first project requirement intelligence")

with st.sidebar:
    st.header("Analysis")
    title = st.text_input("Project title", placeholder="For example, Acme ecommerce platform")
    category = st.selectbox(
        "Project category",
        ["", "Website", "Mobile application", "Business system", "Other"],
    )

request = st.text_area(
    "Project request",
    height=220,
    max_chars=10000,
    placeholder="Paste the client's project request here...",
)

col1, col2 = st.columns([1, 5])
with col1:
    analyze_clicked = st.button("Analyze request", type="primary", use_container_width=True)
with col2:
    st.caption("Minimum 10 characters")

if analyze_clicked:
    if len(request.strip()) < 10:
        st.error("Enter at least 10 characters.")
    else:
        result = analyze(request, title, category)
        st.session_state.analysis = result
        st.session_state.edited_brief = dict(result["brief"])

if "analysis" in st.session_state:
    result = st.session_state.analysis
    summary = result["summary"]
    metric_cols = st.columns(4)
    metric_cols[0].metric("Confirmed", summary["confirmed"])
    metric_cols[1].metric("Unclear", summary["unclear"])
    metric_cols[2].metric("Missing", summary["missing"])
    metric_cols[3].metric("Critical", summary["critical"])

    tabs = st.tabs(
        ["Overview", "Requirements", "Ambiguities", "Dependencies", "Project Brief", "Client Questions"]
    )

    with tabs[0]:
        st.subheader("Original client request")
        st.write(result["original_request"])
        st.subheader("Requirement snapshot")
        for requirement in result["requirements"]:
            st.write(f"**{requirement['text']}**")
            st.caption(
                f"{requirement['status'].title()} | "
                f"{requirement['category']} | "
                f"Evidence: {requirement['evidence'] or 'Absent'}"
            )

    with tabs[1]:
        for requirement in result["requirements"]:
            status = requirement["status"].title()
            st.markdown(f"**{requirement['text']}**")
            st.write(
                f"Category: {requirement['category']}  \n"
                f"Status: {status}  \n"
                f"Evidence: {requirement['evidence'] or 'Absent'}  \n"
                f"Explanation: {requirement['explanation']}"
            )
            st.divider()

    with tabs[2]:
        if not result["ambiguities"]:
            st.info("No ambiguities detected.")
        for ambiguity in result["ambiguities"]:
            st.markdown(f"### {ambiguity['phrase']}")
            st.write(f"**Severity:** {ambiguity['severity']}")
            st.write(f"**Why:** {ambiguity['why']}")
            st.write(f"**Needed:** {ambiguity['needed']}")
            st.write(f"**Impact:** {ambiguity['impact']}")
            st.code(ambiguity["question"])

    with tabs[3]:
        if not result["dependencies"]:
            st.info("No potential dependencies detected.")
        for dependency in result["dependencies"]:
            st.markdown(f"### {dependency['decision']}")
            st.write(f"**Affected:** {dependency['affected']}")
            st.write(f"**Reason:** {dependency['reason']}")
            st.write(f"**Potential impact:** {dependency['impact']}")

    with tabs[4]:
        edited_brief = st.session_state.edited_brief
        for section, value in edited_brief.items():
            edited_brief[section] = st.text_area(
                section, value=value, height=100, key=f"brief-{section}"
            )
        markdown = "\n\n".join(
            f"## {section}\n{value}" for section, value in edited_brief.items()
        )
        st.download_button(
            "Download project brief",
            data=f"# {result['title']}\n\n{markdown}\n",
            file_name="project-brief.md",
            mime="text/markdown",
        )

    with tabs[5]:
        if not result["questions"]:
            st.info("No clarification questions generated.")
        for question in result["questions"]:
            st.markdown(f"**{question['priority']} priority:** {question['text']}")
            st.caption(f"Related to: {question['related']}. {question['reason']}")

    st.info(
        "Rule-based analysis is a draft. Review all requirements and confirm "
        "unresolved decisions before beginning development."
    )
