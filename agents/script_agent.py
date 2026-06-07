import json
import re
from typing import Dict, Any, List
import google.generativeai as genai
from openai import OpenAI
from groq import Groq

import config.settings as settings
from utils.cache import get_cached_script, set_cached_script

class ScriptAgent:
    def __init__(self):
        pass

    def generate_script(self, prompt: str, mode: str, language: str = "English", provider: str = None) -> Dict[str, Any]:
        """
        Generate a structured video script based on a prompt and generation mode.
        Checks cache first. Falls back to mock generator if APIs are unavailable.
        """
        if not provider:
            provider = settings.DEFAULT_LLM_PROVIDER

        # Check Cache
        cached = get_cached_script(prompt, mode, language)
        if cached:
            print("Retrieved script from cache.")
            return cached

        system_instruction = self._get_system_prompt(mode, language)
        user_prompt = f"Topic: {prompt}\nLanguage: {language}\nMode: {mode}"

        script_data = None
        error_msg = ""

        # Attempt to use selected provider
        try:
            if provider == "gemini" and settings.GEMINI_API_KEY:
                script_data = self._call_gemini(system_instruction, user_prompt)
            elif provider == "openai" and settings.OPENAI_API_KEY:
                script_data = self._call_openai(system_instruction, user_prompt)
            elif provider == "groq" and settings.GROQ_API_KEY:
                script_data = self._call_groq(system_instruction, user_prompt)
            else:
                error_msg = f"Provider '{provider}' selected but API key is missing or invalid."
        except Exception as e:
            error_msg = f"Error calling {provider}: {str(e)}"
            print(error_msg)

        # Fallback to any active key if the selected one failed or was missing
        if not script_data:
            print("Attempting to find an alternative active API key...")
            for alt_provider, key in [
                ("gemini", settings.GEMINI_API_KEY),
                ("openai", settings.OPENAI_API_KEY),
                ("groq", settings.GROQ_API_KEY)
            ]:
                if key and alt_provider != provider:
                    try:
                        print(f"Trying alternative provider: {alt_provider}")
                        if alt_provider == "gemini":
                            script_data = self._call_gemini(system_instruction, user_prompt)
                        elif alt_provider == "openai":
                            script_data = self._call_openai(system_instruction, user_prompt)
                        elif alt_provider == "groq":
                            script_data = self._call_groq(system_instruction, user_prompt)
                        if script_data:
                            break
                    except Exception as alt_e:
                        print(f"Alternative provider {alt_provider} failed: {alt_e}")

        # Fallback to Mock script if all API requests fail
        if not script_data:
            print("Falling back to local Rule-Based Mock Script Generator...")
            script_data = self._generate_mock_script(prompt, mode, language)

        # Cache the result
        if script_data:
            set_cached_script(prompt, mode, language, script_data)

        return script_data

    def _call_gemini(self, system: str, user: str) -> Dict[str, Any]:
        genai.configure(api_key=settings.GEMINI_API_KEY)
        model = genai.GenerativeModel(
            model_name="gemini-1.5-flash",
            generation_config={"response_mime_type": "application/json"},
            system_instruction=system
        )
        response = model.generate_content(user)
        return self._parse_json(response.text)

    def _call_openai(self, system: str, user: str) -> Dict[str, Any]:
        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user}
            ]
        )
        return self._parse_json(response.choices[0].message.content)

    def _call_groq(self, system: str, user: str) -> Dict[str, Any]:
        client = Groq(api_key=settings.GROQ_API_KEY)
        response = client.chat.completions.create(
            model="llama-3.1-70b-versatile",
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user}
            ]
        )
        return self._parse_json(response.choices[0].message.content)

    def _parse_json(self, text: str) -> Dict[str, Any]:
        text = text.strip()
        # Strip markdown code blocks if present
        if text.startswith("```"):
            match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, re.DOTALL | re.IGNORECASE)
            if match:
                text = match.group(1)
        return json.loads(text)

    def _get_system_prompt(self, mode: str, language: str) -> str:
        base_prompt = f"""
You are an expert Educational Script Writer and Video Storyboard Artist.
You write highly engaging scripts and translate them into a clear visual storyboard.
Respond ONLY with a valid JSON object. Do not include markdown codeblocks or conversational text in your response.

The JSON structure must be:
{{
  "title": "A short engaging title of the video",
  "language": "{language}",
  "scenes": [
    {{
      "scene_number": 1,
      "narration_text": "The exact script text that the voiceover will read for this scene. Keep it highly educational and engaging, around 15-30 words per scene.",
      "visual_prompt": "A detailed, descriptive prompt suitable for image generation, describing the illustration, concept art, or visualization for this scene.",
      "keywords": ["List", "of", "3-5", "key", "words", "to", "appear", "on", "screen"],
      "shapes": [
        {{
          "type": "circle|rectangle|arrow|line",
          "label": "Short label for the shape (e.g. 'Solar Ray')",
          "motion": "scale_up|fade_in|slide_left|rotate",
          "color": "#HEXCODE"
        }}
      ]
    }}
  ]
}}
"""
        if mode == "whiteboard":
            mode_desc = """
For Whiteboard mode:
- The visuals will be drawn on notebook paper.
- 'keywords' should be the exact phrases and headings drawn by hand.
- 'visual_prompt' should describe what simple diagram sketch or icon to draw.
- Limit scenes to 3 to 5 scenes to keep compilation time reasonable.
"""
        elif mode == "animated":
            mode_desc = """
For Animated mode:
- The video will contain dynamic 2D motion graphics.
- In 'shapes', specify the geometric objects that represent the mechanical/scientific process (like nodes in a network, solar rays, energy flows, loops).
- Specify colors that fit a premium dark or modern workspace theme.
"""
        else:
            mode_desc = """
For Standard AI Video:
- 'visual_prompt' should represent scenic, photographic, or high-quality cinematic visuals that align perfectly with the narration.
"""
        return base_prompt + mode_desc

    def _generate_mock_script(self, prompt: str, mode: str, language: str) -> Dict[str, Any]:
        """Generate a fallback educational script locally without using an API key."""
        clean_prompt = prompt.strip()
        title = f"Understanding {clean_prompt}"
        
        # We'll create custom scenes based on the prompt
        scenes = []
        if mode == "whiteboard":
            scenes = [
                {
                    "scene_number": 1,
                    "narration_text": f"Welcome! Today, we are exploring {clean_prompt}. Let's break this complex concept down step by step.",
                    "visual_prompt": f"A sketch representing the core idea of {clean_prompt}.",
                    "keywords": [clean_prompt, "Introduction", "Core Idea"],
                    "shapes": [{"type": "circle", "label": "Core Idea", "motion": "scale_up", "color": "#1E88E5"}]
                },
                {
                    "scene_number": 2,
                    "narration_text": "How does it work? There are two primary mechanisms. First, we establish our inputs and parameters. Second, we process them dynamically.",
                    "visual_prompt": "A flow diagram showing inputs connecting to a processing box.",
                    "keywords": ["Mechanism", "1. Inputs", "2. Processing"],
                    "shapes": [
                        {"type": "rectangle", "label": "Inputs", "motion": "slide_left", "color": "#43A047"},
                        {"type": "arrow", "label": "Flow", "motion": "fade_in", "color": "#E53935"},
                        {"type": "rectangle", "label": "Processing", "motion": "scale_up", "color": "#8E24AA"}
                    ]
                },
                {
                    "scene_number": 3,
                    "narration_text": f"In conclusion, {clean_prompt} empowers us to solve modern problems efficiently. Thank you for learning with us today!",
                    "visual_prompt": "A lightbulb or success icon representing knowledge and completion.",
                    "keywords": ["Key Takeaway", "Efficiency", "Finished!"],
                    "shapes": [{"type": "circle", "label": "Solution", "motion": "rotate", "color": "#FDD835"}]
                }
            ]
        elif mode == "animated":
            scenes = [
                {
                    "scene_number": 1,
                    "narration_text": f"Let's visualize the inner workings of {clean_prompt}. We start with the energy or data source at the center.",
                    "visual_prompt": "A glowing central core representing power and initialization.",
                    "keywords": ["System Core", "Energy Source"],
                    "shapes": [{"type": "circle", "label": "Source Core", "motion": "scale_up", "color": "#00E5FF"}]
                },
                {
                    "scene_number": 2,
                    "narration_text": "Next, energy flows outward along the connectors, distributing power across the nodes of the system.",
                    "visual_prompt": "Connecting lines radiating from a central point to outer modules.",
                    "keywords": ["Distribution", "Connectors", "Nodes"],
                    "shapes": [
                        {"type": "line", "label": "Connector A", "motion": "fade_in", "color": "#76FF03"},
                        {"type": "line", "label": "Connector B", "motion": "fade_in", "color": "#76FF03"},
                        {"type": "circle", "label": "Node 1", "motion": "scale_up", "color": "#FF3D00"},
                        {"type": "circle", "label": "Node 2", "motion": "scale_up", "color": "#FF3D00"}
                    ]
                },
                {
                    "scene_number": 3,
                    "narration_text": "And that is how the cycles interact. Clean, structured, and highly collaborative.",
                    "visual_prompt": "A synchronized mechanical or systemic cycle looping seamlessly.",
                    "keywords": ["System Sync", "Loop Completed"],
                    "shapes": [{"type": "rectangle", "label": "Stable Loop", "motion": "rotate", "color": "#D500F9"}]
                }
            ]
        else: # Standard mode
            scenes = [
                {
                    "scene_number": 1,
                    "narration_text": f"Have you ever wondered how {clean_prompt} shape our world? It is a fascinating topic with deep historical roots.",
                    "visual_prompt": f"A cinematic widescreen view showing the early dawn of {clean_prompt}.",
                    "keywords": [clean_prompt, "History", "Origins"],
                    "shapes": []
                },
                {
                    "scene_number": 2,
                    "narration_text": "At its heart, this concept drives major innovations across technology, society, and our everyday lives.",
                    "visual_prompt": "A vibrant digital network of interconnected nodes and data streams running around the globe.",
                    "keywords": ["Innovation", "Technology", "Impact"],
                    "shapes": []
                },
                {
                    "scene_number": 3,
                    "narration_text": "As we look to the future, the possibilities are endless. Embracing this knowledge is the first step.",
                    "visual_prompt": "A bright futuristic horizon with a silhouette of a person looking forward.",
                    "keywords": ["Future", "Possibilities", "Conclusion"],
                    "shapes": []
                }
            ]

        # Multi-language mock translation placeholders (simple dictionary just for UI demos)
        if language.lower() in ["spanish", "español"]:
            for s in scenes:
                s["narration_text"] = "[Spanish Voiceover] " + s["narration_text"]
        elif language.lower() in ["french", "français"]:
            for s in scenes:
                s["narration_text"] = "[French Voiceover] " + s["narration_text"]

        return {
            "title": title,
            "language": language,
            "scenes": scenes
        }
