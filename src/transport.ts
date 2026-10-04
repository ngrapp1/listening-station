// How the face talks to the engine.
//
// Inside the Tauri app, frames and state arrive as Tauri events (PLAN.md §2)
// and commands go through `invoke`. In a plain browser tab (development preview
// against `ls-tool headless`), the same messages travel over the WebSocket.

import type { Bootstrap, OutEvent } from "./types";

export interface Transport {
  readonly kind: "tauri" | "websocket";
  boot(): Promise<Bootstrap>;
  onEvent(handler: (ev: OutEvent) => void): void;
  cmd(c: Record<string, unknown>): Promise<unknown>;
}

class TauriTransport implements Transport {
  readonly kind = "tauri" as const;
  private handlers: ((ev: OutEvent) => void)[] = [];

  async boot(): Promise<Bootstrap> {
    const { listen } = await import("@tauri-apps/api/event");
    await listen<OutEvent>("ls", (e) => this.handlers.forEach((h) => h(e.payload)));
    return (await this.cmd({ cmd: "bootstrap" })) as Bootstrap;
  }

  onEvent(handler: (ev: OutEvent) => void) {
    this.handlers.push(handler);
  }

  async cmd(c: Record<string, unknown>): Promise<unknown> {
    const { invoke } = await import("@tauri-apps/api/core");
    return invoke("command", { cmd: c });
  }
}

class WsTransport implements Transport {
  readonly kind = "websocket" as const;
  private handlers: ((ev: OutEvent) => void)[] = [];
  private ws?: WebSocket;
  private nextId = 1;
  private waiting = new Map<number, (v: { ok: boolean; result?: unknown; error?: string }) => void>();
  private booted = false;

  private emit(ev: OutEvent) {
    this.handlers.forEach((h) => h(ev));
  }

  boot(): Promise<Bootstrap> {
    return new Promise((resolve) => {
      const connect = () => {
        const proto = location.protocol === "https:" ? "wss:" : "ws:";
        const ws = new WebSocket(`${proto}//${location.host}/ws?frames=1`);
        this.ws = ws;
        ws.onmessage = (m) => {
          const msg = JSON.parse(m.data);
          if (msg.type === "hello") {
            // After a reconnect (engine restarted), re-apply everything the
            // bootstrap carries as ordinary events.
            if (this.booted) {
              const b = msg.bootstrap as Bootstrap;
              this.emit({ type: "params", seq: 0, values: b.values });
              this.emit({ type: "media", media: b.media });
              this.emit({ type: "state", state: b.state });
            }
            this.booted = true;
            resolve(msg.bootstrap);
          }
          else if (msg.type === "reply") this.waiting.get(msg.req)?.(msg), this.waiting.delete(msg.req);
          else this.emit(msg);
        };
        // Always ready: reconnect quietly if the engine restarts.
        ws.onclose = () => setTimeout(connect, 1000);
      };
      connect();
    });
  }

  onEvent(handler: (ev: OutEvent) => void) {
    this.handlers.push(handler);
  }

  cmd(c: Record<string, unknown>): Promise<unknown> {
    return new Promise((resolve, reject) => {
      const id = this.nextId++;
      this.waiting.set(id, (r) => (r.ok ? resolve(r.result) : reject(new Error(r.error))));
      this.ws?.send(JSON.stringify({ ...c, req: id }));
    });
  }
}

export function makeTransport(): Transport {
  return "__TAURI_INTERNALS__" in window ? new TauriTransport() : new WsTransport();
}
