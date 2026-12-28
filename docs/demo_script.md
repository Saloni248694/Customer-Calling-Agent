
# Three-Minute Demo Script

## Project: Customer Calling Agent

### 0:00–0:25 Introduction

"Hello, today I am demonstrating my AI/ML Intern Assignment: Customer Calling Agent.

This project is designed for a home appliance repair service.

The system automatically simulates customer calls, confirms appointments, collects appliance details and decides whether to confirm, cancel, reschedule or escalate a booking.

I have implemented three agents using LangGraph and LangChain."

### 0:25–0:55 Calling Agent

"The first agent is the Calling Agent.

It loads the customer's appointment and presents three options:

1. Press 1 to confirm.
2. Press 2 to cancel.
3. Press 3 to reschedule.

It also handles invalid inputs, no-answer situations and do-not-call requests.

Every customer response is saved."

Demonstrate an invalid input and a normal confirmation.

### 0:55–1:30 Detail Agent

"The second agent is the Detail Agent.

When a customer confirms or reschedules, it collects:

- Appliance type.
- Appliance problem.
- Address landmark.
- Preferred appointment slot.

It supports both Hindi and English.

The extracted information is converted into structured JSON."

Show one Hindi and one English example.

### 1:30–2:10 Decision Agent

"The third agent is the Decision Agent.

It checks technician skills and availability before confirming appointments.

If a customer cancels, the system checks the waiting list and tries to assign the freed slot.

If the requested slot is unavailable, it keeps the original appointment.

Urgent and unclear cases are sent to human review."

Demonstrate a busy slot and a burning-smell safety case.

### 2:10–2:35 Databases and RAG

"I use PostgreSQL for customers, technicians, appointments and waiting-list information.

MongoDB stores call transcripts, extracted JSON and agent decision logs.

The RAG system retrieves information from the FAQ and price list.

If an answer is unavailable, it does not invent a price and sends the question for human assistance."

### 2:35–3:00 Conclusion

"The project uses LangGraph for agent orchestration, LangChain for model integration, and LangSmith for execution tracing.

I have also included automated tests, bilingual JSONL examples, an architecture diagram and an integration design.

The current demonstration uses mock data and text simulation.

Thank you."

## Demo Checklist

Before recording:

- Start PostgreSQL.
- Start MongoDB.
- Activate virtual environment.
- Run automated tests.
- Start Streamlit dashboard.
- Prepare Hindi and English examples.
- Prepare an urgent safety example.
- Open GitHub repository.

Do not display API keys, passwords or personal customer information.
