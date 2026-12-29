/** Suppress accidental reloads only when launched as an installed app. */
export function installed() {
  return window.matchMedia?.("(display-mode: standalone)").matches ||
    (navigator as Navigator & { standalone?: boolean }).standalone === true;
}

export function guardRefresh(event: KeyboardEvent) {
  if (event.altKey || event.shiftKey || event.isComposing || !installed()) return;
  if (event.key === "F5" || ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "r")) {
    event.preventDefault();
  }
}
