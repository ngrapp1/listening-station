// The disc's recorded band as a real-time material (three.js TSL, WebGPU).
//
// A disc is a reflection grating: tracks at pitch d (1.6 µm on MiniDisc and
// CD) diffract the light, and the wavelength that reaches the eye satisfies
//   d · |(L + V) · r̂| = m λ
// where r̂ points along the radius (across the tracks), L is the direction
// to the light and V to the viewer. The lobe is narrow along the track
// direction t̂ (the half vector must lie across the tracks), which draws the
// familiar rainbow spokes. Wavelength to colour: Zucconi's six-bump fit.
//
// A pressed album carries pits only as far as the music runs, so the band
// ends at the radius the album's length reaches, and each track gap shows
// as a faint ring (design/media/edition_masks.py computes the same radii).

import * as THREE from "three/webgpu";
import { Fn, uniform, vec3, float, positionWorld, cameraPosition, normalize, dot, cross, abs, exp, saturate, length, max, mix } from "three/tsl";

const spectrum = Fn(([lambda]) => {
  const w = vec3(lambda.sub(400).div(300));
  const c1 = vec3(3.54585104, 2.93225262, 2.41593945), x1 = vec3(0.69549072, 0.49228336, 0.2769988), y1 = vec3(0.02312639, 0.15225084, 0.52607955);
  const c2 = vec3(3.9030714, 3.21182957, 3.96587128), x2 = vec3(0.11748627, 0.86755042, 0.6607786), y2 = vec3(0.8489713, 0.88445281, 0.73949448);
  const a = c1.mul(w.sub(x1)), b = c2.mul(w.sub(x2));
  return saturate(vec3(1).sub(a.mul(a)).sub(y1)).add(saturate(vec3(1).sub(b.mul(b)).sub(y2)));
});

// Programme radius for a time, on a disc whose programme runs from r0 to r1
// over `full` seconds (area grows linearly with time).
export function radiusAt(seconds, r0 = 15.4, r1 = 30.8, full = 80 * 60) {
  return Math.sqrt(r0 * r0 + (r1 * r1 - r0 * r0) * Math.min(1, seconds / full));
}

export function gratingMaterial({ tracks = [], pitchNm = 1600, strength = 6, lobe = 12 } = {}) {
  const centre = uniform(new THREE.Vector3());
  const axis = uniform(new THREE.Vector3(0, 1, 0));
  const light = uniform(new THREE.Vector3(0, 1, 0));
  const lightPower = uniform(1);
  const total = tracks.reduce((a, b) => a + b, 0);
  const bandEnd = total ? radiusAt(total) * 0.001 : 1;
  let acc = 0;
  const gaps = tracks.slice(0, -1).map((s) => radiusAt((acc += s)) * 0.001);

  const m = new THREE.MeshPhysicalNodeMaterial({ color: 0xc9cbd0, metalness: 1, roughness: 0.14 });
  const geom = () => {
    const d = positionWorld.sub(centre);
    const radial = d.sub(axis.mul(dot(d, axis)));
    const r = length(radial);
    return { r, rh: radial.div(max(r, 1e-6)) };
  };
  const band = Fn(() => {
    const { r } = geom();
    let b = saturate(float(bandEnd).sub(r).div(0.00015));
    for (const g of gaps) { const u = r.sub(g).div(0.00005); b = b.mul(float(1).sub(exp(u.mul(u).negate()).mul(0.55))); }
    return b;
  });
  m.emissiveNode = Fn(() => {
    const { rh } = geom();
    const t = cross(axis, rh);
    const V = normalize(cameraPosition.sub(positionWorld));
    const s = abs(dot(light.add(V), rh));
    const H = normalize(light.add(V));
    const ht = dot(H, t);
    const w = exp(ht.mul(ht).mul(-lobe));
    const col = spectrum(s.mul(pitchNm)).add(spectrum(s.mul(pitchNm / 2)).mul(0.5)).add(spectrum(s.mul(pitchNm / 3)).mul(0.25));
    return col.mul(w).mul(band()).mul(strength).mul(lightPower);
  })();
  // Pits scatter a little: the band is a touch rougher than the mirror beyond it.
  m.roughnessNode = mix(float(0.06), float(0.16), band());
  m.userData.grating = { centre, axis, light, lightPower, bandEnd, gaps };
  return m;
}
