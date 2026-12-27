# My Daily Planner — Windows EXE project

This package can build a standalone Windows `DailyPlanner.exe` using GitHub Actions. You do **not** need Python installed on your own Windows computer; GitHub's Windows build machine installs Python temporarily to create the EXE.

## Build the EXE without installing Python locally

1. Sign in to GitHub or create a free account at https://github.com/.
2. Create a new repository. You can name it `daily-planner`.
3. Upload the contents of this extracted folder to the repository. Make sure the `.github/workflows/build-windows.yml` file is included. If the `.github` folder is hidden in File Explorer, enable **View → Show → Hidden items**.
4. On the repository page, open **Actions**.
5. Select **Build Windows Daily Planner** and click **Run workflow**.
6. Wait for the workflow to finish successfully.
7. Open the completed workflow run and download the artifact named **DailyPlanner-Windows**.
8. Extract the downloaded artifact. It contains `DailyPlanner.exe`. Double-click it to run.

## Local build (optional)
If Python is installed locally, you can instead double-click `build_windows.bat`.

## App notes
- Tasks are saved locally in `%USERPROFILE%\DailyPlanner\planner.db`.
- Keep the app running to receive due-task prompts.
- The app supports daily, weekly, and monthly views, categories, completion status, snoozing, light/dark mode, and always-on-top.
