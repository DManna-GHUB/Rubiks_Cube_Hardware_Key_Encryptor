import cv2
import numpy as np
import torch
import serial
import subprocess
import time
import sys
import json
import os


# ============================================================
# RUBIK'S CUBE HARDWARE KEY ENCRYPTOR
# ============================================================
#
# Camera
#    ↓
# Colour Classification
#    ↓
# 54 Facelets
#    ↓
# Physical Cube Validation
#    ↓
# CubeCode
#    ↓
# ASCII Text
#    ↓
# Arduino Serial
#
# ============================================================


# ============================================================
# PROJECT
# ============================================================

PROJECT_NAME = "Rubik's Cube Hardware Key Encryptor"
VERSION_TEXT = "V1.0.1 Stable"

WINDOW_NAME = "Rubik's Cube Hardware Key Encryptor"


# ============================================================
# CAMERA
# ============================================================

CAMERA_SOURCE = 1

# True: test the UI without DroidCam or Arduino.
# Set to False when you are ready to scan using the real hardware.
TEST_MODE = False

REQUESTED_CAMERA_WIDTH = 1920
REQUESTED_CAMERA_HEIGHT = 1080
REQUESTED_CAMERA_FPS = 60


# ============================================================
# ARDUINO
# ============================================================

ARDUINO_PORT = "COM4"
BAUD_RATE = 9600


# ============================================================
# CUBE CONVENTION
# ============================================================
#
# U = White
# R = Red
# F = Green
# D = Yellow
# L = Orange
# B = Blue
#
# Scan order:
#
# 1. Top / White
# 2. Right / Red
# 3. Front / Green
# 4. Bottom / Yellow
# 5. Left / Orange
# 6. Back / Blue
#
# ============================================================

FACE_ORDER = "URFDLB"

FACE_NAMES = [
    "UP (White)",
    "RIGHT (Red)",
    "FRONT (Green)",
    "DOWN (Yellow)",
    "LEFT (Orange)",
    "BACK (Blue)"
]

FACE_DISPLAY_NAMES = [
    "Top (White)",
    "Right (Red)",
    "Front (Green)",
    "Bottom (Yellow)",
    "Left (Orange)",
    "Back (Blue)"
]

NUM_FACES = 6


# ============================================================
# CUBECODE REFERENCE
# ============================================================

EXPECTED_TEST_TEXT = "Shoot"
EXPECTED_TEST_CUBECODE = "358234419060"


# ============================================================
# WINDOW
# ============================================================
#
# 4:3 because DroidCam currently reports 640x480.
#
# NEVER switch to fullscreen.
# ============================================================

UI_WIDTH = 960
UI_HEIGHT = 720


# ============================================================
# UI COLOURS - OpenCV BGR
# ============================================================

COLOR_WHITE = (245, 245, 245)
COLOR_LIGHT = (215, 215, 215)
COLOR_MUTED = (155, 155, 155)
COLOR_DIM = (105, 105, 105)

# Cyan / turquoise
COLOR_CYAN = (225, 215, 65)

# Intel / camera blue
COLOR_BLUE = (235, 125, 45)

# RTX / active output green
COLOR_GREEN = (80, 220, 110)

# Offline warning orange
COLOR_ORANGE = (40, 165, 245)

# Yellow
COLOR_YELLOW = (45, 225, 245)

# Red
COLOR_RED = (70, 85, 240)

# UI panel colours
COLOR_HEADER = (24, 27, 32)
COLOR_FOOTER = (18, 21, 25)
COLOR_DARK = (8, 10, 13)

# Scanner
COLOR_GRID = (225, 225, 225)


# ============================================================
# HUD STATE
# ============================================================

hud_status_message = ""
hud_status_until = 0

# Updated every frame; the mouse callback itself is registered only once.
mouse_copy_button = None
mouse_copy_sequence = ""


# ============================================================
# PYTORCH
# ============================================================

print(
    "[INFO] Initializing PyTorch Hardware Acceleration..."
)

device = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

print(
    f"[INFO] Compute Device Selected: "
    f"{device.type.upper()}"
)


# ============================================================
# HSV COLOUR MODEL
# ============================================================

COLOR_NAMES = [
    "U",
    "R",
    "F",
    "D",
    "L",
    "B"
]

# OpenCV HSV:
#
# H = 0..179
# S = 0..255
# V = 0..255

BASE_COLORS_HSV = torch.tensor(
    [
        [0,   35, 245],     # White
        [0,  210, 190],     # Red
        [60, 220, 170],     # Green
        [30, 220, 220],     # Yellow
        [15, 225, 190],     # Orange
        [120, 220, 180],    # Blue
    ],
    dtype=torch.float32,
    device=device
)


# ============================================================
# STANDARD URFDLB FACELET MAP
# ============================================================

CORNER_FACELETS = [
    (8, 9, 20),         # URF
    (6, 18, 38),        # UFL
    (0, 36, 47),        # ULB
    (2, 45, 11),        # UBR

    (29, 26, 15),       # DFR
    (27, 44, 24),       # DLF
    (33, 53, 42),       # DBL
    (35, 17, 51),       # DRB
]

CORNER_NAMES = [
    "URF",
    "UFL",
    "ULB",
    "UBR",
    "DFR",
    "DLF",
    "DBL",
    "DRB"
]

CORNER_COLORS = [
    ("U", "R", "F"),
    ("U", "F", "L"),
    ("U", "L", "B"),
    ("U", "B", "R"),

    ("D", "F", "R"),
    ("D", "L", "F"),
    ("D", "B", "L"),
    ("D", "R", "B")
]


# IMPORTANT:
# BR = B4 + R6
# Zero-based = (48, 14)

EDGE_FACELETS = [
    (5, 10),        # UR
    (7, 19),        # UF
    (3, 37),        # UL
    (1, 46),        # UB

    (32, 16),       # DR
    (28, 25),       # DF
    (30, 43),       # DL
    (34, 52),       # DB

    (23, 12),       # FR
    (21, 41),       # FL
    (50, 39),       # BL
    (48, 14),       # BR
]

EDGE_NAMES = [
    "UR",
    "UF",
    "UL",
    "UB",
    "DR",
    "DF",
    "DL",
    "DB",
    "FR",
    "FL",
    "BL",
    "BR"
]

EDGE_COLORS = [
    ("U", "R"),
    ("U", "F"),
    ("U", "L"),
    ("U", "B"),

    ("D", "R"),
    ("D", "F"),
    ("D", "L"),
    ("D", "B"),

    ("F", "R"),
    ("F", "L"),
    ("B", "L"),
    ("B", "R")
]


