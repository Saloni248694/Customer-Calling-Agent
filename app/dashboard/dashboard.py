
import streamlit as st
import pandas as pd
from app.graph.workflow import run_workflow

# --------------------------------------------------
# Page configuration
# --------------------------------------------------
st.set_page_config(
    page_title="Customer Calling Agent",
    page_icon="📞",
    layout="wide"
)

# --------------------------------------------------
# Demo data
# These will be replaced with database records later.
# --------------------------------------------------

calls = [
    {
        "Customer": "Rahul Sharma",
        "Phone": "XXXXXX1234",
        "Response": "Confirmed",
        "Call Status": "Answered",
        "Language": "English",
        "Technician": "Technician 1",
        "Time Slot": "10:00 AM"
    },
    {
        "Customer": "Priya Verma",
        "Phone": "XXXXXX2345",
        "Response": "Reschedule",
        "Call Status": "Answered",
        "Language": "Hindi",
        "Technician": "Technician 2",
        "Time Slot": "12:00 PM"
    },
    {
        "Customer": "Amit Patel",
        "Phone": "XXXXXX3456",
        "Response": "No response",
        "Call Status": "No Answer",
        "Language": "English",
        "Technician": "Not assigned",
        "Time Slot": "Not assigned"
    },
    {
        "Customer": "Sneha Gupta",
        "Phone": "XXXXXX4567",
        "Response": "Human handoff",
        "Call Status": "Answered",
        "Language": "Hindi",
        "Technician": "Pending",
        "Time Slot": "Pending"
    },
    {
        "Customer": "Vikas Singh",
        "Phone": "XXXXXX5678",
        "Response": "Cancelled",
        "Call Status": "Answered",
        "Language": "English",
        "Technician": "Not assigned",
        "Time Slot": "Not assigned"
    },
    {
        "Customer": "Anjali Mehta",
        "Phone": "XXXXXX6789",
        "Response": "Confirmed",
        "Call Status": "Answered",
        "Language": "Hindi",
        "Technician": "Technician 1",
        "Time Slot": "02:00 PM"
    },
    {
        "Customer": "Rohit Verma",
        "Phone": "XXXXXX7890",
        "Response": "Reschedule",
        "Call Status": "Answered",
        "Language": "English",
        "Technician": "Technician 2",
        "Time Slot": "03:00 PM"
    },
    {
        "Customer": "Neha Kapoor",
        "Phone": "XXXXXX8901",
        "Response": "Confirmed",
        "Call Status": "Answered",
        "Language": "English",
        "Technician": "Technician 3",
        "Time Slot": "10:00 AM"
    },
    {
        "Customer": "Arjun Malhotra",
        "Phone": "XXXXXX9012",
        "Response": "No response",
        "Call Status": "No Answer",
        "Language": "Hindi",
        "Technician": "Not assigned",
        "Time Slot": "Not assigned"
    },
    {
        "Customer": "Pooja Nair",
        "Phone": "XXXXXX0123",
        "Response": "Human handoff",
        "Call Status": "Answered",
        "Language": "English",
        "Technician": "Pending",
        "Time Slot": "Pending"
    }
]


df = pd.DataFrame(calls)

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
        "Human Handoff"
    ]
)

st.sidebar.caption("Customer Calling Agent — Demo Dashboard")

# --------------------------------------------------
# Dashboard page
# --------------------------------------------------
if page == "Dashboard":

    st.title("📊 Customer Calling Agent Dashboard")
    st.caption("Monitor customer calls and repair visit confirmations.")

    total_calls = len(df)
    confirmed = len(df[df["Response"] == "Confirmed"])
    cancelled = len(df[df["Response"] == "Cancelled"])
    rescheduled = len(df[df["Response"] == "Reschedule"])
    handoff = len(df[df["Response"] == "Human handoff"])
    no_answer = len(df[df["Call Status"] == "No Answer"])

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Calls", total_calls)
    col2.metric("Confirmed Visits", confirmed)
    col3.metric("Cancelled Visits", cancelled)

    col4, col5, col6 = st.columns(3)

    col4.metric("Reschedule Requests", rescheduled)
    col5.metric("No Answer", no_answer)
    col6.metric("Human Handoffs", handoff)

    st.divider()

    st.subheader("Call Response Summary")

    response_counts = df["Response"].value_counts()
    st.bar_chart(response_counts)

    st.subheader("Recent Call Activity")
    st.dataframe(df, use_container_width=True, hide_index=True)



