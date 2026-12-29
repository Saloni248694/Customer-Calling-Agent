
import streamlit as st
import pandas as pd

from app.graph.workflow import run_workflow
from app.graph.storage import get_available_appointments


# --------------------------------------------------
# Page configuration
# --------------------------------------------------

st.set_page_config(
    page_title="Customer Calling Agent",
    page_icon="📞",
    layout="wide",
)


# --------------------------------------------------
# Session state
# --------------------------------------------------

if "last_result" not in st.session_state:
    st.session_state.last_result = None

if "last_action" not in st.session_state:
    st.session_state.last_action = None

if "last_appointment_id" not in st.session_state:
    st.session_state.last_appointment_id = None


# --------------------------------------------------
# Sidebar
# --------------------------------------------------

st.sidebar.title("📞 Calling Agent")

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Call Simulator",
        "Call History",
        "Technician Schedule",
        "Human Handoff",
        "RAG Testing",
    ],
)

st.sidebar.caption(
    "Customer Calling Agent — Database Connected"
)


# --------------------------------------------------
# Database helper
# --------------------------------------------------

def load_appointments():

    try:
        return get_available_appointments()

    except Exception as error:
        st.error(
            f"PostgreSQL error: {error}"
        )
        return None


# --------------------------------------------------
# Dashboard
# --------------------------------------------------

if page == "Dashboard":

    st.title("📊 Customer Calling Agent")

    st.caption(
        "AI-powered repair appointment confirmation system."
    )

    appointments = load_appointments()

    if appointments is None:
        st.stop()

    if not appointments:
        st.warning(
            "No appointments found in PostgreSQL."
        )
        st.info(
            "Add customer and appointment records "
            "to your database first."
        )
        st.stop()

    df = pd.DataFrame(appointments)

    total = len(df)

    confirmed = (
        df["status"] == "confirmed"
    ).sum()

    cancelled = (
        df["status"] == "cancelled"
    ).sum()

    rescheduled = (
        df["status"] == "rescheduled"
    ).sum()

    handoff = (
        df["status"] == "escalated"
    ).sum()

    no_answer = (
        df["status"] == "no_answer"
    ).sum()

    c1, c2, c3 = st.columns(3)

    c1.metric("Total Appointments", total)
    c2.metric("Confirmed", int(confirmed))
    c3.metric("Cancelled", int(cancelled))

    c4, c5, c6 = st.columns(3)

    c4.metric("Rescheduled", int(rescheduled))
    c5.metric("No Answer", int(no_answer))
    c6.metric("Human Handoff", int(handoff))

    st.divider()

    st.subheader("Appointment Status Summary")

    st.bar_chart(
        df["status"].value_counts()
    )

    st.subheader("Database Appointment Records")

    st.dataframe(
        df,
        width="stretch",
        hide_index=True,
    )


# --------------------------------------------------
# Call Simulator
# --------------------------------------------------

