// Dim with the room (owner, 27 Nov): the webcam reads only the room's brightness and dims the picture in a dark room, so
// the screen does not pull attention from the listening. Off until turned on ("Dim with the room" on the Dial, Station's
// system.room_dim). Reads one 64 x 48 frame every 2 s; no image is kept or sent, only one number. Webcams adjust their own
// exposure, which hides how dark a room is, so it asks for a fixed manual exposure where the camera allows it, and
// otherwise reads the exposure the camera chose (a long exposure means a dark room). The brightness then eases over about
// 20 s between a floor (system.room_dim_floor, 20 %) and full, as a plain multiply of the picture.
(() => {
  if (location.port !== "47800" || typeof STV === "undefined") return;
  const ROOM = { on: false, stream: null, video: null, cv: null, lum: null, factor: 1, mode: "", last: 0 };
  window.__room = ROOM;
  const say = msg => fetch("/api/cmd", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ cmd: "log", msg: "room: " + msg }) }).catch(() => {});
  const stop = () => { if (ROOM.stream) ROOM.stream.getTracks().forEach(t => t.stop()); ROOM.stream = null; ROOM.lum = null; ROOM.mode = ""; };
  async function start() {
    try {
      ROOM.stream = await navigator.mediaDevices.getUserMedia({ video: { width: 64, height: 48, frameRate: 5 }, audio: false });
      const track = ROOM.stream.getVideoTracks()[0], caps = track.getCapabilities ? track.getCapabilities() : {};
      if (caps.exposureMode && caps.exposureMode.includes("manual") && caps.exposureTime) {
        const t = caps.exposureTime.min + (caps.exposureTime.max - caps.exposureTime.min) * 0.15;
        try { await track.applyConstraints({ advanced: [{ exposureMode: "manual", exposureTime: t }] }); ROOM.mode = "fixed exposure"; } catch (e) { ROOM.mode = "camera's own exposure"; }
      } else ROOM.mode = caps.exposureTime ? "camera's own exposure" : "picture only";
      ROOM.video = Object.assign(document.createElement("video"), { muted: true, playsInline: true }); ROOM.video.srcObject = ROOM.stream; await ROOM.video.play();
      ROOM.cv = Object.assign(document.createElement("canvas"), { width: 64, height: 48 });
      say("camera on, " + ROOM.mode);
    } catch (e) { ROOM.mode = "no camera: " + (e.name || e.message); say(ROOM.mode); stop(); }
  }
  function sample() {
    if (!ROOM.video || !ROOM.cv) return;
    const x = ROOM.cv.getContext("2d", { willReadFrequently: true }); x.drawImage(ROOM.video, 0, 0, 64, 48);
    const d = x.getImageData(0, 0, 64, 48).data; let s = 0; for (let i = 0; i < d.length; i += 4) s += 0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2];
    let lum = s / (d.length / 4) / 255;
    if (ROOM.mode === "camera's own exposure") { const st = ROOM.stream.getVideoTracks()[0].getSettings(); if (st.exposureTime) lum = Math.min(1, lum * 20 / Math.max(1, st.exposureTime)); }   // a longer exposure: a darker room
    ROOM.lum = ROOM.lum === null ? lum : ROOM.lum + (lum - ROOM.lum) * 0.1;   // about 20 s at one sample every 2 s
    if ((ROOM.n = (ROOM.n || 0) + 1) % 15 === 1) say(`brightness ${lum.toFixed(3)}, smoothed ${ROOM.lum.toFixed(3)}, picture ${ROOM.factor.toFixed(2)}`);
  }
  function frame() {
    requestAnimationFrame(frame);
    const want = !!STV["system.room_dim"];
    if (want !== ROOM.on) { ROOM.on = want; if (want) start(); else { stop(); } }
    const now = performance.now(); if (ROOM.on && now - ROOM.last > 2000) { ROOM.last = now; sample(); }
    // Calibrated 27 Nov in the owner's room (fixed exposure): lamps on read a steady 0.145, lights off 0.000. So full
    // brightness from 0.12 up, the floor at 0.01 and below (the first guess, 0.04 to 0.34, dimmed the lit room to 48 %).
    const floor = +(STV["system.room_dim_floor"] ?? 0.2), target = ROOM.on && ROOM.lum !== null ? floor + (1 - floor) * Math.min(1, Math.max(0, (ROOM.lum - 0.01) / 0.11)) : 1;
    ROOM.factor += (target - ROOM.factor) * 0.01;   // eases with the room, never in a jump
    const f = Math.round(ROOM.factor * 100) / 100; if (f !== ROOM.shown) { ROOM.shown = f; stage.style.filter = f < 0.995 ? `brightness(${f})` : ""; }
  }
  requestAnimationFrame(frame);
})();
