//! Windows-only engine parts: WASAPI loopback capture on the default render
//! device, endpoint volume, and the system media session (GSMTC) for metadata
//! and transport.

use super::sources::{EndpointVolume, PcmSource};
use super::{Artwork, MediaState, Shared, SignalFormat, Transport};
use base64::Engine as _;
use std::collections::hash_map::DefaultHasher;
use std::hash::{Hash, Hasher};
use std::sync::mpsc::{self, Receiver, RecvTimeoutError, Sender};
use std::sync::Arc;
use std::time::{Duration, Instant};
use wasapi::{DeviceEnumerator, Direction, SampleType, StreamMode, WaveFormat};
use windows::Media::Control::{
    GlobalSystemMediaTransportControlsSession as Session, GlobalSystemMediaTransportControlsSessionManager as SessionManager,
    GlobalSystemMediaTransportControlsSessionPlaybackStatus as PlaybackStatus,
};
use windows::Storage::Streams::DataReader;
use windows::Win32::Media::Audio::Endpoints::IAudioEndpointVolume;
use windows::Win32::Media::Audio::{eConsole, eRender, IMMDeviceEnumerator, MMDeviceEnumerator};
use windows::Win32::System::Com::{CoCreateInstance, CLSCTX_ALL};

/// Event wait per read; if nothing arrives the device is silent.
const WAIT_MS: u32 = 20;
/// Loopback buffer; generous so a stalled UI thread never loses audio.
const BUFFER_HNS: i64 = 2_000_000; // 200 ms
/// Without packets for this long, treat the device as silent (packets
/// normally arrive every ~10 ms while anything is rendering).
const SILENCE_AFTER: Duration = Duration::from_millis(60);
/// How often to check for a default-device change and read the endpoint volume.
const DEVICE_CHECK: Duration = Duration::from_millis(1000);
/// After a track change, keep re-reading artwork for this long: players often
/// publish the new title before the new thumbnail.
const ARTWORK_SETTLE: Duration = Duration::from_secs(4);

fn e2s<E: std::fmt::Display>(e: E) -> String {
    e.to_string()
}

fn endpoint_volume() -> Option<EndpointVolume> {
    unsafe {
        let en: IMMDeviceEnumerator = CoCreateInstance(&MMDeviceEnumerator, None, CLSCTX_ALL).ok()?;
        let dev = en.GetDefaultAudioEndpoint(eRender, eConsole).ok()?;
        let vol: IAudioEndpointVolume = dev.Activate(CLSCTX_ALL, None).ok()?;
        Some(EndpointVolume {
            scalar: vol.GetMasterVolumeLevelScalar().ok()?,
            db: vol.GetMasterVolumeLevel().ok()?,
            mute: vol.GetMute().ok()?.as_bool(),
            // ENDPOINT_HARDWARE_SUPPORT_VOLUME (endpointvolume.h); not exported by the windows crate.
            hardware: vol.QueryHardwareSupport().map(|m| m & 0x1 != 0).unwrap_or(false),
        })
    }
}

/// Change the Windows output volume by `db` decibels, within the device's range; returns (before, after, min, max) in
/// dB. Even loudness steps at any level (owner, 27 Nov: 2 % of the scalar jumped at low listening levels). The calling
/// thread must have COM initialised.
pub fn nudge_volume_db(db: f32) -> Option<(f32, f32, f32, f32)> {
    unsafe {
        let en: IMMDeviceEnumerator = CoCreateInstance(&MMDeviceEnumerator, None, CLSCTX_ALL).ok()?;
        let dev = en.GetDefaultAudioEndpoint(eRender, eConsole).ok()?;
        let vol: IAudioEndpointVolume = dev.Activate(CLSCTX_ALL, None).ok()?;
        let (mut lo, mut hi, mut inc) = (0f32, 0f32, 0f32);
        vol.GetVolumeRange(&mut lo, &mut hi, &mut inc).ok()?;
        let a = vol.GetMasterVolumeLevel().ok()?;
        let b = (a + db).clamp(lo, hi);
        vol.SetMasterVolumeLevel(b, std::ptr::null()).ok()?;
        Some((a, b, lo, hi))
    }
}

pub struct LoopbackSource {
    client: wasapi::AudioClient,
    capture: wasapi::AudioCaptureClient,
    event: wasapi::Handle,
    fmt: SignalFormat,
    device_id: String,
    bytes: Vec<u8>,
    last_data: Instant,
    last_check: Instant,
    volume: Option<EndpointVolume>,
}

