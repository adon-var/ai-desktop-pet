import math
import random
from PyQt6.QtCore import Qt, QPoint, QPointF
from PyQt6.QtGui import QPainter, QColor, QPen, QPainterPath, QRadialGradient, QLinearGradient

PX = 3
_PARTICLES = []

THEMES = {
    "crimson": {
        "out": QColor(18, 8, 10), "dark": QColor(148, 18, 26), "mid": QColor(218, 38, 42), "hi": QColor(255, 110, 95),
        "wing": QColor(245, 155, 38), "belly": QColor(255, 215, 85), "horn": QColor(255, 235, 165),
        "eye": QColor(85, 245, 220), "fire": [QColor(255, 245, 110), QColor(255, 145, 28), QColor(210, 38, 20)],
    },
    "obsidian": {
        "out": QColor(10, 8, 14), "dark": QColor(24, 18, 34), "mid": QColor(52, 42, 68), "hi": QColor(98, 82, 128),
        "wing": QColor(195, 28, 42), "belly": QColor(248, 110, 32), "horn": QColor(255, 215, 75),
        "eye": QColor(255, 220, 55), "fire": [QColor(255, 235, 95), QColor(245, 85, 25), QColor(175, 22, 30)],
    },
    "shadow": {
        "out": QColor(8, 8, 14), "dark": QColor(32, 32, 44), "mid": QColor(68, 68, 84), "hi": QColor(118, 118, 142),
        "wing": QColor(115, 52, 195), "belly": QColor(155, 115, 245), "horn": QColor(245, 242, 230),
        "eye": QColor(145, 235, 255), "fire": [QColor(225, 245, 255), QColor(135, 95, 255), QColor(75, 28, 175)],
    },
    "frost": {
        "out": QColor(8, 14, 24), "dark": QColor(18, 42, 78), "mid": QColor(38, 84, 142), "hi": QColor(96, 162, 235),
        "wing": QColor(65, 175, 235), "belly": QColor(175, 240, 255), "horn": QColor(220, 250, 255),
        "eye": QColor(255, 85, 85), "fire": [QColor(235, 255, 255), QColor(95, 215, 255), QColor(35, 115, 215)],
    },
    "jade": {
        "out": QColor(8, 20, 14), "dark": QColor(14, 74, 42), "mid": QColor(32, 142, 82), "hi": QColor(88, 212, 136),
        "wing": QColor(235, 185, 45), "belly": QColor(248, 215, 95), "horn": QColor(255, 238, 165),
        "eye": QColor(255, 85, 55), "fire": [QColor(225, 255, 185), QColor(65, 225, 115), QColor(18, 125, 65)],
    },
    "solar": {
        "out": QColor(32, 16, 6), "dark": QColor(185, 108, 14), "mid": QColor(248, 185, 38), "hi": QColor(255, 238, 130),
        "wing": QColor(255, 245, 195), "belly": QColor(255, 252, 230), "horn": QColor(255, 95, 35),
        "eye": QColor(235, 45, 25), "fire": [QColor(255, 255, 220), QColor(255, 185, 40), QColor(235, 75, 15)],
    },
    "void": {
        "out": QColor(8, 6, 16), "dark": QColor(22, 14, 48), "mid": QColor(48, 32, 106), "hi": QColor(108, 78, 192),
        "wing": QColor(225, 65, 175), "belly": QColor(120, 215, 255), "horn": QColor(240, 215, 255),
        "eye": QColor(255, 85, 215), "fire": [QColor(255, 215, 255), QColor(215, 65, 235), QColor(85, 25, 165)],
    },
    "celestial": {
        "out": QColor(24, 26, 36), "dark": QColor(165, 175, 196), "mid": QColor(228, 234, 248), "hi": QColor(255, 255, 255),
        "wing": QColor(145, 185, 235), "belly": QColor(255, 225, 135), "horn": QColor(255, 205, 75),
        "eye": QColor(235, 45, 55), "fire": [QColor(255, 250, 190), QColor(255, 195, 65), QColor(225, 115, 25)],
    },
}

EVOLVED_FIRE = {
    "orange": [QColor(255, 245, 110), QColor(255, 145, 28), QColor(210, 38, 20)],
    "blue": [QColor(220, 252, 255), QColor(65, 195, 255), QColor(25, 95, 235)],
    "purple": [QColor(250, 215, 255), QColor(185, 65, 255), QColor(105, 20, 185)],
    "emerald": [QColor(225, 255, 185), QColor(65, 225, 115), QColor(18, 125, 65)],
}

def _snap(val):
    return int(round(val))

def _fill_curved_path(painter: QPainter, path: QPainterPath, fill: QColor, outline: QColor = None):
    painter.setPen(QPen(outline, 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin) if outline else Qt.PenStyle.NoPen)
    painter.setBrush(fill)
    painter.drawPath(path)

def _draw_3d_shaded_sphere(painter: QPainter, cx: float, cy: float, rx: float, ry: float, th: dict, is_back=False):
    """Smooth anti-aliased 3D sphere with top-left specular highlight and deep rim shadow."""
    out_c, dark_c, mid_c, hi_c = th["out"], th["dark"], th["mid"], th.get("hi", th["mid"])
    if is_back:
        mid_c = dark_c
        hi_c = th["mid"]
    grad = QRadialGradient(QPointF(cx - rx * 0.25, cy - ry * 0.35), max(rx, ry) * 1.35)
    grad.setColorAt(0.0, hi_c)
    grad.setColorAt(0.55, mid_c)
    grad.setColorAt(1.0, dark_c)
    painter.setPen(QPen(out_c, 2))
    painter.setBrush(grad)
    painter.drawEllipse(QPointF(cx, cy), rx, ry)

