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
}
