//! Surface Dial, read through Windows raw input so it works while Station is not focused.
//! Windows' RadialController API only talks to the foreground window; raw input with RIDEV_INPUTSINK on a
//! message-only window receives the Dial's HID reports (Generic Desktop page 0x01, System Multi-Axis Controller 0x0E)
//! whatever is in front.

use std::sync::OnceLock;

/// What the Dial did. Rotation is in the Dial's counts, clockwise positive (Microsoft's radial-controller convention is
/// 3,600 a turn; the Surface Dial's descriptor declares no unit, so the count per turn is a registry value).
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum DialEvent { Rotate(i32), Press, Release }

type Sink = Box<dyn Fn(&[u8]) + Send + Sync>;
static SINK: OnceLock<Sink> = OnceLock::new();

/// Decode one raw report. Layout measured with `ls-tool dial` on 20 Nov 2026: byte 0 report id 1; byte 1 bit 0 the
/// button, bit 1 set while the Dial is in use; bytes 2-3 the rotation since the last report, signed 16-bit (usage 0x37).
pub fn decode(r: &[u8], pressed: &mut bool) -> Vec<DialEvent> {
    let mut out = Vec::new();
    if r.len() < 3 || r[0] != 0x01 { return out; }
    if r.len() < 4 { return out; }
    let b = r[1] & 1 != 0;
    let rot = i16::from_le_bytes([r[2], r[3]]) as i32;
    if b != *pressed { *pressed = b; out.push(if b { DialEvent::Press } else { DialEvent::Release }); }
    if rot != 0 { out.push(DialEvent::Rotate(rot)); }
    out
}

/// What the hand meant (Dial plan, 27 Nov). Turn: turned while not pressed. Click: a short press (under `click_s`).
/// Double: two clicks with under `double_s` between them; with `instant` (the settings sheet holds the Dial) clicks are
/// not held back for a second one. Long: held `long_s` without turning, fired while still held. PressTurn: turned while
/// held, after `hold_deg` of travel; it cancels the click and the long press, and turning after a long press is ignored.
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Gesture { Turn(f64), Click, Double, Long, PressTurn(f64) }

pub struct Gestures { pressed: bool, t_press: f64, moved: f64, held_turn: bool, long_done: bool, pending: Option<f64>,
    pub click_s: f64, pub double_s: f64, pub long_s: f64, pub hold_deg: f64 }

impl Default for Gestures {
    fn default() -> Self { Self { pressed: false, t_press: 0.0, moved: 0.0, held_turn: false, long_done: false, pending: None,
        click_s: 0.5, double_s: 0.3, long_s: 0.6, hold_deg: 5.0 } }
}

impl Gestures {
    fn flush(&mut self, out: &mut Vec<Gesture>) { if self.pending.take().is_some() { out.push(Gesture::Click); } }
    /// One Dial event at time `t` (seconds); `deg` is degrees per count.
    pub fn feed(&mut self, e: DialEvent, deg: f64, t: f64, instant: bool) -> Vec<Gesture> {
        let mut out = Vec::new();
        match e {
            DialEvent::Rotate(n) => { let d = n as f64 * deg;
                if !self.pressed { self.flush(&mut out); out.push(Gesture::Turn(d)); }
                else if self.held_turn { out.push(Gesture::PressTurn(d)); }
                else if !self.long_done { self.moved += d; if self.moved.abs() >= self.hold_deg { self.held_turn = true; self.flush(&mut out); out.push(Gesture::PressTurn(self.moved)); } } }
            DialEvent::Press => { self.pressed = true; self.t_press = t; self.moved = 0.0; self.held_turn = false; self.long_done = false; }
            DialEvent::Release => { self.pressed = false;
                if self.held_turn || self.long_done || t - self.t_press >= self.click_s { self.flush(&mut out); }
                else if instant { self.flush(&mut out); out.push(Gesture::Click); }
                else if self.pending.take().is_some() { out.push(Gesture::Double); }
                else { self.pending = Some(t); } }
        }
        out
    }
    /// Timers: the long press while held, and a single click once no second click came.
    pub fn poll(&mut self, t: f64) -> Vec<Gesture> {
        let mut out = Vec::new();
        if self.pressed && !self.held_turn && !self.long_done && t - self.t_press >= self.long_s { self.long_done = true; self.flush(&mut out); out.push(Gesture::Long); }
        if !self.pressed && self.pending.is_some_and(|p| t - p >= self.double_s) { self.flush(&mut out); }
        out
    }
}

