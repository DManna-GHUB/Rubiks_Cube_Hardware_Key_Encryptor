<p align="center">
  <img src="docs/images/Rubik%27s%20Cube%20Encryptor_1.png" alt="Rubik's Cube Hardware Key Encryptor project logo" width="250">
</p>

<h1 align="center">Rubik's Cube Hardware Key Encryptor</h1>

<p align="center">
  <strong>A physical data-encoding and recovery system built with computer vision and cube code to activate subsystems.</strong>
</p>

<p align="center">
  <a href="https://github.com/DManna-GHUB/Rubiks_Cube_Hardware_Key_Encryptor"><img src="https://img.shields.io/badge/VIEW%20REPOSITORY-0B5CAD?style=for-the-badge&amp;logo=github&amp;logoColor=white" alt="View repository"></a>&nbsp;
  <a href="https://github.com/DManna-GHUB/Rubiks_Cube_Hardware_Key_Encryptor/issues"><img src="https://img.shields.io/badge/REPORT%20AN%20ISSUE-2563EB?style=for-the-badge&amp;logo=github&amp;logoColor=white" alt="Report an issue"></a>&nbsp;
  <a href="https://github.com/DManna-GHUB/Rubiks_Cube_Hardware_Key_Encryptor/releases"><img src="https://img.shields.io/badge/RELEASE-V1.0.1-0891B2?style=for-the-badge" alt="Release v1.0.1"></a>
</p>

<p align="center">
  <a href="#system-overview"><img src="https://img.shields.io/badge/OVERVIEW-0EA5E9?style=for-the-badge" alt="Overview"></a>&nbsp;
  <a href="#computer-vision--cuda"><img src="https://img.shields.io/badge/COMPUTER%20VISION-0284C7?style=for-the-badge" alt="Computer vision"></a>&nbsp;
  <a href="#cube-state-validation"><img src="https://img.shields.io/badge/VALIDATION-2563EB?style=for-the-badge" alt="Validation"></a>&nbsp;
  <a href="#arduino-hardware-system"><img src="https://img.shields.io/badge/ARDUINO-0D9488?style=for-the-badge&logo=arduino&logoColor=white" alt="Arduino"></a>&nbsp;
  <a href="#installation--execution"><img src="https://img.shields.io/badge/SETUP-475569?style=for-the-badge" alt="Setup"></a>
</p>

<p align="center">
  <a href="https://docs.python.org/3.11/"><img src="https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&amp;logo=python&amp;logoColor=white" alt="Python 3.11" height="28"></a>&nbsp;
  <a href="https://docs.opencv.org/"><img src="https://img.shields.io/badge/OpenCV-5C3EE8?style=for-the-badge&amp;logo=opencv&amp;logoColor=white" alt="OpenCV" height="28"></a>&nbsp;
  <a href="https://pytorch.org/"><img src="https://img.shields.io/badge/PyTorch-EE4C2C?style=for-the-badge&amp;logo=pytorch&amp;logoColor=white" alt="PyTorch" height="28"></a>&nbsp;
  <a href="https://developer.nvidia.com/cuda-toolkit"><img src="https://img.shields.io/badge/NVIDIA_CUDA-76B900?style=for-the-badge&amp;logo=nvidia&amp;logoColor=white" alt="NVIDIA CUDA" height="28"></a>
  <br><br>
  <a href="https://nodejs.org/"><img src="https://img.shields.io/badge/Node.js-339933?style=for-the-badge&amp;logo=nodedotjs&amp;logoColor=white" alt="Node.js" height="28"></a>&nbsp;
  <a href="https://www.npmjs.com/package/cubecode"><img src="https://img.shields.io/badge/CubeCode-1.0.4-16A34A?style=for-the-badge" alt="CubeCode 1.0.4" height="28"></a>&nbsp;
  <a href="https://docs.arduino.cc/"><img src="https://img.shields.io/badge/Arduino-008184?style=for-the-badge&amp;logo=arduino&amp;logoColor=white" alt="Arduino" height="28"></a>&nbsp;
  <a href="https://platformio.org/"><img src="https://img.shields.io/badge/PlatformIO-F5822A?style=for-the-badge&amp;logo=platformio&amp;logoColor=white" alt="PlatformIO" height="28"></a>
