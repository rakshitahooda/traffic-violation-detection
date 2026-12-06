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

## Run on Windows and PowerShell

```powershell
cd traffic-violation-detection
py -m pip install -r requirements.txt
py run.py
```

Then open http://127.0.0.1:8000/

Use the Start simulation button for the synthetic road scene. Use Live camera to try browser webcam preview with a labelled synthetic overlay. If no camera or permission is available, the simulation still works.

For Python desktop camera with OpenCV installed:

```powershell
py -m app.camera
```

## Run on Linux or macOS

```bash
cd traffic-violation-detection
python3 -m pip install -r requirements.txt
python3 run.py
```

## Tests

```powershell
py -m unittest discover -s tests -v
```

```bash
python3 -m unittest discover -s tests -v
```

Current result: 9 tests pass.

## Regenerate the demo video

```bash
python3 tools/make_demo_video.py
```

This writes `assets/demo.mp4` and `assets/poster.png`. On first run it downloads the credited daylight footage from Wikimedia Commons to `assets/footage.webm` (git ignored). It needs ffmpeg available. Plate and seatbelt values in the overlays come from `app/pipeline.py` synthetic fallbacks and are labelled on screen.

## Tech stack

Python, OpenCV, YOLO style detection interface, BoT-SORT style tracking interface, PaddleOCR interface, Pillow, standard library web server.

Core demo runs with Pillow only. Real YOLO weights, BoT-SORT implementation, and PaddleOCR models are optional and are not bundled. When they are supplied, they can replace the synthetic fallbacks behind the reader interfaces in `app/pipeline.py`.

## How tracking works here

`app/pipeline.py` holds the real logic for this prototype:

- `MonitoringZone` defines entry and exit bounds.
- `ViolationPipeline` matches detections between frames using distance, assigns a new ID only when nothing close exists, and closes a track at exit.
- Duplicate evidence for the same track is prevented.
- `SyntheticPlateReader` and `SyntheticSeatbeltChecker` are deterministic fallbacks, labelled `synthetic_fallback` in every record.

## Limitations

- Synthetic data only. No accuracy claim for plates or seatbelts.
- Night, rain, heavy traffic, and camera angle changes can cause ID switches and low OCR confidence in real systems.
- Low confidence plates need human review. Duplicate violation prevention and OCR thresholding are design notes for a real build, not solved here.
- Mobile phone usage detection is not included. It was mentioned as a next step in the source post.
- Do not use for fines, enforcement, or legal evidence.

## Project status

Portfolio prototype for learning and demonstration. Windows run was tested on Linux only in this build environment. Please test the PowerShell steps on your machine and report any issue.

## License

MIT. See LICENSE.
