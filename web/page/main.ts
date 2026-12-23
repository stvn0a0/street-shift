import { by } from "./files.ts";
import { startMap } from "./map.ts";
import { drawErrors, startPatches } from "./patches.ts";

startPatches().catch(() => { by("status").textContent = "The patches didn't load. Reload the page to try again."; });
drawErrors().catch(() => { by("errors").closest("figure")!.remove(); });

const near = new IntersectionObserver((seen) => {
  if (!seen.some((s) => s.isIntersecting)) return;
  near.disconnect();
  startMap().catch(() => { by("reading").textContent = "The map didn't load. Reload the page to try again."; });
}, { rootMargin: "300px" });
near.observe(by("map"));