def _draw_3d_limb_smooth(painter: QPainter, p1: QPointF, p2: QPointF, width: float, th: dict, is_back=False):
    """Smooth 3D cylindrical limb segment with highlight core and crisp dark outline."""
    out_c = th["out"]
    fill_c = th["dark"] if is_back else th["mid"]
    hi_c = th["mid"] if is_back else th.get("hi", th["mid"])
    painter.setPen(QPen(out_c, width + 4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawLine(p1, p2)
    painter.setPen(QPen(fill_c, width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawLine(p1, p2)
    painter.setPen(QPen(hi_c, max(1.5, width * 0.35), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawLine(QPointF(p1.x(), p1.y() - 1.5), QPointF(p2.x(), p2.y() - 1.5))

def draw_pearl(painter: QPainter, cx: int, cy: int, frame: int):
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    pulse = math.sin(frame * 0.25) * 3
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(255, 120, 30, 90))
    painter.drawEllipse(QPointF(cx, cy), 18 + pulse, 18 + pulse)
    painter.setBrush(QColor(255, 220, 80, 180))
    painter.drawEllipse(QPointF(cx, cy), 11 + pulse * 0.5, 11 + pulse * 0.5)
    painter.setBrush(QColor(255, 255, 235))
    painter.drawEllipse(QPointF(cx, cy), 6, 6)
    painter.restore()

def draw_den_and_gold(painter: QPainter, cx: int, cy: int, frame: int = 0, species: str = "eastern"):
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
    px = 4
    w, h = 48, 32
    ox, oy = cx - (w * px) // 2, cy - (h * px) // 2

    if species == "eastern":
        for row in range(6):
            span = 14 + row * 5
            sx = (w - span) // 2
            for c in range(span):
                col = QColor(235, 195, 55) if (row in (0, 5) or c in (0, span - 1)) else QColor(185, 28, 36)
                painter.fillRect(ox + (sx + c) * px, oy + (4 + row) * px, px, px, col)
        for col_x in (14, 32):
            for ry in range(10, 24):
                painter.fillRect(ox + col_x * px, oy + ry * px, px * 2, px, QColor(195, 32, 38))
        for y in range(21, 31):
            for x in range(4, 44):
                if ((x - 24) ** 2) / 380.0 + ((y - 26) ** 2) / 22.0 <= 1.0:
                    col = QColor(255, 255, 255) if y < 25 else QColor(195, 215, 245)
                    painter.fillRect(ox + x * px, oy + y * px, px, px, col)
    elif species == "drake":
        for y in range(10, 32):
            span = int(26 + (y - 10) * 0.95)
            sx = (w - span) // 2
            for c in range(span):
                is_lava = (y in (12, 13, 14) and 6 < c < span - 6) or ((c + y * 3) % 13 == 0 and y > 15)
                col = QColor(255, 165, 35) if (is_lava and (frame // 5 + c) % 2 == 0) else (
                    QColor(235, 65, 18) if is_lava else (QColor(58, 42, 46) if (c + y) % 4 == 0 else QColor(32, 24, 28))
                )
                painter.fillRect(ox + (sx + c) * px, oy + y * px, px, px, col)
    elif species == "water":
        for y in range(22, 32):
            for x in range(3, 45):
                col = QColor(35, 125, 148) if y < 25 else QColor(22, 78, 108)
                painter.fillRect(ox + x * px, oy + y * px, px, px, col)
        for bx, bh, c_col in [(8, 12, QColor(245, 85, 135)), (14, 9, QColor(255, 155, 65)), (35, 13, QColor(155, 85, 235)), (40, 8, QColor(65, 215, 175))]:
            for ry in range(22 - bh, 22):
                painter.fillRect(ox + bx * px, oy + ry * px, px * 2, px, c_col)
        painter.fillRect(ox + 22 * px, oy + 19 * px, px * 4, px * 4, QColor(235, 250, 255))
    elif species == "aztec":
        for tier in range(4):
            tw = 16 + tier * 7
            sx = (w - tw) // 2
            ty = 8 + tier * 6
            for ry in range(ty, ty + 6):
                for c in range(tw):
                    moss = ((c * 7 + ry) % 9 == 0)
                    col = QColor(52, 168, 82) if moss else (QColor(168, 162, 135) if ry == ty else QColor(118, 114, 95))
                    painter.fillRect(ox + (sx + c) * px, oy + ry * px, px, px, col)
    elif species == "norse":
        for sx, sh in [(6, 16), (13, 22), (22, 26), (31, 21), (39, 15)]:
            for ry in range(31 - sh, 31):
                half = max(1, int((ry - (31 - sh)) * 0.25) + 1)
                for dx in range(-half, half + 1):
                    col = QColor(215, 248, 255) if dx < 0 else QColor(95, 185, 235)
                    painter.fillRect(ox + (sx + dx) * px, oy + ry * px, px, px, col)
    else:
        for y in range(h):
            for x in range(w):
                nx = (x - w / 2) / (w / 2)
                ny = (y - h * 0.76) / (h * 0.76)
                d = nx * nx + ny * ny
                if y > h - 4 or d < 1.02:
                    col = QColor(10, 8, 16) if (d < 0.64 and y < h - 3) else (
                        QColor(72, 76, 92) if (x + y) % 5 == 0 else (
                            QColor(24, 24, 32) if (x * y) % 3 == 0 else QColor(46, 48, 60)
                        )
                    )
                    painter.fillRect(ox + x * px, oy + y * px, px, px, col)
        mw = 44
        mx, my = cx - (mw * px) // 2, oy + (h - 10) * px
        for row in range(10):
            span = min(mw, 18 + row * 3)
            sx = (mw - span) // 2
            for c in range(span):
                seed = (row * 17 + c * 31) % 23
                twinkle = ((frame // 6 + row * 3 + c * 7) % 29 == 0)
                col = QColor(255, 250, 160) if (twinkle or seed in (2, 11)) else (
                    QColor(238, 42, 72) if seed == 0 else (
                        QColor(42, 218, 120) if seed == 1 else (
                            QColor(245, 190, 32) if seed % 2 == 0 else QColor(180, 118, 12)
                        )
                    )
                )
                painter.fillRect(mx + (sx + c) * px, my + row * px, px, px, col)
    painter.restore()

def draw_scorch_marks(painter: QPainter, scorches: list, frame: int, embers: list = None):
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setPen(Qt.PenStyle.NoPen)

    for s in scorches:
        ratio = s["life"] / s["max_life"]
        sx, sy, rad = s["x"], s["y"], s["r"]
        halo_r = rad * 1.9
        halo = QRadialGradient(QPointF(sx, sy), halo_r)
        halo.setColorAt(0.0, QColor(10, 7, 8, int(min(225, ratio * 265))))
        halo.setColorAt(0.55, QColor(20, 14, 14, int(min(140, ratio * 180))))
        halo.setColorAt(1.0, QColor(15, 12, 12, 0))
        painter.setBrush(halo)
        painter.drawEllipse(QPointF(sx, sy), halo_r, halo_r * 0.65)

        if ratio > 0.20:
            heat = min(1.0, (ratio - 0.20) / 0.55)
            ember_grad = QRadialGradient(QPointF(sx, sy), rad * 0.72)
            ember_grad.setColorAt(0.0, QColor(255, int(90 + heat * 95), 25, int(heat * 240)))
            ember_grad.setColorAt(0.65, QColor(185, 32, 8, int(heat * 155)))
            ember_grad.setColorAt(1.0, QColor(40, 10, 5, 0))
            painter.setBrush(ember_grad)
            painter.drawEllipse(QPointF(sx, sy), rad * 0.72, rad * 0.42)

    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Plus)
    for s in scorches:
        ratio = s["life"] / s["max_life"]
        if ratio <= 0.35:
            continue
        sx, sy, rad = s["x"], s["y"], s["r"]
        seed = s.get("seed", int(sx + sy))
        intensity = min(1.0, (ratio - 0.35) / 0.45)

        for k in range(5):
            phase = frame * 0.32 + seed * 0.7 + k * 1.4
            rise = ((frame * 1.6 + k * 9 + seed) % 28) * intensity
            wy = sy - rise
            wx = sx + math.sin(phase) * (rad * 0.35) + (k - 2) * (rad * 0.16)
            puff_r = rad * (0.48 - (rise / 65.0)) * intensity
            if puff_r <= 2.0:
                continue
            pgrad = QRadialGradient(QPointF(wx, wy), puff_r)
            if rise < 10:
                pgrad.setColorAt(0.0, QColor(255, 240, 160, int(190 * intensity)))
                pgrad.setColorAt(0.5, QColor(255, 130, 20, int(135 * intensity)))
            else:
                pgrad.setColorAt(0.0, QColor(255, 120, 20, int(145 * intensity)))
                pgrad.setColorAt(0.55, QColor(210, 35, 10, int(90 * intensity)))
            pgrad.setColorAt(1.0, QColor(120, 10, 0, 0))
            painter.setBrush(pgrad)
            painter.drawEllipse(QPointF(wx, wy), puff_r * 0.85, puff_r * 1.25)

    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
    if embers:
        for e in embers:
            er = e["life"] / e["max_life"]
            if e.get("smoke"):
                painter.setBrush(QColor(45, 42, 48, int(er * 80)))
                sz = 10.0 + (1.0 - er) * 14.0
                painter.drawEllipse(QPointF(e["x"], e["y"]), sz, sz * 0.85)
            elif e.get("electric"):
                painter.setBrush(QColor(175, 235, 255, int(er * 210)))
                painter.drawEllipse(QPointF(e["x"], e["y"]), 1.6, 1.6)
            else:
                painter.setBrush(QColor(255, int(155 + er * 100), 60, int(er * 240)))
                painter.drawEllipse(QPointF(e["x"], e["y"]), 2.0, 2.0)

    painter.restore()

def draw_portal(painter: QPainter, cx: int, cy: int, frame: int, scale_factor: float = 1.0):
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
    painter.translate(_snap(cx), _snap(cy))
    painter.scale(scale_factor, scale_factor)
    for rx, ry, col in [
        (42, 63, QColor(125, 20, 210)), (33, 51, QColor(225, 45, 25)),
        (21, 33, QColor(255, 180, 45)), (12, 18, QColor(15, 8, 24)),
    ]:
        wob = _snap(math.sin(frame * 0.4 + rx) * 3)
        painter.fillRect(-rx - wob, -ry + wob, (rx + wob) * 2, (ry - wob) * 2, col)
    painter.restore()

def _draw_sculpted_head(painter, hx, hy, pitch, frame, state, fire_nova, facing_camera, is_petted, th, eye_glow, species):
    out_c, dark_c, mid_c, hi_c = th["out"], th["dark"], th["mid"], th.get("hi", th["mid"])
    mane_c, horn_c = th["wing"], th["horn"]

    painter.save()
    painter.translate(hx, hy)
    painter.rotate(math.degrees(pitch))
    if math.cos(pitch) < 0:
        painter.scale(1, -1)

    if species == "eastern":
        mane = QPainterPath(QPointF(-2, -8))
        mane.quadTo(QPointF(-18, -18), QPointF(-24, -8))
        mane.quadTo(QPointF(-16, 4), QPointF(-4, 8))
        _fill_curved_path(painter, mane, mane_c, out_c)
        antler = QPainterPath(QPointF(-2, -6))
        antler.quadTo(QPointF(-12, -16), QPointF(-20, -24))
        antler.lineTo(QPointF(-14, -16))
        antler.lineTo(QPointF(-10, -22))
        antler.quadTo(QPointF(-6, -14), QPointF(2, -7))
        _fill_curved_path(painter, antler, horn_c, out_c)
    elif species == "aztec":
        for k, col in enumerate([QColor(235, 48, 58), QColor(252, 195, 38), QColor(45, 205, 115), QColor(45, 165, 235)]):
            plume = QPainterPath(QPointF(-2, -6 + k * 2))
            plume.quadTo(QPointF(-16 - k * 2, -20 + k * 5), QPointF(-26 - k * 2, -12 + k * 6))
            plume.quadTo(QPointF(-14, -6 + k * 4), QPointF(-2, -3 + k * 2))
            _fill_curved_path(painter, plume, col, out_c)
    elif species == "norse":
        ice = QPainterPath(QPointF(-2, -7))
        ice.lineTo(QPointF(-16, -22))
        ice.lineTo(QPointF(-14, -14))
        ice.lineTo(QPointF(-24, -18))
        ice.lineTo(QPointF(-10, -6))
        _fill_curved_path(painter, ice, QColor(205, 248, 255), out_c)
    elif species == "water":
        for fy, ang_off in ((-9, -24), (-4, -26), (1, -22)):
            frill = QPainterPath(QPointF(-4, fy))
            frill.quadTo(QPointF(-16, fy - 7), QPointF(ang_off, fy - 3))
            frill.quadTo(QPointF(-15, fy + 3), QPointF(-4, fy + 3))
            _fill_curved_path(painter, frill, mane_c, out_c)
    else:
        horn = QPainterPath(QPointF(-2, -7))
        horn.quadTo(QPointF(-15, -16), QPointF(-25, -22))
        horn.quadTo(QPointF(-11, -11), QPointF(2, -6))
        _fill_curved_path(painter, horn, horn_c, out_c)

    jaw_drop = 8 if (state == "fire" or fire_nova) else (abs(int(math.sin(frame * 0.45) * 5)) if facing_camera else 0)
    jaw = QPainterPath(QPointF(-4, 2))
    jaw.lineTo(QPointF(20, 3 + jaw_drop))
    jaw.lineTo(QPointF(16, 8 + jaw_drop))
    jaw.lineTo(QPointF(-4, 7))
    jaw.closeSubpath()
    _fill_curved_path(painter, jaw, dark_c, out_c)

    skull_grad = QLinearGradient(QPointF(0, -11), QPointF(0, 4))
    skull_grad.setColorAt(0.0, hi_c)
    skull_grad.setColorAt(0.55, mid_c)
    skull_grad.setColorAt(1.0, dark_c)
    skull = QPainterPath(QPointF(-8, -9))
    skull.quadTo(QPointF(4, -12), QPointF(12, -6))
    skull.lineTo(QPointF(24, -4))
    skull.lineTo(QPointF(22, 3))
    skull.lineTo(QPointF(-6, 3))
    skull.closeSubpath()
    painter.setPen(QPen(out_c, 2))
    painter.setBrush(skull_grad)
    painter.drawPath(skull)

    if species == "eastern":
        w_wave = math.sin(frame * 0.35) * 6
        whisker = QPainterPath(QPointF(18, 0))
        whisker.cubicTo(QPointF(4, 10 + w_wave), QPointF(-12, 4 - w_wave), QPointF(-26, 10 + w_wave))
        painter.setPen(QPen(horn_c, 2))
        painter.drawPath(whisker)

    if is_petted:
        painter.setPen(QPen(eye_glow, 2))
        painter.drawLine(2, -4, 6, -7)
        painter.drawLine(6, -7, 10, -4)
    else:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(eye_glow)
        painter.drawEllipse(QPointF(6, -5), 4.5, 2.5)
        painter.setBrush(out_c)
        painter.drawEllipse(QPointF(7, -5), 1.5, 2.2)
    painter.restore()

def _draw_3d_winged_dragon(painter, spine_pts, frame, state, turn_blend, th, fcols, species):
    out_c, dark_c, mid_c = th["out"], th["dark"], th["mid"]
    mane_c, belly_c, horn_c = th["wing"], th["belly"], th["horn"]
    is_drake = (species == "drake")
    is_aztec = (species == "aztec")

    hx, hy = spine_pts[0][:2]
    nx, ny = spine_pts[1][:2]
    pitch = math.atan2(hy - ny, hx - nx)
    dir_f = turn_blend if abs(turn_blend) > 0.15 else (0.15 if turn_blend >= 0 else -0.15)
    abs_f = abs(dir_f)

    sh_x = hx - dir_f * (22.0 if is_drake else 26.0)
    sh_y = hy + (14.0 if is_drake else 10.0) - math.sin(pitch) * 6.0
    hip_x = sh_x - dir_f * (15.0 if is_drake else 25.0)
    hip_y = sh_y + (15.0 if is_drake else 4.0)

    flap = math.sin(frame * 0.42) if state == "flying" else math.sin(frame * 0.12) * 0.18
    elb_x = sh_x - dir_f * 18.0
    elb_y = sh_y - 26.0 - flap * 16.0
    tip_x = elb_x - dir_f * 32.0
    tip_y = elb_y - 10.0 - flap * 18.0

    bw = QPainterPath(QPointF(sh_x, sh_y - 4))
    bw.lineTo(QPointF(elb_x, elb_y))
    bw.lineTo(QPointF(tip_x, tip_y))
    bw.quadTo(QPointF(elb_x - dir_f * 8, elb_y + 22), QPointF(sh_x - dir_f * 8, sh_y + 6))
    bw.closeSubpath()
    _fill_curved_path(painter, bw, dark_c, out_c)

    walk_cyc = frame * 0.38 if state == "walking" else 0.0
    if is_drake:
        b_hip = QPointF(hip_x + dir_f * 3, hip_y)
        b_knee = QPointF(b_hip.x() + dir_f * 6 - (math.sin(walk_cyc) * 5 * abs_f if state == "walking" else 0), b_hip.y() + 11)
        b_foot = QPointF(b_knee.x() - (math.sin(walk_cyc) * 7 * abs_f if state == "walking" else dir_f * 5), b_knee.y() + 11)
        _draw_3d_limb_smooth(painter, b_hip, b_knee, 10, th, is_back=True)
        _draw_3d_limb_smooth(painter, b_knee, b_foot, 7, th, is_back=True)
    else:
        for bx, ph in ((sh_x + dir_f * 3, 0.0), (hip_x + dir_f * 3, math.pi)):
            b_hip = QPointF(bx, hip_y + 2)
            b_knee = QPointF(b_hip.x() - dir_f * 5 - (math.sin(walk_cyc + ph) * 5 * abs_f if state == "walking" else 0), b_hip.y() + 10)
            b_foot = QPointF(b_knee.x() + (dir_f * 4 - math.sin(walk_cyc + ph) * 6 * abs_f if state == "walking" else -dir_f * 6), b_knee.y() + 9)
            _draw_3d_limb_smooth(painter, b_hip, b_knee, 8, th, is_back=True)
            _draw_3d_limb_smooth(painter, b_knee, b_foot, 6, th, is_back=True)

    tail_joints = [QPointF(hip_x, hip_y)]
    for idx in (9, 12, 15, 17, 19):
        px, py = spine_pts[idx][:2]
        tx = hip_x + (px - spine_pts[6][0]) * 0.85
        ty = hip_y + (py - spine_pts[6][1]) * 0.85
        tail_joints.append(QPointF(tx, ty))

    top_t, bot_t = [], []
    for k, pt in enumerate(tail_joints):
        w = max(2.2, (1.0 - k / 5.0) * (10.0 if is_drake else 8.5))
        top_t.append(QPointF(pt.x(), pt.y() - w))
        bot_t.append(QPointF(pt.x(), pt.y() + w))
    tpath = QPainterPath(top_t[0])
    for pt in top_t[1:]:
        tpath.lineTo(pt)
    for pt in reversed(bot_t):
        tpath.lineTo(pt)
    tpath.closeSubpath()
    _fill_curved_path(painter, tpath, mid_c, out_c)

    t_end, t_prev = tail_joints[-1], tail_joints[-2]
    t_ang = math.atan2(t_end.y() - t_prev.y(), t_end.x() - t_prev.x())
    painter.save()
    painter.translate(t_end.x(), t_end.y())
    painter.rotate(math.degrees(t_ang))
    if is_drake:
        flick = math.sin(frame * 0.5) * 4
        fl = QPainterPath(QPointF(-2, 0))
        fl.quadTo(QPointF(14, -15 + flick), QPointF(28, -2 + flick))
        fl.quadTo(QPointF(14, 13 + flick), QPointF(-2, 3))
        _fill_curved_path(painter, fl, fcols[1], out_c)
        fl_in = QPainterPath(QPointF(0, 0))
        fl_in.quadTo(QPointF(10, -7), QPointF(17, 0))
        fl_in.quadTo(QPointF(10, 7), QPointF(0, 0))
        _fill_curved_path(painter, fl_in, fcols[0])
    elif is_aztec:
        for k, fc in enumerate((QColor(235, 48, 58), QColor(252, 195, 38), QColor(45, 205, 115))):
            pl = QPainterPath(QPointF(0, (k - 1) * 3))
            pl.quadTo(QPointF(12, (k - 1) * 8), QPointF(22, (k - 1) * 5))
            pl.quadTo(QPointF(10, (k - 1) * 2), QPointF(0, (k - 1) * 3))
            _fill_curved_path(painter, pl, fc, out_c)
    else:
        spade = QPainterPath(QPointF(-2, -5))
        spade.lineTo(QPointF(16, 0))
        spade.lineTo(QPointF(-2, 5))
        spade.lineTo(QPointF(3, 0))
        spade.closeSubpath()
        _fill_curved_path(painter, spade, horn_c, out_c)
    painter.restore()

    _draw_3d_limb_smooth(painter, QPointF(hx - dir_f * 3, hy + 4), QPointF(sh_x, sh_y), 13, th)
    _draw_3d_shaded_sphere(painter, (sh_x + hip_x) * 0.5, (sh_y + hip_y) * 0.5 + 2, 12 + 4 * abs_f, 11, th)
    _draw_3d_shaded_sphere(painter, hip_x, hip_y, 10 + 3 * abs_f, 12 if is_drake else 10, th)
    _draw_3d_shaded_sphere(painter, sh_x, sh_y, 11 + 4 * abs_f, 15 if is_drake else 12, th)

    belly_th = {"out": out_c, "dark": belly_c, "mid": belly_c, "hi": QColor(255, 250, 210)}
    _draw_3d_shaded_sphere(painter, sh_x + dir_f * 5, sh_y + 5, 6 + 3 * abs_f, 9, belly_th)

    if is_drake:
        f_hip = QPointF(hip_x - dir_f * 2, hip_y + 2)
        f_knee = QPointF(f_hip.x() + dir_f * 7 + (math.sin(walk_cyc) * 6 * abs_f if state == "walking" else 0), f_hip.y() + 11)
        f_foot = QPointF(f_knee.x() + (math.sin(walk_cyc) * 8 * abs_f if state == "walking" else -dir_f * 5), f_knee.y() + 11)
        _draw_3d_limb_smooth(painter, f_hip, f_knee, 11, th)
        _draw_3d_limb_smooth(painter, f_knee, f_foot, 8, th)
        _draw_3d_limb_smooth(painter, QPointF(sh_x + dir_f * 6, sh_y - 2), QPointF(sh_x + dir_f * 16, sh_y + 4), 6, th)
    else:
        for fx, ph in ((sh_x + dir_f * 3, math.pi), (hip_x - dir_f * 2, 0.0)):
            f_hip = QPointF(fx, hip_y + 3)
            f_knee = QPointF(f_hip.x() - dir_f * 4 + (math.sin(walk_cyc + ph) * 6 * abs_f if state == "walking" else 0), f_hip.y() + 10)
            f_foot = QPointF(f_knee.x() + (dir_f * 4 + math.sin(walk_cyc + ph) * 7 * abs_f if state == "walking" else -dir_f * 6), f_knee.y() + 9)
            _draw_3d_limb_smooth(painter, f_hip, f_knee, 8, th)
            _draw_3d_limb_smooth(painter, f_knee, f_foot, 6, th)

    mem_col = QColor(32, 148, 158) if is_drake else (QColor(45, 205, 115) if is_aztec else mane_c)
    fw = QPainterPath(QPointF(sh_x, sh_y - 3))
    fw.lineTo(QPointF(elb_x, elb_y - 4))
    fw.lineTo(QPointF(tip_x - dir_f * 6, tip_y - 4))
    fw.quadTo(QPointF(tip_x + dir_f * 4, tip_y + 18), QPointF(elb_x - dir_f * 10, elb_y + 16))
    fw.quadTo(QPointF(elb_x, elb_y + 24), QPointF(sh_x - dir_f * 4, sh_y + 5))
    fw.closeSubpath()
    _fill_curved_path(painter, fw, mem_col, out_c)
    _draw_3d_limb_smooth(painter, QPointF(sh_x, sh_y - 3), QPointF(elb_x, elb_y - 4), 5, th)
    _draw_3d_limb_smooth(painter, QPointF(elb_x, elb_y - 4), QPointF(tip_x - dir_f * 6, tip_y - 4), 4, th)

def _draw_snom(painter, cx, cy, frame, state, facing_right, edge="bottom", is_petted=False):
    """Renders Snom (cute translucent ice caterpillar/slug) with accordion crawl & ice crystal spikes."""
    painter.save()
    painter.translate(cx, cy)

    # Rotate Snom to cling naturally to left, right, or top screen edges!
    if edge == "right":
        painter.rotate(-90)
    elif edge == "left":
        painter.rotate(90)
    elif edge == "top":
        painter.rotate(180)

    if not facing_right:
        painter.scale(-1, 1)

    # Caterpillar accordion squish/stretch cycle when crawling
    crawl = math.sin(frame * 0.28) if state == "walking" else math.sin(frame * 0.08) * 0.15
    stretch_x = 1.0 + crawl * 0.14
    squish_y = 1.0 - crawl * 0.10
    painter.scale(stretch_x, squish_y)

    out_c = QColor(45, 75, 115)
    body_white = QColor(246, 250, 255)
    ice_outer = QColor(155, 222, 252, 215)
    ice_hi = QColor(225, 248, 255, 235)
    ice_shadow = QColor(95, 175, 225, 200)

    # 1. Soft white caterpillar underbelly & rear nubs
    belly = QPainterPath()
    belly.addRoundedRect(-24, 4, 46, 13, 6, 6)
    _fill_curved_path(painter, belly, body_white, out_c)

    # 2. Translucent icy shell dome with dorsal crystal spikes
    shell = QPainterPath(QPointF(-26, 8))
    shell.quadTo(QPointF(-28, -12), QPointF(-16, -15))
    shell.lineTo(QPointF(-12, -24))  # Rear ice spike
    shell.lineTo(QPointF(-6, -15))
    shell.lineTo(QPointF(-1, -26))   # Top ice spike
    shell.lineTo(QPointF(5, -15))
    shell.lineTo(QPointF(10, -22))   # Front ice spike
    shell.lineTo(QPointF(15, -12))
    shell.quadTo(QPointF(22, -4), QPointF(18, 9))
    shell.closeSubpath()

    grad = QLinearGradient(QPointF(0, -24), QPointF(0, 10))
    grad.setColorAt(0.0, ice_hi)
    grad.setColorAt(0.55, ice_outer)
    grad.setColorAt(1.0, ice_shadow)
    painter.setPen(QPen(out_c, 2))
    painter.setBrush(grad)
    painter.drawPath(shell)

    # 3. Cute round white face, tiny eyes & Snom mouth cheeks!
    face = QPainterPath()
    face.addEllipse(QPointF(16, 6), 10, 9)
    _fill_curved_path(painter, face, body_white, out_c)

    # Tiny dot eyes (or happy squint when petted / Zzz when sleeping)
    painter.setPen(QPen(out_c, 2))
    if species == "snom":
        _draw_snom(painter, cx, cy + 16, frame, state, facing_right, surface_edge, is_petted)
        if is_petted and frame % 4 == 0:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(185, 240, 255, 220))
            painter.drawEllipse(QPointF(cx + random.randint(-16, 16), cy - 16 - (frame % 14)), 4, 4)
        painter.restore()
        return

    if state == "sleeping":
        painter.drawLine(16, 4, 20, 4)
    elif is_petted:
        painter.drawLine(16, 5, 18, 2)
        painter.drawLine(18, 2, 20, 5)
    else:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(25, 35, 55))
        painter.drawEllipse(QPointF(18, 4), 2.2, 2.5)

    # Signature twin round mouth-cheeks ("w")
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(body_white)
    painter.drawEllipse(QPointF(24, 8), 3.5, 3.0)
    painter.drawEllipse(QPointF(21, 9), 3.5, 3.0)
    painter.setPen(QPen(out_c, 1.5))
    painter.drawArc(20, 6, 7, 6, 0, -180 * 16)

    # 4. Shoot sparkling 3D ice crystal shards when attacking!
    if state == "fire":
        for k in range(3):
            dist = ((frame * 9 + k * 24) % 95) + 28
            iy = -2 + (k - 1) * 9
            shard = QPainterPath(QPointF(dist + 12, iy))
            shard.lineTo(QPointF(dist, iy - 4))
            shard.lineTo(QPointF(dist - 8, iy))
            shard.lineTo(QPointF(dist, iy + 4))
            shard.closeSubpath()
            _fill_curved_path(painter, shard, ice_hi, out_c)

    painter.restore()

def draw_dragon(
    painter: QPainter,
    cx: int,
    cy: int,
    state: str,
    mood: str,
    frame: int,
    facing_right: bool,
    rotation_deg: float = 0.0,
    fire_nova: bool = False,
    spine_pts: list = None,
    theme_name: str = "crimson",
    facing_camera: bool = False,
    fire_tier: str = "default",
    is_petted: bool = False,
    species: str = "eastern",
    turn_blend: float = 1.0,
    surface_edge: str = "bottom",
):
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    th = THEMES.get(theme_name, THEMES["crimson"])
    out_c, dark_c, mid_c = th["out"], th["dark"], th["mid"]
    mane_c, belly_c = th["wing"], th["belly"]
    eye_glow = QColor(255, 55, 35) if mood == "annoying" else th["eye"]
    fcols = EVOLVED_FIRE.get(fire_tier, th["fire"])

    painter.setPen(Qt.PenStyle.NoPen)
    for p in list(_PARTICLES):
        p["x"] += p["vx"]
        p["y"] += p["vy"] + math.sin(frame * 0.4 + p["x"] * 0.08) * 0.45
        p["vx"] *= 0.96
        p["vy"] -= 0.11
        p["life"] -= 1
        if p["life"] <= 0:
            _PARTICLES.remove(p)
        else:
            ratio = p["life"] / p["max_life"]
            age = 1.0 - ratio
            puff_r = 5.0 + age * 18.0
            grad = QRadialGradient(QPointF(p["x"], p["y"]), puff_r)
            if ratio > 0.65:
                c0, c1 = fcols[0], fcols[1]
                grad.setColorAt(0.0, QColor(c0.red(), c0.green(), c0.blue(), 235))
                grad.setColorAt(0.55, QColor(c1.red(), c1.green(), c1.blue(), 170))
                grad.setColorAt(1.0, QColor(c1.red(), c1.green(), c1.blue(), 0))
            elif ratio > 0.30:
                c1, c2 = fcols[1], fcols[2]
                grad.setColorAt(0.0, QColor(c1.red(), c1.green(), c1.blue(), 195))
                grad.setColorAt(0.6, QColor(c2.red(), c2.green(), c2.blue(), 125))
                grad.setColorAt(1.0, QColor(c2.red(), c2.green(), c2.blue(), 0))
            else:
                grad.setColorAt(0.0, QColor(65, 60, 70, int(ratio * 260)))
                grad.setColorAt(1.0, QColor(65, 60, 70, 0))
            painter.setBrush(grad)
            painter.drawEllipse(QPointF(p["x"], p["y"]), puff_r, puff_r)

    if state == "sleeping":
        painter.translate(cx, cy)
        if not facing_right:
            painter.scale(-1, 1)
        for i in range(15, -1, -1):
            ang = i * 0.42
            sx = math.cos(ang) * (10 + i * 1.4)
            sy = 14 + math.sin(ang) * 6
            r = 8 if i < 10 else max(4, 15 - i)
            _draw_3d_shaded_sphere(painter, sx, sy, r, r * 0.85, th)
        _draw_3d_shaded_sphere(painter, 20, 12, 11, 6, th)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(eye_glow)
        painter.drawRect(18, 11, 8, 2)
        painter.restore()
        return

    if not spine_pts or len(spine_pts) < 20:
        dir_s = 1 if facing_right else -1
        spine_pts = [(cx - dir_s * i * 6.5, cy + math.sin(frame * 0.35 - i * 0.45) * 9) for i in range(20)]

    if species in ("western", "drake", "aztec"):
        _draw_3d_winged_dragon(painter, spine_pts, frame, state, turn_blend, th, fcols, species)
    else:
        order = list(range(19, -1, -1))
        if len(spine_pts[0]) >= 3:
            order.sort(key=lambda idx: spine_pts[idx][2])
        for i in order:
            pt = spine_pts[i]
            sx, sy = pt[0], pt[1]
            roll_ang = pt[3] if len(pt) >= 4 else 0.0
            radius = 10.5 if i < 4 else max(3.5, 9.8 - (i - 4) * 0.42)

            if i == 19:
                px_prev, py_prev = spine_pts[18][:2]
                ang = math.atan2(sy - py_prev, sx - px_prev)
                painter.save()
                painter.translate(sx, sy)
                painter.rotate(math.degrees(ang))
                if species == "water":
                    fluke = QPainterPath(QPointF(-2, 0))
                    fluke.quadTo(QPointF(16, -20), QPointF(28, -14))
                    fluke.lineTo(QPointF(19, 0))
                    fluke.lineTo(QPointF(28, 14))
                    fluke.quadTo(QPointF(16, 20), QPointF(-2, 0))
                    _fill_curved_path(painter, fluke, mane_c, out_c)
                else:
                    tuft = QPainterPath(QPointF(0, 0))
                    tuft.quadTo(QPointF(12, -10), QPointF(22, -3))
                    tuft.quadTo(QPointF(12, 7), QPointF(0, 3))
                    _fill_curved_path(painter, tuft, mane_c, out_c)
                painter.restore()

            if i % 2 == 1 and i < 18:
                if species == "norse":
                    spire = QPainterPath(QPointF(sx + 4, sy - radius))
                    spire.lineTo(QPointF(sx - 2, sy - radius - 12))
                    spire.lineTo(QPointF(sx - 7, sy - radius))
                    _fill_curved_path(painter, spire, QColor(205, 248, 255), out_c)
                elif species == "water":
                    sail = QPainterPath(QPointF(sx + 5, sy - radius))
                    sail.quadTo(QPointF(sx - 2, sy - radius - 14), QPointF(sx - 8, sy - radius))
                    _fill_curved_path(painter, sail, mane_c, out_c)
                else:
                    fin = QPainterPath(QPointF(sx + 3, sy - radius))
                    fin.quadTo(QPointF(sx - 2, sy - radius - 8), QPointF(sx - 6, sy - radius - 2))
                    _fill_curved_path(painter, fin, mane_c, out_c)

            if i in (4, 11):
                swing = math.sin(frame * 0.4 + i) * 4
                if species == "water":
                    flip = QPainterPath(QPointF(sx, sy + 4))
                    flip.quadTo(QPointF(sx - 10, sy + 16), QPointF(sx - 18, sy + 14 + swing))
                    flip.quadTo(QPointF(sx - 12, sy + 6), QPointF(sx + 4, sy + 4))
                    _fill_curved_path(painter, flip, mane_c, out_c)
                else:
                    _draw_3d_limb_smooth(painter, QPointF(sx, sy + 4), QPointF(sx + swing, sy + 14), 6, th)

            _draw_3d_shaded_sphere(painter, sx, sy, radius, radius * 0.88, th)
            if i < 15:
                belly_flip = math.cos(roll_ang)
                if belly_flip > -0.25:
                    bel = QPainterPath()
                    bel.addEllipse(QPointF(sx, sy + radius * 0.35 * belly_flip), radius * 0.75, radius * 0.4 * max(0.2, abs(belly_flip)))
                    _fill_curved_path(painter, bel, belly_c)

    hx, hy = spine_pts[0][:2]
    nx, ny = spine_pts[1][:2]
    pitch = math.atan2(hy - ny, hx - nx)
    _draw_sculpted_head(painter, hx, hy, pitch, frame, state, fire_nova, facing_camera, is_petted, th, eye_glow, species)

    if is_petted and frame % 4 == 0:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 225, 85, 220))
        painter.drawEllipse(QPointF(hx + random.randint(-18, 18), hy - 18 - (frame % 15)), 4, 4)

    if state == "fire" or fire_nova:
        if fire_nova:
            for ang in range(0, 360, 45):
                rad = math.radians(ang + frame * 15)
                _PARTICLES.append({"x": hx, "y": hy, "vx": math.cos(rad) * 4.5, "vy": math.sin(rad) * 4.5, "life": 18, "max_life": 18})
        else:
            for _ in range(4):
                spread = random.uniform(-0.18, 0.18)
                spd = random.uniform(6.5, 10.5)
                _PARTICLES.append({
                    "x": hx + math.cos(pitch) * 22, "y": hy + math.sin(pitch) * 22,
                    "vx": math.cos(pitch + spread) * spd, "vy": math.sin(pitch + spread) * spd,
                    "life": random.randint(18, 25), "max_life": 25
                })

    painter.restore()
