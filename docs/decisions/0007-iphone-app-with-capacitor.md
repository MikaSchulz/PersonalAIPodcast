# 0007: Package the web app as an iPhone app with Capacitor

- **Status:** proposed
- **Date:** 2026-12-25

## Context

The app should be installed on the owner's iPhone through Xcode and use native features. An app store release is out of scope for now but should stay possible. This builds on [0002](0002-web-app-on-cloud-run.md): the server side stays on Cloud Run.

## Options

- **Web app on the home screen only:** no Xcode, fastest. No access to most native features.
- **Web app packaged with [Capacitor](https://capacitorjs.com):** one interface for browser and iPhone, native features through plugins. The app store path stays open, though Apple rejects apps that are little more than a website.
- **Fully native app in Swift:** best integration, but a second interface to build and maintain.

## Decision

One React interface, packaged with Capacitor as an iPhone app. There is already experience with this approach from another project.

M4 brings the native features that listening needs: playback with the screen locked, controls on the lock screen, and downloads for offline listening. Requesting an episode by voice comes next if it proves useful.

## Consequences

The interface is built once and can be developed in the browser. Building for the iPhone needs a Mac with Xcode. With a free Apple account the app has to be reinstalled every 7 days; push notifications such as "your episode is ready" need the paid developer program.