</p>

---

## System overview

The **Rubik's Cube Hardware Key Encryptor** is a hardware–software prototype that explores the use of a conventional 3×3 Rubik's Cube as a physical medium for digital data encoding and recovery. It brings together camera-based colour recognition, HSV image processing, PyTorch tensor operations with optional NVIDIA CUDA acceleration, mathematical cube-state validation, CubeCode integration, serial communication, and an Arduino-controlled electromechanical system.

The workflow begins with an ASCII message entered into the Web version of **CubeCode**, which generates a corresponding cube configuration. The configuration is manually reproduced on a physical Rubik's Cube. A smartphone camera captures the six faces, and a Python application reconstructs the 54 facelets in the standard `URFDLB` order. The reconstructed state is checked for physical validity before being passed to a local Node.js integration of the `cubecode` package. The returned CubeCode integer is converted into hexadecimal bytes and recovered as ASCII text.

After successful decoding, the host application can transmit the recovered message to an Arduino Uno over USB serial. In the current firmware, the exact case-sensitive message `Shoot` is used as the activation token for the electromechanical demonstration sequence.

## Project at a glance

| Area | Implementation |
|---|---|
| Physical data medium | 3×3 Rubik's Cube with 54 coloured facelets |
| Camera | Samsung M33 5G using DroidCam over USB |
| Host application | Python 3.11 and OpenCV |
| Colour processing | HSV sampling and weighted colour-distance classification |
| GPU processing | PyTorch with CUDA when available; CPU fallback otherwise |
| Cube validation | URFDLB reconstruction, corner/edge identity, orientation and parity checks |
| Data mapping | Node.js and the `cubecode` npm package |
| Embedded controller | Arduino Uno R3 SMD / ATmega328P |
| Host-to-controller link | USB serial, configured for COM4 at 9600 baud |
| Hardware outputs | Two MG90 servos, four transistor-switched laser channels, LEDs and passive buzzer |
| Development environment | Windows 11, Visual Studio Code and PlatformIO |

## System architecture

### End-to-end data flow

The Web encoder is used to prepare the physical cube. The repository contains the camera-scanning application and the local Node.js decoding integration.

| Stage | Process | Output |
|---|---|---|
| **01 · Encode** | ASCII message → CubeCode Web interface | Generated cube configuration |
| **02 · Prepare** | Manually reproduce the configuration | Physical 3×3 cube |
| **03 · Acquire** | Samsung M33 5G → DroidCam USB → OpenCV | Six face images in `U, R, F, D, L, B` order |
| **04 · Classify** | 3×3 region sampling → HSV extraction → PyTorch / CUDA | 54 classified facelets |
| **05 · Validate** | Facelet checks → cubie reconstruction → orientation and parity checks | Validated URFDLB cube state |
| **06 · Decode** | Python → Node.js → CubeCode | Numerical value → hexadecimal → ASCII |
| **07 · Control** | PySerial → Arduino Uno | Recovered message sent over USB serial |
| **08 · Demonstrate** | Arduino firmware → sensor and actuator logic | Electromechanical sequence |

### Host software and hardware boundary

| Host computer — Windows | USB connection | Arduino-controlled system |
|---|---|---|
| OpenCV GUI and camera acquisition | Smartphone camera via DroidCam USB | Arduino Uno R3 / ATmega328P |
| HSV extraction and colour classification | USB serial, 9600 baud | Two MG90 servo signals |
| PyTorch tensor operations and CUDA | Recovered ASCII message | Four 2N2222A switching channels |
| Cube-state reconstruction and validation |  | IR proximity sensor input |
| Node.js / CubeCode decoding |  | LED indicators and passive buzzer |
| PySerial transmission |  | Four laser-module channels |

