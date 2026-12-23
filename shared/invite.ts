/** Where a game is: the address of its server, and the room if the link names one. */
export interface Invite { server: string; room: string | null }

/**
 * Finds an invite in what someone pasted or opened: the link itself, a chat message
 * around it, or the app's own tycoon://join?link=... Null if there is none.
 */
export function parseInvite(text: string): Invite | null {
  const own = /^tycoon:\/\/join\/?\?link=([^&#\s]+)/i.exec(text.trim());
  if (own) try { text = decodeURIComponent(own[1]); } catch { return null; }
  // People also leave out the https://.
  const found = /https?:\/\/[^\s<>"']+/i.exec(text)?.[0] ?? (/^[a-z0-9-]+(\.[a-z0-9-]+)+(:\d+)?([/?]\S*)?$/i.test(text.trim()) ? `https://${text.trim()}` : null);
  if (!found) return null;
  let url: URL;
  try { url = new URL(found); } catch { return null; }
  const room = /^[a-z]{5}(?![a-z])/i.exec(url.searchParams.get('room') ?? '')?.[0].toUpperCase() ?? null;
  return { server: url.origin, room };
}