// The COM objects are created and used only on the audio thread.
unsafe impl Send for LoopbackSource {}

impl LoopbackSource {
    pub fn open() -> Result<Self, String> {
        let _ = wasapi::initialize_mta();
        let en = DeviceEnumerator::new().map_err(e2s)?;
        let device = en.get_default_device(&Direction::Render).map_err(e2s)?;
        let device_id = device.get_id().map_err(e2s)?;
        let name = device.get_friendlyname().unwrap_or_else(|_| "default output".into());
        let mut client = device.get_iaudioclient().map_err(e2s)?;
        let mix = client.get_mixformat().map_err(e2s)?;
        let rate = mix.get_samplespersec();
        let device_bits = device.get_device_format().ok().map(|f| f.get_validbitspersample());
        // Ask for float stereo at the mix rate: the engine downmixes channels if
        // the device has more than two, and never resamples.
        let want = WaveFormat::new(32, 32, &SampleType::Float, rate as usize, 2, None);
        let mode = StreamMode::EventsShared { autoconvert: true, buffer_duration_hns: BUFFER_HNS };
        client.initialize_client(&want, &Direction::Capture, &mode).map_err(e2s)?;
        let event = client.set_get_eventhandle().map_err(e2s)?;
        let capture = client.get_audiocaptureclient().map_err(e2s)?;
        client.start_stream().map_err(e2s)?;
        let fmt = SignalFormat { device: name, sample_rate: rate, device_bits, mix_channels: mix.get_nchannels(), locked: rate == 44_100 };
        log::info!("loopback opened: {fmt:?}");
        Ok(LoopbackSource {
            client,
            capture,
            event,
            fmt,
            device_id,
            bytes: vec![0u8; 0],
            last_data: Instant::now(),
            last_check: Instant::now() - DEVICE_CHECK,
            volume: endpoint_volume(),
        })
    }
}

impl Drop for LoopbackSource {
    fn drop(&mut self) {
        let _ = self.client.stop_stream();
    }
}

impl PcmSource for LoopbackSource {
    fn format(&self) -> SignalFormat {
        self.fmt.clone()
    }

    fn label(&self) -> String {
        format!("loopback: {}", self.fmt.device)
    }

    fn read(&mut self, out: &mut Vec<f32>) -> Result<(), String> {
        if self.last_check.elapsed() >= DEVICE_CHECK {
            self.last_check = Instant::now();
            self.volume = endpoint_volume();
            let en = DeviceEnumerator::new().map_err(e2s)?;
            let id = en.get_default_device(&Direction::Render).and_then(|d| d.get_id()).map_err(e2s)?;
            if id != self.device_id {
                return Err("default output device changed; reopening".into());
            }
        }
        let got_event = self.event.wait_for_event(WAIT_MS).is_ok();
        let mut any = false;
        loop {
            let frames = match self.capture.get_next_packet_size().map_err(e2s)? {
                Some(n) if n > 0 => n as usize,
                _ => break,
            };
            self.bytes.resize(frames * 8, 0);
            let (n, info) = self.capture.read_from_device(&mut self.bytes).map_err(e2s)?;
            let n = n as usize;
            if info.flags.silent {
                out.extend(std::iter::repeat(0.0f32).take(n * 2));
            } else {
                out.extend(self.bytes[..n * 8].chunks_exact(4).map(|c| f32::from_le_bytes([c[0], c[1], c[2], c[3]])));
            }
            any = true;
        }
        if any {
            self.last_data = Instant::now();
        } else if !got_event && self.last_data.elapsed() >= SILENCE_AFTER {
            // Loopback delivers nothing while nothing plays: synthesise the
            // silence so the clock and the meters keep moving.
            let n = (self.last_data.elapsed().as_secs_f64() * self.fmt.sample_rate as f64) as usize;
            out.extend(std::iter::repeat(0.0f32).take(n * 2));
            self.last_data = Instant::now();
        }
        Ok(())
    }

    fn endpoint_volume(&self) -> Option<EndpointVolume> {
        self.volume
    }
}

// ------------------------------------------------------------------ media

fn hstr(r: windows::core::Result<windows::core::HSTRING>) -> String {
    r.map(|h| h.to_string_lossy()).unwrap_or_default()
}