# ============================================================
# SERIAL
# ============================================================

def init_serial():
    """
    Attempt Arduino connection.

    Scanner continues even when Arduino is offline.
    """

    print(
        f"[INFO] Attempting to connect to Arduino "
        f"on {ARDUINO_PORT}..."
    )

    try:

        ser = serial.Serial(
            ARDUINO_PORT,
            BAUD_RATE,
            timeout=2
        )

        # Arduino UNO resets after opening COM.
        time.sleep(2)

        print(
            f"[SUCCESS] Arduino connected on "
            f"{ARDUINO_PORT}"
        )

        return ser

    except Exception as e:

        print(
            f"[WARNING] Could not connect to Arduino: "
            f"{e}"
        )

        print(
            "[INFO] Continuing in software-only mode."
        )

        return None


def get_output_status(ser):
    """
    Determine actual COM status.
    """

    if ser is not None:

        try:

            if ser.is_open:
                return "Enabled"

        except Exception:
            pass

    return "Offline"


# ============================================================
# CAMERA
# ============================================================

def configure_camera(cap):
    """
    Request FHD/60 where supported.
    """

    cap.set(
        cv2.CAP_PROP_FRAME_WIDTH,
        REQUESTED_CAMERA_WIDTH
    )

    cap.set(
        cv2.CAP_PROP_FRAME_HEIGHT,
        REQUESTED_CAMERA_HEIGHT
    )

    cap.set(
        cv2.CAP_PROP_FPS,
        REQUESTED_CAMERA_FPS
    )

    actual_width = int(
        cap.get(
            cv2.CAP_PROP_FRAME_WIDTH
        )
    )

    actual_height = int(
        cap.get(
            cv2.CAP_PROP_FRAME_HEIGHT
        )
    )

    actual_fps = cap.get(
        cv2.CAP_PROP_FPS
    )

    print(
        f"[INFO] Camera resolution: "
        f"{actual_width}x{actual_height}"
    )

    print(
        f"[INFO] Camera FPS reported: "
        f"{actual_fps:.1f}"
    )

    return (
        actual_width,
        actual_height,
        actual_fps
    )


def format_camera_mode(
    width,
    height,
    fps
):

    if (
        width >= 1900
        and
        height >= 1000
        and
        fps >= 50
    ):

        return "FHD 1080 @60"

    return (
        f"{width}x{height} @{fps:.0f}"
    )


# ============================================================
# GRID
# ============================================================

def generate_rois(
    width,
    height
):
    """
    Compact, centered scanner grid.

    Designed specifically around a 960x720 window.
    """

    # ~330px total scanner size
    grid_total = 330

    grid_x = (
        width -
        grid_total
    ) // 2

    grid_y = 225

    cell = grid_total // 3

    rois = []

    for row in range(3):

        for col in range(3):

            x = (
                grid_x +
                col * cell
            )

            y = (
                grid_y +
                row * cell
            )

            if col == 2:

                w = (
                    grid_x +
                    grid_total -
                    x
                )

            else:

                w = cell

            if row == 2:

                h = (
                    grid_y +
                    grid_total -
                    y
                )

            else:

                h = cell

            rois.append(
                (
                    x,
                    y,
                    w,
                    h
                )
            )

    return (
        rois,
        grid_x,
        grid_y,
        grid_total
    )


# ============================================================
# COLOUR EXTRACTION
# ============================================================

def extract_facelet_colors(
    frame,
    rois
):

    hsv_frame = cv2.cvtColor(
        frame,
        cv2.COLOR_BGR2HSV
    )

    extracted = []

    for (
        x,
        y,
        w,
        h
    ) in rois:

        # Central 60%
        margin_x = int(
            w * 0.20
        )

        margin_y = int(
            h * 0.20
        )

        patch = hsv_frame[
            y + margin_y:
            y + h - margin_y,

            x + margin_x:
            x + w - margin_x
        ]

        pixels = patch.reshape(
            -1,
            3
        )

        # Remove very dark pixels
        pixels = pixels[
            pixels[:, 2] > 40
        ]

        if len(pixels) == 0:

            median = np.array(
                [0, 0, 0],
                dtype=np.float32
            )

        else:

            median = np.median(
                pixels,
                axis=0
            ).astype(
                np.float32
            )

        extracted.append(
            median
        )

    return extracted


# ============================================================
# COLOUR CLASSIFIER
# ============================================================

def classify_colors_cuda(
    extracted_colors
):

    # Convert once to NumPy array first.
    extracted_array = np.asarray(
        extracted_colors,
        dtype=np.float32
    )

    target = torch.from_numpy(
        extracted_array
    ).to(device)

    H = target[:, 0].unsqueeze(1)
    S = target[:, 1].unsqueeze(1)
    V = target[:, 2].unsqueeze(1)

    base_H = BASE_COLORS_HSV[
        :, 0
    ].unsqueeze(0)

    base_S = BASE_COLORS_HSV[
        :, 1
    ].unsqueeze(0)

    base_V = BASE_COLORS_HSV[
        :, 2
    ].unsqueeze(0)

    # Circular hue difference
    hue_diff = torch.abs(
        H - base_H
    )

    hue_diff = torch.minimum(
        hue_diff,
        180.0 - hue_diff
    )

    hue_diff /= 90.0

    # Saturation
    sat_diff = (
        torch.abs(
            S - base_S
        ) / 255.0
    )

    # Value
    val_diff = (
        torch.abs(
            V - base_V
        ) / 255.0
    )

    # Weighted distance
    distance = (
        hue_diff * 3.0 +
        sat_diff * 1.5 +
        val_diff * 0.6
    )

    # White
    white_mask = (
        S < 80
    )

    distance[:, 0] = torch.where(
        white_mask[:, 0],

        sat_diff[:, 0] +
        val_diff[:, 0] * 0.5,

        distance[:, 0] + 2.0
    )

    # Don't classify non-saturated colours as coloured
    colored_mask = (
        S >= 80
    )

    distance[:, 1:] = torch.where(
        colored_mask,

        distance[:, 1:],

        distance[:, 1:] + 3.0
    )

    # Best class
    indices = torch.argmin(
        distance,
        dim=1
    )

    return [
        COLOR_NAMES[
            int(index)
        ]
        for index in
        indices.cpu().tolist()
    ]


# ============================================================
# CLIPBOARD
# ============================================================

