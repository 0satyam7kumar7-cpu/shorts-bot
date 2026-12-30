Repository Overview
shorts-bot is an automated video generation and publishing bot designed to create short-form video content using Python, MoviePy, Flask, Edge-TTS, and Google Gemini.
---
Tech Stack & Setup
1. Python & Core Dependencies
Python 3.10+ recommended.
Install dependencies via pip:
pip install -r requirements.txt
2. MoviePy
Used for automated video editing, clip composition, and subtitle rendering.
3. Flask
Web server and API backend for triggering generation tasks and managing content.
Run locally with: python app.py
4. Edge-TTS
High-quality text-to-speech generation for voiceovers.
5. Google Gemini AI
Generates scripts, hooks, and metadata. Set your API key:
export GEMINI_API_KEY="your-api-key"