/// TimeSpan is in 100 ns units.
fn secs(t: windows::core::Result<windows::Foundation::TimeSpan>) -> f64 {
    t.map(|t| t.Duration as f64 / 1e7).unwrap_or(0.0)
}

fn read_artwork(props: &windows::Media::Control::GlobalSystemMediaTransportControlsSessionMediaProperties) -> Option<Artwork> {
    let r = props.Thumbnail().ok()?;
    let s = r.OpenReadAsync().ok()?.join().ok()?;
    let size = s.Size().ok()? as u32;
    if size == 0 {
        return None;
    }
    let mime = hstr(s.ContentType());
    let reader = DataReader::CreateDataReader(&s).ok()?;
    let got = reader.LoadAsync(size).ok()?.join().ok()?;
    let mut buf = vec![0u8; got as usize];
    reader.ReadBytes(&mut buf).ok()?;
    let mut h = DefaultHasher::new();
    buf.hash(&mut h);
    Some(Artwork { mime: if mime.is_empty() { "image/jpeg".into() } else { mime }, b64: base64::engine::general_purpose::STANDARD.encode(&buf), hash: h.finish() })
}

fn read_session(sess: &Session, prev: &MediaState, fetch_art: bool) -> windows::core::Result<MediaState> {
    let props = sess.TryGetMediaPropertiesAsync()?.join()?;
    let pb = sess.GetPlaybackInfo()?;
    let tl = sess.GetTimelineProperties()?;
    let status = pb.PlaybackStatus()?;
    let start = secs(tl.StartTime());
    // Spotify refreshes the timeline only every few seconds; Position is as of LastUpdatedTime, not
    // now. Bring it to now, or the clock snaps back at every poll and leaps when Spotify updates.
    let playing = status == PlaybackStatus::Playing;
    let mut position_s = (secs(tl.Position()) - start).max(0.0);
    if playing {
        if let Ok(at) = tl.LastUpdatedTime() {
            let now = std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .map(|d| (d.as_nanos() / 100) as i64 + 116_444_736_000_000_000) // 100 ns ticks since 1601
                .unwrap_or(0);
            let age = (now - at.UniversalTime) as f64 / 1e7;
            if (0.0..30.0).contains(&age) {
                position_s += age;
            }
        }
    }
    let mut st = MediaState {
        available: true,
        app: hstr(sess.SourceAppUserModelId()),
        title: hstr(props.Title()),
        artist: hstr(props.Artist()),
        album: hstr(props.AlbumTitle()),
        duration_s: (secs(tl.EndTime()) - start).max(0.0),
        position_s,
        playing,
        artwork: None,
        album_artist: hstr(props.AlbumArtist()),
        subtitle: hstr(props.Subtitle()),
        genres: props.Genres().map(|g| g.into_iter().map(|h| h.to_string()).collect()).unwrap_or_default(),
        track_number: props.TrackNumber().unwrap_or(0).max(0) as u32,
        kind: match pb.PlaybackType().ok().and_then(|t| t.Value().ok()) {
            Some(t) if t == windows::Media::MediaPlaybackType::Music => "music",
            Some(t) if t == windows::Media::MediaPlaybackType::Video => "video",
            Some(t) if t == windows::Media::MediaPlaybackType::Image => "image",
            _ => "unknown",
        }
        .into(),
        station: String::new(),
        title_from: "session".into(),
    };
    // A player that gives the media controls a title but no artist may show the playing track in its window title,
    // as "Artist - Title" (UMP playing radio: session "Atmospheric dnb s0urce", window "Blu Mar Ten - Famous Lost
    // Words"). Then the window has the track, and the session's title is the station.
    if st.artist.is_empty() {
        if let Some((artist, title)) = player_window_title(&st.app).and_then(|w| split_track(&w, &st.title, &st.app)) {
            st.station = std::mem::take(&mut st.title);
            if st.album.is_empty() {
                st.album = st.station.clone();
            }
            st.title = title;
            st.artist = artist;
            st.title_from = "window".into();
        }
    }
    st.artwork = if fetch_art || !st.same_track(prev) { read_artwork(&props) } else { prev.artwork.clone() };
    Ok(st)
}

