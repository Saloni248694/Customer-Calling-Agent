
from app.rag.retriever import answer_question

questions = [
    "What are your service charges?",
    "How much does AC repair cost?",
    "Do you repair washing machines?",
    "What is the price of microwave repair?",
]

for question in questions:
    result = answer_question(question)
    print("\nQuestion:", question)
    print("Status:", result["status"])
    print("Answer:", result["answer"])
    print("Reason:", result["reason"])
    print("Sources:", result["sources"])
