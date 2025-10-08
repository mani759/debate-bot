from flask import Flask, request, jsonify, render_template
import requests
import sqlite3
import json
from datetime import datetime

app = Flask(__name__)

# API Configuration
API_KEY = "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"
API_URL = "https://openrouter.ai/api/v1/chat/completions"

Headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json", 
    "HTTP-Referer": "http://localhost",
}

# Global variables for current debate session
current_debate = {
    "history": "",
    "topic": "",
    "bot_stance": "",
    "user_stance": "",
    "turn_count": 0
}

# Database initialization
def init_db():
    conn = sqlite3.connect('debates.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS debates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            topic TEXT NOT NULL,
            bot_stance TEXT NOT NULL,
            user_stance TEXT NOT NULL,
            full_history TEXT NOT NULL,
            turn_count INTEGER NOT NULL,
            rating REAL,
            rating_explanation TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

# Initialize database on startup
init_db()

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/debate", methods=["POST"])
def debate():
    global current_debate

    user_input = request.json.get("user_input")
    topic = request.json.get("topic")
    bot_stance = request.json.get("bot_stance")
    user_stance = request.json.get("user_stance")

    # Initialize or update current debate session
    if current_debate["topic"] != topic or current_debate["bot_stance"] != bot_stance:
        current_debate = {
            "history": "",
            "topic": topic,
            "bot_stance": bot_stance,
            "user_stance": user_stance,
            "turn_count": 0
        }

    current_debate["history"] += f"User({user_stance}): {user_input}\n"
    current_debate["turn_count"] += 1

    messages = [
        {
            "role": "system",
            "content": "You are a debate bot AI. Keep your arguments short, clear, and under 150 words. Be respectful but firm in your position."
        },
        {
            "role": "user",
            "content": f"Topic: {topic}\nStance: {bot_stance}\nHistory:\n{current_debate['history']}\nMake a concise argument."
        }
    ]

    data = {
        "model": "openai/gpt-3.5-turbo",
        "messages": messages,
        "max_tokens": 150,
        "temperature": 0.7
    }

    try:
        response = requests.post(API_URL, headers=Headers, json=data)
        result = response.json()

        if "error" in result:
            return jsonify({"error": result["error"]["message"]}), 400

        bot_response = result["choices"][0]["message"]["content"]
        current_debate["history"] += f"Bot({bot_stance}): {bot_response}\n"

        return jsonify({
            "bot_response": bot_response,
            "turn_count": current_debate["turn_count"]
        })

    except Exception as e:
        return jsonify({"error": f"API request failed: {str(e)}"}), 500

@app.route("/complete_debate", methods=["POST"])
def complete_debate():
    global current_debate

    if not current_debate["history"]:
        return jsonify({"error": "No active debate to complete"}), 400

    try:
        # Generate debate rating using AI
        rating_result = rate_debate(
            current_debate["topic"],
            current_debate["history"],
            current_debate["bot_stance"],
            current_debate["user_stance"]
        )

        # Save to database
        conn = sqlite3.connect('debates.db')
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO debates (topic, bot_stance, user_stance, full_history, turn_count, rating, rating_explanation)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            current_debate["topic"],
            current_debate["bot_stance"], 
            current_debate["user_stance"],
            current_debate["history"],
            current_debate["turn_count"],
            rating_result["rating"],
            rating_result["explanation"]
        ))

        debate_id = cursor.lastrowid
        conn.commit()
        conn.close()

        # Reset current debate
        current_debate = {"history": "", "topic": "", "bot_stance": "", "user_stance": "", "turn_count": 0}

        return jsonify({
            "success": True,
            "debate_id": debate_id,
            "rating": rating_result["rating"],
            "explanation": rating_result["explanation"],
            "message": "Debate completed and saved successfully!"
        })

    except Exception as e:
        return jsonify({"error": f"Failed to complete debate: {str(e)}"}), 500

def rate_debate(topic, history, bot_stance, user_stance):
    """Rate the debate using AI analysis"""

    rating_prompt = f"""
    Please analyze this debate and provide a rating from 1-10 (where 10 is excellent) based on:
    - Quality of arguments from both sides
    - Logic and reasoning
    - Evidence provided
    - Respectful discourse
    - Overall engagement

    Topic: {topic}
    Bot Position: {bot_stance}
    User Position: {user_stance}

    Full Debate History:
    {history}

    Please respond with ONLY a JSON object in this format:
    {{"rating": 8.5, "explanation": "Brief explanation of the rating"}}
    """

    messages = [
        {
            "role": "system",
            "content": "You are an expert debate judge. Analyze debates objectively and provide fair ratings with constructive feedback."
        },
        {
            "role": "user",
            "content": rating_prompt
        }
    ]

    data = {
        "model": "openai/gpt-3.5-turbo",
        "messages": messages,
        "max_tokens": 200,
        "temperature": 0.3
    }

    try:
        response = requests.post(API_URL, headers=Headers, json=data)
        result = response.json()

        if "error" in result:
            return {"rating": 5.0, "explanation": "Could not generate rating due to API error"}

        # Parse the AI response to extract rating
        ai_response = result["choices"][0]["message"]["content"]

        # Try to extract JSON from the response
        try:
            # Find JSON-like content in the response
            import re
            json_match = re.search(r'{.*}', ai_response, re.DOTALL)
            if json_match:
                rating_data = json.loads(json_match.group())
                return {
                    "rating": float(rating_data.get("rating", 5.0)),
                    "explanation": rating_data.get("explanation", "Rating provided by AI judge")
                }
        except:
            pass

        # Fallback: extract number from response
        import re
        numbers = re.findall(r'\\d+\\.?\\d*', ai_response)
        rating = float(numbers[0]) if numbers else 5.0
        rating = max(1.0, min(10.0, rating))  # Ensure rating is between 1-10

        return {
            "rating": rating,
            "explanation": ai_response[:200] + "..." if len(ai_response) > 200 else ai_response
        }

    except Exception as e:
        return {"rating": 5.0, "explanation": f"Could not generate rating: {str(e)}"}

@app.route("/get_debate_history", methods=["GET"])
def get_debate_history():
    """Endpoint to retrieve past debates"""
    try:
        conn = sqlite3.connect('debates.db')
        cursor = conn.cursor()
        cursor.execute('''
            SELECT id, topic, bot_stance, user_stance, rating, rating_explanation, created_at, turn_count
            FROM debates 
            ORDER BY created_at DESC 
            LIMIT 10
        ''')

        debates = cursor.fetchall()
        conn.close()

        debate_list = []
        for debate in debates:
            debate_list.append({
                "id": debate[0],
                "topic": debate[1],
                "bot_stance": debate[2],
                "user_stance": debate[3],
                "rating": debate[4],
                "explanation": debate[5],
                "date": debate[6],
                "turns": debate[7]
            })

        return jsonify({"debates": debate_list})

    except Exception as e:
        return jsonify({"error": f"Failed to retrieve debates: {str(e)}"}), 500

@app.route("/reset_debate", methods=["POST"])
def reset_debate():
    """Reset the current debate session"""
    global current_debate
    current_debate = {"history": "", "topic": "", "bot_stance": "", "user_stance": "", "turn_count": 0}
    return jsonify({"success": True, "message": "Debate session reset"})

if __name__ == "__main__":
    app.run(debug=True)