## Physical camera setup

The Samsung M33 5G is used as an external camera through DroidCam's USB camera mode. OpenCV acquires the video stream, and the application guides the user through the six faces in a fixed sequence. The cube and phone should remain stable and aligned with the on-screen 3×3 sampling grid during capture.

<p align="center">
  <img src="docs/images/Rubik%27s%20Cube%20Encryptor_2.jpeg" alt="Smartphone camera setup showing the cube from above" width="520">
</p>
<p align="center"><sub><strong>Camera setup</strong> · Top view</sub></p>

<p align="center">
  <img src="docs/images/Rubik%27s%20Cube%20Encryptor_6.jpeg" alt="Angled view of the smartphone camera and Rubik's Cube scanning setup" width="520">
</p>
<p align="center"><sub><strong>Camera setup</strong> · Angled view</sub></p>

### Face order and colour convention

| Face identifier | Physical face | Centre colour |
|---|---|---|
| `U` | Up | White |
| `R` | Right | Red |
| `F` | Front | Green |
| `D` | Down | Yellow |
| `L` | Left | Orange |
| `B` | Back | Blue |

Each face contributes nine facelets, producing a 54-character string in `URFDLB` order. The centre stickers establish the face convention used by the validator.

## Computer vision & CUDA

The scanning application is implemented in `main_scanner_cuda.py`. OpenCV handles camera acquisition, image conversion, region-of-interest extraction, and GUI rendering. For each sticker, the application samples the central 60% of its grid cell, filters very dark pixels (`V <= 40`), and calculates the median HSV value of the remaining pixels. Median sampling reduces the influence of isolated highlights, shadows, and edge pixels.

### HSV colour classification

The classifier compares extracted HSV samples with six reference colour values. OpenCV's HSV ranges are used (`H: 0–179`, `S: 0–255`, `V: 0–255`). Hue distance is calculated circularly to handle values near the ends of the hue scale. A weighted distance combines Hue, Saturation, and Value differences. White is treated separately using low saturation (`S < 80`) rather than hue, because white has no meaningful dominant hue.

### PyTorch and NVIDIA CUDA

PyTorch converts the extracted colour samples into tensors and performs supported tensor operations on the selected compute device:

- **CUDA available:** supported tensor calculations run on the NVIDIA GPU.
- **CUDA unavailable:** the application falls back to CPU processing.

This keeps the scanner usable without a CUDA-capable environment. CUDA accelerates the tensor-based classification stage; it does not replace OpenCV camera acquisition or cube-state validation.

### Why HSV?

HSV separates colour identity (Hue) from saturation and brightness. This makes the classifier easier to tune when lighting changes affect brightness or colour intensity. It does not remove all environmental effects: reflections, strong shadows, camera auto-white-balance, and inaccurate framing can still affect classification.

## Cube-state validation

A correct colour count alone cannot establish whether a scanned arrangement is physically reachable. A 54-facelet pattern may contain nine stickers of each colour and still describe an impossible cube. The application therefore converts the facelet string into the cubie representation:

| Field | Meaning | Length |
|---|---|---:|
| `cp` | Corner permutation | 8 |
| `co` | Corner orientation | 8 |
| `ep` | Edge permutation | 12 |
| `eo` | Edge orientation | 12 |

Before decoding, the validator checks:

1. Exactly 54 facelets are present.
2. Only `U`, `R`, `F`, `D`, `L`, and `B` identifiers are present.
3. Each colour occurs exactly nine times.
4. Centre facelets match the `URFDLB` convention.
5. All eight corner pieces and twelve edge pieces are identified exactly once.
6. Corner orientation sum: `ΣCO ≡ 0 (mod 3)`.
7. Edge orientation sum: `ΣEO ≡ 0 (mod 2)`.
8. Corner and edge permutation parity match.

