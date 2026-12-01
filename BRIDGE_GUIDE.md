# Wayfinder Bridge Guide (Object Detection + Agentic AI ↔ Navigation + Mobile App)

This guide explains **in simple terms** what data formats and endpoints your **Object Detection + Agentic AI** code needs to send so it connects directly to the **Wayfinder Navigation Backend** and the **Android Mobile App**—without needing to touch or rebuild the APK.

---

## 1. How the Whole System Connects

```text
[Phone Camera / Mobile App]  ---(1. Wi-Fi HTTP: POST /api/frame)--->  [Laptop: Flask + Navigator]
                                                                               ^         |
[Friend's Object Detection   <--(2. Reads /api/frame.jpg or on_frame)----------+         |
   + Agentic AI Script]      ---(3. Sends objects, obstacles & goto)---------->+         |
                                                                                         v
[Phone Mobile App UI]        <--(4. Live SSE stream: /api/stream, ~30 ms)----------------+
```

1. **Grid starts empty:** The real backend (`LiveWorld`) has **no** built-in walls or objects—everything on the map comes from your detector.
2. **Phone sends camera frames (optional):** When the user taps **Start camera** in the mobile app, the app sends 1 JPEG image/sec to `POST /api/frame`. Your detector can either use that phone camera stream **or** a laptop/USB webcam (`navigation/camera.py`).
3. **Your code sends detected objects & obstacles** in **metres** on a `12.0 m × 8.0 m` map (customizable).
4. **Your Agentic AI calls the navigation tools** (`move_to_object`, `check_status`) or `POST /api/goto`.
5. **The Mobile App updates live** automatically (~30 ms) without any code changes to the app!

---

## 2. Map Coordinate System (Very Important!)

All coordinates sent to navigation must be converted from **camera pixels** into **real-world room metres**:

- **Default map size:** `width = 12.0` metres, `height = 8.0` metres (configurable via `LiveWorld(width=..., height=...)`).
- **Origin `(0, 0)`:** **Top-left corner** of the map.
  - `x` goes **right** (`0.0` to `12.0` m).
  - `y` goes **down** (`0.0` to `8.0` m).
- **Default robot start position:** `(x = 1.0, y = 4.0)`.
- **Valid target range:** `0 < x < width` and `0 < y < height`.
- **Robot size & stopping distance:** Robot radius is `0.25 m`; it automatically stops `0.60 m` away from a target object and steers `0.47 m` clear around other objects.

---

## 3. Exact Input Formats You Must Send

