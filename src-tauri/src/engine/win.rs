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
    };
    st.artwork = if fetch_art || !st.same_track(prev) { read_artwork(&props) } else { prev.artwork.clone() };
    Ok(st)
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
                    Err(e) => log::warn!("media read: {e}"),
                }
            }
            None => {
                let mut slot = shared.live_media.lock().unwrap();
                if slot.state.available {
                    slot.update(MediaState::default());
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
