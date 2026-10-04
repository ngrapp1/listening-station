// Client side of the parameter registry. Shaders and CSS read values only
// from here: shaders through a generated uniform struct, CSS through custom
// properties. Neither contains its own tunable numbers.

import type { ParamDef, ParamValue, Registry } from "./types";

const ARCMIN_TO_RAD = Math.PI / (180 * 60);
const INCH_M = 0.0254;
/// Reference height for parameters given in "px@2160".
export const REF_HEIGHT_PX = 2160;

export const shaderName = (id: string) => id.replace(/\./g, "_");
export const cssName = (id: string) => `--p-${id.replace(/[._]/g, "-")}`;

export class Params {
  readonly defs: ParamDef[];
  private byId = new Map<string, ParamDef>();
  values: Record<string, ParamValue>;
  /// Bumped on every change, so renderers know to re-upload uniforms.
  version = 0;

  constructor(reg: Registry, values: Record<string, ParamValue>) {
    this.defs = reg.params;
    for (const d of reg.params) this.byId.set(d.id, d);
    this.values = { ...values };
  }

  def(id: string) {
    return this.byId.get(id);
  }

  set(changes: Record<string, ParamValue>) {
    Object.assign(this.values, changes);
    this.version++;
  }

  /// Numeric view of any parameter: bools are 0/1, numeric enums their value,
  /// other enums their option index.
  num(id: string): number {
    const v = this.values[id];
    const d = this.byId.get(id);
    if (typeof v === "number") return v;
    if (typeof v === "boolean") return v ? 1 : 0;
    if (d?.type === "enum" && typeof v === "string") {
      const n = Number(v);
      return Number.isFinite(n) ? n : Math.max(0, d.options?.indexOf(v) ?? 0);
    }
    return 0;
  }

  /// Parameters visible to a face's shaders, in registry order.
  shaderParams(face: string): ParamDef[] {
    return this.defs.filter((d) => d.scope === "global" || d.scope === face);
  }

  wgslStruct(face: string): string {
    const fields = this.shaderParams(face).map((d) => `  ${shaderName(d.id)}: f32,`);
    return `struct Params {\n${fields.join("\n")}\n};\n`;
  }

  glslUniforms(face: string): string {
    return this.shaderParams(face).map((d) => `uniform float p_${shaderName(d.id)};`).join("\n") + "\n";
  }

  /// Fill a uniform buffer laid out like `wgslStruct` (all f32, packed).
  pack(face: string, out: Float32Array) {
    this.shaderParams(face).forEach((d, i) => (out[i] = this.num(d.id)));
  }

  /// Physical CSS-pixel size of a visual angle on the configured display.
  private arcminToCssPx(arcmin: number, viewportH: number): number {
    const d = this.num("scale.viewing_distance_m");
    const diag = this.num("scale.display_diagonal_in") * INCH_M;
    const aspect = this.num("scale.display_aspect");
    const heightM = diag / Math.sqrt(1 + aspect * aspect);
    const sizeM = 2 * d * Math.tan((arcmin * ARCMIN_TO_RAD) / 2);
    return (sizeM / heightM) * viewportH;
  }

  /// Push every value to CSS custom properties, plus the derived type sizes
  /// and colours (PLAN.md §3 rule 4: sizes derive from viewing distance).
  applyCss(root: HTMLElement, viewportH: number) {
    const s = root.style;
    for (const d of this.defs) {
      const v = this.values[d.id];
      s.setProperty(cssName(d.id), typeof v === "boolean" ? (v ? "1" : "0") : String(v));
    }
    const capRatio = this.num("type.cap_ratio");
    const font = (arcmin: number) => `${(this.arcminToCssPx(arcmin, viewportH) / capRatio).toFixed(3)}px`;
    s.setProperty("--t-title", font(this.num("type.title_arcmin")));
    s.setProperty("--t-body", font(this.num("type.body_arcmin")));
    s.setProperty("--t-engraved", font(this.num("type.engraved_arcmin")));
    s.setProperty("--u", `${(viewportH / REF_HEIGHT_PX).toFixed(5)}px`);
    s.setProperty("--margin", `${(this.num("scale.margin") * viewportH).toFixed(3)}px`);
    const grey = (l: number) => `color(srgb-linear ${l} ${l} ${l})`;
    s.setProperty("--c-primary", grey(this.num("type.luma_primary")));
    s.setProperty("--c-secondary", grey(this.num("type.luma_secondary")));
    s.setProperty("--c-engraved", grey(this.num("type.luma_engraved")));
  }
}
