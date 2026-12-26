# The app

The interface of the podcast app (milestone M4): one React page, packaged
with Capacitor as an iPhone app and installed through Xcode, as decided in
[0007](../docs/decisions/0007-iphone-app-with-capacitor.md).

## State

This is the first step. The app has its frame, the three areas in the tab
bar, the list of episodes and the page of one episode.

- **Episodes are invented samples.** There is no server interface yet, so
  the app ships three made-up episodes and says so on the start screen.
  The screens read episodes through `src/data/episodeSource.ts`; the server
  replaces `src/data/sampleEpisodes.ts` behind that interface.
- **Nothing plays yet.** The play button is shown but switched off.
- Series, marked moments, describing a wish and the profile follow in
  later steps. The click prototype shows where they are heading.
- The Xcode project in `ios/` was generated with Capacitor 9.2.1 on Linux.
  It has not been built with Xcode or run on a phone yet. It asks for
  iOS 17.5 or newer, because the colours use `light-dark()`.

## Work on it

Needs Node.js 22 or newer.

```bash
cd app
npm install
npm run dev          # in the browser, with reload
npm test             # screens and rules
npm run lint
npm run format:check
npm run build        # type check and the files the iPhone app ships
```

## Put it on an iPhone

Needs a Mac with Xcode, Node.js 24 or newer (the Capacitor command line
asks for it) and an Apple ID.

```bash
cd app
npm install
npm run cap:sync
npx cap open ios
```

In Xcode: select the target **App**, open **Signing & Capabilities**, choose
your team, connect the phone, pick it as the run destination and press Run.
With a free Apple ID the app stops opening after seven days and is then
installed again the same way.

## Layout

| Folder           | Holds                                                         |
| ---------------- | ------------------------------------------------------------- |
| `src/domain`     | what an episode is and the rules about it, no React           |
| `src/data`       | where episodes come from: the interface and the sample source |
| `src/screens`    | one file per screen                                           |
| `src/components` | parts several screens share                                   |
| `src/styles`     | design tokens and shared building blocks                      |
| `src/texts.ts`   | every text the listener reads (German)                        |