def copy_to_clipboard(
    text
):

    global hud_status_message
    global hud_status_until

    if not text:
        return

    try:

        if os.name == "nt":

            subprocess.run(
                ["clip"],
                input=text,
                text=True,
                check=True
            )

        else:

            import tkinter as tk

            root = tk.Tk()
            root.withdraw()

            root.clipboard_clear()
            root.clipboard_append(text)
            root.update()

            root.destroy()

        hud_status_message = (
            f"Copied: {text}"
        )

        hud_status_until = (
            int(
                time.time() * 1000
            )
            + 1800
        )

        print(
            f"[CLIPBOARD] Copied: {text}"
        )

    except Exception as e:

        print(
            f"[WARNING] Clipboard failed: {e}"
        )


# ============================================================
# ICONS
# ============================================================

def draw_space_icon(
    frame,
    x,
    y
):

    cv2.rectangle(
        frame,
        (
            x,
            y
        ),
        (
            x + 30,
            y + 14
        ),
        COLOR_LIGHT,
        2
    )

    cv2.line(
        frame,
        (
            x + 7,
            y + 7
        ),
        (
            x + 23,
            y + 7
        ),
        COLOR_LIGHT,
        2
    )


def draw_exit_icon(
    frame,
    x,
    y
):

    cv2.line(
        frame,
        (
            x,
            y
        ),
        (
            x + 15,
            y + 15
        ),
        COLOR_LIGHT,
        2
    )

    cv2.line(
        frame,
        (
            x + 15,
            y
        ),
        (
            x,
            y + 15
        ),
        COLOR_LIGHT,
        2
    )


def draw_camera_icon(
    frame,
    x,
    y
):

    cv2.rectangle(
        frame,
        (
            x,
            y
        ),
        (
            x + 27,
            y + 17
        ),
        COLOR_BLUE,
        2
    )

    cv2.rectangle(
        frame,
        (
            x + 6,
            y - 5
        ),
        (
            x + 16,
            y
        ),
        COLOR_BLUE,
        2
    )

    cv2.circle(
        frame,
        (
            x + 17,
            y + 8
        ),
        5,
        COLOR_BLUE,
        2
    )


def draw_clipboard_icon(
    frame,
    x,
    y
):

    cv2.rectangle(
        frame,
        (
            x,
            y + 4
        ),
        (
            x + 16,
            y + 24
        ),
        COLOR_LIGHT,
        2
    )

    cv2.rectangle(
        frame,
        (
            x + 4,
            y
        ),
        (
            x + 12,
            y + 6
        ),
        COLOR_LIGHT,
        2
    )

    cv2.line(
        frame,
        (
            x + 4,
            y + 11
        ),
        (
            x + 13,
            y + 11
        ),
        COLOR_LIGHT,
        1
    )

    cv2.line(
        frame,
        (
            x + 4,
            y + 16
        ),
        (
            x + 13,
            y + 16
        ),
        COLOR_LIGHT,
        1
    )


# ============================================================
# CORNER BRACES
# ============================================================

def draw_corner_braces(
    frame,
    x,
    y,
    w,
    h
):

    length = 24
    thickness = 3

    # Top-left
    cv2.line(
        frame,
        (
            x,
            y
        ),
        (
            x + length,
            y
        ),
        COLOR_GRID,
        thickness
    )

    cv2.line(
        frame,
        (
            x,
            y
        ),
        (
            x,
            y + length
        ),
        COLOR_GRID,
        thickness
    )

    # Bottom-right
    bx = (
        x + w
    )

    by = (
        y + h
    )

    cv2.line(
        frame,
        (
            bx,
            by
        ),
        (
            bx - length,
            by
        ),
        COLOR_GRID,
        thickness
    )

    cv2.line(
        frame,
        (
            bx,
            by
        ),
        (
            bx,
            by - length
        ),
        COLOR_GRID,
        thickness
    )


# ============================================================
# MODERN HUD
# ============================================================

