# tt-video-cutter

Cut part of a YouTube video and save it as an MP4. It runs only on your computer.

## Use it

1. Double-click `start.bat`. The first run installs everything and adds a desktop shortcut.
2. Paste a YouTube link and click **Load video**.
3. Set the start and end, then click **Create clip**.

Clips are saved in the `downloads` folder.

The app runs in the background with no window. Click **Quit** on the page to stop it.

After the first run, open it with the **Video Cutter** shortcut on your desktop.

## Cut types

- **Exact:** starts and ends where you choose. Slower, because the clip is re-encoded.
- **Fast:** copies the video as it is. May be off by a few seconds.

## If something breaks

Run `update.bat`, then start the app again.

## Needs

Windows 10 or 11 and an internet connection.

The first run checks for Python (3.10 or newer) and Node.js (22 or newer). If one is missing, it asks before installing it. If that fails, install them yourself and run `start.bat` again:

- https://www.python.org/downloads/
- https://nodejs.org/

Only download videos you own or have permission to use.
