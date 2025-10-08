# Enhanced Debate Bot

A Flask-based debate bot that allows users to debate with an AI on various topics, complete debates, receive AI ratings, and store debate history in a database.

## New Features Added:
✅ **Complete Debate Button** - Finish debates and get ratings
✅ **AI-Powered Rating System** - Get 1-10 ratings with explanations  
✅ **Database Storage** - All debates stored in SQLite database
✅ **Debate History** - View past debates and ratings
✅ **Reset Functionality** - Clear current debate session
✅ **Turn Counter** - Track debate progress
✅ **Improved UI** - Better responsive design

## Setup Instructions:

1. **Install Dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Create Templates Folder:**
   ```bash
   mkdir templates
   mv index.html templates/
   ```

3. **Run the Application:**
   ```bash
   python main.py
   ```

4. **Access the App:**
   Open your browser and go to `http://localhost:5000`

## Database:
- SQLite database (`debates.db`) will be created automatically
- Stores: topic, stances, full history, turn count, rating, explanation, timestamp

## API Endpoints:
- `GET /` - Main debate interface
- `POST /debate` - Send debate message
- `POST /complete_debate` - Complete and rate current debate
- `POST /reset_debate` - Reset current debate session
- `GET /get_debate_history` - Retrieve past debates

## Usage:
1. Choose a debate topic and stances
2. Exchange arguments with the AI bot
3. Click "Complete Debate" after at least 2 turns
4. View your rating and explanation
5. Check debate history to see past debates

## Rating Criteria:
The AI judges debates based on:
- Quality of arguments from both sides
- Logic and reasoning
- Evidence provided
- Respectful discourse
- Overall engagement

Scores range from 1-10 with detailed explanations.