### A. Detected Objects (`objects`)
Objects are the **targets** the user or AI agent can ask the robot to go to (they automatically appear as clickable chips in the mobile app and as obstacles the robot avoids unless it's the target).

Each object is a dictionary/JSON object:
```json
{
  "label": "red box",
  "x": 10.5,
  "y": 6.5,
  "color": "#E5484D"
}
```

| Field | Type | Required? | Meaning |
| :--- | :--- | :--- | :--- |
| `label` | `string` | **Yes** | Object name (e.g., `"chair"`, `"bottle"`, `"person"`). Used by AI (`move_to_object("chair")`) and shown on the app button. |
| `x` | `float` | **Yes** | Center X position on the map in **metres**. |
| `y` | `float` | **Yes** | Center Y position on the map in **metres**. |
| `color` | `string` | Optional | Hex color for the map dot & button (e.g., `"#3E63DD"`). Defaults to gray if omitted. |

**Note:** Sending `set_objects([...])` or `POST /api/objects` **replaces** the full object list with what you currently send.

---

### B. Detected Obstacles (`obstacles`)
Obstacles are **boxes/rectangles** the robot must avoid (walls, furniture, people, etc.).

Each obstacle is a rectangle defined by its **top-left corner `(x, y)`** plus **width `w`** and **height `h`** (all in **metres**):
```json
{
  "x": 3.0,
  "y": 2.0,
  "w": 1.0,
  "h": 0.5
}
```

| Field | Type | Required? | Meaning |
| :--- | :--- | :--- | :--- |
| `x` | `float` | **Yes** | Top-left corner X in **metres**. |
| `y` | `float` | **Yes** | Top-left corner Y in **metres**. |
| `w` | `float` | **Yes** | Width of the obstacle in **metres**. |
| `h` | `float` | **Yes** | Height of the obstacle in **metres**. |

**Note:** Sending `set_obstacles([...])` or `POST /api/obstacles` **replaces** all live obstacles on every call. Send the current list of obstacles each frame (send `[]` when clear).

---

## 4. Two Ways to Connect Your Code (Pick One)

### Option 1: Same Python Process (Recommended — Fastest & Easiest)
Your detection + Agentic AI script imports `LiveWorld`, `Navigator`, `create_app`, and `tools.py` directly and starts the Flask server in a background thread:

```python
import socket
import threading
import time
from navigation import LiveWorld, Navigator, TOOL_SCHEMAS, make_tools
from server.app import create_app

# 1. Create the empty world + navigator (sense=None means live obstacles are known instantly)
world = LiveWorld(width=12.0, height=8.0)
nav = Navigator(world, sense=None)
tools = make_tools(nav)  # Ready for your Agentic AI / Ollama / LLM tool calls

# 2. Optional: receive camera frames streamed from the mobile app
latest_phone_jpeg = None
def on_phone_frame(jpeg_bytes: bytes):
    global latest_phone_jpeg
    latest_phone_jpeg = jpeg_bytes

world.on_frame = on_phone_frame

# 3. Start the Flask server so the mobile app can connect on port 5000
def start_server():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except OSError:
        ip = "your-pc-ip"
    finally:
        s.close()
    print(f"\n  Phone Connect URL : http://{ip}:5000  (same Wi-Fi)\n")
    create_app(world, nav).run(host="0.0.0.0", port=5000, threaded=True)

threading.Thread(target=start_server, daemon=True).start()

# 4. In your detection loop, push detected objects & obstacles every frame:
while True:
    # Replace these with your detector's real outputs (converted to metres):
    detected_objects = [
        {"label": "chair", "x": 6.0, "y": 3.5, "color": "#3E63DD"},
        {"label": "bottle", "x": 9.5, "y": 5.0, "color": "#30A46C"},
    ]
    detected_obstacles = [
        {"x": 4.0, "y": 2.5, "w": 0.8, "h": 1.2},
    ]

    world.set_objects(detected_objects)
    world.set_obstacles(detected_obstacles)

    # Example: when your Agentic AI decides to go to an object:
    # result = tools["move_to_object"]("chair")
    # status = tools["check_status"]()
    time.sleep(0.1)
```

---

### Option 2: Separate Process via HTTP API
If your detector runs in a separate Python script (or another process), run `python run.py` in one terminal and send HTTP requests to `http://localhost:5000` from your script:

| Action | Method & URL | JSON Body / Response |
| :--- | :--- | :--- |
| Update all obstacles | `POST /api/obstacles` | `{"obstacles": [{"x": 3.0, "y": 2.0, "w": 1.0, "h": 0.5}]}` |
| Update all objects | `POST /api/objects` | `{"objects": [{"label": "chair", "x": 6.0, "y": 3.5, "color": "#3E63DD"}]}` |
| Command robot to an object | `POST /api/goto` | `{"label": "chair"}` (or `{"x": 5.0, "y": 3.0}`) |
| Check robot status & pose | `GET /api/state` | Returns `status`, `pose`, `distance_to_target`, `replans`, `objects`, `live`, `path` |
| Stop robot | `POST /api/cancel` | `{}` |
| Reset map & robot | `POST /api/reset` | `{}` |
| Read latest phone camera image | `GET /api/frame.jpg` | Returns raw `image/jpeg` bytes |

Example in Python using `requests`:
```python
import requests

BASE = "http://localhost:5000"

requests.post(f"{BASE}/api/objects", json={
    "objects": [{"label": "chair", "x": 6.0, "y": 3.5, "color": "#3E63DD"}]
})
requests.post(f"{BASE}/api/obstacles", json={
    "obstacles": [{"x": 4.0, "y": 2.5, "w": 0.8, "h": 1.2}]
})
# Drive to the chair
res = requests.post(f"{BASE}/api/goto", json={"label": "chair"}).json()
```

---

## 5. Connecting Your Agentic AI Tools (`navigation/tools.py`)

`navigation/tools.py` already provides LLM tool schemas (`TOOL_SCHEMAS`) and callable wrappers (`make_tools(nav)`):

- **`move_to_object(label: str)`**
  Drives the robot to the detected object matching `label` (case-insensitive) and returns:
  ```json
  {"status": "reached", "message": "Reached chair", "replans": 0, "pose": {"x": 5.4, "y": 3.5, "heading": 0.0}, "target": {"x": 6.0, "y": 3.5, "label": "chair"}, "distance_to_target": 0.6}
  ```
  Possible `status` values: `"reached"`, `"blocked"`, `"error"`, `"cancelled"`.
- **`check_status()`**
  Returns the robot's current pose, target, distance, and status without moving it.

---

## 6. Rules for Keeping the Existing Mobile APK Working (No Reinstall Needed!)

As long as your backend follows these rules, **nobody needs to rebuild or reinstall the Android APK**:
1. Keep the Flask server running on **`host="0.0.0.0"`, `port=5000`** (via `create_app(world, nav)` in `server/app.py`).
2. Do **not** rename or break the existing routes in `server/app.py` (`/api/map`, `/api/state`, `/api/stream`, `/api/goto`, `/api/cancel`, `/api/reset`, `/api/frame`) or their CORS headers.
3. Both the laptop running the Python backend and the phone running the Wayfinder APK must be on the **same Wi-Fi network or phone hotspot** (and Windows Firewall must allow Python on port `5000`).
4. In the mobile app, tap **Change server** (if already connected elsewhere) and type the `http://<laptop-IP>:5000` address printed in the laptop terminal.