elif page == "Call Simulator":

    st.title("📞 Customer Calling Simulator")

    st.write(
        "Simulate customer responses and execute "
        "the actual LangGraph workflow."
    )

    # Fetch actual appointments from PostgreSQL

    appointments = load_appointments()

    if appointments is None:
        st.stop()

    if not appointments:

        st.warning(
            "No appointments available in PostgreSQL."
        )

        st.info(
            "Create an appointment before running the simulator."
        )

        st.stop()

    # Display actual appointment records

    appointment_options = {
        (
            f"ID: {item['id']} | "
            f"{item['customer']} | "
            f"{item['appliance']} | "
            f"{item['date']} | "
            f"{item['slot']}"
        ): item["id"]

        for item in appointments
    }

    selected_appointment = st.selectbox(
        "Select Appointment",
        options=list(appointment_options.keys()),
    )

    appointment_id = appointment_options[
        selected_appointment
    ]

    selected_record = next(
        item
        for item in appointments
        if item["id"] == appointment_id
    )

    # Customer information

    st.divider()

    st.subheader("Customer Information")

    c1, c2 = st.columns(2)

    c1.write(
        f"**Customer:** {selected_record['customer']}"
    )

    c1.write(
        f"**Phone:** {selected_record['phone']}"
    )

    c1.write(
        f"**Appliance:** {selected_record['appliance']}"
    )

    c2.write(
        f"**Appointment Date:** {selected_record['date']}"
    )

    c2.write(
        f"**Original Slot:** {selected_record['slot']}"
    )

    c2.write(
        f"**Current Status:** {selected_record['status']}"
    )

    st.divider()

    # Customer response

    st.subheader("1. Customer Response")

    st.info(
        "Agent: Hello! Your repair visit is scheduled. "
        "Reply 1 to confirm, 2 to cancel, "
        "or 3 to reschedule."
    )

    action = st.radio(
        "Select customer response",
        [
            "Confirm",
            "Cancel",
            "Reschedule",
            "Wrong Input (7)",
            "No Answer",
            "Do Not Call",
            "Safety Issue",
        ],
    )

    st.divider()

    # Customer details

    st.subheader("2. Customer Details")

    language = st.selectbox(
        "Customer Language",
        ["English", "Hindi"],
        index=(
            1 if selected_record["language"].lower() == "hi"
            else 0
        ),
    )

    appliance_options = [
        "ac",
        "washing_machine",
        "refrigerator",
        "fan",
        "geyser",
        "microwave",
        "television",
        "tubelight",
    ]

    current_appliance = selected_record["appliance"]

    if current_appliance in appliance_options:
        appliance_index = appliance_options.index(
            current_appliance
        )
    else:
        appliance_options.append(current_appliance)
        appliance_index = len(appliance_options) - 1

    appliance = st.selectbox(
        "Appliance",
        appliance_options,
        index=appliance_index,
    )

    if language == "English":

        problem_placeholder = (
            "Example: AC is not cooling"
        )

        landmark_placeholder = "Near City Mall"

    else:

        problem_placeholder = (
            "उदाहरण: फ्रिज ठंडा नहीं कर रहा है"
        )

        landmark_placeholder = "सिटी मॉल के पास"

    problem = st.text_input(
        "Appliance Problem",
        placeholder=problem_placeholder,
    )

    landmark = st.text_input(
        "Address Landmark",
        value=selected_record["address"],
        placeholder=landmark_placeholder,
    )

    preferred_slot = st.selectbox(
        "Preferred Time Slot",
        [
            "09:00-11:00",
            "11:00-13:00",
            "14:00-16:00",
            "16:00-18:00",
        ],
    )

    safety_issue = st.selectbox(
        "Safety issue (if any)",
        [
            "None",
            "Burning smell",
            "Gas smell",
            "Sparking",
            "Smoke",
        ],
    )

    st.caption(
        "For confirmation, the original appointment slot "
        "is retained unless another slot is requested. "
        "For rescheduling, the preferred slot is used."
    )

    st.divider()

    # Execute workflow

    if st.button(
        "🚀 Execute AI Workflow",
        type="primary",
        width="stretch",
    ):

        replies = []

        if action == "Confirm":
            replies = ["1"]

        elif action == "Cancel":
            replies = ["2"]

        elif action == "Reschedule":
            replies = ["3"]

        elif action == "Wrong Input (7)":
            replies = ["7", "8"]

        elif action == "No Answer":
            replies = []

        elif action == "Do Not Call":
            replies = ["Do not call me again"]

        elif action == "Safety Issue":

            replies = [
                "1",
                safety_issue if safety_issue != "None"
                else "burning smell",
            ]

        # Add customer details

        if action in ["Confirm", "Reschedule"]:

            if not problem.strip():
                st.warning(
                    "Please enter the appliance problem."
                )
                st.stop()

            if not landmark.strip():
                st.warning(
                    "Please enter the address landmark."
                )
                st.stop()

            details_text = (
                f"appliance: {appliance} | "
                f"problem: {problem} | "
                f"landmark: {landmark} | "
                f"time: {preferred_slot}"
            )

            replies.append(details_text)

        try:

            with st.spinner(
                "Running LangGraph agents..."
            ):

                result = run_workflow(
                    appointment_id,
                    replies,
                )

            st.session_state.last_result = result

            st.session_state.last_action = action

            st.session_state.last_appointment_id = (
                appointment_id
            )

            st.success(
                "Workflow executed successfully!"
            )

        except Exception as error:

            st.error(
                f"Workflow execution failed: {error}"
            )

    # Workflow results

    result = st.session_state.last_result

    if (
        result
        and st.session_state.last_appointment_id
        == appointment_id
    ):

        st.divider()

        st.subheader("3. Agent Decision")

        col1, col2 = st.columns(2)

        col1.metric(
            "Customer Action",
            st.session_state.last_action,
        )

        col2.metric(
            "Final Outcome",
            result.get("outcome", "Unknown"),
        )

        st.write("**Decision Reason:**")

        st.info(
            result.get(
                "reason",
                "No reason available",
            )
        )

        # Extracted details

        details = result.get("details") or {}

        if details:

            st.subheader(
                "4. Extracted Customer Details"
            )

            st.json(details)

            if details.get("complete"):

                st.success(
                    "All required customer details extracted."
                )

            else:

                st.warning(
                    "Some details are missing. "
                    "Human review may be required."
                )

        # Safety issue

        if result.get("urgent"):

            st.error(
                "🚨 Urgent safety issue. "
                "Human intervention required."
            )

        # Technician assignment

        st.subheader(
            "5. Technician Assignment"
        )

        st.write(
            "**Technician ID:**",
            result.get(
                "technician_id",
                "Not assigned",
            ),
        )

        st.write(
            "**Appointment Slot:**",
            result.get(
                "slot",
                "Not assigned",
            ),
        )

        # Transcript

        st.subheader(
            "6. Conversation Transcript"
        )

        for turn in result.get("turns", []):

            if turn.get("role") == "agent":

                st.info(
                    "🤖 Agent: "
                    + turn.get("text", "")
                )

            else:

                st.success(
                    "👤 Customer: "
                    + turn.get("text", "")
                )

        # Download result

        st.download_button(
            "Download Workflow Result",
            data=pd.Series(result).to_json(
                force_ascii=False,
                indent=4,
            ),
            file_name="calling_agent_result.json",
            mime="application/json",
        )