def draw_modern_hud(
    frame,
    face_idx,
    rois,
    classified,
    grid_x,
    grid_y,
    grid_total,
    ser,
    camera_mode
):

    global hud_status_message
    global hud_status_until

    height, width = (
        frame.shape[:2]
    )


    # ========================================================
    # HEADER
    # ========================================================

    # Solid-ish header for legibility.
    cv2.rectangle(
        frame,
        (
            0,
            0
        ),
        (
            width,
            125
        ),
        COLOR_HEADER,
        -1
    )


    # Small cyan accent line
    cv2.rectangle(
        frame,
        (
            0,
            124
        ),
        (
            width,
            126
        ),
        COLOR_CYAN,
        -1
    )


    # ========================================================
    # TOP LEFT - ENCRYPTING
    # ========================================================

    cv2.putText(
        frame,
        "Encrypting",
        (
            24,
            35
        ),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.70,
        COLOR_CYAN,
        2,
        cv2.LINE_AA
    )

    dots = "." * (
        (
            int(
                time.time() * 1000
            ) // 450
        )
        % 4
    )

    cv2.putText(
        frame,
        dots,
        (
            138,
            35
        ),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.70,
        COLOR_CYAN,
        2,
        cv2.LINE_AA
    )


    # ========================================================
    # SPACE / PROCEED
    # ========================================================

    draw_space_icon(
        frame,
        25,
        53
    )

    cv2.putText(
        frame,
        "[SPACE]",
        (
            67,
            68
        ),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.46,
        COLOR_WHITE,
        1,
        cv2.LINE_AA
    )

    cv2.putText(
        frame,
        "to Proceed",
        (
            142,
            68
        ),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.46,
        COLOR_MUTED,
        1,
        cv2.LINE_AA
    )


    # ========================================================
    # Q / EXIT
    # ========================================================

    draw_exit_icon(
        frame,
        25,
        88
    )

    cv2.putText(
        frame,
        "[ Q ]",
        (
            67,
            102
        ),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.46,
        COLOR_WHITE,
        1,
        cv2.LINE_AA
    )

    cv2.putText(
        frame,
        "to Exit",
        (
            127,
            102
        ),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.46,
        COLOR_MUTED,
        1,
        cv2.LINE_AA
    )


    # ========================================================
    # TOP RIGHT - PROJECT INFORMATION
    # ========================================================

    right_margin = 24

    title_scale = 0.48

    title_size, _ = cv2.getTextSize(
        PROJECT_NAME,
        cv2.FONT_HERSHEY_SIMPLEX,
        title_scale,
        1
    )

    project_x = (
        width -
        title_size[0] -
        right_margin
    )


    cv2.putText(
        frame,
        PROJECT_NAME,
        (
            project_x,
            34
        ),
        cv2.FONT_HERSHEY_SIMPLEX,
        title_scale,
        COLOR_WHITE,
        1,
        cv2.LINE_AA
    )


    cv2.putText(
        frame,
        VERSION_TEXT,
        (
            project_x,
            58
        ),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.43,
        COLOR_MUTED,
        1,
        cv2.LINE_AA
    )


    cv2.putText(
        frame,
        camera_mode,
        (
            project_x,
            81
        ),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.43,
        COLOR_MUTED,
        1,
        cv2.LINE_AA
    )


    # ========================================================
    # ACTUAL COM STATUS
    # ========================================================

    output_status = (
        get_output_status(
            ser
        )
    )

    output_color = (
        COLOR_GREEN
        if output_status == "Enabled"
        else COLOR_ORANGE
    )

    output_text = (
        f"Output : {ARDUINO_PORT} "
        f"({output_status})"
    )


    cv2.putText(
        frame,
        output_text,
        (
            project_x,
            105
        ),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.43,
        output_color,
        1,
        cv2.LINE_AA
    )


    # ========================================================
    # FACE TITLE
    # ========================================================

    if face_idx < NUM_FACES:

        face_text = (
            FACE_DISPLAY_NAMES[
                face_idx
            ]
        )

        face_size, _ = cv2.getTextSize(
            face_text,
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            1
        )

        face_x = (
            grid_x +
            (
                grid_total -
                face_size[0]
            ) // 2
        )

        cv2.putText(
            frame,
            face_text,
            (
                face_x,
                grid_y - 12
            ),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            COLOR_WHITE,
            1,
            cv2.LINE_AA
        )


    # ========================================================
    # COPY BUTTON
    # ========================================================
    #
    # IMPORTANT:
    # It is completely outside the grid.
    # ========================================================

    copy_text = (
        "Copy face colour code"
    )

    copy_scale = 0.39

    copy_text_size, _ = cv2.getTextSize(
        copy_text,
        cv2.FONT_HERSHEY_SIMPLEX,
        copy_scale,
        1
    )

    copy_width = (
        copy_text_size[0] +
        52
    )

    copy_height = 31

    copy_x = (
        grid_x +
        (
            grid_total -
            copy_width
        ) // 2
    )

    copy_y = 145


    # Button
    cv2.rectangle(
        frame,
        (
            copy_x,
            copy_y
        ),
        (
            copy_x + copy_width,
            copy_y + copy_height
        ),
        COLOR_DARK,
        -1
    )

    cv2.rectangle(
        frame,
        (
            copy_x,
            copy_y
        ),
        (
            copy_x + copy_width,
            copy_y + copy_height
        ),
        (95, 100, 108),
        1
    )


    draw_clipboard_icon(
        frame,
        copy_x + 9,
        copy_y + 3
    )

    cv2.putText(
        frame,
        copy_text,
        (
            copy_x + 33,
            copy_y + 21
        ),
        cv2.FONT_HERSHEY_SIMPLEX,
        copy_scale,
        COLOR_LIGHT,
        1,
        cv2.LINE_AA
    )


    # ========================================================
    # GRID
    # ========================================================

    for i, (
        x,
        y,
        w,
        h
    ) in enumerate(rois):

        # Very light dark tint
        overlay = frame.copy()

        cv2.rectangle(
            overlay,
            (
                x + 1,
                y + 1
            ),
            (
                x + w - 1,
                y + h - 1
            ),
            COLOR_DARK,
            -1
        )

        cv2.addWeighted(
            overlay,
            0.07,
            frame,
            0.93,
            0,
            frame
        )


        # Cell border
        cv2.rectangle(
            frame,
            (
                x,
                y
            ),
            (
                x + w,
                y + h
            ),
            COLOR_GRID,
            1
        )


        # ----------------------------------------------------
        # Detected letter
        # ----------------------------------------------------

        if classified:

            letter = (
                classified[i]
            )

            font_scale = 0.92

            text_size, _ = cv2.getTextSize(
                letter,
                cv2.FONT_HERSHEY_SIMPLEX,
                font_scale,
                2
            )

            tx = (
                x +
                (
                    w -
                    text_size[0]
                ) // 2
            )

            ty = (
                y +
                (
                    h +
                    text_size[1]
                ) // 2
            )


            # Small black tile behind character.
            pad_x = 6
            pad_y = 4

            cv2.rectangle(
                frame,
                (
                    tx - pad_x,
                    ty -
                    text_size[1] -
                    pad_y
                ),
                (
                    tx +
                    text_size[0] +
                    pad_x,
                    ty + pad_y
                ),
                COLOR_DARK,
                -1
            )


            cv2.putText(
                frame,
                letter,
                (
                    tx,
                    ty
                ),
                cv2.FONT_HERSHEY_SIMPLEX,
                font_scale,
                COLOR_WHITE,
                2,
                cv2.LINE_AA
            )


    # ========================================================
    # CORNER BRACES
    # ========================================================

    draw_corner_braces(
        frame,
        grid_x,
        grid_y,
        grid_total,
        grid_total
    )


    # ========================================================
    # STATUS AREA
    # ========================================================
    #
    # This is a completely reserved area beneath the grid.
    # Nothing is allowed to overlap it.
    # ========================================================

    status_top = (
        grid_y +
        grid_total +
        14
    )

    status_bottom = 622


    # Subtle status separator
    cv2.line(
        frame,
        (
            grid_x + 25,
            status_top
        ),
        (
            grid_x +
            grid_total -
            25,
            status_top
        ),
        (75, 75, 80),
        1
    )


    # --------------------------------------------------------
    # Status: Scanning
    # --------------------------------------------------------

    status_text = (
        "Status: UI Test Mode"
        if TEST_MODE
        else "Status: Scanning"
    )

    status_size, _ = cv2.getTextSize(
        status_text,
        cv2.FONT_HERSHEY_SIMPLEX,
        0.40,
        1
    )

    status_x = (
        grid_x +
        (
            grid_total -
            status_size[0]
        ) // 2
    )

    cv2.putText(
        frame,
        status_text,
        (
            status_x,
            status_top + 21
        ),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.40,
        COLOR_MUTED,
        1,
        cv2.LINE_AA
    )


    # --------------------------------------------------------
    # Current position
    # --------------------------------------------------------

    if face_idx < NUM_FACES:

        position = (
            FACE_DISPLAY_NAMES[
                face_idx
            ]
        )

        position_size, _ = cv2.getTextSize(
            position,
            cv2.FONT_HERSHEY_SIMPLEX,
            0.56,
            1
        )

        position_x = (
            grid_x +
            (
                grid_total -
                position_size[0]
            ) // 2
        )

        cv2.putText(
            frame,
            position,
            (
                position_x,
                status_top + 49
            ),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.56,
            COLOR_WHITE,
            1,
            cv2.LINE_AA
        )


        # ----------------------------------------------------
        # Counter
        # ----------------------------------------------------

        counter = (
            f"{face_idx + 1}/6"
        )

        counter_size, _ = cv2.getTextSize(
            counter,
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            1
        )

        counter_x = (
            grid_x +
            (
                grid_total -
                counter_size[0]
            ) // 2
        )

        cv2.putText(
            frame,
            counter,
            (
                counter_x,
                status_top + 75
            ),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            COLOR_MUTED,
            1,
            cv2.LINE_AA
        )


    # ========================================================
    # COPY CONFIRMATION
    # ========================================================

    now = int(
        time.time() * 1000
    )

    if (
        hud_status_message
        and
        now < hud_status_until
    ):

        message_size, _ = cv2.getTextSize(
            hud_status_message,
            cv2.FONT_HERSHEY_SIMPLEX,
            0.37,
            1
        )

        message_x = (
            grid_x +
            (
                grid_total -
                message_size[0]
            ) // 2
        )

        cv2.putText(
            frame,
            hud_status_message,
            (
                message_x,
                status_top + 101
            ),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.37,
            COLOR_GREEN,
            1,
            cv2.LINE_AA
        )


    # ========================================================
    # FOOTER
    # ========================================================

    footer_top = 656


    cv2.rectangle(
        frame,
        (
            0,
            footer_top
        ),
        (
            width,
            height
        ),
        COLOR_FOOTER,
        -1
    )


    # Thin footer separator
    cv2.rectangle(
        frame,
        (
            0,
            footer_top
        ),
        (
            width,
            footer_top + 1
        ),
        (65, 70, 78),
        -1
    )


    # --------------------------------------------------------
    # Camera
    # --------------------------------------------------------

    draw_camera_icon(
        frame,
        22,
        footer_top + 20
    )

    camera_label = (
        "CAM OFFLINE / TEST"
        if TEST_MODE
        else "CAM 1 Live"
    )
    camera_label_color = (
        COLOR_ORANGE
        if TEST_MODE
        else COLOR_BLUE
    )

    cv2.putText(
        frame,
        camera_label,
        (
            60,
            footer_top + 39
        ),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.42 if TEST_MODE else 0.48,
        camera_label_color,
        1,
        cv2.LINE_AA
    )


    # Indicator: orange in test mode, green when camera is live.
    cv2.circle(
        frame,
        (
            44,
            footer_top + 49
        ),
        3,
        COLOR_ORANGE if TEST_MODE else COLOR_GREEN,
        -1
    )


    # --------------------------------------------------------
    # Intel
    # --------------------------------------------------------

    cv2.putText(
        frame,
        "intel",
        (
            width - 87,
            footer_top + 25
        ),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.40,
        COLOR_BLUE,
        1,
        cv2.LINE_AA
    )


    # --------------------------------------------------------
    # RTX
    # --------------------------------------------------------

    cv2.putText(
        frame,
        "RTX",
        (
            width - 83,
            footer_top + 48
        ),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.53,
        COLOR_GREEN,
        1,
        cv2.LINE_AA
    )


    return (
        copy_x,
        copy_y,
        copy_x + copy_width,
        copy_y + copy_height
    )


