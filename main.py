from PyQt6.QtNetwork import QLocalServer, QLocalSocket
import os
import sys
import math
import random
from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QVBoxLayout, QMenu, QSystemTrayIcon, QInputDialog
)
from PyQt6.QtCore import Qt, QTimer, QPoint, QThread, pyqtSignal, QBuffer, QIODevice
from PyQt6.QtGui import QPainter, QAction, QPixmap, QIcon, QCursor
from ai_brain import PetBrain
from voice_listener import VoiceListener
from senses import LaptopSenses
from dragon_renderer import (
    draw_dragon, draw_den_and_gold, draw_portal, draw_pearl, draw_scorch_marks
)
from sound_fx import play_roar, play_fire, play_flap

class ScreenEffectsOverlay(QWidget):
    """Transparent click-through full-screen overlay for spreading fire, scorch marks & Flaming Pearl."""
    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.WindowTransparentForInput |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        geom = QApplication.primaryScreen().virtualGeometry()
        self.setGeometry(geom)
        self.scorches = []
        self.embers = []
        self.pearl_pos = None
        self.frame = 0

    def add_scorch(self, x, y, radius=24, gen=0):
        self.scorches.append({"x": x, "y": y, "r": radius, "life": 240, "max_life": 240, "gen": gen, "seed": random.randint(1, 999)})
        if len(self.scorches) > 58:
            self.scorches.pop(0)
        self.show()

    def step(self):
        self.frame += 1
        for s in list(self.scorches):
            s["life"] -= 1
            ratio = s["life"] / s["max_life"]

            # Noticeable organic fire spread (up to 3 generations) + screen electrical sparks
            if ratio > 0.55 and s["gen"] < 3 and len(self.scorches) < 55 and random.random() < 0.055:
                ang = random.uniform(0, 2.0 * math.pi)
                dist = random.uniform(22.0, 44.0)
                nx = s["x"] + math.cos(ang) * dist
                ny = s["y"] + math.sin(ang) * (dist * 0.7)
                self.add_scorch(nx, ny, radius=max(15, s["r"] * 0.86), gen=s["gen"] + 1)

            if ratio > 0.55 and random.random() < 0.045:
                self.embers.append({
                    "x": s["x"] + random.uniform(-14, 14),
                    "y": s["y"] + random.uniform(-8, 8),
                    "vx": random.uniform(-2.4, 2.4),
                    "vy": random.uniform(-3.0, 1.5),
                    "life": 16, "max_life": 16, "smoke": False, "electric": True
                })

            # Spawn buoyant rising sparks while burning, or smoke wisps while cooling
            if ratio > 0.45 and random.random() < 0.22:
                self.embers.append({
                    "x": s["x"] + random.uniform(-10, 10),
                    "y": s["y"] - 6,
                    "vx": random.uniform(-0.8, 0.8),
                    "vy": random.uniform(-2.6, -1.2),
                    "life": 28, "max_life": 28, "smoke": False
                })
            elif 0.15 < ratio <= 0.45 and random.random() < 0.12:
                self.embers.append({
                    "x": s["x"] + random.uniform(-8, 8),
                    "y": s["y"] - 4,
                    "vx": random.uniform(-0.5, 0.5),
                    "vy": random.uniform(-1.6, -0.8),
                    "life": 35, "max_life": 35, "smoke": True
                })

            if s["life"] <= 0:
                self.scorches.remove(s)

        for e in list(self.embers):
            e["x"] += e["vx"] + math.sin(self.frame * 0.2 + e["y"] * 0.05) * 0.45
            e["y"] += e["vy"]
            e["vy"] *= 0.98
            e["life"] -= 1
            if e["life"] <= 0:
                self.embers.remove(e)

        if not self.scorches and not self.embers and self.pearl_pos is None:
            if self.isVisible():
                self.hide()
        else:
            self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        if self.scorches or self.embers:
            draw_scorch_marks(p, self.scorches, self.frame, self.embers)
        if self.pearl_pos is not None:
            draw_pearl(p, self.pearl_pos.x(), self.pearl_pos.y(), self.frame)

class AIWorker(QThread):
    finished = pyqtSignal(str, str)

    def __init__(self, brain, text, image_bytes=None):
        super().__init__()
        self.brain = brain
        self.text = text
        self.image_bytes = image_bytes

    def run(self):
        try:
            mood, reply = self.brain.ask(self.text, image_bytes=self.image_bytes)
            self.finished.emit(mood, reply)
        except Exception as e:
            self.finished.emit("annoying", f"Error: {str(e)[:50]}")

