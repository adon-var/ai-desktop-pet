import subprocess
from datetime import datetime
import psutil

class LaptopSenses:
    def __init__(self):
        self.was_plugged = None

    def get_battery_status(self):
        try:
            batt = psutil.sensors_battery()
            if batt:
                return int(batt.percent), bool(batt.power_plugged)
        except Exception:
            pass
        return None, None

    def get_active_window_title(self):
        try:
            win_id = subprocess.check_output(
                ["xprop", "-root", "_NET_ACTIVE_WINDOW"],
                stderr=subprocess.DEVNULL, text=True
            ).strip().split()[-1]
            if win_id and win_id != "0x0":
                out = subprocess.check_output(
                    ["xprop", "-id", win_id, "WM_NAME"],
                    stderr=subprocess.DEVNULL, text=True
                )
                if "=" in out:
                    return out.split("=", 1)[1].strip().strip('"')
        except Exception:
            pass
        return "Desktop"

    def get_active_window_rect(self):
        """Gets active window (x, y, w, h) using built-in xprop + xwininfo."""
        try:
            win_id = subprocess.check_output(
                ["xprop", "-root", "_NET_ACTIVE_WINDOW"],
                stderr=subprocess.DEVNULL, text=True
            ).strip().split()[-1]
            if not win_id or win_id == "0x0":
                return None

            # Ignore Desktop window itself
            wtype = subprocess.check_output(
                ["xprop", "-id", win_id, "_NET_WM_WINDOW_TYPE"],
                stderr=subprocess.DEVNULL, text=True
            )
            if "DESKTOP" in wtype:
                return None

            info = subprocess.check_output(
                ["xwininfo", "-id", win_id],
                stderr=subprocess.DEVNULL, text=True
            )
            vals = {}
            for line in info.splitlines():
                line = line.strip()
                if line.startswith("Absolute upper-left X:"):
                    vals["x"] = int(line.split(":")[1].strip())
                elif line.startswith("Absolute upper-left Y:"):
                    vals["y"] = int(line.split(":")[1].strip())
                elif line.startswith("Width:"):
                    vals["w"] = int(line.split(":")[1].strip())
                elif line.startswith("Height:"):
                    vals["h"] = int(line.split(":")[1].strip())
            if len(vals) == 4:
                return vals["x"], vals["y"], vals["w"], vals["h"]
        except Exception:
            pass
        return None

    def get_context_summary(self):
        now = datetime.now().strftime("%I:%M %p")
        window = self.get_active_window_title()
        percent, plugged = self.get_battery_status()
        batt_str = f"{percent}% ({'charging' if plugged else 'on battery'})" if percent is not None else "unknown"
        return f"Time: {now} | Active window: {window} | Battery: {batt_str}"

    def check_spontaneous_reaction(self):
        percent, plugged = self.get_battery_status()
        window = self.get_active_window_title().lower()
        hour = datetime.now().hour

        if plugged is not None and self.was_plugged is not None and plugged != self.was_plugged:
            self.was_plugged = plugged
            if plugged:
                return ("happy", "fire", "*Sniffs power cord* Mmm, delicious electricity!")
            return ("annoying", "roar", "Hey! Who unplugged my snack cable?!")
        self.was_plugged = plugged

        if percent is not None and percent <= 20 and not plugged:
            return ("sleeping", "roar", f"*Weak yawn* Battery at {percent}%... plug me in!")
        if 0 <= hour < 4:
            return ("sleeping", "roar", "*Yawns smoke* It's past midnight... go to sleep!")
        if "youtube" in window or "netflix" in window:
            return ("annoying", "roar", "*Peeks at screen* Watching videos without me?!")
        if "visual studio code" in window or "code" in window:
            return ("happy", "roar", "*Peeks at your code* Building something cool?")
        return None