/// "Artist - Title" from a player's window title, when it names something other than the session's own title or app.
fn split_track(window: &str, session_title: &str, app: &str) -> Option<(String, String)> {
    let w = window.trim();
    if w.is_empty() || w.eq_ignore_ascii_case(session_title.trim()) || w.eq_ignore_ascii_case(app.trim()) {
        return None;
    }
    let (a, t) = w.split_once(" - ")?;
    let (a, t) = (a.trim(), t.trim());
    (!a.is_empty() && !t.is_empty()).then(|| (a.to_string(), t.to_string()))
}

/// The title of a visible top-level window of the program behind a media session, found by its app ID: the program's
/// file name or one of its folders (app ID "UMP" for C:\Users\...\Programs\UMP\Rewind.exe).
fn player_window_title(aumid: &str) -> Option<String> {
    use windows::Win32::Foundation::{CloseHandle, HWND, LPARAM};
    use windows::Win32::System::Threading::{OpenProcess, QueryFullProcessImageNameW, PROCESS_NAME_WIN32, PROCESS_QUERY_LIMITED_INFORMATION};
    use windows::Win32::UI::WindowsAndMessaging::{EnumWindows, GetWindowTextW, GetWindowThreadProcessId, IsWindowVisible};
    let key = aumid.rsplit([char::from(92u8), '!']).next().unwrap_or("").trim_end_matches(".exe").to_lowercase();
    if key.is_empty() {
        return None;
    }
    struct Find {
        key: String,
        out: Option<String>,
    }
    unsafe extern "system" fn each(h: HWND, l: LPARAM) -> windows::core::BOOL {
        let f = unsafe { &mut *(l.0 as *mut Find) };
        if !unsafe { IsWindowVisible(h) }.as_bool() {
            return true.into();
        }
        let mut text = [0u16; 512];
        let n = unsafe { GetWindowTextW(h, &mut text) };
        if n <= 0 {
            return true.into();
        }
        let mut pid = 0u32;
        unsafe { GetWindowThreadProcessId(h, Some(&mut pid)) };
        let Ok(p) = (unsafe { OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, false, pid) }) else { return true.into() };
        let mut path = [0u16; 1024];
        let mut len = path.len() as u32;
        let ok = unsafe { QueryFullProcessImageNameW(p, PROCESS_NAME_WIN32, windows::core::PWSTR(path.as_mut_ptr()), &mut len) }.is_ok();
        let _ = unsafe { CloseHandle(p) };
        if ok {
            let path = String::from_utf16_lossy(&path[..len as usize]).to_lowercase();
            if path.split(char::from(92u8)).any(|seg| seg == f.key || seg.trim_end_matches(".exe") == f.key) {
                f.out = Some(String::from_utf16_lossy(&text[..n as usize]));
                return false.into();
            }
        }
        true.into()
    }
    let mut f = Find { key, out: None };
    let _ = unsafe { EnumWindows(Some(each), LPARAM(&mut f as *mut Find as isize)) };
    f.out
}

/// A visible window of a known music player, as (program name, window title), when Windows has no media session.
fn known_player_window() -> Option<(String, String)> {
    use windows::Win32::Foundation::{CloseHandle, HWND, LPARAM};
    use windows::Win32::System::Threading::{OpenProcess, QueryFullProcessImageNameW, PROCESS_NAME_WIN32, PROCESS_QUERY_LIMITED_INFORMATION};
    use windows::Win32::UI::WindowsAndMessaging::{EnumWindows, GetWindowTextW, GetWindowThreadProcessId, IsWindowVisible};
    const PLAYERS: [&str; 7] = ["spotify", "rewind", "vlc", "foobar2000", "aimp", "musicbee", "tidal"];
    unsafe extern "system" fn each(h: HWND, l: LPARAM) -> windows::core::BOOL {
        let out = unsafe { &mut *(l.0 as *mut Option<(String, String)>) };
        if !unsafe { IsWindowVisible(h) }.as_bool() {
            return true.into();
        }
        let mut text = [0u16; 512];
        let n = unsafe { GetWindowTextW(h, &mut text) };
        if n <= 0 {
            return true.into();
        }
        let title = String::from_utf16_lossy(&text[..n as usize]);
        if !title.contains(" - ") {
            return true.into();
        }
        let mut pid = 0u32;
        unsafe { GetWindowThreadProcessId(h, Some(&mut pid)) };
        let Ok(p) = (unsafe { OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, false, pid) }) else { return true.into() };
        let mut path = [0u16; 1024];
        let mut len = path.len() as u32;
        let ok = unsafe { QueryFullProcessImageNameW(p, PROCESS_NAME_WIN32, windows::core::PWSTR(path.as_mut_ptr()), &mut len) }.is_ok();
        let _ = unsafe { CloseHandle(p) };
        if ok {
            let path = String::from_utf16_lossy(&path[..len as usize]).to_lowercase();
            let exe = path.rsplit(char::from(92u8)).next().unwrap_or("").trim_end_matches(".exe").to_string();
            if PLAYERS.contains(&exe.as_str()) {
                *out = Some((exe, title));
                return false.into();
            }
        }
        true.into()
    }
    let mut out: Option<(String, String)> = None;
    let _ = unsafe { EnumWindows(Some(each), LPARAM(&mut out as *mut _ as isize)) };
    out
}