An invalid state is rejected before decoding. This prevents an incomplete or physically impossible arrangement from being passed to the CubeCode integration.

## CubeCode integration & ASCII recovery

After validation, Python prepares a Cube Format payload containing `cp`, `co`, `ep`, and `eo`, then invokes `decoder.js` through the Node.js runtime. The JavaScript integration passes the cubie state to `cubecode.encodeCube()`, retains the result as a `BigInt`, and converts it into hexadecimal bytes. The resulting bytes are interpreted as ASCII text.

The Web version of CubeCode is used to generate the configuration for the physical cube. The local Node.js integration performs the corresponding state-to-number mapping during recovery.

### Reference test vector

| Representation | Value |
|---|---|
| Original ASCII | `Shoot` |
| CubeCode decimal | `358234419060` |
| Hexadecimal | `53686F6F74` |
| Recovered ASCII | `Shoot` |

## Arduino hardware system

The electromechanical subsystem is built around an **Arduino Uno R3 SMD (ATmega328P)**. Its firmware is located in `Arduino_Laser_Turret_V1.0.0/src/main.cpp` and is configured as a PlatformIO Arduino Uno project. The Arduino receives newline-terminated ASCII text over USB serial at 9600 baud.

### Hardware components

| Component | Quantity | Function |
|---|---:|---|
| Arduino Uno R3 SMD / ATmega328P | 1 | Main embedded controller |
| MG90-series metal-gear micro servos | 2 | Pan-and-tilt movement of the gimbal |
| CHT1230 red cross-line laser modules (650 nm, 5 mW as specified for the build) | 4 | Switched optical outputs |
| 2N2222A NPN transistors | 4 | Individual switching channels for the laser modules |
| 3-pin IR proximity sensor module | 1 | Proximity input |
| LEDs | 4 | Visual status indication |
| Passive piezoelectric buzzer | 1 | Audible feedback |
| Regulated external 5 V supply | 1 | Separate supply for the actuator arrangement |
| Custom pan-and-tilt gimbal, brackets, wires and connectors | — | Mechanical mounting and interconnection |

### Firmware I/O map

The following assignments are defined in the current `main.cpp`:

| Arduino pin | Function |
|---|---|
| D5 | Passive buzzer |
| D6 | IR proximity sensor output |
| D7 | Tilt servo signal |
| D8 | Pan servo signal |
| D9–D12 | Four 2N2222A transistor-driver control channels |
| A0–A3 | Four LED indicators |
| USB serial | Host communication at 9600 baud |

The Arduino pins provide control signals; they do not supply the laser modules' load current directly. The transistor channels switch the laser modules independently. The servo power arrangement uses the separate regulated 5 V supply, with a common ground reference between the controller and external supply. Exact passive-component values and a fully annotated wiring schematic are not specified here; consult and verify the physical circuit before reproducing it.

### Firmware sequence

The firmware starts in an idle state with output channels initialised to their inactive condition. It reads incoming serial data as a line and trims whitespace. In the current build, the exact case-sensitive string `Shoot` causes a transition into the demonstration's active state. The firmware then coordinates the servo pair, IR input, transistor-driver outputs, LEDs, and buzzer as a programmed electromechanical sequence.

The Python application appends a newline to the recovered ASCII text before sending it over serial, matching the Arduino's line-based input handling. A different decoded message will not trigger the current `Shoot`-specific firmware condition unless that condition is changed in the firmware.

<p align="center">
  <img src="docs/images/Rubik%27s%20Cube%20Encryptor_4.jpeg" alt="Top view of the Arduino laser turret circuit" width="620">
</p>
<p align="center"><sub><strong>Turret electronics</strong> · Top view</sub></p>

<p align="center">
  <img src="docs/images/Rubik%27s%20Cube%20Encryptor_5.jpeg" alt="Wide view of the turret circuit and wiring" width="620">
