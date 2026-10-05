// What main.ts needs from a face.

import type { AppState, Frame, MediaState } from "../types";

export interface Face {
  /// Registry scope and engine face name.
  readonly name: string;
  /// Instrument faces have no GLSL twin (owner decision, docs/phase-1-plan.md).
  readonly webgpuOnly: boolean;
  diagText: string;
  onFrame(f: Frame): void;
  onMedia(m: MediaState): void;
  onState(s: AppState): void;
  /// Advance simulated bodies; returns the shader's dynamic inputs.
  tick(frameDt: number): number[];
  /// Place HTML annotation that must line up with shader geometry.
  layout(viewW: number, viewH: number): void;
  /// Remove the face's HTML.
  dispose(): void;
  /// Album artwork decoded for the GPU (null: none), for faces that derive
  /// colour from it.
  onArtwork?(img: ImageBitmap | null): void;
  /// Measured state for acceptance checks, reported with the frame statistics.
  report?(): unknown;
}
