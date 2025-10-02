"""Chat wrapper using Claude Agent SDK with query() function."""
import base64
from pathlib import Path
from typing import List, AsyncIterator
from claude_agent_sdk import query, ClaudeAgentOptions, AssistantMessage, TextBlock
from claude_agent_sdk._internal.transport.subprocess_cli import SubprocessCLITransport
from PIL import Image


class Chat:
    """Chat interface using Claude Agent SDK query() function."""

    def __init__(self):
        # Use local Claude Code CLI (version 2.0.1) instead of global one
        self.cli_path = Path.home() / ".local/node_modules/.bin/claude"
        print(f"[Chat] Using Claude CLI: {self.cli_path}")
        print(f"[Chat] Claude Code uses its own OAuth auth, no API key needed")

        self.options = ClaudeAgentOptions(
            system_prompt={
                "type": "preset",
                "preset": "claude_code"
            },
            setting_sources=["project"],  # Load CLAUDE.md
            permission_mode="acceptEdits",
            allowed_tools=["Read"],  # Allow Read tool for images
            model="claude-sonnet-4-5"
        )

    def _encode_image(self, image_path: str) -> dict:
        """Encode image to base64 for API."""
        img = Image.open(image_path)

        # Determine media type
        media_type_map = {
            'PNG': 'image/png',
            'JPEG': 'image/jpeg',
            'JPG': 'image/jpeg',
            'WEBP': 'image/webp',
            'GIF': 'image/gif'
        }
        media_type = media_type_map.get(img.format, 'image/jpeg')

        # Read and encode
        with open(image_path, 'rb') as f:
            image_data = base64.standard_b64encode(f.read()).decode('utf-8')

        return {
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": media_type,
                "data": image_data
            }
        }

    async def send_message(self, text: str, images: List[str] = None) -> AsyncIterator[str]:
        """
        Send a message and stream the response.

        Args:
            text: User message text
            images: List of image file paths

        Yields:
            Response text chunks
        """
        print(f"[Chat] send_message called: text={text[:50] if text else None}, images={images}")

        # Build prompt - Agent SDK uses Read tool for images
        if images:
            import shutil
            # Copy images to working directory so SDK can find them
            copied_images = []
            for idx, img_path in enumerate(images):
                target = Path(f"temp_image_{idx}.png")
                shutil.copy2(img_path, target)
                copied_images.append(str(target))
                print(f"[Chat] Copied {img_path} -> {target}")

            # Explicitly ask Claude to read the files
            image_refs = "\n".join([f"Read the image file: {img}" for img in copied_images])
            prompt = f"{image_refs}\n\nUser request: {text or 'Analyze this image'}"
            print(f"[Chat] Prompt with {len(images)} image(s)")
        else:
            prompt = text
            print(f"[Chat] Text-only prompt")

        # Create transport with custom CLI path
        transport = SubprocessCLITransport(
            prompt=prompt,
            options=self.options,
            cli_path=self.cli_path
        )

        # Stream the response using query()
        print(f"[Chat] Calling query() with custom CLI transport")
        try:
            async for message in query(prompt=prompt, options=self.options, transport=transport):
                print(f"[Chat] Received message type: {type(message).__name__}")
                if isinstance(message, AssistantMessage):
                    for block in message.content:
                        if isinstance(block, TextBlock):
                            print(f"[Chat] Yielding text chunk: {block.text[:50]}...")
                            yield block.text
        except RuntimeError as e:
            if "cancel scope" in str(e):
                print(f"[Chat] Ignoring cancel scope error (SDK cleanup)")
            else:
                raise