fn run_transport(sess: &Session, t: Transport) -> windows::core::Result<bool> {
    let op = match t {
        Transport::Play => sess.TryPlayAsync()?,
        Transport::Pause => sess.TryPauseAsync()?,
        Transport::Toggle => sess.TryTogglePlayPauseAsync()?,
        Transport::Next => sess.TrySkipNextAsync()?,
        Transport::Previous => sess.TrySkipPreviousAsync()?,
    };
    op.join()
}

pub fn spawn_media(shared: Arc<Shared>, poll_ms: f64) -> Sender<Transport> {
    let (tx, rx) = mpsc::channel();
    std::thread::Builder::new().name("ls-media".into()).spawn(move || media_thread(shared, rx, poll_ms)).expect("spawn media thread");
    tx
}

fn media_thread(shared: Arc<Shared>, rx: Receiver<Transport>, poll_ms: f64) {
    let _ = wasapi::initialize_mta();
    let poll = Duration::from_secs_f64(poll_ms.max(20.0) / 1000.0);
    let mut mgr: Option<SessionManager> = None;
    let mut track_changed_at = Instant::now() - ARTWORK_SETTLE;
    loop {
        if mgr.is_none() {
            mgr = SessionManager::RequestAsync().and_then(|op| op.join()).map_err(|e| log::warn!("media session manager: {e}")).ok();
        }
        let sess = mgr.as_ref().and_then(|m| m.GetCurrentSession().ok());
        match &sess {
            Some(sess) => {
                let prev = shared.live_media.lock().unwrap().state.clone();
                let settling = track_changed_at.elapsed() < ARTWORK_SETTLE;
                let t0 = Instant::now();
                match read_session(sess, &prev, settling) {
                    Ok(st) => {
                        if !st.same_track(&prev) {
                            log::debug!("media: new track {:?} (read took {:?})", st.title, t0.elapsed());
                            track_changed_at = Instant::now();
                        }
                        shared.live_media.lock().unwrap().update(st);
                    }
                    Err(e) => {
                        // a dead link to Windows' media service (the player or the service restarted: "The RPC server is
                        // unavailable"): drop it and ask for a new one on the next poll, instead of failing until Station restarts
                        log::warn!("media read: {e}; reconnecting");
                        mgr = None;
                    }
                }
            }
            None => {
                // No media session (owner, 27 Nov: Spotify was playing but published none): a known player's window
                // title, "Artist - Title", is the next best source; without one, nothing is known
                let st = known_player_window().map(|(app, w)| split_track(&w, "", &app).map(|(artist, title)| MediaState {
                    available: true, app, title, artist, playing: true, kind: "music".into(), title_from: "window".into(), ..Default::default() })).flatten();
                let mut slot = shared.live_media.lock().unwrap();
                match st {
                    Some(st) => { if !st.same_track(&slot.state) || !slot.state.available { slot.update(st); } }
                    None => { if slot.state.available { slot.update(MediaState::default()); } }
                }
            }
        }
        match rx.recv_timeout(poll) {
            Ok(t) => {
                if let Some(sess) = &sess {
                    let t0 = Instant::now();
                    let r = run_transport(sess, t);
                    log::debug!("transport {t:?} returned after {:?}", t0.elapsed());
                    if let Err(e) = r {
                        log::warn!("transport {t:?}: {e}");
                    }
                }
            }
            Err(RecvTimeoutError::Timeout) => {}
            Err(RecvTimeoutError::Disconnected) => return,
        }
    }
}
