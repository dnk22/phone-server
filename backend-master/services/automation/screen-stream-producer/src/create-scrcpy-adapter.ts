import {
  createMockScrcpyAdapter,
  type ScrcpyAdapter,
} from "./scrcpy-adapter.js";
import { RealScrcpyAdapter } from "./real-scrcpy-adapter.js";

export function createScrcpyAdapter(): ScrcpyAdapter {
  return process.env.SCREEN_STREAM_PRODUCER_ADAPTER === "mock"
    ? createMockScrcpyAdapter()
    : new RealScrcpyAdapter();
}
