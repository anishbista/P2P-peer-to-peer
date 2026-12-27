# P2P lending demo for Nepal

People in Nepal lend small amounts to other people through a mobile app. **This is a demo:** the people and the money are invented, and the outside services are stand-ins. P2P lending has no clear legal basis in Nepal yet: see [Before going live](docs/BEFORE_GOING_LIVE.md).

There are two parts you see: a **mobile app** for borrowers and lenders, and a **staff portal** in the web browser.

## Start it

You need about 20 minutes the first time, mostly for downloads.

### 1. Install these once

| What | For | Check it with |
| --- | --- | --- |
| [Docker](https://docs.docker.com/get-docker/) with Compose | The database | `docker compose version` |
| [uv](https://docs.astral.sh/uv/getting-started/installation/) | The server. It also gets the right Python by itself | `uv --version` |
| Pango | Making the agreement PDF. Most Linux desktops have it. On a Mac: `brew install pango` | `pango-view --version`, or just go on |
| [Flutter](https://docs.flutter.dev/get-started/install) 3.32 with the Android tools | The mobile app | `flutter doctor` |
| An Android phone with a USB cable and [USB debugging](https://developer.android.com/studio/debug/dev-options) on, or an Android emulator | Showing the app | `adb devices` |

Without a phone you can still use the staff portal.

### 2. Start the server

Open a terminal in the main folder of the project:

```
docker compose -f infra/docker-compose.yml up -d --wait
cd backend
uv run python manage.py migrate
uv run python manage.py load_demo
uv run python manage.py createsuperuser
uv run python manage.py runserver
```

- `load_demo` adds 319 invented people.
- `createsuperuser` asks for a name, an email (leave it empty) and a password. This is your first staff account, an Admin.
- Leave this terminal open. The staff portal is at http://localhost:8000/portal/.

### 3. Start the helper program

Open a **second terminal** in the main folder, and leave it open too:

```
cd backend
uv run python manage.py send_outbox --watch
```

It sends waiting changes to the core banking system, reminds people, and runs the daily check. Without it, a new loan can wait for its payment table, and nobody gets a reminder. It is quiet when all is well.

### 4. Start the app

Connect the phone and allow USB debugging when it asks. Open a **third terminal** in the main folder:

```
adb reverse tcp:8000 tcp:8000
cd mobile
flutter run --dart-define=API_BASE_URL=http://localhost:8000
```

- `adb reverse` lets the phone reach the server on your computer. Do it again after unplugging the phone.
- With an emulator, leave out `adb reverse`, and start with `flutter run` alone.
- `adb` is in the folder `platform-tools` of the Android SDK, for example `~/Android/Sdk/platform-tools/adb`.

### 5. Try it

Choose English. Tap "Already approved? Log in with password". Enter `9790000101` and the password `demo-himal-2083`. You are Sita Demo.

**To show the platform to others, follow the [demo script](docs/DEMO_SCRIPT.md).** It takes 10 minutes.

## Next time

Start the database, `runserver`, `send_outbox --watch` and the app again. Your data is still there. To begin from zero: portal, "Demo tools", "Reset demo…".

## Give it to someone else

They get three files: the app (APK), the [submission guide](docs/guides/submission.pdf) and [How it works](docs/guides/how-it-works.pdf). The portal is a website, so they get its address.

**The address of the server is fixed inside the APK when you build it.** So first decide where the server runs.

**On your computer, for people on the same Wi-Fi**

1. Find the address of your computer: `ip -4 addr` on Linux, `ipconfig getifaddr en0` on a Mac. Take the one of the Wi-Fi, for example `192.168.1.20`.
2. Start the server so that others can reach it (in `backend/`). Start the helper program of step 3 too:

   ```
   DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,192.168.1.20 uv run python manage.py runserver 0.0.0.0:8000
   ```

3. Build the app (in `mobile/`) with the same address:

   ```
   flutter build apk --release --dart-define=API_BASE_URL=http://192.168.1.20:8000
   ```

   The file is `mobile/build/app/outputs/flutter-apk/app-release.apk`.
4. The portal is at `http://192.168.1.20:8000/portal/`. Open it on another device to test. If it does not open, the firewall of your computer blocks port 8000.

When your computer gets another address, build the app again. Your computer must stay on while they test.

**For people somewhere else** you need a server on the internet. The project is not prepared for that yet: with an `https://` address, the login of the portal is refused until a setting is added. See [Before going live](docs/BEFORE_GOING_LIVE.md).

**Before you send it**

1. Portal, "Demo tools", "Reset demo…", so they begin at the start.
2. Portal, "Staff", "Add staff": an account of their own with the role Admin. Do not give them yours.
3. Fill in the four orange places in `docs/guides/submission.html`, and make the PDF again (in `backend/`): `uv run weasyprint ../docs/guides/submission.html ../docs/guides/submission.pdf`
4. Send the staff password separately, not in the PDF.

## If something does not work

| What you see | What to do |
| --- | --- |
| "connection refused" from `migrate` | The database is not running. Do the first line of step 2 again |
| "port is already allocated" | Another program uses port 5433. Start with another one: put `POSTGRES_PORT=5434` in front of every command of steps 2 and 3 |
| "That port is already in use." | Another `runserver` is open in some terminal. Close it |
| `cannot load library 'libpango...'` | Install Pango (step 1) |
| The app says "Could not connect." | Is `runserver` still running? Do `adb reverse tcp:8000 tcp:8000` again |
| "Your payment table is being prepared." for long | The helper program of step 3 is not running |
| `adb devices` shows "unauthorized" | Unlock the phone and allow USB debugging |

## Read more

| For | Page |
| --- | --- |
| Borrowers, lenders, staff | [Borrower guide](docs/guides/borrower.md), [lender guide](docs/guides/lender.md), [staff guide](docs/guides/staff.md) |
| Whoever gives the demo | [Demo script](docs/DEMO_SCRIPT.md) |
| Whoever decides about it | [What is mock](docs/WHAT_IS_MOCK.md), [Before going live](docs/BEFORE_GOING_LIVE.md) |
| Everyone who wants details | [All features](docs/README.md) |
| Developers | [Current state](docs/CURRENT_STATE.md), [Architecture](docs/ARCHITECTURE.md), and `CLAUDE.md` for all commands |
