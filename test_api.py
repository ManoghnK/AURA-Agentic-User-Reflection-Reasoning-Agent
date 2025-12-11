"""
AURA API Test Script
Quick command-line testing of the API
"""

import requests
import json
import config 


API_URL = "http://localhost:7860"

def test_full_flow():
    """Test complete post generation flow"""
    
    session_id = "test_session_123"
    
    print("="*70)
    print("🧪 TESTING AURA API")
    print("="*70)
    
    # Step 1: Process Topic
    print("\n1️⃣ Processing topic...")
    response = requests.post(f"{API_URL}/process-topic", json={
        "session_id": session_id,
        "topic": "Machine learning trends",
        "post_type": "AI Trend / News",
        "newsapi_key": config.NEWSAPI_KEY,
        "github_token": config.GITHUB_TOKEN
    })
    
    result = response.json()
    print(f"   ✅ {result['message']}")
    print(f"   📄 Summary: {result['data']['summary'][:100]}...")
    print(f"\n   Question 1: {result['data']['question']}")
    
    # Step 2: Answer first question
    print("\n2️⃣ Answering question 1...")
    answer1 = input("\n   Your answer: ")
    
    response = requests.post(f"{API_URL}/answer-question", json={
        "session_id": session_id,
        "answer": answer1
    })
    
    result = response.json()
    print(f"\n   {result['message']}")
    print(f"   Follow-up: {result['data']['question']}")
    
    # Step 3: Answer follow-up 1
    print("\n3️⃣ Answering follow-up 1...")
    answer2 = input("\n   Your answer: ")
    
    response = requests.post(f"{API_URL}/answer-question", json={
        "session_id": session_id,
        "answer": answer2
    })
    
    result = response.json()
    print(f"\n   {result['message']}")
    print(f"   Follow-up 2: {result['data']['question']}")
    
    # Continue for all questions...
    print("\n💡 Continue answering all questions to generate draft")
    print("   Or use the interactive docs: http://localhost:7860/docs")

if __name__ == "__main__":
    # Quick health check
    print("\n🏥 Health check...")
    r = requests.get(f"{API_URL}/health")
    print(f"   {r.json()}")
    
    print("\n" + "="*70)
    choice = input("\nRun full test? (y/n): ")
    
    if choice.lower() == 'y':
        test_full_flow()
    else:
        print("\n✅ API is running!")
        print(f"   Interactive docs: {API_URL}/docs")