</p>
<p align="center"><sub><strong>Turret electronics</strong> · Wider view of the prototype wiring</sub></p>

## Graphical user interface

The scanner interface is rendered with OpenCV. The current layout is designed around a 960 × 720 display area and presents the camera/scanning view, face-capture guidance, project/version information, processing state, decoded output, and Arduino connection status.

| Key | Action |
|---|---|
| `SPACE` | Capture the requested face and advance the scan |
| `C` | Copy the current face sequence to the clipboard |
| `Q` | Exit the application |

<p align="center">
  <img src="docs/images/Rubik%27s%20Cube%20Encryptor_3.jpeg" alt="Rubik's Cube Hardware Key Encryptor scanning GUI" width="760">
</p>
<p align="center"><sub><strong>Scanner interface</strong> · Live scanning session</sub></p>

### UI test mode

Set `TEST_MODE = True` in `main_scanner_cuda.py` to preview the interface without DroidCam or the Arduino. In this mode, the application skips camera and serial initialisation and renders the interface using a test background. It does not perform live face capture, classify stickers, validate a real cube, decode a message, or operate the Arduino. Set `TEST_MODE = False` for a live hardware session.

<p align="center">
  <img src="docs/images/Rubik%27s%20Cube%20Encryptor_10.jpeg" alt="Scanner interface in UI test mode without camera or Arduino" width="760">
</p>
<p align="center"><sub><strong>UI test mode</strong> · Interface preview without camera or Arduino</sub></p>

## Software stack

| Layer | Tools / libraries | Responsibility |
|---|---|---|
| Main application | Python 3.11 | Coordinates scanning, validation, decoding and serial output |
| Image acquisition and GUI | OpenCV (`cv2`) | Camera capture, image conversion, drawing and user interaction |
| Array processing | NumPy | Pixel and HSV sample handling |
| Tensor processing | PyTorch | Vectorised colour-distance calculations |
| GPU acceleration | NVIDIA CUDA | Accelerates supported PyTorch operations when available |
| Serial communication | PySerial | Sends recovered ASCII text to the Arduino |
| Decoder | Node.js / JavaScript | Runs the local CubeCode integration |
| Cube-state mapping | `cubecode` npm package | Converts the cube state to its mapped integer |
| Embedded firmware | Arduino C++ / Arduino framework | Reads serial commands and controls the hardware |
| Servo control | Arduino Servo library | Controls the two MG90 servos |
| Build environment | PlatformIO / AVR-GCC | Builds and uploads the Uno firmware |

Python packages are listed in `requirements.txt`. The Node.js dependency is declared in `package.json` and locked in `package-lock.json`; `cubecode` version `1.0.4` was present in the documented dependency check.

## Repository structure

```text
Rubiks_Cube_Hardware_Key_Encryptor/
├── README.md
├── main_scanner_cuda.py             # Python scanner, GUI, HSV, validation and serial output
├── decoder.js                       # Node.js CubeCode and ASCII conversion
├── requirements.txt                 # Python dependencies
├── package.json                     # Node.js package metadata and dependencies
├── package-lock.json                # Locked npm dependency tree
├── .gitignore
├── Arduino_Laser_Turret_V1.0.0/
│   ├── platformio.ini               # PlatformIO configuration (Arduino Uno)
│   ├── src/
│   │   └── main.cpp                 # Arduino firmware
│   ├── include/
│   ├── lib/
│   └── test/
└── docs/
    └── images/
        ├── Rubik's Cube Encryptor_1.png
        ├── Rubik's Cube Encryptor_2.jpeg
        ├── Rubik's Cube Encryptor_6.jpeg
        ├── Rubik's Cube Encryptor_4.jpeg
        ├── Rubik's Cube Encryptor_5.jpeg
        ├── Rubik's Cube Encryptor_3.jpeg
        ├── Rubik's Cube Encryptor_10.jpeg
        └── Rubik's Cube Encryptor_7.jpeg
```

