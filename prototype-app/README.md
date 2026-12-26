# Click prototype as an iPhone app

A throwaway wrapper that puts the click prototype of the podcast app on a
phone, so that the flow can be judged in the hand before the real app (M4)
is built. It follows [decision 0007](../docs/decisions/0007-iphone-app-with-capacitor.md):
one web page, packaged with Capacitor, installed through Xcode.

**What it is not:** it has no server, no audio and no AI. All episodes are
invented, wishes are read by keyword only, and everything is stored in the
web view on the phone. Nothing here is reused by the real app; the folder
is removed once M4 has its own interface.

The interface text and the notes inside `www/index.html` are German,
because the prototype was written for German listeners in one file.

## Install on an iPhone

Needs a Mac with Xcode, Node.js 24 or newer and an Apple ID.

```bash
cd prototype-app
npm install
npx cap sync ios
npx cap open ios
```

In Xcode: select the target **App**, open **Signing & Capabilities**, choose
your team, connect the phone, pick it as the run destination and press Run.
With a free Apple ID the app stops opening after seven days and is then
installed again the same way.

## Change the prototype

Replace `www/index.html`, then run `npx cap sync ios` and Run in Xcode again.

## State

The Xcode project was generated with Capacitor 9.2.1 on Linux. It has not
been built with Xcode or run on a phone yet.