class DesktopDragon(QWidget):
    def __init__(self):
        super().__init__()
        self.brain = PetBrain()
        self.senses = LaptopSenses()
        self.fx_overlay = ScreenEffectsOverlay()

        self.mood = "idle"
        self.state = "flying"
        self.facing_right = True
        self.anim_frame = 0
        self.vx = 3.0
        self.vy = 0.0
        self.fly_target = None
        self.flying_to_den = False
        self.gravity_active = False
        self.walk_dir = 1
        self.dragging = False
        self.drag_moved = False
        self.drag_pos = QPoint()
        self.dnd_mode = False
        self.manual_sleep = False
        self.sound_enabled = True
        self.dragon_theme = "crimson"
        self.fire_override = "auto"
        self.dragon_species = "eastern"
        self.turn_blend = 1.0
        self.surface_edge = "bottom"
        self.snom_dir = 1
        self.is_talking = False

        # Autonomous Creature Needs + New Interactive States
        self.energy = 85
        self.playfulness = 40
        self.curiosity = 50
        self.follow_cursor_mode = False
        self.torch_screen_mode = False
        self.pomodoro_active = False
        self.pet_rubs = 0
        self.last_pet_pos = None
        self.petted_timer = 0

        self.active_trick = None
        self.trick_step = 0
        self.trick_origin = QPoint()
        self.rotation_deg = 0.0
        self.fire_nova = False
        self.portal_step = 0
        self.spine_history = [(195 - i * 6.5, 135) for i in range(20)]

        self.setMouseTracking(True)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(340, 240)

        self.layout = QVBoxLayout()
        self.speech_bubble = QLabel("")
        self.speech_bubble.setWordWrap(True)
        self.speech_bubble.setFixedHeight(44)
        self.speech_bubble.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.speech_bubble.setStyleSheet(
            "background-color: white; color: #222; border: 2px solid #333;"
            "border-radius: 10px; padding: 6px 10px; font-family: Arial;"
            "font-size: 12px; font-weight: bold;"
        )
        self.speech_bubble.hide()
        self.layout.addWidget(self.speech_bubble)
        self.layout.addStretch()
        self.setLayout(self.layout)

        self._setup_tray()
        avail = QApplication.primaryScreen().availableGeometry()
        if self.dragon_species == "snom":
            act = random.choices(["crawl", "shoot_ice", "nap_here", "turn"], weights=[45, 20, 20, 15])[0]
            if act == "crawl":
                self.state = "walking"
            elif act == "shoot_ice":
                self.state = "fire"
                self.say("*Ptoo!* Ice Shard!", 2200)
                QTimer.singleShot(1400, lambda: setattr(self, "state", "walking") if self.dragon_species == "snom" else None)
            elif act == "nap_here":
                self.state = "sleeping"
                self.say("Snom... zzz...", 4000)
            else:
                self.snom_dir *= -1
                self.facing_right = (self.snom_dir > 0)
                self.state = "walking"
            return


        self.move(avail.width() - 360, 150)

        # Monitor clipboard automatically for Dragon's Hoard
        self.clipboard = QApplication.clipboard()
        self.clipboard.dataChanged.connect(self._on_clipboard_change)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(30)

        self.ai_behavior_timer = QTimer(self)
        self.ai_behavior_timer.timeout.connect(self.choose_next_action)
        self.ai_behavior_timer.start(9000)

        self.sense_timer = QTimer(self)
        self.sense_timer.timeout.connect(self.check_senses)
        self.sense_timer.start(45000)

        self.pomodoro_timer = QTimer(self)
        self.pomodoro_timer.setSingleShot(True)
        self.pomodoro_timer.timeout.connect(self.finish_pomodoro)

        self.listener = VoiceListener(wake_words=("dragon", "hey dragon", "hi dragon", "pixel", "hey pixel"))
        self.listener.wake_detected.connect(self._on_voice_wake)
        self.listener.speech_heard.connect(self._on_voice_heard)
        self.listener.speech_recognized.connect(self.handle_voice_command)
        self.listener.start()

    def _on_voice_wake(self):
        filler = random.choice([
            "*Snorts hot smoke* Rawww?",
            "*Embers flare in nostrils* Hmph?",
            "*Low chest rumble* Mmm?",
            "*Sparks crackle* Listening...",
        ])
        if self.sound_enabled:
            play_roar()
        self.say(filler, 4500)

    def _on_voice_heard(self):
        filler = random.choice([
            "*Smoke curls from snout* Hmm...",
            "*Tilts horned head* Mmm...",
            "*Fiery breath hisses* Let me think...",
            "*Tail flicks* Rawww...",
        ])
        self.say(filler, 8000)

    def _setup_tray(self):
        pix = QPixmap(32, 32)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        draw_dragon(p, 16, 20, "idle", "idle", 0, True, theme_name=self.dragon_theme)
        p.end()

        self.tray = QSystemTrayIcon(QIcon(pix), self)
        self.tray_menu = QMenu()

        self.stats_act = QAction("Rank: Hatchling (0 XP)", self)
        self.stats_act.setEnabled(False)
        self.tray_menu.addAction(self.stats_act)
        self.tray_menu.addSeparator()

        stop_act = QAction("Stop Torch / Follow Mode (ESC)", self)
        stop_act.triggered.connect(self.stop_all_modes)
        self.tray_menu.addAction(stop_act)

        chat_act = QAction("Chat with Dragon", self)
        chat_act.triggered.connect(self.open_chat)
        self.tray_menu.addAction(chat_act)

        powers_menu = QMenu("Dragon Powers", self.tray_menu)
        for label, fn in [
            ("Follow My Cursor (Toggle)", self.toggle_follow_cursor),
            ("Summon Flaming Pearl", self.summon_pearl),
            ("Torch Screen (Fire Trail)", self.toggle_torch_screen),
            ("What's on my screen? (Vision)", lambda: self.glance_at_screen()),
            ("Pomodoro Focus Guard (25m)", lambda: self.start_pomodoro(25)),
        ]:
            act = QAction(label, powers_menu)
            act.triggered.connect(fn)
            powers_menu.addAction(act)
        self.tray_menu.addMenu(powers_menu)

        self.hoard_menu = QMenu("Dragon's Hoard (Clipboard)", self.tray_menu)
        self.hoard_menu.aboutToShow.connect(self._populate_hoard_menu)
        self.tray_menu.addMenu(self.hoard_menu)

        species_menu = QMenu("Dragon Species (6 World Types)", self.tray_menu)
        for label, sp in [
            ("1. Eastern Lung Dragon (Chinese)", "eastern"),
            ("2. Western Winged Wyvern (European)", "western"),
            ("3. Bipedal Flame Drake (Charizard-Style)", "drake"),
            ("4. Abyssal Sea Leviathan (Oceanic)", "water"),
            ("5. Feathered Quetzalcoatl (Aztec)", "aztec"),
            ("6. Norse Frost Lindworm (Scandinavian)", "norse"),
            ("7. Snom (Ice Caterpillar)", "snom"),
        ]:
            act = QAction(label, species_menu)
            act.triggered.connect(lambda checked=False, s=sp: setattr(self, "dragon_species", s))
            species_menu.addAction(act)
        self.tray_menu.addMenu(species_menu)

        style_menu = QMenu("Dragon Style (8 Types)", self.tray_menu)
        for label, key in [
            ("1. Imperial Crimson & Gold", "crimson"),
            ("2. Obsidian & Hellfire", "obsidian"),
            ("3. Ashen Shadow Demon", "shadow"),
            ("4. Abyssal Frost Drake", "frost"),
            ("5. Jade Forest Spirit", "jade"),
            ("6. Solar Phoenix Gold", "solar"),
            ("7. Void Cosmic Nebula", "void"),
            ("8. White Celestial Shenron", "celestial"),
        ]:
            act = QAction(label, style_menu)
            act.triggered.connect(lambda checked=False, k=key: setattr(self, "dragon_theme", k))
            style_menu.addAction(act)
        self.tray_menu.addMenu(style_menu)

        fire_menu = QMenu("Fire Breath Color", self.tray_menu)
        for label, fkey in [
            ("Auto (Follow XP Evolution)", "auto"),
            ("Classic Hellfire (Orange)", "orange"),
            ("Sky Drake (Blue Plasma)", "blue"),
            ("Celestial Elder (Purple Shadow)", "purple"),
            ("Jade Spirit (Emerald Flame)", "emerald"),
        ]:
            act = QAction(label, fire_menu)
            act.triggered.connect(lambda checked=False, fk=fkey: (setattr(self, "fire_override", fk), self.refresh_stats()))
            fire_menu.addAction(act)
        self.tray_menu.addMenu(fire_menu)

        tricks_menu = QMenu("Dragon Tricks", self.tray_menu)
        for label, code in [
            ("Backflip", "backflip"),
            ("3D Barrel Roll", "barrel_roll"),
            ("Loop-the-Loop", "loop"),
            ("360° Tail Whip Slash", "tail_whip"),
            ("Sky Rocket", "sky_rocket"),
            ("360° Fire Nova", "fire_nova"),
            ("Taskbar Zoomies", "zoomies"),
            ("Roast Cursor", "annoy_cursor"),
        ]:
            act = QAction(label, tricks_menu)
            act.triggered.connect(lambda checked=False, t=code: self.start_trick(t))
            tricks_menu.addAction(act)
        self.tray_menu.addMenu(tricks_menu)

        self.tray_menu.addSeparator()
        autostart_act = QAction("Enable Auto-Start on Login", self)
        autostart_act.triggered.connect(self.install_autostart)
        self.tray_menu.addAction(autostart_act)

        dnd_act = QAction("Sleep in Den / Wake Up", self)
        dnd_act.triggered.connect(lambda checked=False: self.toggle_dnd(manual=True))
        self.tray_menu.addAction(dnd_act)

        quit_act = QAction("Exit", self)
        quit_act.triggered.connect(self.close_app)
        self.tray_menu.addAction(quit_act)

        self.tray.setContextMenu(self.tray_menu)
        self.tray.show()
        self.refresh_stats()

    def refresh_stats(self):
        xp, rank, auto_tier = self.brain.memory.get_stats()
        active_fire = auto_tier if self.fire_override == "auto" else self.fire_override
        self.stats_act.setText(f"Rank: {rank} ({xp} XP | {active_fire.title()} Fire)")

    def _on_clipboard_change(self):
        txt = self.clipboard.text()
        if txt:
            self.brain.memory.add_clipboard_item(txt)

    def _populate_hoard_menu(self):
        self.hoard_menu.clear()
        items = self.brain.memory.get_clipboard_hoard()
        if not items:
            empty = QAction("(Copy text with Ctrl+C to hoard it)", self.hoard_menu)
            empty.setEnabled(False)
            self.hoard_menu.addAction(empty)
            return
        for snip in items:
            preview = snip.replace("\n", " ")[:38] + ("..." if len(snip) > 38 else "")
            act = QAction(f"Copy: {preview}", self.hoard_menu)
            act.triggered.connect(lambda checked=False, s=snip: (self.clipboard.setText(s), self.say("Restored from my hoard!", 2500)))
            self.hoard_menu.addAction(act)
        self.hoard_menu.addSeparator()
        explain_act = QAction("Ask Dragon to Explain Latest Copy", self.hoard_menu)
        explain_act.triggered.connect(lambda: self.ask_ai(f"Briefly explain what I just copied:\n{items[0][:1200]}"))
        self.hoard_menu.addAction(explain_act)

    def toggle_follow_cursor(self):
        if self.dnd_mode:
            self.toggle_dnd()
        self.follow_cursor_mode = not self.follow_cursor_mode
        self.gravity_active = False
        self.fly_target = None
        self.state = "flying"
        self.say("Following your cursor! Left-click me to release." if self.follow_cursor_mode else "Roaming free again!", 3000)

    def summon_pearl(self):
        if self.dnd_mode:
            self.toggle_dnd()
        avail = QApplication.primaryScreen().availableGeometry()
        px = random.randint(140, avail.width() - 180)
        py = random.randint(120, avail.height() - 160)
        self.fx_overlay.pearl_pos = QPoint(px, py)
        self.fx_overlay.show()
        self.gravity_active = False
        self.fly_target = QPoint(px - 170, py - 135)
        self.state = "flying"
        self.say("*Chasing the Flaming Pearl!*", 3000)

    def toggle_torch_screen(self):
        if self.dnd_mode:
            self.toggle_dnd()
        self.torch_screen_mode = not self.torch_screen_mode
        if self.torch_screen_mode:
            self.gravity_active = False
            self.follow_cursor_mode = False
            self.state = "fire"
            if self.sound_enabled:
                play_fire()
            self.say("*Torching wherever you aim for 6s!* (Press ESC to stop)", 4500)
            QTimer.singleShot(6000, lambda: self.stop_all_modes() if self.torch_screen_mode else None)
        else:
            self.state = "idle"
            self.say("Torch Mode off.", 2000)

    def glance_at_screen(self, prompt="What am I looking at on my screen? Comment briefly!"):
        self.hide()
        self.fx_overlay.hide()
        QApplication.processEvents()
        pix = QApplication.primaryScreen().grabWindow(0)
        self.show()
        scaled = pix.scaledToWidth(1024, Qt.TransformationMode.SmoothTransformation)
        buf = QBuffer()
        buf.open(QIODevice.OpenModeFlag.WriteOnly)
        scaled.save(buf, "PNG")
        self.ask_ai(prompt, image_bytes=bytes(buf.data()))

    def start_pomodoro(self, minutes=25):
        self.pomodoro_active = True
        self.follow_cursor_mode = False
        self.pomodoro_timer.start(minutes * 60 * 1000)
        if not self.dnd_mode:
            self.toggle_dnd()
        self.say(f"Focus Guard ON ({minutes}m)! I'll nap quietly.", 4500)

    def finish_pomodoro(self):
        self.pomodoro_active = False
        if self.dnd_mode:
            self.toggle_dnd()
        self.brain.memory.add_xp(50)
        self.refresh_stats()
        self.start_trick("fire_nova")
        self.say("25m Focus Complete! +50 XP!", 7000)

    def install_autostart(self):
        autostart_dir = os.path.expanduser("~/.config/autostart")
        os.makedirs(autostart_dir, exist_ok=True)
        work_dir = os.path.abspath(".")
        py_exec = sys.executable
        desktop_file = os.path.join(autostart_dir, "ai-desktop-dragon.desktop")
        with open(desktop_file, "w") as f:
            f.write(f"[Desktop Entry]\nType=Application\nName=AI Desktop Dragon\nExec={py_exec} {work_dir}/main.py\nPath={work_dir}\nX-GNOME-Autostart-enabled=true\n")
        self.say("Auto-start enabled! I'll greet you on login.", 4500)

    def _send_den_to_desktop_layer(self):
        if self.windowFlags() & Qt.WindowType.WindowStaysOnTopHint:
            pos = self.pos()
            self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, False)
            self.move(pos)
            self.show()
        self.lower()

    def _bring_dragon_to_top(self):
        if not (self.windowFlags() & Qt.WindowType.WindowStaysOnTopHint):
            pos = self.pos()
            self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
            self.move(pos)
            self.show()
        self.raise_()

    def den_spot(self):
        avail = QApplication.primaryScreen().availableGeometry()
        return QPoint(avail.width() - 340, avail.bottom() - 210)

    def is_den_covered(self):
        rect = self.senses.get_active_window_rect()
        if not rect:
            return False
        wx, wy, ww, wh = rect
        dp = self.den_spot()
        return (wx < dp.x() + 280 and wx + ww > dp.x() + 40 and wy < dp.y() + 200 and wy + wh > dp.y() + 40)

    def floor_y(self):
        avail = QApplication.primaryScreen().availableGeometry()
        return avail.bottom() - 195

    def _end_speech(self):
        self.speech_bubble.hide()
        self.is_talking = False

    def say(self, text, duration=5000):
        if not hasattr(self, "hide_timer"):
            self.hide_timer = QTimer(self)
            self.hide_timer.setSingleShot(True)
            self.hide_timer.timeout.connect(self._end_speech)
        self.hide_timer.stop()
        self.is_talking = True
        self.speech_bubble.setText(text)
        self.speech_bubble.show()
        if duration > 0:
            self.hide_timer.start(duration)

    def open_chat(self):
        if self.dnd_mode:
            self.toggle_dnd()
        text, ok = QInputDialog.getText(None, "Dragon Translator", "Talk to dragon or type a command:")
        if ok and text.strip():
            self.handle_voice_command(text.strip())

    def handle_voice_command(self, text):
        low = text.lower()
        if "barrel" in low:
            self.start_trick("barrel_roll")
        elif "loop" in low:
            self.start_trick("loop")
        elif "backflip" in low or "flip" in low:
            self.start_trick("backflip")
        elif "whip" in low or "spin" in low:
            self.start_trick("tail_whip")
        elif "sky" in low or "rocket" in low:
            self.start_trick("sky_rocket")
        elif "nova" in low:
            self.start_trick("fire_nova")
        elif "follow" in low:
            self.toggle_follow_cursor()
        elif "pearl" in low or "orb" in low:
            self.summon_pearl()
        elif "torch" in low or "burn" in low:
            self.toggle_torch_screen()
        elif "look at" in low or "screen" in low:
            self.glance_at_screen(text)
        elif "focus" in low or "pomodoro" in low:
            self.start_pomodoro(25)
        elif "sleep" in low or "nap" in low:
            if not self.dnd_mode:
                self.toggle_dnd()
        elif "wake" in low:
            if self.dnd_mode:
                self.toggle_dnd()
        else:
            self.ask_ai(text)

    def start_trick(self, trick_name):
        if self.dnd_mode:
            self.toggle_dnd()
        self.gravity_active = False
        self.active_trick = trick_name
        self.trick_step = 0
        self.trick_origin = QPoint(self.pos().x(), self.pos().y())
        self.rotation_deg = 0.0
        self.fire_nova = False
        self.fly_target = None

        if trick_name == "annoy_cursor":
            cur = QCursor.pos()
            self.fly_target = QPoint(cur.x() - 200, cur.y() - 135)
            self.state = "flying"
            self.say("*Swoops at your cursor!* Rawr!", 3000)
            if self.sound_enabled:
                play_roar()
        elif trick_name == "fire_nova":
            self.state = "flying"
            self.fire_nova = True
            self.say("*360° Fire Nova!*", 2500)
            if self.sound_enabled:
                play_fire()
        elif trick_name == "barrel_roll":
            self.state = "flying"
            self.say("*Corkscrew Barrel Roll!*", 2200)
            if self.sound_enabled:
                play_flap()
        elif trick_name == "zoomies":
            self.state = "walking"
            self.say("*Dragon Zoomies!*", 2500)
            if self.sound_enabled:
                play_roar()
        else:
            self.state = "flying"
            if self.sound_enabled:
                play_flap()

    def _run_trick_step(self):
        self.trick_step += 1
        avail = QApplication.primaryScreen().availableGeometry()
        floor = self.floor_y()
        dir_s = 1.0 if self.facing_right else -1.0

        if self.active_trick == "backflip":
            if self.trick_step >= 32:
                self._end_trick()
        elif self.active_trick == "tail_whip":
            self.vx, self.vy = 0.0, 0.0
            if self.trick_step == 1 and self.sound_enabled:
                play_fire()
            if self.trick_step >= 32:
                self._end_trick()
        elif self.active_trick == "barrel_roll":
            self.vx = dir_s * 6.5
            self.vy = 0.0
            nx = max(10, min(avail.width() - 320, int(round(self.pos().x() + self.vx))))
            self.move(nx, self.pos().y())
            if self.trick_step >= 42:
                self._end_trick()
        elif self.active_trick == "loop":
            ang = (self.trick_step / 44.0) * 2.0 * math.pi
            self.vx = dir_s * math.cos(ang) * 8.5
            self.vy = -math.sin(ang) * 8.5
            nx = max(10, min(avail.width() - 320, int(round(self.pos().x() + self.vx))))
            ny = max(40, min(floor - 20, int(round(self.pos().y() + self.vy))))
            self.move(nx, ny)
            if self.trick_step >= 44:
                self._end_trick()
        elif self.active_trick == "sky_rocket":
            if self.trick_step < 32:
                # Fluid S-spiral ascent so the 20-segment spine coils gracefully instead of looking like a stick
                self.vx = math.cos(self.trick_step * 0.38) * 8.5
                self.vy = -8.5
                self.facing_right = (self.vx >= 0)
                nx = max(20, min(avail.width() - 340, int(round(self.pos().x() + self.vx))))
                ny = max(40, int(round(self.pos().y() + self.vy)))
                self.move(nx, ny)
            elif self.trick_step == 32:
                self.vx, self.vy = 0.0, 0.0
                self.state = "fire"
                if self.sound_enabled:
                    play_fire()
            elif self.trick_step > 48:
                self._end_trick()
        elif self.active_trick == "fire_nova":
            self.vx, self.vy = 0.0, -1.5
            self.move(self.pos().x(), max(60, self.pos().y() - 1))
            if self.trick_step >= 35:
                self._end_trick()
        elif self.active_trick == "zoomies":
            self.vx = self.walk_dir * 9.0
            self.vy = 0.0
            nx = int(round(self.pos().x() + self.vx))
            if nx < 10:
                self.walk_dir = 1
            elif nx > avail.width() - 320:
                self.walk_dir = -1
            self.facing_right = (self.walk_dir > 0)
            self.move(nx, floor)
            if self.trick_step >= 55:
                self._end_trick()
        elif self.active_trick == "annoy_cursor":
            if self.fly_target:
                dx = self.fly_target.x() - self.pos().x()
                dy = self.fly_target.y() - self.pos().y()
                dist = math.hypot(dx, dy)
                if dist < 20:
                    self.fly_target = None
                    self.facing_right = QCursor.pos().x() >= (self.pos().x() + 170)
                    self.state = "fire"
                    if self.sound_enabled:
                        play_fire()
                else:
                    self.vx = (dx / dist) * 7.5
                    self.vy = (dy / dist) * 7.5
                    self.facing_right = (dx >= 0)
                    self.move(int(round(self.pos().x() + self.vx)), int(round(self.pos().y() + self.vy)))
            elif self.trick_step > 55:
                self._end_trick()

    def _end_trick(self):
        self.active_trick = None
        self.rotation_deg = 0.0
        self.fire_nova = False
        self.fly_target = None
        self.state = "idle"
        self.vy = 0.0

    def choose_next_action(self):
        if self.dragging or self.active_trick or self.portal_step > 0 or self.follow_cursor_mode or self.torch_screen_mode:
            return
        avail = QApplication.primaryScreen().availableGeometry()

        if self.dnd_mode:
            self.energy = min(100, self.energy + 18)
            if not self.pomodoro_active and not self.manual_sleep and self.energy >= 100:
                self.toggle_dnd()
            return

        drain = random.randint(14, 22) if self.state == "flying" else random.randint(4, 8)
        self.energy = max(0, self.energy - drain)
        self.playfulness = min(100, self.playfulness + random.randint(8, 16))
        self.curiosity = min(100, self.curiosity + random.randint(10, 18))

        if self.energy <= 15:
            self.toggle_dnd(manual=False)
            return
        if self.energy <= 38 and self.state == "flying" and not self.fly_target:
            self.gravity_active = True
            self.state = "walking"
            self.say("*Pants softly* Tired of flying... landing to rest.", 3000)
            return
        if self.playfulness >= 85:
            self.playfulness = 15
            self.start_trick(random.choice(["backflip", "barrel_roll", "loop", "tail_whip", "sky_rocket"]))
            return
        if self.curiosity >= 75:
            self.curiosity = 15
            self.gravity_active = False
            tx = random.randint(60, avail.width() - 340)
            ty = random.randint(60, self.floor_y() - 60)
            self.fly_target = QPoint(tx, ty)
            self.state = "flying"
            return

        mood_pick = random.choices(["rest_floor", "patrol_floor", "gentle_hover", "spark"], weights=[40, 25, 25, 10])[0]
        if mood_pick == "rest_floor":
            self.fly_target = None
            self.gravity_active = True
            if self.pos().y() >= self.floor_y() - 5:
                self.state = "idle"
        elif mood_pick == "patrol_floor":
            self.fly_target = None
            self.gravity_active = True
            self.state = "walking"
            self.walk_dir = random.choice([-1, 1])
            self.facing_right = (self.walk_dir > 0)
        elif mood_pick == "gentle_hover":
            self.fly_target = None
            self.gravity_active = False
            self.state = "idle"
        else:
            self.state = "fire"
            if self.sound_enabled:
                play_fire()
            QTimer.singleShot(900, lambda: setattr(self, "state", "idle"))

    def tick(self):
        self.anim_frame += 1
        target_turn = 1.0 if self.facing_right else -1.0
        self.turn_blend += (target_turn - self.turn_blend) * 0.16
        self.fx_overlay.step()
        if self.petted_timer > 0:
            self.petted_timer -= 1

        avail = QApplication.primaryScreen().availableGeometry()
        floor = self.floor_y()
        x, y = self.pos().x(), self.pos().y()

        if self.torch_screen_mode and not self.dragging:
            if self.anim_frame % 3 == 0:
                cur = QCursor.pos()
                self.fx_overlay.add_scorch(cur.x() + random.randint(-8, 8), cur.y() + random.randint(-6, 6), random.randint(24, 34))
            if self.anim_frame % 22 == 0 and self.sound_enabled:
                play_fire()
        elif self.state == "fire" and not self.torch_screen_mode and self.anim_frame % 5 == 0:
            hx_world = x + int(self.spine_history[0][0])
            hy_world = y + int(self.spine_history[0][1])
            dir_s = 1 if self.facing_right else -1
            self.fx_overlay.add_scorch(hx_world + dir_s * random.randint(55, 105), hy_world + random.randint(-12, 22), random.randint(18, 26))

        if self.anim_frame % 12 == 0 and self.state == "sleeping" and not self.flying_to_den and self.portal_step == 0:
            self.move(self.den_spot())
            self._send_den_to_desktop_layer()

        if self.portal_step > 0:
            self.portal_step += 1
            if self.portal_step == 25:
                self.state = "sleeping"
                self.move(self.den_spot())
            elif self.portal_step >= 42:
                self.portal_step = 0
                self._send_den_to_desktop_layer()
            self.update()
            return

        if self.dragon_species == "snom" and not self.dragging:
            spd = 1.6
            if self.state == "walking":
                if self.surface_edge == "bottom":
                    nx = int(round(x + self.snom_dir * spd))
                    if nx >= avail.width() - 250:
                        self.surface_edge = "right"
                    elif nx <= -80:
                        self.surface_edge = "left"
                    self.facing_right = (self.snom_dir > 0)
                    self.move(nx, floor)
                elif self.surface_edge == "right":
                    ny = int(round(y - self.snom_dir * spd))
                    if ny <= 10:
                        self.surface_edge = "top"
                    elif ny >= floor:
                        self.surface_edge = "bottom"
                    self.move(avail.width() - 250, ny)
                elif self.surface_edge == "top":
                    nx = int(round(x - self.snom_dir * spd))
                    if nx <= -80:
                        self.surface_edge = "left"
                    elif nx >= avail.width() - 250:
                        self.surface_edge = "right"
                    self.move(nx, 10)
                elif self.surface_edge == "left":
                    ny = int(round(y + self.snom_dir * spd))
                    if ny >= floor:
                        self.surface_edge = "bottom"
                    elif ny <= 10:
                        self.surface_edge = "top"
                    self.move(-80, ny)
            self.update()
            return

        if not self.dragging:
            if self.active_trick:
                self._run_trick_step()
            elif self.follow_cursor_mode and not self.dnd_mode:
                cur = QCursor.pos()
                orbit_x = math.cos(self.anim_frame * 0.06) * 75.0
                orbit_y = math.sin(self.anim_frame * 0.06) * 45.0
                tx = cur.x() - 170 + orbit_x
                ty = cur.y() - 135 + orbit_y
                dx, dy = tx - x, ty - y
                self.vx += (dx * 0.06 - self.vx) * 0.16
                self.vy += (dy * 0.06 - self.vy) * 0.16
                self.facing_right = (self.vx >= 0)
                self.state = "flying"
                self.move(int(round(x + self.vx)), int(round(y + self.vy)))
            elif self.torch_screen_mode:
                cur = QCursor.pos()
                # Hover cleanly to the left or right of your cursor so your target stays uncovered while burning!
                side_offset = -290 if cur.x() > 360 else 50
                tx = cur.x() + side_offset
                ty = max(30, min(floor - 20, cur.y() - 145))
                dx, dy = tx - x, ty - y
                self.vx += (dx * 0.08 - self.vx) * 0.18
                self.vy += (dy * 0.08 - self.vy) * 0.18
                self.facing_right = (cur.x() >= (self.pos().x() + 170))
                self.state = "fire"
                self.move(int(round(x + self.vx)), int(round(y + self.vy)))
            elif self.state == "flying" and self.fly_target:
                dx, dy = self.fly_target.x() - x, self.fly_target.y() - y
                dist = math.hypot(dx, dy)
                if dist < 24:
                    self.fly_target = None
                    if self.fx_overlay.pearl_pos is not None:
                        self.fx_overlay.pearl_pos = None
                        self.brain.memory.add_xp(15)
                        self.refresh_stats()
                        self.say("*Caught the Flaming Pearl! +15 XP*", 3500)
                    if self.flying_to_den:
                        self.flying_to_den = False
                        self.state = "sleeping"
                        self._send_den_to_desktop_layer()
                        self.say("Zzz... Coiled on gold in my den.", 3000)
                else:
                    base_ang = math.atan2(dy, dx)
                    perp_ang = base_ang + math.pi / 2.0
                    slither_amp = min(5.2, dist * 0.045) * math.sin(self.anim_frame * 0.16)
                    spd = 4.6 if self.flying_to_den else 4.2
                    desired_vx = math.cos(base_ang) * spd + math.cos(perp_ang) * slither_amp
                    desired_vy = math.sin(base_ang) * spd + math.sin(perp_ang) * slither_amp
                    self.vx += (desired_vx - self.vx) * 0.08
                    self.vy += (desired_vy - self.vy) * 0.08
                    self.facing_right = (dx >= 0)
                    self.move(int(round(x + self.vx)), int(round(y + self.vy)))
            elif y < floor and self.gravity_active and not self.dnd_mode:
                self.state = "flying"
                self.vy = min(self.vy + 0.12, 3.4)
                slither_x = math.sin(self.anim_frame * 0.11) * 3.8
                self.vx += (slither_x - self.vx) * 0.10
                self.facing_right = (self.vx >= 0)
                new_x = max(10, min(avail.width() - 320, int(round(x + self.vx))))
                new_y = min(floor, int(round(y + self.vy)))
                self.move(new_x, new_y)
                if new_y >= floor:
                    self.vy = 0.0
                    self.state = "idle"
            elif self.state == "walking" and not self.dnd_mode:
                self.vx = self.walk_dir * 2.5
                self.vy = 0.0
                new_x = int(round(x + self.vx))
                if new_x < 10:
                    self.walk_dir = 1
                elif new_x > avail.width() - 320:
                    self.walk_dir = -1
                self.facing_right = (self.walk_dir > 0)
                self.move(new_x, floor)
            elif not self.dnd_mode:
                self.vx *= 0.85
                self.vy = math.sin(self.anim_frame * 0.08) * 0.7
                self.move(int(round(x + self.vx)), int(round(y + self.vy)))

        win_dx = self.pos().x() - x
        win_dy = self.pos().y() - y
        speed_mag = math.hypot(self.vx, self.vy)
        dir_s = 1.0 if self.facing_right else -1.0
        is_tricking = (self.active_trick is not None and self.active_trick not in ("fire_nova",))
        is_moving_fast = (is_tricking or (self.state == "flying" and speed_mag >= 1.2))

        if self.state == "fire" and not self.fire_nova:
            cur = QCursor.pos()
            aim_dx = cur.x() - (self.pos().x() + 170.0)
            aim_dy = cur.y() - (self.pos().y() + 135.0)
            self.facing_right = (aim_dx >= 0)
            aim_ang = math.atan2(aim_dy, aim_dx)
            head_x = 170.0 + math.cos(aim_ang) * 26.0
            head_y = 135.0 + math.sin(aim_ang) * 20.0
        elif self.active_trick == "backflip":
            t_ang = (self.trick_step / 32.0) * 2.0 * math.pi
            head_x = 170.0 + dir_s * math.cos(t_ang) * 42.0
            head_y = 125.0 - math.sin(t_ang) * 42.0
        elif self.active_trick == "barrel_roll":
            c_ang = self.trick_step * 0.36
            head_x = (195.0 if self.facing_right else 145.0) + dir_s * math.sin(c_ang) * 14.0
            head_y = 135.0 - math.cos(c_ang) * 34.0
        elif is_moving_fast and speed_mag > 0.1:
            move_ang = math.atan2(self.vy, self.vx)
            head_x = 170.0 + math.cos(move_ang) * 26.0
            head_y = 135.0 + math.sin(move_ang) * 20.0
        else:
            head_x = 195.0 if self.facing_right else 145.0
            head_y = 135.0 + math.sin(self.anim_frame * 0.12) * 4.0

        if self.active_trick == "tail_whip":
            whip_ang = (self.trick_step / 16.0) * 2.0 * math.pi
            dir_b = -1.0 if self.facing_right else 1.0
            new_spine = []
            for i in range(20):
                if i <= 4:
                    new_spine.append((head_x + dir_b * (i * 6.0), head_y + (i * 2.0), 0.0, 0.0))
                else:
                    t = (i - 4) / 15.0
                    lag_ang = whip_ang - t * 1.15
                    sx = 170.0 + math.cos(lag_ang) * (24.0 + t * 78.0) * (-dir_b)
                    sy = 145.0 + math.sin(lag_ang) * (8.0 + t * 22.0)
                    new_spine.append((sx, sy, math.sin(lag_ang), 3.0))
        elif self.active_trick == "barrel_roll":
            dir_b = -1.0 if self.facing_right else 1.0
            new_spine = []
            for i in range(20):
                phase = self.trick_step * 0.36 - i * 0.34
                new_spine.append((head_x + dir_b * (i * 6.2) + math.sin(phase) * 8.0, 135.0 - math.cos(phase) * 30.0, math.sin(phase), phase))
        elif self.state == "fire" and not self.fire_nova:
            new_spine = [(head_x, head_y)]
            cur = QCursor.pos()
            aim_ang = math.atan2(cur.y() - (self.pos().y() + 135.0), cur.x() - (self.pos().x() + 170.0))
            back_ang = aim_ang + math.pi
            for i in range(1, 20):
                cx_prev, cy_prev = new_spine[i - 1][0], new_spine[i - 1][1]
                if i <= 3:
                    new_spine.append((cx_prev + math.cos(back_ang) * 6.8, cy_prev + math.sin(back_ang) * 6.8))
                else:
                    sway = math.sin(self.anim_frame * 0.12 - i * 0.3) * 3.0
                    dir_b = -1.0 if self.facing_right else 1.0
                    ang = math.atan2(sway, dir_b * 6.8)
                    new_spine.append((cx_prev + math.cos(ang) * 6.8, cy_prev + math.sin(ang) * 6.8))
        elif is_moving_fast:
            new_spine = [(head_x, head_y)]
            for i in range(1, 20):
                px, py = self.spine_history[i][0] - win_dx, self.spine_history[i][1] - win_dy
                cx_prev, cy_prev = new_spine[i - 1][0], new_spine[i - 1][1]
                ang = math.atan2(py - cy_prev, px - cx_prev)
                new_spine.append((cx_prev + math.cos(ang) * 6.8, cy_prev + math.sin(ang) * 6.8))
        else:
            new_spine = [(head_x, head_y)]
            dir_b = -1.0 if self.facing_right else 1.0
            for i in range(1, 20):
                px, py = self.spine_history[i][0] - win_dx, self.spine_history[i][1] - win_dy
                cx_prev, cy_prev = new_spine[i - 1][0], new_spine[i - 1][1]
                wave_y = math.sin(self.anim_frame * 0.16 - i * 0.36) * 4.2
                tx = px * 0.52 + (cx_prev + dir_b * 6.8) * 0.48
                ty = py * 0.52 + (cy_prev + wave_y) * 0.48
                ang = math.atan2(ty - cy_prev, tx - cx_prev)
                new_spine.append((cx_prev + math.cos(ang) * 6.8, cy_prev + math.sin(ang) * 6.8))
        self.spine_history = new_spine
        self.update()

    def check_senses(self):
        if self.dnd_mode:
            return
        reaction = self.senses.check_spontaneous_reaction()
        if reaction:
            mood, _, msg = reaction
            self.mood = mood
            self.say(msg, 5000)
            if mood == "annoying":
                self.start_trick("annoy_cursor")

    def ask_ai(self, text, image_bytes=None):
        self.say("Thinking...", 12000)
        self.worker = AIWorker(self.brain, text, image_bytes=image_bytes)
        self.worker.finished.connect(self.on_ai_reply)
        self.worker.start()

    def on_ai_reply(self, mood, reply):
        self.mood = mood
        self.refresh_stats()
        self.say(reply, 7000)
        if not self.dnd_mode:
            self.listener.paused = False
            self.listener.keep_listening(12)
        if mood == "annoying":
            self.start_trick("annoy_cursor")
        elif self.sound_enabled:
            play_roar()

    def paintEvent(self, event):
        p = QPainter(self)
        _, _, auto_tier = self.brain.memory.get_stats()
        fire_tier = auto_tier if self.fire_override == "auto" else self.fire_override
        if self.state == "sleeping" and self.portal_step == 0 and self.dragon_species != "snom":
            draw_den_and_gold(p, 170, 150, self.anim_frame, self.dragon_species)
        if self.portal_step > 0:
            scale = min(1.0, self.portal_step / 12.0) if self.portal_step < 30 else max(0.1, (42 - self.portal_step) / 12.0)
            draw_portal(p, 225 if self.facing_right else 115, 145, self.anim_frame, scale)
        if self.portal_step < 26:
            draw_dragon(
                p, 170, 150, self.state, self.mood, self.anim_frame, self.facing_right,
                self.rotation_deg, self.fire_nova, self.spine_history, self.dragon_theme,
                self.is_talking, fire_tier, (self.petted_timer > 0), self.dragon_species, self.turn_blend, self.surface_edge
            )

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if self.dnd_mode:
                return
            self.active_trick = None
            self.rotation_deg = 0.0
            self.dragging = True
            self.drag_moved = False
            self.fly_target = None
            self.drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.dragging = False
            if self.dnd_mode:
                self.toggle_dnd(manual=True)
            else:
                self.toggle_torch_screen()

    def mouseMoveEvent(self, event):
        pos = event.globalPosition().toPoint()
        if self.dragging:
            if (pos - self.drag_pos - self.pos()).manhattanLength() > 5:
                self.drag_moved = True
                self.state = "flying"
            new_pos = pos - self.drag_pos
            if new_pos.x() != self.pos().x():
                self.facing_right = new_pos.x() > self.pos().x()
            self.move(new_pos)
        elif not self.dnd_mode:
            if self.last_pet_pos is not None:
                dist = (pos - self.last_pet_pos).manhattanLength()
                if 4 < dist < 50:
                    self.pet_rubs += 1
                    self.petted_timer = 15
                    if self.pet_rubs >= 18:
                        self.pet_rubs = 0
                        self.brain.memory.add_xp(5)
                        self.refresh_stats()
                        if self.sound_enabled:
                            play_roar()
                        self.say("*Purrs happily* +5 XP!", 2500)
            self.last_pet_pos = pos

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            was_tap = self.dragging and not self.drag_moved
            self.dragging = False
            self.vy = 0.0
            if was_tap:
                self.toggle_follow_cursor()

    def stop_all_modes(self):
        self.torch_screen_mode = False
        self.follow_cursor_mode = False
        self.active_trick = None
        self.state = "idle"
        self.say("At ease!", 2000)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.stop_all_modes()
        super().keyPressEvent(event)

    def contextMenuEvent(self, event):
        self.tray_menu.exec(event.globalPos())

    def toggle_dnd(self, manual=True):
        self.dnd_mode = not self.dnd_mode
        self.listener.paused = self.dnd_mode
        self.active_trick = None
        self.follow_cursor_mode = False
        self.rotation_deg = 0.0
        if self.dnd_mode:
            self.manual_sleep = manual
            if self.is_den_covered():
                self.portal_step = 1
                self.state = "fire"
                if self.sound_enabled:
                    play_fire()
                self.say("*Spits portal through windows to den!* Zzz...", 3000)
            else:
                self.flying_to_den = True
                self.fly_target = self.den_spot()
                self.state = "flying"
                self.say("Flying to my gold den to nap...", 3000)
        else:
            self.manual_sleep = False
            self.energy = max(self.energy, 85)
            self.flying_to_den = False
            self.portal_step = 0
            self._bring_dragon_to_top()
            self.state = "flying"
            self.say("Rawr! Awake!", 2500)

    def close_app(self):
        self.listener.stop()
        self.fx_overlay.close()
        self.tray.hide()
        QApplication.instance().quit()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    _probe = QLocalSocket()
    _probe.connectToServer("ai_desktop_dragon_single_instance")
    if _probe.waitForConnected(150):
        sys.exit(0)
    QLocalServer.removeServer("ai_desktop_dragon_single_instance")
    _lock = QLocalServer()
    _lock.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
    _lock.listen("ai_desktop_dragon_single_instance")
    app.setQuitOnLastWindowClosed(False)
    pet = DesktopDragon()
    pet.show()
    from PyQt6.QtCore import QObject, QEvent
    class GlobalEscFilter(QObject):
        def eventFilter(self, obj, ev):
            if ev.type() == QEvent.Type.KeyPress and ev.key() == Qt.Key.Key_Escape:
                pet.stop_all_modes()
            return False
    esc_filter = GlobalEscFilter()
    app.installEventFilter(esc_filter)
    pet.say("Rub me to pet, click once to follow your cursor, or check my System Tray!")
    sys.exit(app.exec())