## Installation & execution

### Prerequisites

- Windows 10/11 or a compatible Python environment.
- Python 3.11 (developed using Python 3.11 64-bit).
- Node.js and npm available on `PATH`.
- Git.
- Visual Studio Code (recommended).
- PlatformIO IDE extension or PlatformIO Core for firmware builds.
- A compatible NVIDIA driver and CUDA-enabled PyTorch build for GPU acceleration. CPU fallback is supported.
- DroidCam on the smartphone and its desktop client on the host computer for the documented camera setup.

### 1. Clone the repository

```powershell
git clone https://github.com/DManna-GHUB/Rubiks_Cube_Hardware_Key_Encryptor.git
cd Rubiks_Cube_Hardware_Key_Encryptor
```

### 2. Create the Python environment

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks virtual-environment activation, use the Python executable inside `.venv` directly or adjust the execution policy for the current session according to your environment's security settings.

### 3. Install Node.js dependencies

Run this from the repository root:

```powershell
npm ci
```

The Python application invokes `node decoder.js`, so Node.js must be installed and available from the terminal's `PATH`. Run the scanner from the repository root so the relative `decoder.js` path resolves correctly.

### 4. Check PyTorch device selection

```powershell
python -c "import torch; print('CUDA available:', torch.cuda.is_available()); print('Device:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU')"
```

If CUDA is unavailable, the scanner selects CPU processing. For GPU use, install a PyTorch build compatible with the installed NVIDIA driver using the current PyTorch installation guidance; the generic requirements file does not pin a specific CUDA build.

### 5. Build and upload the Arduino firmware

Open the PlatformIO project directory:

```powershell
cd Arduino_Laser_Turret_V1.0.0
pio run
pio run -t upload
```

Select the appropriate upload port if PlatformIO does not detect the board automatically. The project targets an Arduino Uno using the AVR platform and Arduino framework. Return to the repository root before launching the Python scanner:

```powershell
cd ..
```

### 6. Configure the scanner

The current configuration is defined near the top of `main_scanner_cuda.py`:

```python
CAMERA_SOURCE = 1
TEST_MODE = False
REQUESTED_CAMERA_WIDTH = 1920
REQUESTED_CAMERA_HEIGHT = 1080
REQUESTED_CAMERA_FPS = 60
ARDUINO_PORT = "COM4"
BAUD_RATE = 9600
```

Adjust `CAMERA_SOURCE` to the index exposed by the host operating system and `ARDUINO_PORT` to the Uno's actual COM port. The application requests 1920×1080 at 60 FPS, but the selected camera driver may negotiate a different resolution or frame rate. The GUI is designed around a 960×720 window.

Make sure the Arduino serial port is not open in the PlatformIO Serial Monitor or another terminal application. Normally, only one application can own the COM port at a time.

### 7. Run the scanner

From the repository root, with the Python environment active and DroidCam running:

```powershell
python main_scanner_cuda.py
```

Follow the on-screen face order. Position each face inside the 3×3 sampling grid and press `SPACE` to capture it. After all six faces are collected, the application reconstructs and validates the cube state. If validation succeeds, it invokes `decoder.js` and displays the recovered message. The text is then sent to the Arduino as a newline-terminated serial message when the board is connected.

## Debugging & development challenges

### HSV misclassification

Initial sticker detection was inconsistent under changing illumination and camera colour balance. The HSV reference values and sampling approach required repeated calibration. Central-region sampling, median HSV values, dark-pixel filtering, low-saturation white handling, and circular Hue distance improved the classification approach. Stable, diffuse lighting and consistent camera positioning remain important for repeatable results.

### Unexpected electrical short in the turret assembly

A particularly time-consuming fault occurred when the physical body of the IR proximity sensor circuit touched the metal body of a laser module. The contact caused a short/intermittent electrical fault that took several hours of troubleshooting to isolate. The two bodies were separated using black electrical insulation tape, and the wiring arrangement was corrected. This highlighted the importance of mechanical clearance, insulation, strain relief, and checking for unintended conductive contact between adjacent modules.

