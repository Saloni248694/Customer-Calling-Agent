from dotenv import load_dotenv
load_dotenv(override=True)

from langsmith import traceable
import os

@traceable(name="Customer Calling Agent Test")
def test_agent():
    return {
        "status": "success",
        "agent": "LangGraph",
        "message": "LangSmith tracing is working"
    }

print("Testing LangSmith...")
print("Project:", os.getenv("LANGSMITH_PROJECT"))

result = test_agent()

print("Result:", result)
print("Test completed.")