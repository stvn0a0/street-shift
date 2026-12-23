// Reads the page's files, from the server or from inside the page when it is the one-file preview.
const PACKED = (globalThis as { PACKED?: Record<string, string> }).PACKED;

export async function read(name: string): Promise<ArrayBuffer> {
  if (PACKED) return Uint8Array.from(atob(PACKED[name]), (c) => c.charCodeAt(0)).buffer;
  const answer = await fetch(name);
  if (!answer.ok) throw new Error(`${name}: ${answer.status}`);
  return answer.arrayBuffer();
}

export async function readJson<T>(name: string): Promise<T> {
  return JSON.parse(new TextDecoder().decode(await read(name)));
}

export function by<T extends Element>(id: string): T {
  return document.getElementById(id) as unknown as T;
}
