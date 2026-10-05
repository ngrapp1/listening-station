// The instrument faces (PLAN.md §4: Cover, later Sleeve and Lathe). The
// object is drawn in the shader; HTML carries only annotation.
// Milestone 1: static instrument, artwork as the label, no motion yet.

import "./instrument.css";
import type { Params } from "../../params";
import type { AppState, Frame, MediaState } from "../../types";
import type { Face } from "../face";

export class InstrumentFace implements Face {
  readonly webgpuOnly = true;
  private root: HTMLElement;
  private diag: HTMLElement;
  diagText = "";

  constructor(
    readonly name: string,
    host: HTMLElement,
    private params: Params,
  ) {
    this.root = document.createElement("div");
    this.root.className = "face-instrument";
    this.diag = document.createElement("div");
    this.diag.className = "diag";
    this.root.appendChild(this.diag);
    host.appendChild(this.root);
  }

  dispose() {
    this.root.remove();
  }

  onFrame(_f: Frame) {}

  onMedia(_m: MediaState) {}

  onState(_s: AppState) {}

  tick(_frameDt: number): number[] {
    this.diag.textContent = this.params.num("system.show_diagnostics") ? this.diagText : "";
    return [];
  }

  layout(_viewW: number, _viewH: number) {}
}
