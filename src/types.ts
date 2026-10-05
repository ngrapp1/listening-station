export type ParamValue = number | boolean | string;

export interface ParamDef {
  id: string;
  label: string;
  group: string;
  scope: string;
  type: "float" | "int" | "bool" | "enum";
  min?: number;
  max?: number;
  step?: number;
  options?: string[];
  default: ParamValue;
  unit: string;
  preset: boolean;
}

export interface Registry {
  groups: { id: string; label: string }[];
  params: ParamDef[];
}

export interface Artwork {
  mime: string;
  b64: string;
  hash: number;
}

export interface MediaState {
  available: boolean;
  app: string;
  title: string;
  artist: string;
  album: string;
  duration_s: number;
  position_s: number;
  playing: boolean;
  artwork: Artwork | null;
}

export interface Level {
  rms_dbfs: [number, number];
  peak_dbfs: [number, number];
}

export interface Frame {
  seq: number;
  clock_s: number;
  level: Level;
  position_s: number;
  playing: boolean;
  /// Recent stereo samples for the scope, interleaved L, R.
  scope: number[];
}

export interface EngineStatus {
  source_kind: string;
  source_label: string;
  format: { device: string; sample_rate: number; device_bits: number | null; mix_channels: number; locked: boolean };
  error: string | null;
  recording: { elapsed_s: number; total_s: number } | null;
  last_capture: string | null;
  endpoint_volume: number | null;
  endpoint_volume_db: number | null;
  endpoint_mute: boolean | null;
  volume_compensation_db: number | null;
}

export interface AppState {
  face: string;
  engine: EngineStatus;
  lan: { enabled: boolean; url: string | null };
  latency: { seq: number; ms: number; frames: number } | null;
  [k: string]: unknown;
}

export interface Bootstrap {
  registry: Registry;
  values: Record<string, ParamValue>;
  face: string;
  faces: string[];
  media: MediaState;
  state: AppState;
}

export type OutEvent =
  | ({ type: "frame" } & Frame)
  | { type: "media"; media: MediaState }
  | { type: "params"; seq: number; values: Record<string, ParamValue> }
  | { type: "state"; state: AppState }
  | { type: "capture"; name: string };