# --------------------------------------------------
# Call Simulator - Live LangGraph Integration
# --------------------------------------------------
elif page == "Call Simulator":

    st.title("📞 Customer Calling Simulator")

    st.write(
        "Select a customer and simulate their response "
        "to the automated calling agent."
    )

    appointment_id = st.selectbox(
        "Select Appointment ID",
        options=list(range(1, 11))
    )

    st.divider()

    st.subheader("Customer Response")

    st.info(
        "The calling agent asks the customer to confirm, "
        "cancel, or reschedule their repair visit."
    )

    customer_details = st.text_area(
        "Additional customer details (for confirmation/rescheduling)",
        placeholder=(
            "Example: Washing machine making noise. "
            "Landmark: Near City Mall. "
            "Preferred time: 2 PM."
        )
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        confirm = st.button(
            "1️⃣ Confirm Visit",
            type="primary",
            width="stretch"
        )

    with col2:
        cancel = st.button(
            "2️⃣ Cancel Visit",
            width="stretch"
        )

    with col3:
        reschedule = st.button(
            "3️⃣ Reschedule",
            width="stretch"
        )

    if confirm or cancel or reschedule:

        if confirm:
            reply = "1"
            action = "Confirm"

        elif cancel:
            reply = "2"
            action = "Cancel"

        else:
            reply = "3"
            action = "Reschedule"

        replies = [reply]

        if action in ["Confirm", "Reschedule"] and customer_details.strip():
            replies.append(customer_details.strip())

        try:
            with st.spinner("🤖 AI agents processing customer response..."):

                result = run_workflow(
                    appointment_id,
                    replies
                )

            st.session_state["last_result"] = result

            st.success("Workflow executed successfully!")

            st.subheader("Agent Decision")

            st.write("**Customer Action:**", action)

            st.write(
                "**Final Outcome:**",
                result.get("outcome", "Not available")
            )

            st.write(
                "**Decision Reason:**",
                result.get("reason", "No reason available")
            )

            if result.get("details"):
                st.subheader("Extracted Customer Details")

                st.json(result["details"])

            st.subheader("Conversation Transcript")

            for turn in result.get("turns", []):

                if turn["role"] == "agent":
                    st.info("🤖 Agent: " + turn["text"])

                else:
                    st.success("👤 Customer: " + turn["text"])

            if result.get("urgent"):
                st.error("⚠️ Urgent case: Human intervention required.")

        except Exception as error:
            st.error(f"Workflow execution failed: {error}")


# --------------------------------------------------
# Call history page
# --------------------------------------------------
elif page == "Call History":

    st.title("📋 Call History")

    selected_status = st.selectbox(
        "Filter by response",
        ["All"] + sorted(df["Response"].unique().tolist())
    )

    filtered_df = df.copy()

    if selected_status != "All":
        filtered_df = filtered_df[
            filtered_df["Response"] == selected_status
        ]

    st.dataframe(
        filtered_df,
        width="stretch",
        hide_index=True
    )

    st.caption(f"Showing {len(filtered_df)} call records.")


# --------------------------------------------------
# Technician schedule page
# --------------------------------------------------
elif page == "Technician Schedule":

    st.title("🛠️ Technician Schedule")

    schedule_df = df[
        df["Technician"].str.startswith("Technician")
    ][["Customer", "Technician", "Time Slot", "Response"]]

    if schedule_df.empty:
        st.info("No technician visits are available.")
    else:
        st.dataframe(
            schedule_df,
            use_container_width=True,
            hide_index=True
        )


# --------------------------------------------------
# Human handoff page
# --------------------------------------------------
elif page == "Human Handoff":

    st.title("🙋 Cases Requiring Human Attention")

    handoff_df = df[
        df["Response"] == "Human handoff"
    ]

    if handoff_df.empty:
        st.success("There are no cases requiring human attention.")
    else:
        st.warning(
            f"{len(handoff_df)} case(s) require human follow-up."
        )

        st.dataframe(
            handoff_df,
            use_container_width=True,
            hide_index=True
        )


# --------------------------------------------------
# Footer
# --------------------------------------------------
st.divider()
st.caption(
    "Customer Calling Agent | Demo dashboard — sample data only"
)
