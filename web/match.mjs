// The C++ matcher in a browser. Both patches are 130 x 130 brightness values, row by row.
export const CUT = 130;
export const SIDE = 41; // the score map is 41 x 41, centered on the best shift

export async function loadMatcher(bytes) {
  const { instance } = await WebAssembly.instantiate(bytes, {});
  const core = instance.exports;
  core._initialize();
  const view = (at, length) => new Float32Array(core.memory.buffer, at, length);

  return {
    match(a, b) {
      if (a.length !== CUT * CUT || b.length !== CUT * CUT) throw new RangeError("a patch must be 130 x 130");
      view(core.street_room_a(), a.length).set(a);
      view(core.street_room_b(), b.length).set(b);
      const [east, south, ratio, ...score] = view(core.street_match_room(), 3 + SIDE * SIDE);
      return { east, south, ratio, score: Float32Array.from(score) }; // ratio 0: blank, nothing measured
    },
    memoryBytes: () => core.memory.buffer.byteLength,
  };
}
