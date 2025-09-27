
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from collections import deque
import asyncio
import json

class TelemetryBus:
    def __init__(self, maxlen=2000):
        self.buf = deque(maxlen=maxlen)
        self.listeners = set()

    def push(self, msg: dict):
        self.buf.append(msg)
        for ws in list(self.listeners):
            try:
                asyncio.create_task(ws.send_text(json.dumps(msg)))
            except Exception:
                pass

bus = TelemetryBus()

def create_app(images_dir: str = None) -> FastAPI:
    app = FastAPI()

    @app.get("/")
    def index():
        return HTMLResponse(_HTML)


    if images_dir:
        try:
            app.mount("/images", StaticFiles(directory=images_dir), name="images")
        except Exception:
            pass
    

    @app.websocket("/ws")
    async def ws(ws: WebSocket):
        await ws.accept()
        bus.listeners.add(ws)
        try:
            # Send recent history
            for m in list(bus.buf)[-200:]:
                await ws.send_text(json.dumps(m))
            while True:
                await asyncio.sleep(60)
        except WebSocketDisconnect:
            pass
        finally:
            bus.listeners.discard(ws)

    return app

_HTML = """
<!doctype html>
<html>
<head>
  <meta charset="utf-8"/>
  <title>gr-sonde-suite Local Map</title>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
  <style>html, body, #map { height: 100%; margin: 0; } .panel{position:absolute;top:10px;right:10px;background:#fff;padding:8px;border:1px solid #ccc;max-width:280px;}</style>
</head>
<body>
<div id="map"></div><div class="panel"><b>Local Wenet images</b><br/><a href="/images/" target="_blank">Open folder</a></div>
<script>
const map = L.map('map').setView([-34.9285, 138.6007], 8); // Adelaide default
L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
  maxZoom: 18, attribution: '&copy; OpenStreetMap'
}).addTo(map);

const sondes = new Map();
const ws = new WebSocket((location.protocol === 'https:' ? 'wss://' : 'ws://') + location.host + '/ws');

function upsertMarker(id, lat, lon, alt, type){
  if(!sondes.has(id)){
    const m = L.marker([lat, lon]).addTo(map);
    sondes.set(id, m);
  }
  const m = sondes.get(id);
  m.setLatLng([lat, lon]);
  m.bindPopup(`${id} (${type||'?'})<br/>alt=${alt??'?'} m`);
}

ws.onmessage = (ev) => {
  try {
    const t = JSON.parse(ev.data);
    if (t.lat !== null && t.lon !== null) {
      upsertMarker(t.serial || t.id || 'unknown', t.lat, t.lon, t.alt_m, t.type);
    }
  } catch(e){}
};
</script>
</body>
</html>
"""
