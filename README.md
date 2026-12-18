# AI Desktop Dragon & Companions

An autonomous, voice-and-text-powered 3D-shaded multi-species dragon desktop companion built with **Python**, **PyQt6**, **SQLite**, and **Google Gemini**.

---

## Key Features

### 1. Six World Dragon Species & Sanctuary Dens
Switch between 6 custom-rendered 3D-shaded dragon species—each featuring articulated wing flaps, tail physics, breathing chest animation, and its own themed sanctuary den when resting:
- **Eastern Lung Dragon (Chinese):** Serpentine whisker-and-antler dragon with a **Jade Cloud Shrine** den.
- **Western Winged Wyvern (European):** Classic horned fire-drake with a **Molten Obsidian Cavern** den.
- **Bipedal Flame Drake:** Upright Charizard-inspired dragon with a blazing tail flame and **Volcanic Crater Altar** den.
- **Abyssal Sea Leviathan:** Finned ocean serpent with a **Bioluminescent Coral Trench** den.
- **Feathered Quetzalcoatl (Aztec):** Plumed sky serpent with a **Sunlit Emerald Temple** den.
- **Norse Frost Lindworm:** Armored ice wyrm with a **Glacial Rune Cavern** den.

### 2. Evolution, Styles & Flame Palettes
- **XP & Growth Stages:** Feed, pet, and chat with your dragon to earn XP and evolve from **Hatchling** -> **Fledgling** -> **Elder Wyrm**, automatically unlocking new color styles.
- **Manual Customization:** Switch anytime between **8 Dragon Styles** (Crimson Drake, Jade Emperor, Frost Wyrm, Void Shadow, Solar Gold, Sakura Blossom, Amethyst Royal, Emerald Forest) and **4 Flame Colors** (Classic Hellfire, Blue Plasma, Purple Shadow, Emerald Flame).

### 3. Interactive Desktop Powers & Mini-Modes
- **Single-Click Follow Cursor Mode:** Click the dragon once to toggle gentle cursor-following flight; click again to return to autonomous roaming.
- **Double-Click Torch Mode (6 Seconds):** Turns your dragon into a cursor-aimed flamethrower with spreading ground fire, rising smoke, and screen-edge ember sparks.
- **Petting & Feeding:** Rub your cursor over the dragon's head/back for golden affection sparks, or drop meat/fish treats from the context menu.
- **Flaming Pearl Chase:** Summon a bouncing mystic pearl that your dragon chases and breathes fire at.
- **Dragon's Hoard (Clipboard Manager):** Automatically saves copied text snippets into a searchable popup hoard.
- **Pomodoro Focus Guard:** Built-in `25-minute` focus timer where your dragon perches quietly and celebrates when your session finishes.
- **Gemini Vision Screen Glance:** Lets your dragon inspect your active screen context (with your permission) to offer helpful tips or witty commentary.

### 4. Voice Wake-Word & Persistent Memory
- **Hands-Free Voice Mode:** Say **"Hey Dragon"** to wake your companion—it reacts immediately with an animated fiery filler response while processing your question via **Google Gemini**, and stays awake for multi-turn follow-up questions.
- **SQLite Long-Term Memory (`memory_manager.py`):** Remembers your name, preferences, XP, species, and recent conversation history across restarts.

---

## Setup & Installation

### 1. Clone & Install Dependencies
```bash
git clone https://github.com
cd ai-desktop-pet
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Your Gemini API Key
Create a `.env` file in the project root (already excluded from Git via `.gitignore`):
```env
GEMINI_API_KEY=your_google_gemini_api_key_here
```

### 3. Run the Dragon
```bash
python main.py
```

---

## Project Structure & Security

- **`main.py`:** PyQt6 transparent overlay window, system tray menu, Pomodoro timer, Dragon's Hoard clipboard manager, and `QLocalServer` (`UserAccessOption`) single-instance lock.
- **`dragon_renderer.py`:** Custom procedural 2D/3D-shaded vector and pixel-particle renderer for all 6 dragon species, fire/smoke/spark physics, and sanctuary dens.
- **`ai_brain.py`:** Google Gemini API integration with personality prompts, screen-glance vision support, and offline fallback responses.
- **`voice_listener.py`:** Background speech recognition thread with wake-word detection and multi-turn conversation state.
- **`memory_manager.py`:** Local SQLite persistence for dragon stats, XP, and chat history.
- **`senses.py` & `sound_fx.py`:** Active window awareness and procedural sound effects.
- **Secret Protection:** `.env` and local `*.db` files are strictly ignored in `.gitignore` so API keys and personal memory databases are never committed.
