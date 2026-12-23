"""Test Groq API connection"""
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

try:
    from groq import Groq
    
    # Get API key
    api_key = os.getenv('GROQ_API_KEY')
    
    if not api_key:
        print("❌ GROQ_API_KEY not found in .env file")
        exit(1)
    
    print("✅ GROQ_API_KEY loaded successfully")
    print(f"🔑 API Key starts with: {api_key[:10]}...")
    
    # Create client
    client = Groq(api_key=api_key)
    
    print("\n🧪 Testing Groq API with a simple request...")
    
    # Test the API
    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
            {"role": "user", "content": "Say 'Hello, Groq is working!' in one sentence."}
        ],
        temperature=0.7,
        max_tokens=100
    )
    
    print(f"\n✅ Response: {response.choices[0].message.content}")
    print("\n🎉 Groq API is working correctly!")
    
except ImportError as e:
    print(f"❌ Groq SDK not installed: {e}")
    print("💡 Run: pip install groq")
except Exception as e:
    print(f"❌ Error testing Groq API: {e}")
    import traceback
    traceback.print_exc()
