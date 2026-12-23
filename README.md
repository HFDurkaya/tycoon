# Tycoon

The Tycoon card game (Daifugō) from Persona 5 Royal, in 3D, for up to four
friends, in the browser or as an Android app. Bots fill empty seats and cover for anyone who drops out.

It comes in five themes: **Neon** (the default), **Dunes**, **Heist**, **Casino**
and **Pastel**. Pick one on the start page, or with the Theme button during a game.
It changes only your own screen, and the browser remembers it.

![A game in the Pastel theme](docs/pastel.webp)

| Neon | Dunes |
| --- | --- |
| ![Neon theme](docs/neon.webp) | ![Dunes theme](docs/dunes.webp) |
| **Heist** | **Casino** |
| ![Heist theme](docs/heist.webp) | ![Casino theme](docs/casino.webp) |

![The game on phones, in four of the themes](docs/phone.webp)

## Get it

You need [Node.js](https://nodejs.org/en/download) 22.18 or newer, and git.

    git clone https://github.com/HFDurkaya/tycoon.git
    cd tycoon
    npm install

## Play on your own computer

    npm start

Open http://localhost:8080, press **Create a room** and then **Start with 3 bots**.
Ctrl+C in the terminal stops the game.

## Play with friends

One of you serves the game. The others only need a browser, on a computer or a phone,
or the Android app below.

1. Install [cloudflared](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/downloads/),
   which makes the public link. It is free and needs no account.
2. Start the game with a link:

       npm run share

   On Linux and macOS `./play.sh` does the same, and runs `npm install` the first time.
3. Wait until the terminal says **Send this link to your friends**.
4. Open http://localhost:8080 yourself, press **Create a room**, then **Copy link**, and
   send that. Friends type a name and press **Join**.
5. Press **Start** when everyone is in. Bots take the empty seats.

Good to know:

- The computer has to stay on and the terminal open while you play.
- Anyone with the link can open the game, so share it only with people you want in.
- The link changes every time you start, and rooms do not survive a restart.
- Since December 2026 Cloudflare can take 2 to 20 minutes to switch a new link on
  ([known issue](https://github.com/cloudflare/cloudflared/issues/1835)). The game shows the
  link once it really works. Start a little early, and do not restart while waiting:
  that starts the wait over.

### On your own network, without a public link

    HOST=0.0.0.0 npm start

In Windows PowerShell: `$env:HOST="0.0.0.0"; npm start`. The terminal prints the address
for the other computers. Your firewall may ask whether to allow it.

### On another port

    PORT=8081 npm start

This also works with `npm run share`. In PowerShell: `$env:PORT="8081"; npm start`.

## The Android app

**[Download tycoon.apk](https://github.com/HFDurkaya/tycoon/releases/latest/download/tycoon.apk)** on an
Android phone and open it. Android asks to allow installing apps from that source first.

The app plays against bots without any connection, and joins friends through the same
invite link as the browser: tap the link and then **Open in the Tycoon app**, or paste the
link into the app. One computer still has to serve the game. It needs Android 8 or newer,
with an up-to-date Android System WebView (version 111 or newer).

### Build it yourself

You need Node.js 24 or newer, a [Java 21 JDK](https://adoptium.net/temurin/releases/?version=21)
and the [Android SDK](https://developer.android.com/studio), which Android Studio installs. Then:

    npm run app

This makes `tycoon.apk`, to install the same way.

- Before sending out an update, raise `version` in `package.json`.
- The file is signed with the building computer's own key (`~/.android/debug.keystore`). Updates
  only install over an app signed with the same key, so keep a copy of it. For the same reason,
  an app you build does not install over the downloaded one: remove that first. Google Play needs a
  separate key.
- An iPhone app could be made from the same code with Capacitor, on a Mac. That is untested.

## Work on it

| Command | What it does |
| --- | --- |
| `npm test` | Rules, bots, server, share link, card layout and theme tests |
| `npm run check` | Type check |
| `npm run app` | Build the Android app |
| `npm run server` and `npm run dev` | Server, and a client that reloads as you edit |
| `npm run assets` | Rebuild every theme's cards, table, backdrop and characters (needs Blender, and Python with Pillow and NumPy) |
| `npm run assets -- dunes` | The same for one theme |

- `shared/`: the rules (`engine.ts`), the bots, a room with its timers (`room.ts`) and the message types
- `server/`: the web server, connections and the share link
- `client/`: the page and the 3D scene. `phone.css` has the phone layout, `app.ts` what only the app has
- `android/`: the project around the page that makes it an app
- `client/src/themes/`: colours, shaders, scenery, sounds and page styles, one file per theme
- `blender/`: the scripts that make what is in `client/assets`, with one file per theme

To add a theme, copy a theme's files in the last two folders, add it to
`client/src/themes/index.ts` and run `npm run assets -- yourtheme`. The first
theme in that list is the default. `npm test` tells you what is still missing.

House rules live at the top of `shared/engine.ts` (points, number of rounds) and
`shared/room.ts` (turn time).

## License

[MIT](LICENSE)