# ============================================================
# MOUSE CALLBACK
# ============================================================

def mouse_callback(
    event,
    x,
    y,
    flags,
    param
):

    global mouse_copy_button
    global mouse_copy_sequence

    if event != cv2.EVENT_LBUTTONDOWN:
        return

    button = mouse_copy_button
    if button is None:
        return

    x1, y1, x2, y2 = button

    if (
        x1 <= x <= x2
        and
        y1 <= y <= y2
    ):

        copy_to_clipboard(
            mouse_copy_sequence
        )


# ============================================================
# HSV DEBUG
# ============================================================

def print_detected_hsv(
    extracted
):

    print()
    print(
        "----------------------------------------------"
    )

    print(
        "DETECTED HSV VALUES"
    )

    print(
        "----------------------------------------------"
    )

    for i, hsv in enumerate(
        extracted
    ):

        print(
            f"Sticker {i + 1:02d}: "
            f"H={hsv[0]:6.1f}  "
            f"S={hsv[1]:6.1f}  "
            f"V={hsv[2]:6.1f}"
        )

    print(
        "----------------------------------------------"
    )


# ============================================================
# CUBE NET
# ============================================================

def print_cube_net(
    cube_string
):

    if len(cube_string) != 54:
        return

    U = cube_string[0:9]
    R = cube_string[9:18]
    F = cube_string[18:27]
    D = cube_string[27:36]
    L = cube_string[36:45]
    B = cube_string[45:54]

    def rows(face):

        return [
            face[0:3],
            face[3:6],
            face[6:9]
        ]

    ur = rows(U)
    rr = rows(R)
    fr = rows(F)
    dr = rows(D)
    lr = rows(L)
    br = rows(B)

    print()

    for row in ur:

        print(
            "                    "
            + " ".join(row)
        )

    print()

    for i in range(3):

        print(
            " ".join(lr[i]),
            " ".join(fr[i]),
            " ".join(rr[i]),
            " ".join(br[i])
        )

    print()

    for row in dr:

        print(
            "                    "
            + " ".join(row)
        )

    print()


# ============================================================
# COLOR COUNT VALIDATION
# ============================================================

def validate_color_counts(
    cube_string
):

    print()
    print(
        "=============================================="
    )

    print(
        "COLOR DISTRIBUTION"
    )

    print(
        "=============================================="
    )

    valid = True

    for color in FACE_ORDER:

        count = cube_string.count(
            color
        )

        print(
            f"{color} = {count}"
        )

        if count != 9:

            valid = False

    return valid


# ============================================================
# PERMUTATION PARITY
# ============================================================

def permutation_parity(
    permutation
):

    inversions = 0

    for i in range(
        len(permutation)
    ):

        for j in range(
            i + 1,
            len(permutation)
        ):

            if (
                permutation[i]
                >
                permutation[j]
            ):

                inversions += 1

    return inversions % 2


# ============================================================
# FACELET → CUBIE
# ============================================================