/// Haptic waveforms the Surface Dial lists (feature report 2), as Manual Trigger ordinals. Felt by the owner on 27 Nov:
/// all three work and are distinct.
pub const TICK: u8 = 3;
pub const FIRM: u8 = 4;
pub const RUMBLE: u8 = 5;

/// Play one waveform on the Dial: output report 1 = [id 1, repeat count, manual trigger, retrigger period (16 bit)],
/// measured from its descriptor on 27 Nov. Writes on a worker thread (a Bluetooth write can take tens of ms), dropping
/// ticks that arrive while one is still being sent.
#[cfg(windows)]
pub fn haptic(waveform: u8) {
    if waveform == 0 { return; }
    static TX: OnceLock<std::sync::mpsc::SyncSender<u8>> = OnceLock::new();
    let tx = TX.get_or_init(|| {
        let (tx, rx) = std::sync::mpsc::sync_channel::<u8>(1);
        std::thread::spawn(move || { let mut path: Option<Vec<u16>> = None;
            for w in rx { if path.is_none() { path = haptic_path(); } if let Some(p) = &path { if !unsafe { write_report(p, w) } { path = None; continue; }
                // 4 and 5 are continuous waveforms: without a stop (ordinal 2) the Dial kept buzzing (owner, 27 Nov)
                if w != TICK { std::thread::sleep(std::time::Duration::from_millis(60)); unsafe { write_report(p, 2) }; } } } });
        tx
    });
    let _ = tx.try_send(waveform);
}
#[cfg(not(windows))]
pub fn haptic(_waveform: u8) {}

#[cfg(windows)]
fn haptic_path() -> Option<Vec<u16>> {
    use windows::Win32::Devices::HumanInterfaceDevice::*;
    use windows::Win32::UI::Input::*;
    unsafe {
        let mut n = 0u32; let sz = std::mem::size_of::<RAWINPUTDEVICELIST>() as u32;
        GetRawInputDeviceList(None, &mut n, sz);
        let mut list = vec![RAWINPUTDEVICELIST::default(); n as usize];
        GetRawInputDeviceList(Some(list.as_mut_ptr()), &mut n, sz);
        for d in list.iter().filter(|d| d.dwType == RIM_TYPEHID) {
            let mut len = 0u32; GetRawInputDeviceInfoW(Some(d.hDevice), RIDI_PREPARSEDDATA, None, &mut len);
            if len == 0 { continue; }
            let mut buf = vec![0u8; len as usize];
            GetRawInputDeviceInfoW(Some(d.hDevice), RIDI_PREPARSEDDATA, Some(buf.as_mut_ptr() as _), &mut len);
            let mut caps = HIDP_CAPS::default();
            if HidP_GetCaps(PHIDP_PREPARSED_DATA(buf.as_ptr() as isize), &mut caps).is_err() || caps.UsagePage != 0x01 || caps.Usage != 0x0E || caps.OutputReportByteLength < 5 { continue; }
            let mut len = 0u32; GetRawInputDeviceInfoW(Some(d.hDevice), RIDI_DEVICENAME, None, &mut len);
            let mut name = vec![0u16; len as usize + 1];
            GetRawInputDeviceInfoW(Some(d.hDevice), RIDI_DEVICENAME, Some(name.as_mut_ptr() as _), &mut len);
            return Some(name);
        }
    }
    None
}

#[cfg(windows)]
unsafe fn write_report(path: &[u16], waveform: u8) -> bool {
    use windows::core::PCWSTR;
    use windows::Win32::Devices::HumanInterfaceDevice::HidD_SetOutputReport;
    use windows::Win32::Foundation::{CloseHandle, GENERIC_READ, GENERIC_WRITE};
    use windows::Win32::Storage::FileSystem::*;
    let Ok(h) = (unsafe { CreateFileW(PCWSTR(path.as_ptr()), (GENERIC_READ | GENERIC_WRITE).0, FILE_SHARE_READ | FILE_SHARE_WRITE, None, OPEN_EXISTING, Default::default(), None) }) else { return false };
    let mut r = [1u8, 0, waveform, 0, 0];
    let ok = unsafe { HidD_SetOutputReport(h, r.as_mut_ptr() as _, r.len() as u32) };
    let _ = unsafe { CloseHandle(h) };
    ok
}

