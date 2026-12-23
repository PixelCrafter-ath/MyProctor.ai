import os
import time
import json
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

# Global client to avoid scope issues
_global_client = None

def get_client():
    global _global_client
    if _global_client is not None:
        return _global_client
        
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY not found in environment variables or .env file.")
    
    _global_client = Groq(api_key=api_key)
    return _global_client

def generate_subjective_questions(subject, topic, count=5):
    """
    Generate subjective exam questions and return them as objects with marks.
    """
    try:
        # Explicitly get the client
        client_local = get_client()
        if client_local is None:
             raise ValueError("Failed to initialize Groq client")
             
        count = min(int(count), 5)
        # UPDATED MODEL: Using llama-3.3-70b-versatile as llama3-8b-8192 is decommissioned
        response = client_local.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user",
                "content": f"Write {count} subjective exam questions for {subject} - {topic}. Number them 1. to {count}. Questions only."}],
            max_tokens=400,
            temperature=0.7
        )
        raw = response.choices[0].message.content.strip()
        questions = []
        for line in raw.split('\n'):
            line = line.strip()
            if line and line[0].isdigit():
                clean = line.split('.', 1)[-1].strip()
                if not clean:
                     clean = line.split(')', 1)[-1].strip()
                if clean:
                    # Return object with default marks
                    questions.append({"question": clean, "marks": 10})
        
        if not questions:
            # Fallback parsing
            lines = [l.strip() for l in raw.split('\n') if l.strip()]
            for l in lines[:5]:
                questions.append({"question": l, "marks": 10})
            
        return {"success": True, "questions": questions[:5]}
    except Exception as e:
        import traceback
        traceback.print_exc() # Print to server console for debugging
        return {"success": False, "error": f"AI Generator Error: {str(e)}"}

def generate_mcq_questions(subject, topic, count=10, difficulty='medium'):
    """
    Generates MCQ questions in a structured format.
    """
    try:
        # Explicitly get the client
        client_local = get_client()
        if client_local is None:
             raise ValueError("Failed to initialize Groq client")
             
        count = min(int(count), 20)
        
        prompt = f"""Generate {count} multiple-choice questions (MCQs) about "{topic}" ({subject}) at {difficulty} difficulty.
Return ONLY a valid JSON array of objects with keys: "question", "a", "b", "c", "d", "ans", "marks".
"ans" must be "a", "b", "c", or "d". "marks" should be 1.
No markdown, no explanation."""

        # UPDATED MODEL: Using llama-3.3-70b-versatile as llama3-8b-8192 is decommissioned
        response = client_local.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=2000,
            temperature=0.7
        )
        
        raw = response.choices[0].message.content.strip()
        if '```' in raw:
            raw = raw.split('```')[1]
            if raw.startswith('json'):
                raw = raw[4:]
        raw = raw.strip()
        
        try:
            questions = json.loads(raw)
            return {"success": True, "questions": questions, "count": len(questions)}
        except json.JSONDecodeError:
            if not raw.endswith(']'):
                last_brace = raw.rfind('}')
                if last_brace != -1:
                    raw = raw[:last_brace+1] + ']'
                    questions = json.loads(raw)
                    return {"success": True, "questions": questions, "count": len(questions)}
            raise ValueError("Failed to parse AI response as JSON")
            
    except Exception as e:
        import traceback
        traceback.print_exc() # Print to server console
        return {"success": False, "error": f"AI Generator Error: {str(e)}"}

def generate_practical_questions(subject, topic, count=3):
    """
    Generates practical/coding exam questions.
    """
    try:
        client_local = get_client()
        if client_local is None:
             raise ValueError("Failed to initialize Groq client")
             
        count = min(int(count), 5)
        
        prompt = f"Generate {count} practical/coding exam questions for {subject} - {topic}. Each should include a problem statement and a brief hint of the solution. Format: 1. Question: ... Hint: ... Number them 1. to {count}."

        response = client_local.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=800,
            temperature=0.7
        )
        
        raw = response.choices[0].message.content.strip()
        questions = []
        # Simple parsing for practical questions
        sections = raw.split('\n\n')
        for sec in sections:
            if 'Question:' in sec:
                try:
                    q_part = sec.split('Question:')[1].split('Hint:')[0].strip()
                    h_part = sec.split('Hint:')[1].strip() if 'Hint:' in sec else "N/A"
                    questions.append({"question": q_part, "hint": h_part, "marks": 20})
                except:
                    continue
        
        if not questions:
            # Fallback
            lines = [l.strip() for l in raw.split('\n') if l.strip()][:count]
            for l in lines:
                questions.append({"question": l, "hint": "Follow requirements", "marks": 20})

        return {"success": True, "questions": questions[:count]}
    except Exception as e:
        import traceback
        traceback.print_exc()
        return {"success": False, "error": f"AI Generator Error: {str(e)}"}