### OpenCV mouse-callback issue

During GUI development, repeatedly registering the mouse callback inside the frame loop caused an OpenCV window/callback error. The callback was moved to a single registration after the window is created, while the current button and sequence state are updated separately.

### Camera and serial connection issues

The phone's USB camera mode may appear under a different camera index on different computers. The Arduino COM port can also change. The `CAMERA_SOURCE` and `ARDUINO_PORT` constants must match the local system. If the Arduino cannot be opened, the scanner reports that it is offline and can continue in software-only mode; a decoded string cannot be transmitted to disconnected hardware.

## Current limitations

- **Manual face capture:** The user positions and captures all six faces in the prescribed order. Automatic physical cube rotation is not implemented.
- **Lighting sensitivity:** HSV reference values and camera auto-white-balance can affect sticker classification. Calibration and stable lighting are important.
- **Camera configuration:** The camera index is a source constant. Actual resolution and frame rate depend on the phone, DroidCam client, and camera driver.
- **Fixed serial configuration:** The default Arduino port is COM4 and the baud rate is 9600; other setups require configuration changes.
- **Reference activation token:** The current firmware recognises the exact string `Shoot`. A different decoded message will not satisfy the current firmware activation condition unless the firmware is updated.
- **ASCII scope:** The JavaScript decoder checks for 7-bit ASCII. It is not a general UTF-8 or arbitrary binary transport implementation.
- **Test-mode scope:** UI test mode previews the interface only; it does not simulate the complete computer-vision and hardware workflow.
- **Prototype documentation:** Exact passive-component values and a fully annotated wiring schematic are not included. Refer to the physical build and verify the circuit before reproducing it.
- **Security scope:** The project demonstrates physical data encoding and recovery, not cryptographically secure encryption or secure communications.

## Future development

1. **Configurable hardware selection:** Add GUI controls or a configuration file for camera index, serial port, frame size, and compute device.
2. **Improved camera calibration:** Add exposure and white-balance guidance, live colour calibration, and per-session reference sampling.
3. **More robust face acquisition:** Add orientation markers, automatic grid alignment, confidence indicators, and recapture prompts for uncertain samples.
4. **Reliable serial protocol:** Add message framing, length fields, checksums, acknowledgements, timeout handling, and explicit command validation.
5. **Expanded message formats:** Introduce a defined UTF-8 or binary payload format with length metadata and error detection.
6. **Automated testing:** Add unit tests for facelet-to-cubie mapping, orientation constraints, parity, decoder input/output, and serial communication.
7. **Modular software design:** Separate camera acquisition, colour calibration, validation, decoding, and hardware communication into independently testable modules.
8. **Safer demonstration hardware:** Use LED substitutes or a fully enclosed optical path with suitable beam stops and hardware interlocks.

## Safety

The prototype includes visible laser modules. Never direct a beam toward a person, animal, vehicle, aircraft, reflective surface, or anyone's eyes. Do not look into a beam or its reflection. Keep the optical path enclosed, use a suitable beam stop, and disconnect power while adjusting the assembly. For classroom or public demonstrations, LED substitutes are preferable unless the laser path is safely contained. The turret is an educational electromechanical demonstrator.

## Complete prototype

<p align="center">
  <img src="docs/images/Rubik%27s%20Cube%20Encryptor_7.jpeg" alt="Full Rubik's Cube Hardware Key Encryptor system overview" width="860">
</p>
<p align="center"><sub><strong>Complete prototype</strong> · Camera, processing computer, and Arduino-controlled hardware</sub></p>

---

<p align="center">
  <strong>Rubik's Cube Hardware Key Encryptor</strong><br>
  <sub>V1.0.1 Stable · Cube Code · Intel · Nvidia RTX </sub>
</p>
