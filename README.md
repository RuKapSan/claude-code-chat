# Twitter Comment Generator - Claude Agent SDK

Generate engaging Twitter comments using Claude Agent SDK with automatic context management.

## Installation

```bash
# Install dependencies via uv
uv sync

# Setup environment
cp .env.example .env
# Add ANTHROPIC_API_KEY to .env
```

## Usage

```bash
uv run python app.py
```

Then open http://localhost:7860 in your browser.

## Features

- 🖼️ **Image Support**: Paste screenshots (Ctrl+V) or upload from file explorer
- 💬 **Streaming Responses**: Real-time comment generation
- 🧠 **Smart Memory**: Agent SDK automatically manages context
- 🎯 **Customizable Voice**: Edit CLAUDE.md to define your style
- 🔄 **Clear Chat**: Reset conversation while keeping your settings

## Files

- `app.py` - Gradio web interface
- `chat.py` - Agent SDK wrapper
- `CLAUDE.md` - System prompt + user memory/style
- `.env` - API key configuration

## Customization

Edit `CLAUDE.md` to customize:
- Your positioning on crypto/tech
- Communication style (serious/humorous/sarcastic)
- Preferred phrases and terminology
- What to avoid in comments

## How It Works

Uses Claude Agent SDK with:
- **CLAUDE.md** for system prompts and memory
- **Automatic context compaction** when approaching limits
- **Image analysis** for tweet screenshots
- **Multi-variant responses** for flexibility