/// Start listening on a background thread; `on_report` gets every raw HID report from the Dial.
#[cfg(windows)]
pub fn listen_raw(on_report: impl Fn(&[u8]) + Send + Sync + 'static) -> Result<(), String> {
    if SINK.set(Box::new(on_report)).is_err() { return Err("dial: already listening".into()); }
    let (tx, rx) = std::sync::mpsc::channel();
    std::thread::Builder::new().name("dial".into()).spawn(move || {
        let r = unsafe { run(&tx) };
        if let Err(e) = r { let _ = tx.send(Err(e)); }
    }).map_err(|e| e.to_string())?;
    rx.recv_timeout(std::time::Duration::from_secs(3)).map_err(|_| "dial: thread did not start".to_string())?
}

/// Start listening and turn reports into events.
#[cfg(windows)]
pub fn listen(on_event: impl Fn(DialEvent) + Send + Sync + 'static) -> Result<(), String> {
    let pressed = std::sync::Mutex::new(false);
    listen_raw(move |r| { let ev = decode(r, &mut pressed.lock().unwrap()); for e in ev { on_event(e); } })
}

/// Take the Dial for Station's window through Windows' RadialController (27 Nov, 0.3.10). Measured with 0.3.9:
/// Windows now sends the Dial's raw reports only to the window in front, its wheel menu took the long press, its
/// Volume tool also turned the volume, and it had set the Dial to about 67 counts a turn (Station assumed 3,600). Owning
/// the Dial for the window hides Windows' menu and default tools while Station is in front, and reports turns in
/// degrees (1° resolution, sent as `Rotate(1)` per degree, so `deg` is 1). Must run on the window's own thread (Tauri's
/// setup); the controller lives for the life of the process. Windows' own haptics are off: Station ticks itself.
#[cfg(windows)]
pub fn own_window(hwnd: isize, on_event: impl Fn(DialEvent) + Send + Sync + 'static) -> Result<(), String> {
    use windows::Foundation::TypedEventHandler;
    use windows_collections::IIterable;
    use windows::UI::Input::*;
    use windows::Win32::Foundation::HWND;
    use windows::Win32::UI::Input::Radial::{IRadialControllerConfigurationInterop, IRadialControllerInterop};
    let e = |e: windows::core::Error| format!("dial: {e}");
    let h = HWND(hwnd as _);
    let ci = windows::core::factory::<RadialController, IRadialControllerInterop>().map_err(e)?;
    let rc: RadialController = unsafe { ci.CreateForWindow(h) }.map_err(e)?;
    rc.SetRotationResolutionInDegrees(1.0).map_err(e)?;
    rc.SetUseAutomaticHapticFeedback(false).map_err(e)?;
    let item = RadialControllerMenuItem::CreateFromKnownIcon(&"Listening Station".into(), RadialControllerMenuKnownIcon::NextPreviousTrack).map_err(e)?;
    rc.Menu().map_err(e)?.Items().map_err(e)?.Append(&item).map_err(e)?;
    let fi = windows::core::factory::<RadialControllerConfiguration, IRadialControllerConfigurationInterop>().map_err(e)?;
    let cfg: RadialControllerConfiguration = unsafe { fi.GetForWindow(h) }.map_err(e)?;
    cfg.SetDefaultMenuItems(&IIterable::<RadialControllerSystemMenuItemKind>::from(Vec::new())).map_err(e)?;
    cfg.SetActiveControllerWhenMenuIsSuppressed(&rc).map_err(e)?;
    cfg.SetIsMenuSuppressed(true).map_err(e)?;
    let f = std::sync::Arc::new(on_event);
    let g = f.clone();
    rc.ButtonPressed(&TypedEventHandler::new(move |_, _| { g(DialEvent::Press); Ok(()) })).map_err(e)?;
    let g = f.clone();
    rc.ButtonReleased(&TypedEventHandler::new(move |_, _| { g(DialEvent::Release); Ok(()) })).map_err(e)?;
    let g = f.clone();
    rc.RotationChanged(&TypedEventHandler::new(move |_, a: windows::core::Ref<RadialControllerRotationChangedEventArgs>| {
        if let Some(a) = a.as_ref() { let d = a.RotationDeltaInDegrees()?.round() as i32; if d != 0 { g(DialEvent::Rotate(d)); } } Ok(()) })).map_err(e)?;
    std::mem::forget((rc, cfg, item));
    Ok(())
}

