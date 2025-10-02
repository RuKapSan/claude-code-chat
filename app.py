"""Gradio UI for Twitter comment generator using Claude Agent SDK."""
import asyncio
import os
from dotenv import load_dotenv
import gradio as gr
from chat import Chat

load_dotenv()

# Global chat instance
chat = Chat()


async def respond_async(message: str, history: list, image):
    """
    Handle user message and generate response (async version).

    Args:
        message: User text input
        history: Chat history
        image: Uploaded/pasted image

    Yields:
        Tuple of (empty string, updated history, parsed options, options visibility)
    """
    print(f"\n[App] respond_async called: message={message[:50] if message else None}, image={image}")

    # Prepare images list
    images = []
    if image is not None:
        # Gradio provides image as file path or PIL Image
        if hasattr(image, 'name'):  # File object
            images.append(image.name)
            print(f"[App] Image added: {image.name}")
        else:  # PIL Image or path
            images.append(str(image))
            print(f"[App] Image added: {image}")

    # Add user message to history
    if image is not None:
        user_msg = f"{message} [📸 Image attached]" if message else "[📸 Image attached]"
    else:
        user_msg = message if message else "(empty message)"

    history.append((user_msg, None))
    print(f"[App] History updated, calling chat.send_message...")

    # Stream response from agent
    response_text = ""
    chunk_count = 0
    # Prepare empty updates for streaming (17 textboxes: 15 options + pick + alt)
    empty_boxes = [gr.update()] * 17

    async for chunk in chat.send_message(message, images):
        chunk_count += 1
        response_text += chunk
        # Update the last message with accumulated response
        history[-1] = (user_msg, response_text)
        if chunk_count % 10 == 0:
            print(f"[App] Streamed {chunk_count} chunks, {len(response_text)} chars total")
        yield "", history, [], gr.Column(visible=False), *empty_boxes

    print(f"[App] Streaming complete: {chunk_count} chunks, {len(response_text)} chars total")

    # Parse options from response (keeps full Context/Assessment in chat)
    options = parse_options(response_text)
    print(f"[App] Parsed {len(options)} options")

    # Separate pick/alt from regular options
    regular_options = []
    pick_text = None
    alt_text = None

    for opt in options:
        if opt.startswith("[PICK]"):
            pick_text = opt.replace("[PICK] ", "")
        elif opt.startswith("[ALT]"):
            alt_text = opt.replace("[ALT] ", "")
        else:
            regular_options.append(opt)

    # Create textbox updates for 15 option boxes
    box_updates = []
    for i in range(15):
        if i < len(regular_options):
            box_updates.append(gr.update(visible=True, value=regular_options[i]))
        else:
            box_updates.append(gr.update(visible=False, value=""))

    # Pick and alt updates
    pick_update = gr.update(visible=bool(pick_text), value=pick_text or "")
    alt_update = gr.update(visible=bool(alt_text), value=alt_text or "")

    # Show options row if options found
    yield "", history, options, gr.Column(visible=len(options) > 0), *box_updates, pick_update, alt_update


def parse_options(text: str) -> list:
    """Extract ALL comment options from Claude's response (15+ variants)."""
    import re
    options = []

    # Extract all numbered options with quotes (1. "text", 2. "text", 3. "text")
    # This works for all 5 style categories
    pattern = r'\d+\.\s*["\']([^"\']+)["\']'
    matches = re.findall(pattern, text)

    for match in matches:
        if match.strip():
            options.append(match.strip())

    # Also extract Pick and Alternative pick
    pick_match = re.search(r'\*\*Pick:\*\*[^-]*-\s*["\']([^"\']+)["\']', text)
    if pick_match:
        options.append(f"[PICK] {pick_match.group(1).strip()}")

    alt_match = re.search(r'\*\*Alternative pick:\*\*[^-]*-\s*["\']([^"\']+)["\']', text)
    if alt_match:
        options.append(f"[ALT] {alt_match.group(1).strip()}")

    print(f"[App] Extracted {len(options)} options from response")
    return options