def facelet_to_cubie(
    cube_string
):

    cp = [-1] * 8
    co = [0] * 8

    ep = [-1] * 12
    eo = [0] * 12


    # --------------------------------------------------------
    # CORNERS
    # --------------------------------------------------------

    for position in range(8):

        facelets = (
            CORNER_FACELETS[position]
        )

        orientation = None

        for ori in range(3):

            color = cube_string[
                facelets[ori]
            ]

            if color in (
                "U",
                "D"
            ):

                orientation = ori

                break

        if orientation is None:

            return False, {
                "type": "corner",
                "slot": position,
                "slot_name":
                    CORNER_NAMES[position],
                "facelets": facelets,
                "colors": [
                    cube_string[i]
                    for i in facelets
                ],
                "reason":
                    "Corner contains no U/D sticker."
            }


        color1 = cube_string[
            facelets[
                (orientation + 1) % 3
            ]
        ]

        color2 = cube_string[
            facelets[
                (orientation + 2) % 3
            ]
        ]

        found = False

        for piece in range(8):

            canonical = (
                CORNER_COLORS[piece]
            )

            if (
                color1 == canonical[1]
                and
                color2 == canonical[2]
            ):

                cp[position] = piece
                co[position] = orientation

                found = True

                break

        if not found:

            return False, {
                "type": "corner",
                "slot": position,
                "slot_name":
                    CORNER_NAMES[position],
                "facelets": facelets,
                "colors": [
                    cube_string[i]
                    for i in facelets
                ],
                "reason":
                    "Unknown corner colour combination."
            }


    # --------------------------------------------------------
    # EDGES
    # --------------------------------------------------------

    for position in range(12):

        facelets = (
            EDGE_FACELETS[position]
        )

        observed0 = cube_string[
            facelets[0]
        ]

        observed1 = cube_string[
            facelets[1]
        ]

        found = False

        for piece in range(12):

            canonical = (
                EDGE_COLORS[piece]
            )

            if (
                observed0 == canonical[0]
                and
                observed1 == canonical[1]
            ):

                ep[position] = piece
                eo[position] = 0

                found = True

                break

            if (
                observed0 == canonical[1]
                and
                observed1 == canonical[0]
            ):

                ep[position] = piece
                eo[position] = 1

                found = True

                break

        if not found:

            return False, {
                "type": "edge",
                "slot": position,
                "slot_name":
                    EDGE_NAMES[position],
                "facelets": facelets,
                "colors": [
                    observed0,
                    observed1
                ],
                "reason":
                    "Unknown edge colour combination."
            }


    return True, {
        "cp": cp,
        "co": co,
        "ep": ep,
        "eo": eo
    }


# ============================================================
# PHYSICAL CUBE VALIDATION
# ============================================================

def validate_physical_cube(
    cube_string
):

    if len(cube_string) != 54:

        return False, (
            "Cube string must contain 54 stickers."
        )


    invalid = (
        set(cube_string)
        -
        set(FACE_ORDER)
    )

    if invalid:

        return False, (
            f"Invalid symbols: {invalid}"
        )


    if not validate_color_counts(
        cube_string
    ):

        return False, (
            "Every colour must occur exactly nine times."
        )


    # --------------------------------------------------------
    # Centers
    # --------------------------------------------------------

    for face_number, face in enumerate(
        FACE_ORDER
    ):

        center_index = (
            face_number * 9
            + 4
        )

        observed = cube_string[
            center_index
        ]

        if observed != face:

            return False, {
                "type":
                    "center",
                "face":
                    face,
                "position":
                    center_index,
                "expected":
                    face,
                "observed":
                    observed,
                "reason":
                    "Center colour does not match "
                    "the URFDLB convention."
            }


    # --------------------------------------------------------
    # Cubies
    # --------------------------------------------------------

    success, result = (
        facelet_to_cubie(
            cube_string
        )
    )

    if not success:

        return False, result


    cp = result["cp"]
    co = result["co"]

    ep = result["ep"]
    eo = result["eo"]


    # --------------------------------------------------------
    # Corner permutation
    # --------------------------------------------------------

    if sorted(cp) != list(
        range(8)
    ):

        return False, {
            "type":
                "corner_permutation",
            "cp":
                cp,
            "reason":
                "Corner permutation contains "
                "duplicates or missing pieces."
        }


    # --------------------------------------------------------
    # Edge permutation
    # --------------------------------------------------------

    if sorted(ep) != list(
        range(12)
    ):

        return False, {
            "type":
                "edge_permutation",
            "ep":
                ep,
            "reason":
                "Edge permutation contains "
                "duplicates or missing pieces."
        }


    # --------------------------------------------------------
    # Corner orientation
    # --------------------------------------------------------

    corner_sum = sum(
        co
    )

    if corner_sum % 3 != 0:

        return False, {
            "type":
                "corner_orientation",
            "co":
                co,
            "sum":
                corner_sum,
            "reason":
                "Corner orientation sum "
                "must be divisible by 3."
        }


    # --------------------------------------------------------
    # Edge orientation
    # --------------------------------------------------------

    edge_sum = sum(
        eo
    )

    if edge_sum % 2 != 0:

        return False, {
            "type":
                "edge_orientation",
            "eo":
                eo,
            "sum":
                edge_sum,
            "reason":
                "Edge orientation sum "
                "must be even."
        }


    # --------------------------------------------------------
    # Parity
    # --------------------------------------------------------

    cp_parity = (
        permutation_parity(cp)
    )

    ep_parity = (
        permutation_parity(ep)
    )

    if cp_parity != ep_parity:

        return False, {
            "type":
                "permutation_parity",
            "cp_parity":
                cp_parity,
            "ep_parity":
                ep_parity,
            "reason":
                "Corner and edge permutation "
                "parities must match."
        }


    return True, result


# ============================================================
# VALIDATION ERROR
# ============================================================

def print_validation_error(
    error
):

    print()
    print(
        "=============================================="
    )

    print(
        "CUBE VALIDATION ERROR"
    )

    print(
        "=============================================="
    )


    if isinstance(
        error,
        str
    ):

        print(error)

        return


    problem = error.get(
        "type",
        "unknown"
    )

    print(
        f"Problem type: {problem}"
    )


    if problem == "center":

        print(
            f"Face: {error['face']}"
        )

        print(
            f"Expected: "
            f"{error['expected']}"
        )

        print(
            f"Observed: "
            f"{error['observed']}"
        )

        print(
            error["reason"]
        )

        return


    if problem in (
        "corner",
        "edge"
    ):

        print(
            f"Slot: "
            f"{error['slot_name']}"
        )

        print(
            "Facelets:"
        )

        for facelet, colour in zip(
            error["facelets"],
            error["colors"]
        ):

            print(
                f"  Index {facelet}: "
                f"{colour}"
            )

        print(
            error["reason"]
        )

        return


    if problem in (
        "corner_permutation",
        "edge_permutation"
    ):

        print(
            error["reason"]
        )

        if "cp" in error:

            print(
                f"CP = {error['cp']}"
            )

        if "ep" in error:

            print(
                f"EP = {error['ep']}"
            )

        return


    if problem in (
        "corner_orientation",
        "edge_orientation"
    ):

        print(
            error["reason"]
        )

        if "co" in error:

            print(
                f"CO = {error['co']}"
            )

        if "eo" in error:

            print(
                f"EO = {error['eo']}"
            )

        return


    if problem == "permutation_parity":

        print(
            error["reason"]
        )

        print(
            f"Corner parity = "
            f"{error['cp_parity']}"
        )

        print(
            f"Edge parity = "
            f"{error['ep_parity']}"
        )