# --------------------------------------------------
# Call History
# --------------------------------------------------

elif page == "Call History":

    st.title("📋 Call History")

    try:

        from app.db.mongo import (
            CALL_TRANSCRIPTS,
            get_client,
            get_database,
        )

        client = get_client()

        try:

            database = get_database(client)

            records = list(
                database[CALL_TRANSCRIPTS].find(
                    {},
                    {"_id": 0},
                ).sort("appointment_id", 1)
            )

        finally:
            client.close()

        if records:

            history_df = pd.DataFrame(records)

            selected = st.selectbox(
                "Filter by outcome",
                ["All"] + sorted(
                    history_df["outcome"]
                    .fillna("Unknown")
                    .unique()
                    .tolist()
                ),
            )

            if selected != "All":

                history_df = history_df[
                    history_df["outcome"] == selected
                ]

            st.dataframe(
                history_df,
                width="stretch",
                hide_index=True,
            )

            st.caption(
                f"Showing {len(history_df)} records."
            )

        else:

            st.info(
                "No call history found in MongoDB yet."
            )

    except Exception as error:

        st.error(
            f"Could not load call history: {error}"
        )


# --------------------------------------------------
# Technician Schedule
# --------------------------------------------------

elif page == "Technician Schedule":

    st.title("🛠️ Technician Schedule")

    appointments = load_appointments()

    if appointments is None:
        st.stop()

    if appointments:

        schedule = pd.DataFrame(appointments)

        schedule = schedule[
            schedule["technician_id"].notna()
        ]

        st.dataframe(
            schedule[
                [
                    "customer",
                    "appliance",
                    "technician_id",
                    "date",
                    "slot",
                    "status",
                ]
            ],
            width="stretch",
            hide_index=True,
        )

    else:

        st.info(
            "No technician appointments found."
        )


# --------------------------------------------------
# Human Handoff
# --------------------------------------------------

elif page == "Human Handoff":

    st.title("🙋 Human Review Cases")

    try:

        from app.db.models import Escalation
        from app.db.postgres import get_sessionmaker

        session = get_sessionmaker()()

        try:

            cases = (
                session.query(Escalation)
                .order_by(Escalation.id.desc())
                .all()
            )

            handoff_records = [
                {
                    "Escalation ID": case.id,
                    "Appointment ID": case.appointment_id,
                    "Reason": case.reason,
                    "Status": case.status,
                }
                for case in cases
            ]

        finally:

            session.close()

        if handoff_records:

            st.warning(
                f"{len(handoff_records)} human review cases."
            )

            st.dataframe(
                pd.DataFrame(handoff_records),
                width="stretch",
                hide_index=True,
            )

        else:

            st.success(
                "No pending human review cases."
            )

    except Exception as error:

        st.error(
            f"Could not load human handoff records: {error}"
        )


# --------------------------------------------------
# RAG Testing
# --------------------------------------------------

elif page == "RAG Testing":

    st.title("📚 RAG Knowledge Assistant")

    st.write(
        "Ask questions about repair services, "
        "service charges and appliance prices."
    )

    question = st.text_input(
        "Enter your question",
        placeholder="How much does AC repair cost?",
    )

    if st.button(
        "🔍 Search Knowledge Base",
        type="primary",
    ):

        if not question.strip():

            st.warning(
                "Please enter a question."
            )

        else:

            try:

                from app.rag.retriever import answer_question

                with st.spinner(
                    "Searching knowledge base..."
                ):

                    response = answer_question(question)

                st.subheader("Agent Response")

                st.write(
                    response.get("answer")
                )

                st.write(
                    "**Reason:**",
                    response.get("reason", ""),
                )

                st.write(
                    "**Sources:**",
                    ", ".join(
                        response.get("sources", [])
                    ),
                )

                st.write(
                    "**Retrieval score:**",
                    response.get("score", "N/A"),
                )

                if response.get("escalate"):

                    st.warning(
                        "Human handoff required. "
                        + response.get("reason", "")
                    )

                else:

                    st.success(
                        "Knowledge-base response retrieved."
                    )

                with st.expander(
                    "Retrieved Documents"
                ):

                    st.write(
                        response.get(
                            "matched_document",
                            response.get("sources", []),
                        )
                    )

            except Exception as error:

                st.error(
                    f"RAG execution failed: {error}"
                )


# --------------------------------------------------
# Footer
# --------------------------------------------------

st.divider()

st.caption(
    "Customer Calling Agent | LangGraph | LangChain | "
    "PostgreSQL | MongoDB | RAG | Demo"
)
