// Builds the Android app: npm run app. Needs a Java 21 JDK and the Android SDK.
import { spawnSync } from 'node:child_process';
import { copyFileSync, existsSync, statSync } from 'node:fs';
import { homedir } from 'node:os';
import { join } from 'node:path';

const root = join(import.meta.dirname, '..'), windows = process.platform === 'win32';
const env: NodeJS.ProcessEnv = { ...process.env, CAP_TELEMETRY_DISABLED: '1' };

function run(command: string, args: string[], cwd = root) {
  // Windows starts .cmd and .bat files only through a shell.
  const { status, error } = spawnSync(command, args, { cwd, env, stdio: 'inherit', shell: windows });
  if (error || status) { console.error(`\n  The app was not built: ${[command, ...args].join(' ')} failed.\n`); process.exit(1); }
}
function need(ok: boolean, what: string) {
  if (!ok) { console.error(`\n  ${what}\n  The README lists what the app needs.\n`); process.exit(1); }
}

const java = env.JAVA_HOME ? join(env.JAVA_HOME, 'bin', 'java') : 'java';
const version = /version "(\d+)/.exec(spawnSync(java, ['-version'], { encoding: 'utf8' }).stderr ?? '')?.[1];
need(Number(version) >= 21, version ? `Java ${version} is too old: version 21 is needed.` : 'Java 21 was not found.');
env.ANDROID_HOME ??= join(homedir(), ...(windows ? ['AppData', 'Local', 'Android', 'Sdk'] : process.platform === 'darwin' ? ['Library', 'Android', 'sdk'] : ['Android', 'Sdk']));
need(existsSync(env.ANDROID_HOME), `The Android SDK was not found in ${env.ANDROID_HOME}. Set ANDROID_HOME if it is somewhere else.`);

run('npx', ['vite', 'build', '--mode', 'app']);
run('npx', ['cap', 'sync', 'android']);
run(windows ? 'gradlew.bat' : './gradlew', ['assembleRelease', '--console=plain', '-q'], join(root, 'android'));
const apk = join(root, 'tycoon.apk');
copyFileSync(join(root, 'android', 'app', 'build', 'outputs', 'apk', 'release', 'app-release.apk'), apk);
console.log(`\n  The app is ready: ${apk} (${(statSync(apk).size / 1e6).toFixed(0)} MB)\n`);
