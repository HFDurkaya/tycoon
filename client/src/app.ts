// What only the phone app has: links that open it, and the back button.
// `vite build --mode app` makes that version; web pages leave all of this out.
import { App } from '@capacitor/app';

/** Calls back with the link that started the app, and with every one opened later. */
export async function onLink(open: (link: string) => void) {
  // The link that started the app can arrive both ways.
  let last = '', at = 0;
  const once = (link?: string) => {
    if (!link || (link === last && Date.now() - at < 3000)) return;
    last = link; at = Date.now();
    open(link);
  };
  await App.addListener('appUrlOpen', (e) => once(e.url));
  once((await App.getLaunchUrl())?.url);
}

/** The back button closes whatever is open. If nothing is, the app steps aside and the game stays. */
export function onBack(close: () => boolean) {
  void App.addListener('backButton', () => { if (!close()) void App.minimizeApp(); });
}
