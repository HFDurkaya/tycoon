import type { CapacitorConfig } from '@capacitor/cli';

const config: CapacitorConfig = {
  appId: 'io.github.hfdurkaya.tycoon',
  appName: 'Tycoon',
  webDir: 'dist-app',
  backgroundColor: '#0b0618',
  // The page itself comes from the phone. Plain http lets it also reach a game on the home network, which has no https.
  server: { androidScheme: 'http' },
  android: { minWebViewVersion: 111 },
  plugins: { SystemBars: { hidden: true, initialViewportFitValueHint: 'cover' } },
};
export default config;
