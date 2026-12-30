# Volta

[Italiano](README.md) · [Website](https://volta.stellakamikaze.org/en/)

Volta is a window for people who keep many Claude Code sessions open. It gathers them in one list, grouped by project, and opens each in a terminal with a click or from the keyboard. You can tell at a glance which sessions are working and which are waiting for your answer, without opening them one by one.

Volta is a fork of [Herdr](https://github.com/herdrdev/herdr-app), by Ogulcan Celik and contributors, under the Apache 2.0 license. Herdr's code and design belong to its authors, and the core that keeps the terminals alive is still theirs; Volta's changes are listed in [NOTICE](NOTICE).

Volta is in beta and changes often: its maintainer uses it every day. The interface is in Italian.

![The Volta window: on the left the projects, grouped in sections with their sessions; in the middle a Claude Code session fixing a chapter; on the right the project's to-dos](docs/img/finestra.png)

## What it looks like

The projects, sessions and texts in these screenshots are made up. To-dos, sections and the right-hand panel come with [Arturo](#with-arturo).

**The Director (⌘J)** lines up the sessions waiting for you. You answer from there, without opening them: each question comes with its options, the recommended one first.

![The Director: four sessions are waiting, and the open one offers two quotes with a recommended answer](docs/img/direttore-scelta.png)

When a session asks for permission, you read the full command and why it stopped, then approve or deny.

![The Director with a permission request: the command that deletes a folder, the reason, and the Approve and Deny buttons](docs/img/direttore-permesso.png)

**A new request (⌘N)** starts from one sentence. Volta suggests the project from what you type, and the session starts while you stay where you are.

![The new request dialog: a sentence and the project suggested from it](docs/img/nuova-richiesta.png)

**All projects (⌘T)** share one screen, and each says whether it is waiting for you.

![The projects screen with six tiles, each showing what it is waiting for](docs/img/progetti.png)

**Lists** are prepared by Claude next to the session. You mark a choice on each row, add a comment if you need to, and send everything at once.

![A list of eighteen photos: Claude's suggestion for each one, with the reason under the selected row](docs/img/scheda.png)

**The light theme** has the same parts as the dark one.

![The same window in the light theme](docs/img/tema-chiaro.png)

## Requirements

- A Mac with Apple silicon (M1 or later). Windows and Intel Macs have no public build yet;
- Apple's command line tools, which bring git and python3: `xcode-select --install`;
- Python 3.8 or later;
- [Claude Code](https://claude.com/claude-code).

You don't need a GitHub account or `gh`.

## Install

In Terminal:

```sh
curl -fsSL https://github.com/stellakamikaze/volta/releases/latest/download/install.sh | sh
```

The installer checks the requirements first: if something is missing, it lists everything at once, each with its fix, and stops without installing anything. Then it downloads the app, checks its sha256 and its signature against the Volta certificate, and puts it in `~/Applications/Volta.app`. If the Herdr core is missing it installs that too, from `releases.herdr.dev`, Herdr's own site: there you trust the authors of Herdr, because Volta does not check that signature. Then it installs the Volta mod and opens the window. Projects live in `~/Progetti`, one subfolder per project, unless you already picked another folder.

You can run the command again whenever you like: the installed app and your settings stay where they are. Messages are in Italian if your system is in Italian, otherwise in English.

## First launch

Volta is not signed by Apple, so macOS treats it as an unknown app. The installer removes the quarantine flag from the app it downloads, so it opens on its own. If you download the package by hand from the Releases and macOS refuses to open it, you have two options:

- System Settings > Privacy & Security > Open Anyway;
- in Terminal, `xattr -dr com.apple.quarantine ~/Applications/Volta.app`.

### The first session

Volta starts sessions in the projects folder (`~/Progetti`), and Claude Code works there only if you trust that folder. Only Claude opened by hand asks, so the first time, in the Terminal:

```sh
cd ~/Progetti && claude
```

Choose "Yes, I trust this folder" (the default answer is "No, exit"), then quit with `/exit`. If you skip this step, Volta reminds you at the first New request.

## Updates

The app downloads new versions by itself from this repository's [Releases](https://github.com/stellakamikaze/volta/releases). The mod (the left column with sessions and projects, the panels and the keys) updates every hour from the signed `volta-mod-<N>` tags of the same repository; a mod without a valid signature is not installed.

## With Arturo

On its own, Volta shows your Claude Code sessions. [Arturo](https://github.com/stellakamikaze/arturo) is an Italian-language setup for Claude Code; inside Volta it adds projects, to-dos and notes on the window. Install it from Claude Code:

```
/plugin marketplace add stellakamikaze/arturo
/plugin install arturo@arturo
```

## Telemetry

Herdr's telemetry is off in Volta: nothing reaches telemetry.herdr.dev, release builds included.

Volta does have usage data of its own, and it is sent only after you say yes. Volta asks once, with a notification; no answer means no, and Volta works the same either way.

- **What is sent.** One summary for each finished day you use Volta: a random number, the day, the app and mod versions, the operating system, whether Arturo is on the computer and sends its own data, how many actions you take (in ranges) and which parts you use, from a fixed list of twelve. Never any text, nor the names of projects, sessions, files or computers.
- **Where it goes.** To the server of whoever maintains Volta and Arturo, hosted by Cloudflare, for 12 months.
- **How to see it, turn it off and delete it.** Open Settings ("Impostazioni") with the gear at the bottom of the left column, then "Dati d'uso". "Fammi vedere cosa parte" shows the exact text. "Spegni e cancella i dati" stops sending and deletes from the server what has already arrived. With `VOLTA_TELEMETRIA=0` or `DO_NOT_TRACK=1` nothing is sent.

The random number stays the same, so this is not anonymous data. Full page, in Italian: [privacy](https://github.com/stellakamikaze/arturo/blob/main/docs/privacy.md#volta).

## Uninstall

If you said yes to usage data, first press "Spegni e cancella i dati" in Impostazioni > Dati d'uso: once uninstalled, Volta can no longer delete it from the server.

```sh
python3 ~/.config/herdr-app/volta_mod.py disattiva
rm -rf ~/Applications/Volta.app ~/Applications/Volta.app.new.noindex ~/Applications/Volta.app.old.noindex ~/Applications/Volta.app.new.json.noindex ~/.cache/volta
```

The first command turns off the hourly mod check, the second removes the app, the copies left by updates and the cache. If `~/.local/bin/herdr-app` points to Volta, remove it with `rm ~/.local/bin/herdr-app`. If `~/.local/bin/volta` is Volta's command (its second line names `volta_mod.py`), remove it with `rm ~/.local/bin/volta`. The settings in `~/.config/herdr-app` stay, since it is the same folder Herdr uses; Claude Code, Arturo and the Herdr core (`hc`) stay too.

## License

Apache 2.0, like Herdr: [LICENSE](LICENSE) and [NOTICE](NOTICE). Third-party licenses are in [THIRD-PARTY-NOTICES](THIRD-PARTY-NOTICES).
