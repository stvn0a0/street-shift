// Numbers to sentences. The same words are used on the first screen and on the map.
type Way = "north-south" | "east-west";

function side(meters: number, way: Way): string {
  const size = Math.abs(meters).toFixed(1);
  if (size === "0.0") return "0.0 m";
  const [plus, minus] = way === "north-south" ? ["south", "north"] : ["east", "west"];
  return `${size} m ${meters > 0 ? plus : minus}`;
}

export function moved(meters: number, bar: number, way: Way = "north-south"): string {
  const maybeStill = Math.abs(meters) <= bar ? ", so it may not have moved" : "";
  return `${side(meters, way)}, give or take ${bar.toFixed(1)}${maybeStill}`;
}

export function survey(meters: number): string {
  return side(meters, "north-south");
}

const REASONS: Record<string, string> = {
  alike: "two positions match almost equally well",
  neighbors: "the ground right around it gives different answers",
  blank: "there is too little to see here",
  far: "the best match is farther away than the tool can follow",
  unsure: "the tool isn't confident here",
};

export function reason(state: string): string {
  return state in REASONS ? `Cannot tell: ${REASONS[state]}` : "Not measured here";
}

export function verdict(inside: boolean): string {
  return inside ? "inside the error bar" : "outside the error bar";
}
