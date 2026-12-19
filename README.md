# Traffic Violation Detection

[![Checks](https://github.com/rakshitahooda/traffic-violation-detection/actions/workflows/checks.yml/badge.svg?branch=master)](https://github.com/rakshitahooda/traffic-violation-detection/actions/workflows/checks.yml)

Original prototype inspired by a public LinkedIn post about AI powered traffic violation detection combining ANPR and seatbelt monitoring from one camera.

This repo is an original synthetic portfolio prototype. It is not a copy of the post author's code, video, or system, and it is not for enforcement use.

## What it does

1. A vehicle enters a monitoring zone and gets a stable track ID.
2. The plate area is zoomed and read. A synthetic fallback reader is used here, clearly labelled.
3. The driver area is zoomed and seatbelt status is checked. A synthetic fallback checker is used here.
4. When the vehicle exits, plate and seatbelt status are linked in one evidence record.
5. Evidence can be exported as JSON. The UI also shows plate close-up and seatbelt zoom insets.

## Demo video

`assets/demo.mp4` is a 20 second demo (1280 by 720) built for this repo. It shows real daytime traffic footage with CCTV style overlays: a monitoring zone, YOLO style tracking boxes with track IDs, a plate zoom inset, a seatbelt zoom inset, and an exit verification footer that links plate and seatbelt status.

![Poster](assets/poster.png)

Footage credit (shown on screen in the video): Moving vehicles in Link road, Cuttack, Odisha, by Subhashish Panigrahi (26 December 2013), CC BY-SA 3.0, via Wikimedia Commons. Source file: https://commons.wikimedia.org/wiki/File:Moving_vehicles_in_Link_road,_Cuttack,_Odisha.webm (direct file: https://upload.wikimedia.org/wikipedia/commons/6/6d/Moving_vehicles_in_Link_road%2C_Cuttack%2C_Odisha.webm). The clip is realtime daytime traffic from a fixed elevated roadside camera at a busy intersection, with bright even lighting and vehicles continuously moving at natural speed. Attribution and ShareAlike are required under CC BY-SA 3.0. The original footage is not bundled in this repo.

All overlay labels, tracking boxes, plate text, and seatbelt panels are original and illustrative. They are drawn by `tools/make_demo_video.py` for this demo only. Plate text and seatbelt status come from the synthetic fallbacks in `app/pipeline.py` and say so on screen. No real model inference (YOLO, BoT-SORT, or PaddleOCR) was run on this footage, and the demo makes no accuracy claim.

Gap note: the footage is a wide intersection view in bright daylight, so individual plates and seatbelts cannot be read from the footage itself. The zoom insets are schematic panels from the synthetic pipeline, not pixel crops from the footage. A real deployment would need a closer street level camera for plate and seatbelt reads.

## Run on Windows and PowerShell (live camera, step by step)

Open PowerShell in the folder that contains this repo, then run each line one at a time:

```powershell
cd traffic-violation-detection
py -m pip install -r requirements.txt
py run.py
```

You should see `Traffic prototype running at http://127.0.0.1:8000/`. Leave that window open. In your browser open exactly this address:

```text
http://127.0.0.1:8000/
```

Use the Start simulation button for the synthetic road scene. For live mode, click Live camera and allow camera when the browser asks.

### What live mode shows

Live mode shows your real webcam preview with a labelled synthetic overlay: an amber box marked `SYNTHETIC OVERLAY - ID 1`, plus the note `Synthetic prototype. Not real detection.` The box and plate text do not come from YOLO or PaddleOCR. They are a demo overlay so you can see the layout working on a real camera feed. The synthetic Start simulation button is the mode that fills the evidence log.

### Troubleshooting live camera

- `Camera blocked: this page is not a secure context`: you opened a LAN or other IP address. Browsers only allow camera on `http://127.0.0.1:8000/` or `http://localhost:8000/`, or on HTTPS. Open `http://127.0.0.1:8000/` on the same computer for the first test.
- `Permission denied`: click the camera or site settings icon in the browser address bar, allow camera for 127.0.0.1, then click Live camera again.
- `No camera found`: check Windows Settings, Privacy and security, Camera is on, and allow the browser app. Try another browser if one app is blocked.
- `Camera is busy in another app`: close Teams, Zoom, Meet, or other tabs using the camera, then try again.
- Black camera preview: some USB cameras need a moment to start. Click Stop live, wait a few seconds, then click Live camera again.

### Python desktop camera (optional)

This path needs OpenCV and shows the same labelled synthetic overlay in a desktop window:

```powershell
py -m pip install opencv-python
py -m app.camera
```

Press q to quit. On Windows the code tries the DSHOW backend first, which is the backend that usually opens a webcam in OpenCV. If no webcam is found it prints the checks above and exits without breaking the browser demo.

## Run on Linux or macOS

Use a virtual environment so the Pillow install stays local to this repo:

```bash
cd traffic-violation-detection
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py
```

You should see `Traffic prototype running at http://127.0.0.1:8000/`. Leave that terminal open, open http://127.0.0.1:8000/ in your browser, and press Ctrl+C in the terminal to stop the server. The server binds to 127.0.0.1 only, so the page works on this computer; `127.0.0.1` and `localhost` count as secure contexts for camera access, while a LAN IP address does not. Simulation mode needs no camera. On macOS the activation line is the same (`source .venv/bin/activate`); if `python3` is missing, install Python 3 from python.org or your package manager first.

## Tests

```powershell
py -m unittest discover -s tests -v
```

```bash
python3 -m unittest discover -s tests -v
```

Current result: 14 tests pass.

## Regenerate the demo video

```bash
python3 tools/make_demo_video.py
```

This writes `assets/demo.mp4` and `assets/poster.png`. On first run it downloads the credited daylight footage from Wikimedia Commons to `assets/footage.webm` (git ignored). It needs ffmpeg available. Plate and seatbelt values in the overlays come from `app/pipeline.py` synthetic fallbacks and are labelled on screen.

## Tech stack

Python, OpenCV, YOLO style detection interface, BoT-SORT style tracking interface, PaddleOCR interface, Pillow, standard library web server.

Core demo runs with Pillow only. Real YOLO weights, BoT-SORT implementation, and PaddleOCR models are optional and are not bundled. When they are supplied, they can replace the synthetic fallbacks behind the reader interfaces in `app/pipeline.py`.

## Evidence record example

Each closed track produces one evidence record. The sample below is the first record returned by `ViolationPipeline().sample_evidence()` in `app/pipeline.py`:

```json
{
  "track_id": 2,
  "plate_number": "RRH-826",
  "plate_confidence": 0.88,
  "plate_source": "synthetic_fallback",
  "seatbelt_status": "worn",
  "seatbelt_confidence": 0.88,
  "violation": "none",
  "entered_frame": 0,
  "exited_frame": 27,
  "zone": {
    "entry_x": 180,
    "exit_x": 980
  },
  "note": "Synthetic prototype evidence. Not for enforcement."
}
```

`violation` is `seatbelt_not_worn` when the synthetic seatbelt checker reports `not_worn`, and `none` otherwise. `plate_source` is `synthetic_fallback` for the built in readers; a real reader plugged into the same interfaces would change that value. Exported logs use the same record shape and are written to `evidence.json` by `export_evidence`.

## How tracking works here

`app/pipeline.py` holds the real logic for this prototype:

- `MonitoringZone` defines entry and exit bounds.
- `ViolationPipeline` matches detections between frames using distance, assigns a new ID only when nothing close exists, and closes a track at exit.
- Duplicate evidence for the same track is prevented.
- `SyntheticPlateReader` and `SyntheticSeatbeltChecker` are deterministic fallbacks, labelled `synthetic_fallback` in every record.

## Project files

- `run.py` - starts the local server through `app/server.py`.
- `run.bat` and `run.ps1` - Windows wrappers that install requirements and then run `run.py`.
- `app/server.py` - standard library web server and static file serving.
- `app/pipeline.py` - tracking logic plus the labelled synthetic plate and seatbelt fallbacks.
- `app/camera.py` - optional desktop camera window; needs OpenCV.
- `app/synthetic.py` - synthetic road scene used by the simulation mode.
- `tests/` - pipeline and server tests.
- `tools/make_demo_video.py` - regenerates `assets/demo.mp4` and `assets/poster.png`.
- `assets/` - demo video and poster. The downloaded source footage is git ignored.

## Limitations

- Synthetic data only. No accuracy claim for plates or seatbelts.
- Night, rain, heavy traffic, and camera angle changes can cause ID switches and low OCR confidence in real systems.
- Low confidence plates need human review. Duplicate violation prevention and OCR thresholding are design notes for a real build, not solved here.
- Mobile phone usage detection is not included. It was mentioned as a next step in the source post.
- Do not use for fines, enforcement, or legal evidence.

## Project status

Portfolio prototype for learning and demonstration. The pipeline and server tests run anywhere Python 3 is available. The PowerShell live-camera steps are documented for Windows, but they still need a maintainer run on a real Windows machine with a webcam before claiming Windows verification.

## License

MIT. See LICENSE.