/// The Dial's own declared input values (usage, logical and physical range, units), read from its HID descriptor.
#[cfg(windows)]
pub fn describe() -> Vec<String> {
    use windows::Win32::Devices::HumanInterfaceDevice::*;
    use windows::Win32::UI::Input::*;
    let mut out = Vec::new();
    unsafe {
        let mut n = 0u32; let sz = std::mem::size_of::<RAWINPUTDEVICELIST>() as u32;
        GetRawInputDeviceList(None, &mut n, sz);
        let mut list = vec![RAWINPUTDEVICELIST::default(); n as usize];
        GetRawInputDeviceList(Some(list.as_mut_ptr()), &mut n, sz);
        for d in list.iter().filter(|d| d.dwType == RIM_TYPEHID) {
            let mut len = 0u32; GetRawInputDeviceInfoW(Some(d.hDevice), RIDI_PREPARSEDDATA, None, &mut len);
            let mut buf = vec![0u8; len as usize]; if len == 0 { continue; }
            GetRawInputDeviceInfoW(Some(d.hDevice), RIDI_PREPARSEDDATA, Some(buf.as_mut_ptr() as _), &mut len);
            let pp = PHIDP_PREPARSED_DATA(buf.as_ptr() as isize); let mut caps = HIDP_CAPS::default();
            if HidP_GetCaps(pp, &mut caps).is_err() || caps.UsagePage != 0x01 || caps.Usage != 0x0E { continue; }
            let mut nv = caps.NumberInputValueCaps; let mut vc = vec![HIDP_VALUE_CAPS::default(); nv as usize];
            let _ = HidP_GetValueCaps(HidP_Input, vc.as_mut_ptr(), &mut nv, pp);
            for v in &vc[..nv as usize] {
                let u = if v.IsRange { v.Anonymous.Range.UsageMin } else { v.Anonymous.NotRange.Usage };
                out.push(format!("page {:#04x} usage {:#04x} report {} bits {} logical {}..{} physical {}..{} units {:#x} exp {}",
                    v.UsagePage, u, v.ReportID, v.BitSize, v.LogicalMin, v.LogicalMax, v.PhysicalMin, v.PhysicalMax, v.Units, v.UnitsExp));
            }
        }
    }
    out
}