# ============================================================
# CUBECODE
# ============================================================

def run_cubecode(
    cube_state
):

    payload = json.dumps(
        {
            "cp":
                cube_state["cp"],

            "co":
                cube_state["co"],

            "ep":
                cube_state["ep"],

            "eo":
                cube_state["eo"]
        }
    )


    print()
    print(
        "=============================================="
    )

    print(
        "CUBECODE MESSAGE DECODER"
    )

    print(
        "=============================================="
    )


    try:

        process = subprocess.run(
            [
                "node",
                "decoder.js",
                payload
            ],
            capture_output=True,
            text=True,
            check=True
        )


    except subprocess.CalledProcessError as e:

        print(
            "[ERROR] decoder.js failed."
        )

        if e.stdout:

            print(
                "\nNode stdout:"
            )

            print(
                e.stdout
            )

        if e.stderr:

            print(
                "\nNode stderr:"
            )

            print(
                e.stderr
            )

        return (
            None,
            None
        )


    except FileNotFoundError:

        print(
            "[ERROR] Node.js was not found."
        )

        return (
            None,
            None
        )


    lines = [
        line.strip()
        for line in
        process.stdout.splitlines()
        if line.strip()
    ]


    cube_code = None
    decoded_text = None


    for line in lines:

        if line.startswith(
            "[CUBECODE]"
        ):

            cube_code = (
                line.split(
                    "]",
                    1
                )[1].strip()
            )

        elif line.startswith(
            "[TEXT]"
        ):

            decoded_text = (
                line.split(
                    "]",
                    1
                )[1].strip()
            )


    if (
        decoded_text is None
        and
        lines
    ):

        decoded_text = (
            lines[-1]
        )


    if cube_code:

        print(
            f"[CUBECODE] "
            f"{cube_code}"
        )


    if decoded_text is not None:

        print(
            f"[TEXT] "
            f"{decoded_text}"
        )


    if cube_code == EXPECTED_TEST_CUBECODE:

        print()
        print(
            "[SUCCESS] CubeCode matches "
            "the 'Shoot' reference."
        )

        if (
            decoded_text ==
            EXPECTED_TEST_TEXT
        ):

            print(
                "[SUCCESS] Decoded message: Shoot"
            )


    return (
        cube_code,
        decoded_text
    )


# ============================================================
# ARDUINO
# ============================================================

def send_text_to_arduino(
    ser,
    text
):

    if ser is None:

        print()
        print(
            "[INFO] Arduino is currently offline."
        )

        print(
            f"[INFO] Would transmit: "
            f"{text}"
        )

        return


    try:

        message = (
            text +
            "\n"
        )

        ser.write(
            message.encode(
                "ascii"
            )
        )

        print()
        print(
            "[SUCCESS] Text transmitted "
            "to Arduino."
        )

        print(
            f"[SERIAL] {text}"
        )

    except Exception as e:

        print(
            f"[ERROR] Arduino transmission failed: "
            f"{e}"
        )


# ============================================================
# MAIN
# ============================================================