def respond(message: str, history: list, image):
    """Sync wrapper for async respond function."""
    import asyncio

    # Get or create event loop
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

    async def _run():
        async for result in respond_async(message, history, image):
            yield result

    gen = _run()

    try:
        while True:
            try:
                result = loop.run_until_complete(gen.__anext__())
                # Unpack 4 values: msg, chatbot, options_state, options_row
                yield result
            except StopAsyncIteration:
                break
    except Exception as e:
        print(f"[App] Error in respond: {e}")
        raise


def clear_conversation():
    """Clear the conversation history (just reload page or restart)."""
    return []


def create_ui():
    """Create Gradio interface."""
    with gr.Blocks(title="Twitter Comment Generator", theme=gr.themes.Soft()) as demo:
        gr.Markdown("# 🐦 Twitter Comment Generator\nGenerate engaging Twitter comments using Claude Agent SDK")

        chatbot = gr.Chatbot(
            label="Chat",
            height=500
        )

        # Quick copy buttons for options
        with gr.Column(visible=False) as options_row:
            gr.Markdown("### 📋 Quick Copy Options")

            # 15 option textboxes (3 rows x 5)
            option_boxes = []
            for row_num in range(3):
                with gr.Row():
                    for col_num in range(5):
                        idx = row_num * 5 + col_num
                        box = gr.Textbox(
                            label=f"Option {idx+1}",
                            interactive=False,
                            visible=False,
                            lines=1,
                            max_lines=2,
                            show_copy_button=True
                        )
                        option_boxes.append(box)

            gr.Markdown("---")
            gr.Markdown("### ✅ Recommended")

            # Pick and Alternative (separate section below)
            with gr.Row():
                pick_box = gr.Textbox(
                    label="✅ PICK",
                    interactive=False,
                    visible=False,
                    lines=1,
                    max_lines=2,
                    show_copy_button=True
                )
                alt_box = gr.Textbox(
                    label="🔄 ALTERNATIVE",
                    interactive=False,
                    visible=False,
                    lines=1,
                    max_lines=2,
                    show_copy_button=True
                )

        # Hidden state to store parsed options
        options_state = gr.State([])

        with gr.Row():
            with gr.Column(scale=4):
                msg = gr.Textbox(
                    label="Your message (optional)",
                    placeholder="Describe the tweet or leave empty to just analyze the image...",
                    lines=3
                )
            with gr.Column(scale=1):
                img = gr.Image(
                    label="Image (paste or upload)",
                    type="filepath",
                    height=150
                )

        with gr.Row():
            submit_btn = gr.Button("Generate Comments", variant="primary", scale=2)
            copy_btn = gr.Button("📋 Copy Last Response", variant="secondary", scale=1)
            clear_btn = gr.Button("Clear Chat", variant="secondary", scale=1)

        # Hidden textbox for clipboard functionality
        clipboard_text = gr.Textbox(visible=False)

        gr.Markdown("""
        ### 💡 Tips:
        - Paste tweet screenshots directly (Ctrl+V in image field)
        - Upload images from file explorer
        - Edit CLAUDE.md to customize your voice and style
        - Each query() call is independent - reload page for fresh start
        """)

        # Event handlers
        all_outputs = [msg, chatbot, options_state, options_row] + option_boxes + [pick_box, alt_box]

        submit_btn.click(
            respond,
            inputs=[msg, chatbot, img],
            outputs=all_outputs
        )

        msg.submit(
            respond,
            inputs=[msg, chatbot, img],
            outputs=all_outputs
        )

        def copy_last_response(history):
            """Extract last assistant response for copying."""
            if history and len(history) > 0:
                last_msg = history[-1]
                if isinstance(last_msg, tuple) and len(last_msg) > 1:
                    return last_msg[1] or ""
            return ""

        copy_btn.click(
            copy_last_response,
            inputs=[chatbot],
            outputs=[clipboard_text],
            js="(history, text) => {navigator.clipboard.writeText(text); return text;}"
        )

        clear_btn.click(
            clear_conversation,
            outputs=[chatbot]
        )

    return demo


if __name__ == "__main__":
    print("[App] Starting Twitter Comment Generator...")
    print("[App] Agent SDK uses Claude Code auth")

    # Agent SDK uses Claude Code auth, no need for explicit API key
    demo = create_ui()
    print("[App] Gradio UI created, launching on port 7860...")
    demo.launch(server_name="0.0.0.0", server_port=7860)
    print("[App] Gradio launched successfully!")