#[cfg(windows)]
unsafe fn run(ready: &std::sync::mpsc::Sender<Result<(), String>>) -> Result<(), String> {
    use windows::core::w;
    use windows::Win32::Foundation::{HWND, LPARAM, LRESULT, WPARAM};
    use windows::Win32::System::LibraryLoader::GetModuleHandleW;
    use windows::Win32::UI::Input::*;
    use windows::Win32::UI::WindowsAndMessaging::*;

    unsafe extern "system" fn proc(h: HWND, m: u32, w: WPARAM, l: LPARAM) -> LRESULT {
        if m == WM_INPUT {
            let mut size = 0u32; let hdr = std::mem::size_of::<RAWINPUTHEADER>() as u32;
            unsafe { GetRawInputData(HRAWINPUT(l.0 as _), RID_INPUT, None, &mut size, hdr) };
            let mut buf = vec![0u8; size as usize];
            if size > 0 && unsafe { GetRawInputData(HRAWINPUT(l.0 as _), RID_INPUT, Some(buf.as_mut_ptr() as _), &mut size, hdr) } == size {
                let ri = unsafe { &*(buf.as_ptr() as *const RAWINPUT) };
                if ri.header.dwType == RIM_TYPEHID.0 {
                    let hid = unsafe { ri.data.hid };
                    let start = std::mem::offset_of!(RAWINPUT, data) + std::mem::offset_of!(RAWHID, bRawData);
                    let (n, each) = (hid.dwCount as usize, hid.dwSizeHid as usize);
                    for i in 0..n { if let Some(r) = buf.get(start + i * each..start + (i + 1) * each) { if let Some(f) = SINK.get() { f(r) } } }
                }
            }
        }
        unsafe { DefWindowProcW(h, m, w, l) }
    }

    let inst = unsafe { GetModuleHandleW(None) }.map_err(|e| e.to_string())?;
    let class = WNDCLASSW { lpfnWndProc: Some(proc), hInstance: inst.into(), lpszClassName: w!("LSDialSink"), ..Default::default() };
    unsafe { RegisterClassW(&class) };
    let hwnd = unsafe { CreateWindowExW(Default::default(), w!("LSDialSink"), w!("Listening Station Dial"), Default::default(), 0, 0, 0, 0, Some(HWND_MESSAGE), None, Some(inst.into()), None) }
        .map_err(|e| format!("dial window: {e}"))?;
    let dev = RAWINPUTDEVICE { usUsagePage: 0x01, usUsage: 0x0E, dwFlags: RIDEV_INPUTSINK, hwndTarget: hwnd };
    unsafe { RegisterRawInputDevices(&[dev], std::mem::size_of::<RAWINPUTDEVICE>() as u32) }.map_err(|e| format!("dial raw input: {e}"))?;
    let _ = ready.send(Ok(()));
    let mut msg = MSG::default();
    while unsafe { GetMessageW(&mut msg, None, 0, 0) }.as_bool() { unsafe { DispatchMessageW(&msg) }; }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn decode() {
        let mut p = false;
        // real reports captured from this Surface Dial on 20 Nov 2026
        assert_eq!(super::decode(&[1, 0x02, 0x02, 0x00, 0x0a, 0x0b, 0x0c, 0x0d, 0x3a], &mut p), vec![DialEvent::Rotate(2)]);
        assert_eq!(super::decode(&[1, 0x02, 0xfe, 0xff, 0x0a, 0x0b, 0x0c, 0x0d, 0x3a], &mut p), vec![DialEvent::Rotate(-2)]);
        assert_eq!(super::decode(&[1, 0x03, 0x00, 0x00, 0x0a, 0x0b, 0x0c, 0x0d, 0x3a], &mut p), vec![DialEvent::Press]);
        assert_eq!(super::decode(&[1, 0x02, 0x00, 0x00, 0x0a, 0x0b, 0x0c, 0x0d, 0x3a], &mut p), vec![DialEvent::Release]);
    }

    use Gesture::*;
    // feeds (time, event) and polls every 10 ms up to `end`; returns what came out, with times
    fn run(evs: &[(f64, DialEvent)], end: f64, instant: bool) -> Vec<(f64, Gesture)> {
        let mut g = Gestures::default(); let mut out = Vec::new(); let mut i = 0; let mut t = 0.0;
        while t <= end + 1e-9 {
            while i < evs.len() && evs[i].0 <= t + 1e-9 { for x in g.feed(evs[i].1, 1.0, evs[i].0, instant) { out.push((evs[i].0, x)); } i += 1; }
            for x in g.poll(t) { out.push((t, x)); }
            t += 0.01;
        }
        out
    }
    use DialEvent::{Press, Release, Rotate};
    fn kinds(v: &[(f64, Gesture)]) -> Vec<Gesture> { v.iter().map(|x| x.1).collect() }

    #[test]
    fn click_waits_for_a_second_click() {
        let v = run(&[(0.0, Press), (0.1, Release)], 1.0, false);
        assert_eq!(kinds(&v), vec![Click]);
        assert!((v[0].0 - 0.4).abs() < 0.02, "single click fires 0.3 s after release, at {}", v[0].0);
    }
    #[test]
    fn click_is_instant_in_the_sheet() {
        let v = run(&[(0.0, Press), (0.1, Release)], 1.0, true);
        assert_eq!(v, vec![(0.1, Click)]);
    }
    #[test]
    fn double_click() {
        assert_eq!(kinds(&run(&[(0.0, Press), (0.1, Release), (0.25, Press), (0.33, Release)], 1.5, false)), vec![Double]);
        // too slow a second click: two single clicks
        assert_eq!(kinds(&run(&[(0.0, Press), (0.1, Release), (0.6, Press), (0.7, Release)], 1.5, false)), vec![Click, Click]);
    }
    #[test]
    fn long_press_fires_while_held_and_ignores_turning_after() {
        let v = run(&[(0.0, Press), (0.9, Rotate(20)), (1.2, Release)], 2.0, false);
        assert_eq!(kinds(&v), vec![Long]);
        assert!((v[0].0 - 0.6).abs() < 0.02);
    }
    #[test]
    fn turning_while_held_is_press_turn_not_click_or_long() {
        let v = run(&[(0.0, Press), (0.05, Rotate(3)), (0.1, Rotate(3)), (0.2, Rotate(10)), (1.0, Release)], 2.0, false);
        assert_eq!(kinds(&v), vec![PressTurn(6.0), PressTurn(10.0)]);
        // a slow turn under the threshold during a long press still gives the long press
        assert_eq!(kinds(&run(&[(0.0, Press), (0.2, Rotate(2)), (0.4, Rotate(2)), (0.9, Release)], 2.0, false)), vec![Long]);
    }
    #[test]
    fn turn_and_slow_release() {
        assert_eq!(kinds(&run(&[(0.0, Rotate(4)), (0.1, Rotate(-2))], 0.5, false)), vec![Turn(4.0), Turn(-2.0)]);
        // a press released between click and long time does nothing
        assert!(run(&[(0.0, Press), (0.55, Release)], 1.5, false).is_empty());
        // a click then a turn: the click fires at once, before the turn
        assert_eq!(kinds(&run(&[(0.0, Press), (0.1, Release), (0.2, Rotate(3))], 1.0, false)), vec![Click, Turn(3.0)]);
    }
}