def main():

    global mouse_copy_button
    global mouse_copy_sequence

    # ========================================================
    # SERIAL AND CAMERA INITIALIZATION
    # ========================================================

    if TEST_MODE:

        print(
            "[TEST] UI test mode enabled."
        )
        print(
            "[TEST] Skipping Arduino and camera initialization."
        )

        ser = None
        cap = None
        camera_mode = "TEST MODE / NO CAMERA"

    else:

        ser = init_serial()

        print(
            f"[INFO] Opening camera source "
            f"{CAMERA_SOURCE}..."
        )

        cap = cv2.VideoCapture(
            CAMERA_SOURCE
        )

        if not cap.isOpened():

            print(
                "[ERROR] Cannot open camera."
            )

            if ser:
                ser.close()

            sys.exit(1)

        print(
            "[SUCCESS] Camera connected."
        )

        (
            actual_width,
            actual_height,
            actual_fps
        ) = configure_camera(
            cap
        )

        camera_mode = format_camera_mode(
            actual_width,
            actual_height,
            actual_fps
        )


    # ========================================================
    # WINDOW
    # ========================================================

    cv2.namedWindow(
        WINDOW_NAME,
        cv2.WINDOW_NORMAL
    )

    # Explicitly force NORMAL mode.
    cv2.setWindowProperty(
        WINDOW_NAME,
        cv2.WND_PROP_FULLSCREEN,
        cv2.WINDOW_NORMAL
    )

    # Fixed 4:3 window
    cv2.resizeWindow(
        WINDOW_NAME,
        UI_WIDTH,
        UI_HEIGHT
    )


    # Center window
    try:

        if os.name == "nt":

            import ctypes

            screen_width = (
                ctypes.windll.user32.GetSystemMetrics(
                    0
                )
            )

            screen_height = (
                ctypes.windll.user32.GetSystemMetrics(
                    1
                )
            )

            x = max(
                0,
                (
                    screen_width -
                    UI_WIDTH
                ) // 2
            )

            y = max(
                0,
                (
                    screen_height -
                    UI_HEIGHT
                ) // 2
            )

            cv2.moveWindow(
                WINDOW_NAME,
                x,
                y
            )

    except Exception:
        pass


    # ========================================================
    # STATE
    # ========================================================

    current_face = 0

    full_cube_string = ""


    # ========================================================
    # MOUSE
    # ========================================================

    cv2.setMouseCallback(
        WINDOW_NAME,
        mouse_callback
    )


    # ========================================================
    # CONSOLE
    # ========================================================

    print()
    print(
        "=============================================="
    )

    print(
        "       RUBIK'S CUBE HARDWARE KEY ENCRYPTOR"
    )

    print(
        "=============================================="
    )

    print(
        f"Version: "
        f"{VERSION_TEXT}"
    )

    print()
    print(
        "SCAN ORDER:"
    )

    for i, face in enumerate(
        FACE_NAMES,
        start=1
    ):

        print(
            f"  {i}. {face}"
        )

    print()
    print(
        "CONTROLS:"
    )

    print(
        "  SPACE = Capture"
    )

    print(
        "  C     = Copy current face"
    )

    print(
        "  Q     = Exit"
    )

    print()
    print(
        f"Output: "
        f"{ARDUINO_PORT} "
        f"({get_output_status(ser)})"
    )


    # ========================================================
    # CAMERA LOOP
    # ========================================================

    while TEST_MODE or current_face < NUM_FACES:

        if TEST_MODE:

            # Synthetic background lets the HUD be tested without a camera.
            frame = np.full(
                (UI_HEIGHT, UI_WIDTH, 3),
                (22, 25, 29),
                dtype=np.uint8
            )

        else:

            ret, raw_frame = cap.read()

            if not ret:

                print(
                    "[ERROR] Camera frame unavailable."
                )

                break

            # Resize to the exact 4:3 UI dimensions.
            frame = cv2.resize(
                raw_frame,
                (
                    UI_WIDTH,
                    UI_HEIGHT
                ),
                interpolation=cv2.INTER_LINEAR
            )


        # ====================================================
        # GRID
        # ====================================================

        (
            rois,
            grid_x,
            grid_y,
            grid_total
        ) = generate_rois(
            UI_WIDTH,
            UI_HEIGHT
        )


        if TEST_MODE:

            # Do not fabricate sticker classifications in UI test mode.
            extracted = []
            classified = []

        else:

            # =================================================
            # EXTRACT
            # =================================================

            extracted = extract_facelet_colors(
                frame,
                rois
            )

            # =================================================
            # CLASSIFY
            # =================================================

            classified = classify_colors_cuda(
                extracted
            )


        # ====================================================
        # HUD
        # ====================================================

        copy_button = (
            draw_modern_hud(
                frame,
                current_face,
                rois,
                classified,
                grid_x,
                grid_y,
                grid_total,
                ser,
                camera_mode
            )
        )


        # ====================================================
        # UPDATE MOUSE DATA (NO CALLBACK RE-REGISTRATION)
        # ====================================================

        mouse_copy_button = copy_button
        mouse_copy_sequence = "".join(classified)


        # ====================================================
        # SHOW
        # ====================================================

        cv2.imshow(
            WINDOW_NAME,
            frame
        )


        # ====================================================
        # INPUT
        # ====================================================

        key = (
            cv2.waitKey(1)
            &
            0xFF
        )


        # ====================================================
        # SPACE = CAPTURE
        # ====================================================

        if key == ord(" ") and not TEST_MODE:

            print()
            print(
                "=============================================="
            )

            print(
                f"[SCAN] Face "
                f"{current_face + 1}/6"
            )

            print(
                f"[SCAN] "
                f"{FACE_NAMES[current_face]}"
            )


            print_detected_hsv(
                extracted
            )


            face_string = (
                "".join(
                    classified
                )
            )


            print(
                f"[SCAN] Face result: "
                f"{face_string}"
            )


            full_cube_string += (
                face_string
            )


            current_face += 1


            print(
                f"[INFO] "
                f"{len(full_cube_string)}/54 "
                f"stickers captured."
            )


            print(
                "[INFO] Cube string:"
            )

            print(
                full_cube_string
            )


            time.sleep(
                0.4
            )


        # ====================================================
        # C = COPY
        # ====================================================

        elif key == ord("c") and not TEST_MODE:

            face_string = (
                "".join(
                    classified
                )
            )

            copy_to_clipboard(
                face_string
            )


        # ====================================================
        # Q = EXIT
        # ====================================================

        elif key == ord("q"):

            print(
                "[INFO] Scanner aborted."
            )

            break


    # ========================================================
    # CLEANUP
    # ========================================================

    if cap is not None:
        cap.release()

    cv2.destroyAllWindows()

    if TEST_MODE:

        print(
            "[TEST] UI test ended. No scan or CubeCode processing was performed."
        )

        return


    # ========================================================
    # INCOMPLETE
    # ========================================================

    if len(full_cube_string) != 54:

        print()
        print(
            "[WARNING] Scan incomplete."
        )

        print(
            f"[INFO] "
            f"{len(full_cube_string)}/54 stickers captured."
        )

        if ser:

            ser.close()

        return


    # ========================================================
    # FULL SCAN
    # ========================================================

    print()
    print(
        "=============================================="
    )

    print(
        "FULL CUBE SCAN"
    )

    print(
        "=============================================="
    )

    print(
        full_cube_string
    )


    print_cube_net(
        full_cube_string
    )


    # ========================================================
    # COLOR COUNTS
    # ========================================================

    if not validate_color_counts(
        full_cube_string
    ):

        print()
        print(
            "[ABORTED] Invalid colour distribution."
        )

        if ser:

            ser.close()

        return


    # ========================================================
    # PHYSICAL VALIDATION
    # ========================================================

    print()
    print(
        "=============================================="
    )

    print(
        "PHYSICAL CUBE VALIDATION"
    )

    print(
        "=============================================="
    )


    valid, result = (
        validate_physical_cube(
            full_cube_string
        )
    )


    if not valid:

        print_validation_error(
            result
        )

        print()
        print(
            "[ABORTED] CubeCode was not called."
        )

        if ser:

            ser.close()

        return


    print(
        "[SUCCESS] Physical cube state is valid."
    )


    print(
        f"CP = {result['cp']}"
    )

    print(
        f"CO = {result['co']}"
    )

    print(
        f"EP = {result['ep']}"
    )

    print(
        f"EO = {result['eo']}"
    )


    # ========================================================
    # CUBECODE
    # ========================================================

    (
        cube_code,
        decoded_text
    ) = run_cubecode(
        result
    )


    if cube_code is None:

        print(
            "[ERROR] CubeCode was not generated."
        )

        if ser:

            ser.close()

        return


    if decoded_text is None:

        print(
            "[ERROR] No decoded text returned."
        )

        if ser:

            ser.close()

        return


    # ========================================================
    # FINAL RESULT
    # ========================================================

    print()
    print(
        "=============================================="
    )

    print(
        "ENCRYPTION RESULT"
    )

    print(
        "=============================================="
    )

    print(
        f"CubeCode : "
        f"{cube_code}"
    )

    print(
        f"Message  : "
        f"{decoded_text}"
    )


    # ========================================================
    # ARDUINO
    # ========================================================

    send_text_to_arduino(
        ser,
        decoded_text
    )


    # ========================================================
    # CLOSE SERIAL
    # ========================================================

    if ser:

        ser.close()

        print(
            "[INFO] Arduino serial connection closed."
        )


# ============================================================
# START
# ============================================================

if __name__ == "__main__":

    main()