import os
import re
import threading
from dotenv import load_dotenv
from google import genai
from google.genai import types
from memory_manager import MemoryManager
from senses import LaptopSenses

load_dotenv()

class PetBrain:
    def __init__(self):
        api_key = os.getenv("GEMINI_API_KEY")
        self.client = genai.Client(api_key=api_key) if (api_key and api_key != "paste_your_api_key_here") else None
        self.memory = MemoryManager()
        self.senses = LaptopSenses()
        self.models = ["gemini-3.1-flash-lite", "gemini-3.5-flash-lite", "gemini-3.7-flash"]
        self.cached_context = "Desktop"
        self._refresh_context_async()

    def _refresh_context_async(self):
        def _worker():
            self.cached_context = self.senses.get_context_summary()
        threading.Thread(target=_worker, daemon=True).start()

    def _generate(self, contents, system_instruction=None, temp=0.7):
        last_err = None
        for model_name in list(self.models):
            try:
                cfg = types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=temp,
                    max_output_tokens=110,
                    thinking_config=types.ThinkingConfig(thinking_budget=0),
                )
                return self.client.models.generate_content(
                    model=model_name, contents=contents, config=cfg
                )
            except Exception as e:
                last_err = e
                if "thinking" in str(e).lower():
                    try:
                        cfg = types.GenerateContentConfig(
                            system_instruction=system_instruction,
                            temperature=temp,
                            max_output_tokens=110,
                        )
                        return self.client.models.generate_content(
                            model=model_name, contents=contents, config=cfg
                        )
                    except Exception as e2:
                        last_err = e2
                if model_name in self.models:
                    self.models.remove(model_name)
                    self.models.append(model_name)
        raise last_err

    def _parse_reply(self, raw_reply):
        mood = "idle"
        match = re.match(r"^\[(IDLE|HAPPY|ANNOYED|SLEEPING)\]\s*(.*)", raw_reply.strip(), re.DOTALL)
        if match:
            mood = match.group(1).lower()
            if mood == "annoyed":
                mood = "annoying"
            return mood, match.group(2).strip()
        return mood, raw_reply.strip()

    def ask(self, user_text, image_bytes=None):
        if not self.client:
            return "happy", "*Happy squeak!* (Add GEMINI_API_KEY in .env to unlock AI chat!)" 
        self.memory.add_message("user", user_text)
        xp, rank, _ = self.memory.add_xp(15)
        facts = self.memory.get_all_facts()
        facts_str = ", ".join(facts) if facts else "None yet"
        recent = self.memory.get_recent_messages(limit=6)
        history_str = "\n".join(f"{r}: {m}" for r, m in recent)

        system_instruction = (
            f"You are Pixel, a {rank} Eastern Lung Dragon living on the user's screen. "
            "Personality: Sharp-witted, loyal, playful, slightly sassy. "
            "Reply in 1-2 short sentences max. "
            f"Known facts about human: {facts_str}. "
            "Start EVERY reply with [IDLE], [HAPPY], [ANNOYED], or [SLEEPING]."
        )

        prompt_text = f"Context: {self.cached_context}\nChat:\n{history_str}\nUser: {user_text}\nReply:"
        self._refresh_context_async()

        if image_bytes:
            contents = [
                types.Part.from_bytes(data=image_bytes, mime_type="image/png"),
                prompt_text,
            ]
        else:
            contents = prompt_text

        response = self._generate(contents, system_instruction=system_instruction, temp=0.75)
        mood, reply_text = self._parse_reply(response.text)

        self.memory.add_message("pet", reply_text)
        threading.Thread(target=self._extract_fact, args=(user_text,), daemon=True).start()
        return mood, reply_text

    def _extract_fact(self, user_text):
        prompt = (
            "Extract one permanent personal fact about the user (name, study, hobby, pet, preference) "
            f"or reply NONE. Max 10 words. Message: \"{user_text}\""
        )
        try:
            res = self._generate(prompt, temp=0.1)
            self.memory.save_fact(res.text)
        except Exception:
            pass
