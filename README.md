# tt-video-cutter

Cut part of a YouTube video and save it as an MP4. It runs only on your computer.

**Windows only.** This app runs on Windows 10 or 11. It does not work on Mac, Linux or phones.

Only download videos you own or have permission to use.

## What you need

- Windows 10 or 11
- An internet connection

The first run also needs Python (3.10 or newer) and Node.js (22 or newer). The app checks for them and asks before installing anything that is missing.

## Set up (first time only)

1. [Download the app](https://github.com/therobiulislam12/tt-video-cutter/archive/refs/heads/main.zip).
2. Right-click the ZIP file and choose **Extract All**. Put the folder somewhere permanent, such as Documents.
3. Open the folder and double-click `start.bat`. If Windows shows a warning, click **More info**, then **Run anyway**.
4. If it asks `Install now? (Y/N)`, type `Y` and press Enter. Windows may ask for permission.
5. Wait a few minutes. The app opens in your browser and adds a **Video Cutter** shortcut to your desktop.

## How to use it

1. Double-click the **Video Cutter** shortcut on your desktop.
2. Paste a YouTube link at the top and click **Load video**.
3. Choose the part you want, in any of these ways:
   - Drag the two blue handles on the timeline below the video.
   - Type the **Start** and **End** times, for example `1:30` or `00:01:30.0`.
   - Play the main video and click **Use player time** at the right moment.
4. Check your choice in the **Selected part** player. Click **Play selected part** to watch it again.
5. Choose the **Quality** and **Cut type**.
6. Click **Create clip** and keep the page open until it finishes.
7. Find the MP4 in your browser downloads, usually the Downloads folder.
8. When you are done, click **Quit** at the top right.

The app runs in the background with no window. Closing the browser tab does not stop it.

## Choosing the options

| Option | What it means |
|---|---|
| 1080p | A good choice for most clips. |
| 1440p or 2160p | Shown only if the video has it. May not play in some players or editing software. |
| Exact | Starts and ends where you choose. Slower. |
| Fast | Quicker, but the start or end may be off by a few seconds. |

Longer clips and higher quality take more time.

## If something goes wrong

| Problem | What to do |
|---|---|
| Downloads stop working | Click **Quit**, double-click `update.bat`, then open the app again. |
| "The cutter is not running" | Open the desktop shortcut again. |
| The shortcut stopped working after moving the folder | Delete the `.venv` folder inside the app folder, then double-click `start.bat`. |
| Setup does not finish | Restart the computer and run `start.bat` again. |
| Python or Node.js will not install | Install them from [python.org](https://www.python.org/downloads/) and [nodejs.org](https://nodejs.org/), then run `start.bat` again. |

## Get a newer version

The app does not update itself. To get changes, click **Quit**, download the ZIP again, extract it and run `start.bat` in the new folder.
