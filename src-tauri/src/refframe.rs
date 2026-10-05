//! Reference frames (PLAN.md §3b): a full-resolution screenshot of the face
//! with the active look embedded as an iTXt chunk, so the look can be restored
//! exactly from the image.

use std::fs;
use std::path::Path;

pub const KEYWORD: &str = "listening-station-look";

pub fn write_png_with_meta(path: &Path, rgba: &[u8], w: u32, h: u32, meta: &str) -> Result<(), String> {
    if let Some(p) = path.parent() {
        fs::create_dir_all(p).map_err(|e| e.to_string())?;
    }
    let f = fs::File::create(path).map_err(|e| e.to_string())?;
    let mut enc = png::Encoder::new(std::io::BufWriter::new(f), w, h);
    enc.set_color(png::ColorType::Rgba);
    enc.set_depth(png::BitDepth::Eight);
    enc.add_itxt_chunk(KEYWORD.into(), meta.into()).map_err(|e| e.to_string())?;
    let mut wr = enc.write_header().map_err(|e| e.to_string())?;
    wr.write_image_data(rgba).map_err(|e| e.to_string())?;
    wr.finish().map_err(|e| e.to_string())
}

/// Decode a PNG (as a browser canvas encodes it) to 8-bit RGBA.
pub fn decode_rgba8(bytes: &[u8]) -> Result<(Vec<u8>, u32, u32), String> {
    let mut dec = png::Decoder::new(std::io::Cursor::new(bytes));
    dec.set_transformations(png::Transformations::EXPAND | png::Transformations::STRIP_16 | png::Transformations::ALPHA);
    let mut reader = dec.read_info().map_err(|e| e.to_string())?;
    let mut buf = vec![0; reader.output_buffer_size().ok_or("png too large")?];
    let info = reader.next_frame(&mut buf).map_err(|e| e.to_string())?;
    buf.truncate(info.buffer_size());
    match info.color_type {
        png::ColorType::Rgba => Ok((buf, info.width, info.height)),
        png::ColorType::Rgb => Ok((buf.chunks_exact(3).flat_map(|p| [p[0], p[1], p[2], 255]).collect(), info.width, info.height)),
        other => Err(format!("unexpected png colour type {other:?}")),
    }
}

pub fn read_meta(path: &Path) -> Result<String, String> {
    let f = fs::File::open(path).map_err(|e| format!("{}: {e}", path.display()))?;
    let dec = png::Decoder::new(std::io::BufReader::new(f));
    let reader = dec.read_info().map_err(|e| e.to_string())?;
    let info = reader.info();
    for t in &info.utf8_text {
        if t.keyword == KEYWORD {
            return t.get_text().map_err(|e| e.to_string());
        }
    }
    Err(format!("{} has no embedded look", path.display()))
}

/// Capture the screen area `rect` (x, y, w, h in physical pixels) of the
/// monitor that contains its centre.
pub fn capture_rect(path: &Path, rect: Option<(i32, i32, u32, u32)>, meta: &str) -> Result<(), String> {
    let mon = match rect {
        Some((x, y, w, h)) => xcap::Monitor::from_point(x + w as i32 / 2, y + h as i32 / 2),
        None => xcap::Monitor::all().and_then(|m| m.into_iter().next().ok_or(xcap::XCapError::new("no monitor"))),
    }
    .map_err(|e| e.to_string())?;
    let img = match rect {
        Some((x, y, w, h)) => {
            let mx = mon.x().map_err(|e| e.to_string())?;
            let my = mon.y().map_err(|e| e.to_string())?;
            mon.capture_region((x - mx).max(0) as u32, (y - my).max(0) as u32, w, h)
        }
        None => mon.capture_image(),
    }
    .map_err(|e| e.to_string())?;
    write_png_with_meta(path, img.as_raw(), img.width(), img.height(), meta)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn meta_roundtrip() {
        let p = std::env::temp_dir().join(format!("ls-ref-{}.png", std::process::id()));
        let meta = r#"{"values":{"ground.luma":0.02},"unit":"×"}"#;
        write_png_with_meta(&p, &[10, 20, 30, 255].repeat(4), 2, 2, meta).unwrap();
        assert_eq!(read_meta(&p).unwrap(), meta);
        let _ = fs::remove_file(p);
    }
}
