# The demo on a server

How the demo runs on a computer on the internet, and how to look after it. **It is still a demo:** invented people, invented money, stand-ins for the outside services. For real use, see [Before going live](BEFORE_GOING_LIVE.md).

## Where it is

| What | Address |
| --- | --- |
| Staff portal | `https://34.60.68.36:8443/portal/` |
| API for the app | `https://34.60.68.36:8443/api/` |

The server also runs another website, on the usual web ports. That is why our address ends in `:8443`. **Port 8443 must be open in two firewalls**, or nobody can reach the demo:

- Google Cloud: the rule `p2p-demo-8443`. It works only for a server with the network tag `p2p-demo`.
- The server itself: `sudo ufw allow 8443/tcp`. `sudo ufw status` shows what is open.

## What runs there

| Part | What it does | Name on the server |
| --- | --- | --- |
| Website and API | Django, started by gunicorn (a program that runs Django on a server) | `p2p-web` |
| Helper program | Sends changes to Mifos, reminders, daily check | `p2p-worker` |
| Mifos | The real core banking system, in Docker | `p2p-mifos-mifos-1` |
| Databases | `p2p`, `fineract_tenants` and `fineract_default`, in the PostgreSQL of the server, each with its own login | `postgresql@17-main` |
| nginx | Receives visitors and speaks HTTPS (the protected kind of web address) | `nginx` |

All of them start by themselves after a restart. The files are in `/srv/p2p`. The passwords are in `/srv/p2p/app/.env`, only on the server.

**The mocks are on, development mode is off.** The setting `DEMO_SERVICES=1` does that. The login code is always `123456`, so anyone with the address can sign up. Use only invented people and pictures.

**Memory is short.** Mifos may use at most 1.3 GB. If memory runs out, Linux stops Mifos first, then our programs, and the other website last. Mifos then starts again by itself.

**The certificate** (it proves the address is ours) is free, from Let's Encrypt. For a bare IP address it is valid for only about 6 days, and the server renews it by itself.

## Look after it

Log in to the server first: `ssh amejpay-api-test`.

| To | Type |
| --- | --- |
| See if all is well | `systemctl status p2p-web p2p-worker` and `sudo docker ps` |
| Read the messages | `sudo journalctl -u p2p-web -u p2p-worker -n 50` |
| Start again | `sudo systemctl restart p2p-web p2p-worker` |
| See free space and memory | `df -h /` and `free -m` |
| Stop the demo | `sudo systemctl stop p2p-web p2p-worker && sudo docker stop p2p-mifos-mifos-1` |

To put the demo back at the start: portal, "Demo tools", "Reset demo…".

## Put a new version on it

The server has its own copy of the code, taken from GitHub (the website where the code is kept). It follows the branch (the line of work) `payment-accounts`. **Only work that is pushed (sent) to GitHub can reach the server**, and pushing alone changes nothing there.

First, on your computer: commit, then `git push origin payment-accounts`.

Then on the server:

```
cd /srv/p2p/app
sudo -u p2p git pull --ff-only
cd backend
sudo -u p2p .venv/bin/python manage.py migrate
sudo -u p2p .venv/bin/python manage.py collectstatic --noinput
sudo systemctl restart p2p-web p2p-worker
```

To see which version is there: `sudo -u p2p git -C /srv/p2p/app log -1 --oneline`.

- The data is safe: the databases, the passwords (`.env`) and the photos (`backend/media`) are not part of the code, so an update does not touch them.
- Never change code on the server. Change it on your computer and push it, or the next update stops with an error.
- This does not add new Python libraries, and does not restart Mifos.
- To save space, the server takes only the folders `backend`, `seed` and `infra`, and the loose files of the main folder.

## The app for the phone

The address is fixed inside the app when it is built, on your computer, in `mobile/`:

```
flutter build apk --release --dart-define=API_BASE_URL=https://34.60.68.36:8443
```

The file is `mobile/build/app/outputs/flutter-apk/app-release.apk`. If the server gets another address, build it again.

## Not done

- No backups. If the server is lost, the demo data is lost.
- No alarm when something stops.
- The app is signed with a test key, so it cannot go in the Play Store.

## For developers

- Server files: `infra/server/` (Mifos, the two services, nginx)
- Settings: `DEMO_SERVICES`, `DJANGO_BEHIND_HTTPS`, `DJANGO_STATIC_ROOT`, `MIFOS_VERIFY_TLS` in `backend/config/settings.py`
- Tests: `backend/core/tests/test_server_settings.py`
