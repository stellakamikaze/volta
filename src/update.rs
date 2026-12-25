//! The app's own updates. An installed app (Linux: `~/.local/share/herdr-app`,
//! macOS: `Volta.app`) checks its channel's `latest.json` (`channel_url`) a little
//! after it opens and every hour, downloads a newer build for this
//! machine, checks its sha256 and its paths, unpacks it next to itself
//! (`<install>.new`) and, on macOS, keeps it only if Volta's certificate
//! signed it (APP_REQUIREMENT, by fingerprint).
//! The frame then shows "Restart"; the swap happens on restart or the next
//! quit, or before opening the next window after a crash. The first start
//! after a swap runs `hc update` for the core.
//!
//! A build from source never updates: only `scripts/package` (the release
//! builds) sets `HERDR_APP_RELEASE`. `scripts/install-macos` makes a
//! Herdr.app too, so the install's shape alone can't tell.
//!
//! The core is checked on the same clock (`core/latest.json`): a newer core
//! of the same generation is offered (also applied after an app update), unless
//! a package manager owns it. Within a generation a newer core only adds.

use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::sync::{Condvar, LazyLock, Mutex};
use std::time::{Duration, Instant};

use crate::settings::UpdateMode;

const EVERY: Duration = Duration::from_secs(60 * 60);
/// After a failed check or download (offline, a damaged file).
const RETRY: Duration = Duration::from_secs(30 * 60);

/// Where this app is installed: the folder (Linux) or bundle (macOS) an
/// update replaces. Read once: after a swap this process's own file is gone.
fn root() -> Option<PathBuf> {
    static ROOT: std::sync::OnceLock<Option<PathBuf>> = std::sync::OnceLock::new();
    ROOT.get_or_init(find_root).clone()
}

fn find_root() -> Option<PathBuf> {
    let exe = std::env::current_exe().ok()?.canonicalize().ok()?;
    let dir = exe.parent()?;
    if cfg!(target_os = "macos") {
        // Herdr.app/Contents/MacOS/Herdr
        let bundle = dir.parent()?.parent()?;
        (bundle.extension()? == "app").then(|| bundle.to_path_buf())
    } else {
        // The release folder holds the binary and its icon; cargo's target/ doesn't.
        dir.join("herdr-app.svg").is_file().then(|| dir.to_path_buf())
    }
}

/// The folder or bundle name inside a release tarball.
/// Volta: the bundle's executable (scripts/package).
const MACOS_EXE: &str = "Contents/MacOS/Volta";
const PACKED: &str = if cfg!(target_os = "macos") { "Volta.app" } else { "herdr-app" };
/// Volta: releases before 12/11/2026 were `Volta Celeste.app`, with this executable.
/// An install keeps its folder name until it moves, so both shapes are read.
const MACOS_EXE_OLD: &str = "Contents/MacOS/Volta Celeste";
const PACKED_OLD: &str = "Volta Celeste.app";

fn beside(root: &Path, suffix: &str) -> PathBuf {
    let mut name = root.file_name().unwrap_or_default().to_os_string();
    name.push(suffix);
    // macOS: Spotlight skips a folder ending in `.noindex`, so a staged
    // `Herdr.app.new` never shows up in search under that name.
    if cfg!(target_os = "macos") {
        name.push(".noindex");
    }
    root.with_file_name(name)
}

fn target() -> String {
    let os = if cfg!(target_os = "macos") {
        "macos"
    } else if cfg!(windows) {
        "windows"
    } else {
        "linux"
    };
    format!("{os}-{}", std::env::consts::ARCH)
}

fn releases() -> String {
    std::env::var("HERDR_RELEASES_URL").unwrap_or_else(|_| "https://releases.herdr.dev".into())
}

/// Volta: the app comes from its own channel, the core still from Herdr's.
/// `VOLTA_RELEASES_URL` at run time (tests; a release build ignores it, #6902), else `app_canale` in the app home's
/// `arturo.json` (a beta tester's local mirror), else at build time, else the public
/// repo's GitHub Releases (F7: a private mirror answers only inside its own network).
const VOLTA_RELEASES: &str = match option_env!("VOLTA_RELEASES_URL") {
    Some(url) => url,
    None => "https://github.com/stellakamikaze/volta/releases/latest/download",
};

fn app_releases() -> String {
    app_channel(std::env::var("VOLTA_RELEASES_URL").ok().filter(|_| !RELEASE), &crate::mods::app_dir().join("arturo.json"))
}

fn app_channel(env: Option<String>, config: &Path) -> String {
    env.or_else(|| channel_in(config)).unwrap_or_else(|| VOLTA_RELEASES.into())
}

/// `app_canale` of an `arturo.json`. Read at every check: the mod may write it while the app runs.
/// A missing or broken file, or an empty value, is no channel.
fn channel_in(path: &Path) -> Option<String> {
    let config: serde_json::Value = serde_json::from_str(&std::fs::read_to_string(path).ok()?).ok()?;
    let url = config["app_canale"].as_str()?.trim().trim_end_matches('/');
    (!url.is_empty()).then(|| url.to_owned())
}

/// The core the app runs, from its `server.status`, and a newer release waiting.
#[derive(Clone, Default, serde::Serialize)]
pub struct CoreInfo {
    pub version: Option<String>,
    /// A package manager that owns it (homebrew, nix, mise): never updated by the app.
    pub managed: Option<String>,
    pub ready: Option<String>,
    pub updating: bool,
    pub error: Option<String>,
}

static CORE: Mutex<CoreInfo> = Mutex::new(CoreInfo { version: None, managed: None, ready: None, updating: false, error: None });

pub fn core() -> CoreInfo {
    CORE.lock().unwrap().clone()
}

/// What the connected core says about itself (on connect and every reconnect).
pub fn set_core(version: Option<String>, managed: Option<String>) {
    let mut c = CORE.lock().unwrap();
    if let (Some(have), Some(ready)) = (&version, &c.ready)
        && !newer(ready, have)
    {
        c.ready = None;
    }
    c.version = version;
    c.managed = managed;
    if c.managed.is_some() {
        c.error = None;
    }
}

fn checks_app() -> Option<PathBuf> {
    root().filter(|_| option_env!("HERDR_APP_RELEASE").is_some() || std::env::var_os("HERDR_RELEASES_URL").is_some() || std::env::var_os("VOLTA_RELEASES_URL").is_some())
}

/// A release build checks the core; a source build only when pointed at a test release server.
fn checks_core() -> bool {
    option_env!("HERDR_APP_RELEASE").is_some() || std::env::var_os("HERDR_RELEASES_URL").is_some()
}

#[derive(Default)]
struct State {
    mode: UpdateMode,
    checks: bool,
    checking: bool,
    checked: Option<u64>,
    check_failed: bool,
    refresh: bool,
    manual_check: bool,
    download: Option<AppRelease>,
    offer: Option<AppRelease>,
    ready: Option<String>,
    applied: bool,
    downloading: bool,
    error: Option<String>,
}

#[derive(Default)]
struct Updater {
    state: Mutex<State>,
    wake: Condvar,
}

static UPDATER: LazyLock<Updater> = LazyLock::new(Updater::default);

static OFF_BY_ENV: LazyLock<bool> = LazyLock::new(|| {
    env_disables_updates(std::env::var_os("HERDR_APP_NO_UPDATE").as_deref())
});

fn env_disables_updates(value: Option<&std::ffi::OsStr>) -> bool {
    value.is_some_and(|value| {
        let value = value.to_string_lossy();
        !value.is_empty() && value != "0" && !value.eq_ignore_ascii_case("false")
    })
}

pub fn disabled_by_env() -> bool {
    *OFF_BY_ENV
}

pub fn automatic_updates() -> bool {
    allows_apply(UPDATER.state.lock().unwrap().mode, disabled_by_env(), Apply::Automatic)
}

pub fn background_updates_allowed() -> bool {
    !disabled_by_env() && UPDATER.state.lock().unwrap().mode != UpdateMode::Off
}

pub fn set_mode(mode: UpdateMode) {
    UPDATER.set_mode(mode);
}

pub fn ready() -> Option<String> {
    UPDATER.state.lock().unwrap().ready.clone()
}

pub fn available_for_notification() -> Option<String> {
    UPDATER.state.lock().unwrap().available_for_notification().map(str::to_owned)
}

impl State {
    fn available(&self) -> Option<&str> {
        self.offer.as_ref().map(|offer| offer.version.as_str())
            .filter(|version| self.ready.as_deref().is_none_or(|ready| newer(version, ready)))
    }

    fn available_for_notification(&self) -> Option<&str> {
        self.available().filter(|_| !(self.mode == UpdateMode::Auto && self.downloading))
    }
}

enum Action {
    Check { manual: bool },
    Download(AppRelease),
}

impl Updater {
    fn set_mode(&self, mode: UpdateMode) {
        let mut state = self.state.lock().unwrap();
        if state.mode != mode {
            state.mode = mode;
            state.refresh = mode != UpdateMode::Off;
            self.wake.notify_one();
        }
    }

    fn check_now(&self) -> Result<(), &'static str> {
        let mut state = self.state.lock().unwrap();
        if !state.checks {
            return Err("this build does not check for updates");
        }
        if !state.checking {
            state.manual_check = true;
            self.wake.notify_one();
        }
        Ok(())
    }

    fn download(&self) -> Result<(), &'static str> {
        let mut state = self.state.lock().unwrap();
        if !state.checks {
            return Err("this build does not check for updates");
        }
        if state.available().is_none() {
            return Err("no update is available to download");
        }
        if !state.downloading {
            state.download = state.offer.clone();
            state.downloading = true;
            state.error = None;
            self.wake.notify_one();
        }
        Ok(())
    }

    fn next_action(&self, deadline: Instant) -> Action {
        let mut state = self.state.lock().unwrap();
        loop {
            if let Some(release) = state.download.take() {
                return Action::Download(release);
            }
            if state.manual_check || (state.mode != UpdateMode::Off && (state.refresh || Instant::now() >= deadline)) {
                let manual = std::mem::take(&mut state.manual_check);
                state.refresh = false;
                state.checking = true;
                return Action::Check { manual };
            }
            state = if state.mode == UpdateMode::Off {
                self.wake.wait(state).unwrap()
            } else {
                self.wake.wait_timeout(state, deadline.saturating_duration_since(Instant::now())).unwrap().0
            };
        }
    }

    fn check(&self, app: Option<&Path>, check_core_release: bool, releases: &str, manual: bool) -> Duration {
        let allowed = || manual || self.state.lock().unwrap().mode != UpdateMode::Off;
        let mut succeeded = true;
        if let Some(root) = app && allowed()
            && let Err(error) = self.check_app(root, &app_releases())
        {
            tracing::warn!("update check: {error}");
            crate::telemetry::count("app_update_failed");
            succeeded = false;
        }
        if check_core_release && allowed() && let Err(error) = check_core_from(releases) {
            tracing::warn!("core update check: {error}");
            succeeded = false;
        }
        let now = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map(|d| d.as_secs()).unwrap_or(0);
        let mut state = self.state.lock().unwrap();
        if manual || state.mode != UpdateMode::Off {
            state.checked = checked_at(succeeded, now);
            state.check_failed = !succeeded;
        }
        state.checking = false;
        if succeeded { EVERY } else { RETRY }
    }

    fn check_app(&self, root: &Path, releases: &str) -> Result<(), String> {
        let release = latest_app(releases)?;
        let verify = {
            let state = self.state.lock().unwrap();
            if state.applied {
                return Ok(());
            }
            state.ready.is_some() || release.is_some()
        };
        let ready = if verify { verified_stage(root) } else { None };
        {
            let mut state = self.state.lock().unwrap();
            if state.applied {
                return Ok(());
            }
            if verify {
                state.ready = ready;
            }
            if state.offer.as_ref().map(|r| &r.version) != release.as_ref().map(|r| &r.version) {
                state.error = None;
            }
            state.offer = release.clone();
            if state.mode != UpdateMode::Auto || state.downloading || state.available().is_none() {
                return Ok(());
            }
            state.downloading = true;
        }
        self.stage(root, releases, release.unwrap(), false)
    }

    fn stage(&self, root: &Path, releases: &str, release: AppRelease, manual: bool) -> Result<(), String> {
        let result = self.stage_release(root, releases, &release, manual);
        let mut state = self.state.lock().unwrap();
        state.downloading = false;
        state.error = result.as_ref().err().cloned();
        result
    }

    fn stage_release(&self, root: &Path, releases: &str, release: &AppRelease, manual: bool) -> Result<(), String> {
        let allowed = |state: &State| !state.applied && (manual || state.mode == UpdateMode::Auto);
        if !allowed(&self.state.lock().unwrap()) {
            return Ok(());
        }
        let version = &release.version;
        // Notes are optional: a missing feed must never hold up the update.
        if !crate::update_notes::has(version)
            && let Ok(text) = curl_text(&channel_url(releases, "changelog.md", version))
            && allowed(&self.state.lock().unwrap())
        {
            crate::update_notes::cache(&text, manual);
        }
        if !allowed(&self.state.lock().unwrap()) {
            return Ok(());
        }

        tracing::info!("downloading Herdr {version}");
        let work = beside(root, ".download");
        let _ = std::fs::remove_dir_all(&work);
        std::fs::create_dir_all(&work).map_err(|e| format!("{}: {e}", work.display()))?;
        let result = unpack(&release.url, &release.sha, &work, RELEASE).and_then(|unpacked| {
            if version_of(&unpacked).as_ref() != Some(version) {
                return Err(format!("the download doesn't run as {version}"));
            }
            let mut state = self.state.lock().unwrap();
            if !allowed(&state) {
                return Ok(());
            }
            let staged = beside(root, ".new");
            let receipt = beside(root, ".new.json");
            let _ = std::fs::remove_file(&receipt);
            let _ = std::fs::remove_dir_all(&staged);
            state.ready = None;
            std::fs::rename(&unpacked, &staged).map_err(|e| format!("{}: {e}", staged.display()))?;
            // Outside the bundle: writing a receipt must not change its signature.
            std::fs::write(receipt, serde_json::json!({ "version": version }).to_string()).map_err(|e| e.to_string())?;
            state.ready = Some(version.clone());
            Ok(())
        });
        let _ = std::fs::remove_dir_all(&work);
        result
    }
}

/// For the settings screen: both programs, what's waiting, when we last looked.
pub fn status() -> serde_json::Value {
    let (app, mode, ready, checked, failed, checks, checking) = {
        let state = UPDATER.state.lock().unwrap();
        let app = serde_json::json!({
            "version": env!("VOLTA_VERSIONE"),
            "ready": state.ready,
            "available": state.available(),
            "downloading": state.downloading,
            "error": state.error,
            "updates": checks_app().is_some() && !disabled_by_env(),
        });
        (app, state.mode, state.ready.clone(), state.checked, state.check_failed, state.checks, state.checking || state.manual_check)
    };
    serde_json::json!({
        "app": app,
        "notes": crate::update_notes::notes(ready.as_deref()),
        "core": core(),
        "mode": mode,
        "off_because": disabled_by_env().then_some("HERDR_APP_NO_UPDATE"),
        "checked": checked,
        "check_failed": failed,
        "checks": checks,
        "checking": checking,
    })
}

pub fn check_now() -> Result<(), &'static str> {
    UPDATER.check_now()
}

pub fn download() -> Result<(), &'static str> {
    UPDATER.download()
}

/// Release builds start the worker even in Off, where it waits for a manual check or a mode change.
pub fn start() {
    if disabled_by_env() {
        return;
    }
    let app = checks_app();
    let core = checks_core();
    if app.is_none() && !core {
        tracing::info!("a build from source: no updates");
        return;
    }
    {
        let mut state = UPDATER.state.lock().unwrap();
        state.checks = true;
        state.refresh = false;
        state.ready = app.as_deref().and_then(verified_stage);
    }
    // Volta (#6966): an app stuck at 0.1.16 for nine days left no line saying whether it checked at all.
    // Say once where it looks, or why the app itself is never checked.
    match &app {
        Some(root) => tracing::info!("update check: app {} at {}, channel {}", env!("VOLTA_VERSIONE"), root.display(), app_releases()),
        None => tracing::info!("update check: app off (installed bundle: {:?})", root()),
    }
    std::thread::spawn(move || {
        let releases = releases();
        let mut deadline = Instant::now() + Duration::from_secs(10);
        loop {
            match UPDATER.next_action(deadline) {
                Action::Check { manual } => {
                    let wait = UPDATER.check(app.as_deref(), core, &releases, manual);
                    deadline = Instant::now() + wait;
                }
                Action::Download(release) => {
                    if let Some(root) = &app && let Err(error) = UPDATER.stage(root, &app_releases(), release, true) {
                        tracing::warn!("update download: {error}");
                        crate::telemetry::count("app_update_failed");
                    }
                }
            }
        }
    });
}

fn checked_at(succeeded: bool, now: u64) -> Option<u64> {
    succeeded.then_some(now)
}

/// Looks for a newer core of this app's generation.
fn check_core_from(releases: &str) -> Result<(), String> {
    if CORE.lock().unwrap().version.is_none() { return Ok(()) }
    let latest = latest_core(releases)?;
    let mut core = CORE.lock().unwrap();
    let same = latest.generation == Some(crate::hc::GENERATION);
    core.ready = (same && core.version.as_deref().is_some_and(|have| newer(&latest.version, have))).then_some(latest.version);
    Ok(())
}

#[derive(serde::Deserialize)]
struct CoreRelease {
    version: String,
    generation: Option<u64>,
}

fn latest_core(releases: &str) -> Result<CoreRelease, String> {
    let text = curl_text(&format!("{releases}/core/latest.json"))?;
    serde_json::from_str(&text).map_err(|e| format!("core/latest.json: {e}"))
}

fn after_update_target<'a>(have: &str, latest: Option<&'a CoreRelease>, generation: u64, core_min: &'a str) -> Option<&'a str> {
    if newer("0.1.5", have) {
        return None;
    }
    Some(match latest {
        Some(latest) if latest.generation == Some(generation) && newer(&latest.version, have) => &latest.version,
        _ => core_min,
    })
}

/// `hc update` (terminals keep running; the app reconnects when the core restarts).
pub fn update_core() {
    if disabled_by_env() {
        return;
    }
    {
        let mut c = CORE.lock().unwrap();
        if c.updating || c.managed.is_some() {
            return;
        }
        c.updating = true;
        c.error = None;
    }
    std::thread::spawn(|| {
        let result = crate::core_bin::update();
        let mut c = CORE.lock().unwrap();
        c.updating = false;
        match result {
            Ok(now) => {
                c.version = Some(now.trim_start_matches("hc ").to_owned());
                c.ready = None;
                crate::telemetry::count("core_update_ok");
            }
            Err(e) => {
                c.error = Some(e);
                crate::telemetry::count("core_update_failed");
            }
        }
    });
}

/// Volta: GitHub Releases end in this. They are flat per tag (`v<version>`), with no `app/` folder.
const GITHUB_LATEST: &str = "/releases/latest/download";

/// Volta: where a channel keeps `latest.json` and a version's `changelog.md`.
/// GitHub (`<repo>/releases/latest/download`): `latest.json` in the base, the notes under
/// the version's tag. Any other base (the tailnet, a tester's `file://` mirror): `app/`.
fn channel_url(base: &str, file: &str, version: &str) -> String {
    match base.strip_suffix(GITHUB_LATEST) {
        Some(_) if file == "latest.json" => format!("{base}/{file}"),
        Some(repo) => format!("{repo}/releases/download/v{version}/{file}"),
        None if file == "latest.json" => format!("{base}/app/{file}"),
        None => format!("{base}/app/{version}/{file}"),
    }
}

#[derive(Clone, Debug, PartialEq)]
struct AppRelease {
    version: String,
    url: String,
    sha: String,
}

/// `releases`: the app's channel (`app_releases`), not Herdr's.
fn latest_app(releases: &str) -> Result<Option<AppRelease>, String> {
    let url = channel_url(releases, "latest.json", "");
    let path = url.strip_prefix(releases).unwrap_or(&url).trim_start_matches('/');
    let text = curl_text(&url)?;
    let manifest: serde_json::Value = serde_json::from_str(&text).map_err(|e| format!("{path}: {e}"))?;
    let version = manifest["version"].as_str().ok_or(format!("{path}: no version"))?;
    if !newer(version, env!("VOLTA_VERSIONE")) {
        tracing::info!("update check: {url} offers {version}, running {}: nothing newer", env!("VOLTA_VERSIONE"));
        return Ok(None);
    }
    let entry = &manifest["targets"][target()];
    let (Some(url), Some(sha)) = (entry["url"].as_str(), entry["sha256"].as_str()) else {
        tracing::warn!("update check: {path} offers {version} but has no url and sha256 for {}", target());
        return Ok(None);
    };
    if origin(url)? != origin(releases)? {
        return Err(format!("{path}: the package is not on the channel's host: {url}"));
    }
    Ok(Some(AppRelease { version: version.into(), url: url.into(), sha: sha.into() }))
}

/// Downloads, checks and unpacks a release into `work`; returns the app inside.
/// `release`: this is a release build (RELEASE), which takes only Volta's signature.
fn unpack(url: &str, sha: &str, work: &Path, release: bool) -> Result<PathBuf, String> {
    let tarball = work.join("app.tar.gz");
    run(curl(url, "600")?.arg("-o").arg(&tarball))?;
    let bytes = std::fs::read(&tarball).map_err(|e| e.to_string())?;
    if sha256(&bytes) != sha.to_ascii_lowercase() {
        return Err("the download is damaged (checksum mismatch)".into());
    }
    // Volta (#6244): nothing is written until every path is inside the app's own folder, and none is a link (#6901).
    for (list, check) in [("-tzf", archive_paths as fn(&str) -> Result<(), String>), ("-tvzf", archive_links)] {
        let listing = crate::spawn::command(system("tar")).arg(list).arg(&tarball).stdin(Stdio::null()).output().map_err(|e| format!("tar: {e}"))?;
        if !listing.status.success() {
            return Err(format!("tar: {}", String::from_utf8_lossy(&listing.stderr).trim()));
        }
        check(&String::from_utf8_lossy(&listing.stdout))?;
    }
    run(crate::spawn::command(system("tar")).arg("-xzf").arg(&tarball).arg("-C").arg(work))?;
    let app = packed_in(work);
    if cfg!(target_os = "macos") {
        // Checked before version_of: the download's executable never runs unless the signature holds.
        let verified = verify_command(&app).output().map_err(|e| format!("codesign: {e}"))?;
        // Authority is absent at -dv, even for a Developer ID release.
        let inspect = || Command::new("/usr/bin/codesign").arg("-dvv").arg(&app).output().map_err(|e| format!("codesign: {e}"));
        prepare_macos_bundle(&app, release, &verified, inspect)?;
    }
    Ok(app)
}

/// Volta (#6244): a release archive holds only the app's own folder. Each path `tar -tzf` lists starts
/// with it (or `./` and it) and has no `..`: nothing absolute, nothing beside the app.
fn archive_paths(listing: &str) -> Result<(), String> {
    let mut paths = 0;
    for line in listing.lines().map(|line| line.trim_end_matches('\r')).filter(|line| !line.is_empty()) {
        let path = line.strip_prefix("./").unwrap_or(line);
        if path.is_empty() {
            continue;
        }
        let mut parts = path.split(['/', '\\']);
        let top = parts.next().unwrap_or_default();
        let ours = top == PACKED || (cfg!(target_os = "macos") && top == PACKED_OLD);
        if !ours || parts.any(|part| part == "..") {
            return Err(format!("the download has a path outside the app: {line}"));
        }
        paths += 1;
    }
    if paths == 0 {
        return Err("the download is empty".into());
    }
    Ok(())
}

/// Volta (#6901): a release archive has no links. One that points outside would put the files listed under it there,
/// with every path still inside the app. In `tar -tvzf` a symlink's line starts with `l`, a hard link's with `h`.
fn archive_links(listing: &str) -> Result<(), String> {
    match listing.lines().find(|line| line.starts_with(['l', 'h'])) {
        Some(line) => Err(format!("the download has a link: {line}")),
        None => Ok(()),
    }
}

/// Volta (#6244): the codesign requirement of its builds, the identifier and the fingerprint of the
/// certificate ("Arturo firma locale" on the Mac that publishes). One copy for the app, the mod and the testers'
/// installer: arturo/firme/volta-app.requisito.
const APP_REQUIREMENT: &str = include_str!("../arturo/firme/volta-app.requisito").trim_ascii();

/// Only scripts/package (the release builds) sets it.
const RELEASE: bool = option_env!("HERDR_APP_RELEASE").is_some();

fn verify_command(app: &Path) -> Command {
    let mut command = Command::new("/usr/bin/codesign");
    command.args(["--verify", "--deep", "--strict"]).arg(format!("-R={APP_REQUIREMENT}")).arg(app).stdin(Stdio::null());
    command
}

/// Volta (#6244): a build that satisfies APP_REQUIREMENT (`verified`) is kept as it is. A release build
/// takes nothing else and never re-signs: a certificate with the right name and another fingerprint, an
/// ad hoc or unsigned build are refused. Only a dev build (an update channel set at run time) re-signs an
/// ad hoc or unsigned build after adding PATH to its plist; `inspect` (`codesign -dvv`) tells which.
fn prepare_macos_bundle(app: &Path, release: bool, verified: &std::process::Output, inspect: impl FnOnce() -> Result<std::process::Output, String>) -> Result<(), String> {
    if verified.status.success() {
        return Ok(());
    }
    if release {
        return Err(format!("the download isn't signed with Volta's certificate: {}", String::from_utf8_lossy(&verified.stderr).trim()));
    }
    let signature = inspect()?;
    dev_signature(signature.status.success(), &String::from_utf8_lossy(&signature.stderr))?;
    // Only known dev builds may change the plist and lose their signature.
    let home = std::env::var("HOME").unwrap_or_default();
    let path = format!("{home}/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin");
    let plist = app.join("Contents/Info.plist");
    run(Command::new("/usr/libexec/PlistBuddy").arg("-c").arg(format!("Add :LSEnvironment:PATH string {path}")).arg(&plist))?;
    run(Command::new("/usr/bin/codesign").args(["--force", "--sign", "-"]).arg(app))?;
    Ok(())
}

/// A dev build re-signs only an ad hoc or unsigned build; any other signature is refused.
fn dev_signature(success: bool, signature: &str) -> Result<(), String> {
    if (success && signature.lines().any(|line| line == "Signature=adhoc"))
        || (!success && signature.lines().any(|line| line.ends_with(": code object is not signed at all")))
    {
        Ok(())
    } else {
        Err(format!("cannot determine app signature: {}", signature.trim()))
    }
}

/// curl and tar: on Windows its own (System32), since Git's tar, often first
/// on PATH, takes `C:\...` for a remote host.
pub fn system(name: &str) -> PathBuf {
    match std::env::var_os("SystemRoot").filter(|_| cfg!(windows)) {
        Some(root) => PathBuf::from(root).join("System32").join(format!("{name}.exe")),
        None => PathBuf::from(name),
    }
}

pub(crate) fn sha256(bytes: &[u8]) -> String {
    use sha2::Digest;
    sha2::Sha256::digest(bytes).iter().map(|b| format!("{b:02x}")).collect()
}

/// Volta (#6902): the scheme and the host of an address the app may download from, in lower case. Only
/// https, a `file://` mirror (no host) and http on this same machine (tests): anything else is refused,
/// an address without a scheme too, so curl never reads one as an option.
fn origin(url: &str) -> Result<(&'static str, String), String> {
    let refused = || format!("only https or file addresses are allowed: {url}");
    let (scheme, rest) = url.split_once("://").ok_or_else(refused)?;
    let host = rest.split(['/', '?', '#', '\\']).next().unwrap_or_default().to_ascii_lowercase();
    match scheme.to_ascii_lowercase().as_str() {
        "https" if !host.is_empty() => Ok(("https", host)),
        "file" if host.is_empty() => Ok(("file", host)),
        "http" if host.strip_prefix("127.0.0.1:").is_some_and(|port| port.parse::<u16>().is_ok()) => Ok(("http", host)),
        _ => Err(refused()),
    }
}

/// curl on an address `origin` allows. A redirect keeps its scheme: https never falls back to http.
fn curl(url: &str, seconds: &str) -> Result<Command, String> {
    let scheme = format!("={}", origin(url)?.0);
    let mut command = crate::spawn::command(system("curl"));
    command.args(["-fsSL", "--max-time", seconds, "--proto", &scheme, "--proto-redir", &scheme, "--url", url]);
    Ok(command)
}

fn curl_text(url: &str) -> Result<String, String> {
    let out = curl(url, "30")?.stdin(Stdio::null()).output().map_err(|e| format!("curl: {e}"))?;
    if !out.status.success() {
        return Err(format!("{url}: {}", String::from_utf8_lossy(&out.stderr).trim()));
    }
    String::from_utf8(out.stdout).map_err(|e| e.to_string())
}

fn run(cmd: &mut Command) -> Result<(), String> {
    let out = cmd.stdin(Stdio::null()).output().map_err(|e| format!("{:?}: {e}", cmd.get_program()))?;
    if out.status.success() {
        Ok(())
    } else {
        Err(format!("{:?}: {}", cmd.get_program(), String::from_utf8_lossy(&out.stderr).trim()))
    }
}

/// The app inside an unpacked release: `Volta.app`, or `Volta Celeste.app` from an older one.
fn packed_in(work: &Path) -> PathBuf {
    let old = work.join(PACKED_OLD);
    if cfg!(target_os = "macos") && !work.join(PACKED).exists() && old.exists() { old } else { work.join(PACKED) }
}

fn exe_in(app: &Path) -> PathBuf {
    if cfg!(target_os = "macos") {
        let old = app.join(MACOS_EXE_OLD);
        if !app.join(MACOS_EXE).exists() && old.exists() { old } else { app.join(MACOS_EXE) }
    } else {
        app.join(format!("herdr-app{}", std::env::consts::EXE_SUFFIX))
    }
}

/// What `herdr-app --version` says in this folder or bundle (`0.2.0`).
fn version_of(app: &Path) -> Option<String> {
    let out = crate::spawn::command(exe_in(app)).arg("--version").stdin(Stdio::null()).stderr(Stdio::null()).output().ok()?;
    let text = String::from_utf8_lossy(&out.stdout);
    if !out.status.success() {
        return None;
    }
    text.trim().strip_prefix("herdr-app ").map(str::to_owned)
}

/// `a` is a later version than `b` (semver; `0.2.0-rc.1` comes before `0.2.0`).
pub(crate) fn newer(a: &str, b: &str) -> bool {
    fn parts(v: &str) -> (Vec<u64>, Option<&str>) {
        let (core, pre) = v.trim_start_matches('v').split_once('-').map_or((v.trim_start_matches('v'), None), |(c, p)| (c, Some(p)));
        (core.split('.').map(|n| n.parse().unwrap_or(0)).collect(), pre)
    }
    let ((ca, pa), (cb, pb)) = (parts(a), parts(b));
    match ca.cmp(&cb) {
        std::cmp::Ordering::Equal => match (pa, pb) {
            (None, Some(_)) => true,
            (Some(x), Some(y)) => x > y,
            _ => false,
        },
        o => o == std::cmp::Ordering::Greater,
    }
}

/// A receipt is published only after the archive and its executable were verified.
/// Legacy stages without one are left for the normal checker to download again.
fn staged_version(root: &Path) -> Option<String> {
    staged_in(root, RELEASE)
}

/// Volta (#6901): the stage waits next to the app for hours, so a release build checks its signature again before
/// running it. `release` as in `unpack`.
fn staged_in(root: &Path, release: bool) -> Option<String> {
    let staged = beside(root, ".new");
    let receipt = beside(root, ".new.json");
    let version = std::fs::read(&receipt).ok().and_then(|bytes| serde_json::from_slice::<serde_json::Value>(&bytes).ok())
        .and_then(|value| value["version"].as_str().map(str::to_owned));
    let version = version?;
    let signed = !(release && cfg!(target_os = "macos")) || verify_command(&staged).output().is_ok_and(|out| out.status.success());
    if !signed || version_of(&staged).as_deref() != Some(&version) {
        tracing::warn!("update: staged executable does not match its verified manifest; discarding it");
        let _ = std::fs::remove_file(receipt);
        let _ = std::fs::remove_dir_all(staged);
        return None;
    }
    Some(version)
}

fn verified_stage(root: &Path) -> Option<String> {
    staged_version(root).filter(|version| newer(version, env!("VOLTA_VERSIONE")))
}

fn startup_target<'a>(running: &str, staged: Option<&'a str>, relaunched: Option<&str>) -> Option<&'a str> {
    if relaunched.is_some() {
        return None;
    }
    staged.filter(|version| newer(version, running))
}

/// Windows can't rename a folder that is a process's working directory, and a
/// launcher or shortcut may start the app in its own folder. Leave it before
/// the core and terminals inherit it, or no update could ever be put in place.
pub fn leave_install_folder() {
    if !cfg!(windows) {
        return;
    }
    let (Some(root), Ok(cwd)) = (root(), std::env::current_dir()) else { return };
    if cwd.canonicalize().is_ok_and(|cwd| cwd.starts_with(&root))
        && let Some(home) = std::env::home_dir()
        && let Err(e) = std::env::set_current_dir(&home)
    {
        tracing::warn!("update: cannot leave the install folder for {}: {e}", home.display());
    }
}

/// Recover a staged hotfix even when the previous window never quit cleanly.
/// The inherited expected version allows only one automatic relaunch.
pub fn apply_on_startup() -> bool {
    let expected = std::env::var("HERDR_APP_UPDATE_EXPECTED").ok();
    if let Some(expected) = &expected {
        // SAFETY: startup runs before any app threads. Do not leak the guard
        // into the core's environment and every terminal it later starts.
        unsafe { std::env::remove_var("HERDR_APP_UPDATE_EXPECTED") };
        if expected != env!("VOLTA_VERSIONE") {
            tracing::warn!("update: relaunched as {}, expected {expected}; not retrying", env!("VOLTA_VERSIONE"));
        }
        return false;
    }
    if !automatic_updates() {
        return false;
    }
    let Some(root) = checks_app() else { return false };
    let staged = staged_version(&root);
    let Some(version) = startup_target(env!("VOLTA_VERSIONE"), staged.as_deref(), expected.as_deref()) else { return false };
    if swap(&root).is_err() {
        return false;
    }
    mark_updated(UpdateMode::Auto);
    relaunch_expected(Some(version))
}

/// Puts the downloaded version in place of this one. The running app keeps
/// its files open, so it can go on until it quits. Ok(false) means nothing is ready.
/// Windows lets a running program's folder be renamed, not deleted: the old
/// one goes on the next start (`after_update`).
#[derive(Clone, Copy)]
pub enum Apply {
    Automatic,
    Explicit,
}

fn allows_apply(mode: UpdateMode, env_disabled: bool, apply: Apply) -> bool {
    !env_disabled && (mode == UpdateMode::Auto || matches!(apply, Apply::Explicit))
}

pub fn apply(apply: Apply) -> std::io::Result<bool> {
    let Some(root) = checks_app() else { return Ok(false) };
    let mut state = UPDATER.state.lock().unwrap();
    let swapped = apply_ready(&root, &mut state, disabled_by_env(), apply)?;
    if swapped {
        mark_updated(state.mode);
    }
    Ok(swapped)
}

fn apply_ready(root: &Path, state: &mut State, env_disabled: bool, apply: Apply) -> std::io::Result<bool> {
    if !allows_apply(state.mode, env_disabled, apply) || state.ready.is_none() {
        return Ok(false);
    }
    let staged = verified_stage(root);
    if state.ready != staged {
        state.ready = staged;
        return Ok(false);
    }
    swap(root)?;
    state.ready = None;
    state.applied = true;
    Ok(true)
}

fn swap(root: &Path) -> std::io::Result<()> {
    let staged = beside(root, ".new");
    let old = beside(root, ".old");
    let _ = std::fs::remove_dir_all(&old);
    if let Err(e) = std::fs::rename(root, &old) {
        tracing::warn!("update: cannot move {} aside: {e}", root.display());
        return Err(e);
    }
    if let Err(e) = std::fs::rename(&staged, root) {
        tracing::warn!("update: cannot put the new version in place: {e}");
        if let Err(rollback) = std::fs::rename(&old, root) {
            tracing::error!("update: cannot restore the previous version: {rollback}");
        }
        return Err(e);
    }
    let _ = std::fs::remove_file(beside(root, ".new.json"));
    Ok(())
}

/// Opens the app again once this process has exited (after `apply`).
pub fn relaunch() -> bool {
    relaunch_expected(None)
}

fn relaunch_exe(root: Option<PathBuf>, expected: Option<&str>) -> Option<PathBuf> {
    match (root, expected) {
        (Some(root), _) => Some(exe_in(&root)),
        (None, None) => std::env::current_exe().ok(),
        (None, Some(_)) => None,
    }
}

#[cfg(windows)]
fn relaunch_expected(expected: Option<&str>) -> bool {
    let Some(exe) = relaunch_exe(root(), expected) else { return false };
    let exe = exe.to_string_lossy().replace('\'', "''");
    let script = format!("Wait-Process -Id {} -ErrorAction SilentlyContinue; Start-Process '{exe}'", std::process::id());
    let mut command = crate::spawn::command("powershell");
    if let Some(expected) = expected {
        command.env("HERDR_APP_UPDATE_EXPECTED", expected);
    }
    let spawned = command
        .args(["-NoProfile", "-NonInteractive", "-Command", &script])
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .spawn();
    match spawned {
        Ok(_) => true,
        Err(e) => {
            tracing::warn!("update: cannot reopen the app: {e}");
            false
        }
    }
}

/// Opens the app again once this process has exited (after `apply`).
#[cfg(unix)]
fn relaunch_expected(expected: Option<&str>) -> bool {
    // LaunchServices need not preserve the startup guard or an isolated home: an expected version execs.
    let root = root();
    let bundle = cfg!(target_os = "macos") && expected.is_none() && root.is_some();
    let target = if bundle { root } else { relaunch_exe(root, expected) };
    let Some(target) = target else { return false };
    let open = if bundle { r#"open "$@""# } else { r#"exec "$1""# };
    let script = format!("while kill -0 \"$0\" 2>/dev/null; do sleep 0.1; done; {open}");
    let spawned = {
        use std::os::unix::process::CommandExt;
        let mut command = Command::new("sh");
        if let Some(expected) = expected {
            command.env("HERDR_APP_UPDATE_EXPECTED", expected);
        }
        command
            .arg("-c")
            .arg(script)
            .arg(std::process::id().to_string());
        if bundle && let Some(value) = std::env::var_os("HERDR_APP_NO_UPDATE") {
            let mut assignment = std::ffi::OsString::from("HERDR_APP_NO_UPDATE=");
            assignment.push(value);
            command.arg("--env").arg(assignment);
        }
        command.arg(target)
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .process_group(0)
            .spawn()
    };
    match spawned {
        Ok(_) => true,
        Err(e) => {
            tracing::warn!("update: cannot reopen the app: {e}");
            false
        }
    }
}

fn marker() -> PathBuf {
    crate::mods::app_dir().join(".updated")
}

fn mark_updated(mode: UpdateMode) {
    let _ = std::fs::write(marker(), if mode == UpdateMode::Auto { "" } else { "manual" });
}

fn take_update_marker(path: &Path, automatic: bool) -> Option<bool> {
    let marker = std::fs::read_to_string(path).ok()?;
    std::fs::remove_file(path).ok()?;
    Some(automatic && marker.is_empty())
}

/// The first start after an app update brings the core to the latest release
/// of this app's generation (`hc update --version`, terminals kept). If the
/// release check fails or offers another generation, keep the minimum pin.
/// Cores before 0.1.5 lack `--version`: they keep their same-generation update
/// path. A core a package manager owns is left alone.
pub fn after_update(connected: std::sync::Arc<crate::hc::Core>) {
    match take_update_marker(&marker(), automatic_updates()) {
        None => return,
        Some(false) => {
            if let Some(root) = root() {
                let _ = std::fs::remove_dir_all(beside(&root, ".old"));
            }
            return;
        }
        Some(true) => {}
    }
    std::thread::spawn(move || {
        if after_update_managed(connected.call("server.status", serde_json::json!({})).map_err(|e| e.to_string()))
            || !automatic_updates()
        {
            return;
        }
        let have = crate::core_bin::version(&crate::core_bin::path()).unwrap_or_default();
        {
            let mut core = CORE.lock().unwrap();
            if core.updating {
                return;
            }
            core.updating = true;
        }
        let latest = latest_core(&releases()).map_err(|e| tracing::warn!("core release check after app update: {e}")).ok();
        if !automatic_updates() {
            CORE.lock().unwrap().updating = false;
            return;
        }
        let target = after_update_target(have.trim_start_matches("hc "), latest.as_ref(), crate::hc::GENERATION, crate::hc::core_min());
        let result = crate::core_bin::update_to(target);
        let mut core = CORE.lock().unwrap();
        core.updating = false;
        match result {
            Ok(now) => {
                if let Some(root) = root() {
                    let _ = std::fs::remove_dir_all(beside(&root, ".old"));
                }
                tracing::info!("herdr-core is {now}");
                core.version = Some(now.trim_start_matches("hc ").to_owned());
                core.error = None;
            }
            Err(e) => {
                tracing::warn!("herdr-core update: {e}");
                core.error = Some(e);
            }
        }
    });
}

fn after_update_managed(status: Result<serde_json::Value, String>) -> bool {
    match status {
        Ok(status) => {
            let text = |key: &str| status[key].as_str().map(str::to_owned);
            set_core(text("version").map(|v| v.trim_start_matches("hc ").to_owned()), text("installed_by"));
            core().managed.is_some()
        }
        Err(e) => {
            tracing::warn!("cannot check core ownership after app update: {e}; attempting the core update");
            false
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[cfg(unix)]
    fn write_version_script(exe: &Path, version: &str) {
        // Write in a child so parallel tests can't fork while the parent holds the executable open for writing.
        run(Command::new("sh")
            .args(["-c", "printf '#!/bin/sh\\necho herdr-app %s\\n' \"$2\" > \"$1\" && chmod +x \"$1\"", "sh"])
            .arg(exe)
            .arg(version)).unwrap();
    }

    #[test]
    fn no_update_env_matches_package_manager_values() {
        use std::ffi::OsStr;

        assert!(!env_disables_updates(None));
        for value in ["", "0", "false", "False", "FALSE"] {
            assert!(!env_disables_updates(Some(OsStr::new(value))), "{value:?}");
        }
        for value in ["1", "true", "yes", "homebrew", "no"] {
            assert!(env_disables_updates(Some(OsStr::new(value))), "{value:?}");
        }
    }

    #[test]
    fn commands_report_unavailable_checks_and_downloads() {
        let updater = Updater::default();
        assert_eq!(updater.check_now(), Err("this build does not check for updates"));
        assert_eq!(updater.download(), Err("this build does not check for updates"));
        updater.state.lock().unwrap().checks = true;
        assert_eq!(updater.download(), Err("no update is available to download"));
    }

    #[test]
    fn automatic_download_keeps_the_version_without_notifying() {
        let mut state = State {
            offer: Some(AppRelease { version: "99.0.0".into(), url: String::new(), sha: String::new() }),
            downloading: true,
            ..State::default()
        };
        assert_eq!(state.available(), Some("99.0.0"));
        assert_eq!(state.available_for_notification(), None);
        state.downloading = false;
        state.error = Some("offline".into());
        assert_eq!(state.available_for_notification(), Some("99.0.0"));
    }

    #[test]
    fn only_automatic_swaps_request_a_core_update() {
        let path = std::env::temp_dir().join(format!("herdr-update-marker-{}", std::process::id()));
        for mode in [UpdateMode::Auto, UpdateMode::Notify, UpdateMode::Off] {
            for env_disabled in [false, true] {
                let automatic = allows_apply(mode, env_disabled, Apply::Automatic);
                std::fs::write(&path, "").unwrap();
                assert_eq!(take_update_marker(&path, automatic), Some(mode == UpdateMode::Auto && !env_disabled));
                assert!(!path.exists());
            }
        }
        std::fs::write(&path, "manual").unwrap();
        assert_eq!(take_update_marker(&path, true), Some(false));
        assert!(!path.exists());
    }

    #[cfg(unix)]
    #[test]
    fn only_auto_swaps_on_quit_and_explicit_restart_honors_the_env_override() {
        let work = std::env::temp_dir().join(format!("herdr-update-policy-{}", std::process::id()));
        let root = work.join(PACKED);
        let staged = beside(&root, ".new");
        let exe = exe_in(&staged);
        let version = "99.0.0";
        for mode in [UpdateMode::Auto, UpdateMode::Notify, UpdateMode::Off] {
            for (apply, env_disabled, swapped) in [
                (Apply::Automatic, false, mode == UpdateMode::Auto),
                (Apply::Automatic, true, false),
                (Apply::Explicit, false, true),
                (Apply::Explicit, true, false),
            ] {
                std::fs::create_dir_all(&root).unwrap();
                std::fs::create_dir_all(exe.parent().unwrap()).unwrap();
                write_version_script(&exe, version);
                std::fs::write(beside(&root, ".new.json"), serde_json::json!({ "version": version }).to_string()).unwrap();
                let mut state = State { mode, ready: Some(version.into()), ..State::default() };
                assert_eq!(apply_ready(&root, &mut state, env_disabled, apply).unwrap(), swapped);
                assert_eq!(exe_in(&root).is_file(), swapped);
                assert_eq!(staged.is_dir(), !swapped);
                std::fs::remove_dir_all(&work).unwrap();
            }
        }
    }

    #[cfg(target_os = "linux")]
    #[test]
    fn off_and_notify_check_metadata_until_the_user_downloads() {
        use std::io::{BufRead, BufReader, Write};
        use std::net::{TcpListener, TcpStream};
        use std::sync::{Arc, mpsc};

        let work = std::env::temp_dir().join(format!("herdr-update-http-{}", std::process::id()));
        let root = work.join("install");
        let payload = work.join(PACKED);
        std::fs::create_dir_all(&payload).unwrap();
        let exe = exe_in(&payload);
        write_version_script(&exe, "99.0.0");
        let archive = work.join("release.tar.gz");
        run(Command::new("tar").arg("-czf").arg(&archive).arg("-C").arg(&work).arg(PACKED)).unwrap();
        let archive = std::fs::read(archive).unwrap();

        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let address = listener.local_addr().unwrap();
        let releases = format!("http://{address}");
        let manifest = serde_json::json!({
            "version": "99.0.0",
            "targets": { (target()): { "url": format!("{releases}/app.tar.gz"), "sha256": sha256(&archive) } },
        }).to_string();
        let core_manifest = serde_json::json!({ "version": "99.0.0", "generation": crate::hc::GENERATION }).to_string();
        let requests = Arc::new(Mutex::new(Vec::new()));
        let seen = requests.clone();
        let server = std::thread::spawn(move || {
            let mut fail_download = true;
            for stream in listener.incoming() {
                let mut stream = stream.unwrap();
                stream.set_read_timeout(Some(Duration::from_secs(5))).unwrap();
                let mut reader = BufReader::new(&mut stream);
                let mut line = String::new();
                if reader.read_line(&mut line).unwrap() == 0 {
                    break;
                }
                let path = line.split_whitespace().nth(1).unwrap().to_owned();
                loop {
                    line.clear();
                    if reader.read_line(&mut line).unwrap() == 0 || line == "\r\n" {
                        break;
                    }
                }
                seen.lock().unwrap().push(path.clone());
                let (status, body): (&str, &[u8]) = match path.as_str() {
                    "/app/latest.json" => ("200 OK", manifest.as_bytes()),
                    "/core/latest.json" => ("200 OK", core_manifest.as_bytes()),
                    "/app.tar.gz" if std::mem::take(&mut fail_download) => ("503 Unavailable", &[]),
                    "/app.tar.gz" => ("200 OK", &archive),
                    _ => ("404 Not Found", &[]),
                };
                write!(stream, "HTTP/1.1 {status}\r\nContent-Length: {}\r\nConnection: close\r\n\r\n", body.len()).unwrap();
                stream.write_all(body).unwrap();
            }
        });

        let updater = Arc::new(Updater::default());
        updater.state.lock().unwrap().checks = true;
        updater.set_mode(UpdateMode::Off);
        set_core(Some("0.1.18".into()), None);
        let worker = updater.clone();
        let (sent, received) = mpsc::channel();
        let check = std::thread::spawn(move || sent.send(worker.next_action(Instant::now())).unwrap());
        assert!(matches!(received.recv_timeout(Duration::from_millis(100)), Err(mpsc::RecvTimeoutError::Timeout)));
        assert!(requests.lock().unwrap().is_empty());
        updater.check_now().unwrap();
        let action = received.recv_timeout(Duration::from_secs(5)).unwrap();
        assert!(matches!(action, Action::Check { manual: true }));
        check.join().unwrap();
        let request_paths = || std::mem::take(&mut *requests.lock().unwrap());
        assert_eq!(updater.check(Some(&root), true, &releases, true), EVERY);
        assert_eq!(request_paths(), ["/app/latest.json", "/core/latest.json"]);
        assert_eq!(core().ready.as_deref(), Some("99.0.0"));
        assert_eq!(updater.state.lock().unwrap().available(), Some("99.0.0"));

        updater.set_mode(UpdateMode::Notify);
        assert!(matches!(updater.next_action(Instant::now() + EVERY), Action::Check { manual: false }));
        assert_eq!(updater.check(Some(&root), true, &releases, false), EVERY);
        assert_eq!(request_paths(), ["/app/latest.json", "/core/latest.json"]);
        assert!(!beside(&root, ".new").exists());

        for succeeds in [false, true] {
            updater.download().unwrap();
            assert!(updater.state.lock().unwrap().downloading);
            let Action::Download(release) = updater.next_action(Instant::now() + EVERY) else { panic!("expected download") };
            assert_eq!(updater.stage(&root, &releases, release, true).is_ok(), succeeds);
            assert_eq!(request_paths(), ["/app/99.0.0/changelog.md", "/app.tar.gz"]);
            let state = updater.state.lock().unwrap();
            assert_eq!(state.error.is_none(), succeeds);
            assert!(!state.downloading);
            assert_eq!(state.ready.as_deref(), succeeds.then_some("99.0.0"));
            assert_eq!(state.available(), (!succeeds).then_some("99.0.0"));
        }

        let auto_root = work.join("auto-install");
        let auto = Updater::default();
        assert!(matches!(auto.next_action(Instant::now()), Action::Check { manual: false }));
        assert_eq!(auto.check(Some(&auto_root), true, &releases, false), EVERY);
        assert_eq!(request_paths(), ["/app/latest.json", "/app/99.0.0/changelog.md", "/app.tar.gz", "/core/latest.json"]);
        for root in [root, auto_root] {
            assert_eq!(staged_version(&root).as_deref(), Some("99.0.0"));
        }

        drop(TcpStream::connect(address).unwrap());
        server.join().unwrap();
        std::fs::remove_dir_all(work).unwrap();
    }

    #[test]
    fn plain_restart_reopens_source_build_but_update_requires_installation() {
        assert_eq!(relaunch_exe(None, None), std::env::current_exe().ok());
        assert_eq!(relaunch_exe(None, Some("1.0")), None);
        let root = PathBuf::from("install");
        assert_eq!(relaunch_exe(Some(root.clone()), None), Some(exe_in(&root)));
    }

    #[cfg(unix)]
    #[test]
    fn managed_cores_report_new_releases_without_running_updates() {
        const CHILD: &str = "HERDR_TEST_MANAGED_CORE_UPDATE";
        if std::env::var_os(CHILD).is_none() {
            let root = std::env::temp_dir().join(format!("herdr-managed-release-{}", std::process::id()));
            std::fs::create_dir_all(root.join("core")).unwrap();
            std::fs::write(root.join("core/latest.json"), r#"{"version":"0.1.20","generation":1}"#).unwrap();
            let output = Command::new(std::env::current_exe().unwrap())
                .args(["--exact", "update::tests::managed_cores_report_new_releases_without_running_updates", "--nocapture"])
                .env(CHILD, "1")
                .env("HERDR_RELEASES_URL", format!("file://{}", root.display()))
                .output().unwrap();
            std::fs::remove_dir_all(root).unwrap();
            assert!(output.status.success(), "{}\n{}", String::from_utf8_lossy(&output.stdout), String::from_utf8_lossy(&output.stderr));
            return;
        }
        crate::core_bin::use_core(PathBuf::from("/nonexistent/herdr-core"));
        for manager in ["nix", "homebrew", "mise", "system package manager"] {
            CORE.lock().unwrap().error = Some("an earlier update failed".into());
            set_core(Some("0.1.18".into()), Some(manager.into()));
            check_core_from(&releases()).unwrap();
            assert_eq!(core().ready.as_deref(), Some("0.1.20"));
            update_core();
            let state = core();
            assert_eq!(state.managed.as_deref(), Some(manager));
            assert!(!state.updating);
            assert!(state.error.is_none());
            assert_eq!(state.ready.as_deref(), Some("0.1.20"));
            assert!(after_update_managed(Ok(serde_json::json!({"version":"0.1.18", "installed_by":manager}))));
            assert!(!after_update_managed(Err("connection closed".into())), "a failed ownership lookup must still attempt the update");
        }
        assert!(!after_update_managed(Ok(serde_json::json!({"version":"0.1.18", "installed_by":null}))));
    }

    #[test]
    fn failed_check_clears_success_and_recovery_records_a_new_time() {
        use std::io::{Read, Write};
        use std::net::TcpListener;

        // An isolated release server drops the first connection, then recovers.
        // No environment changes, app window, core, or installed files are involved.
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let url = format!("http://{}", listener.local_addr().unwrap());
        let server = std::thread::spawn(move || {
            for recover in [false, true] {
                let (mut stream, _) = listener.accept().unwrap();
                stream.set_read_timeout(Some(Duration::from_secs(5))).unwrap();
                let mut request = Vec::new();
                while !request.ends_with(b"\r\n\r\n") {
                    let mut byte = [0];
                    stream.read_exact(&mut byte).unwrap();
                    request.push(byte[0]);
                }
                assert!(request.starts_with(b"GET /app/latest.json HTTP/1.1\r\n"));
                if recover {
                    let body = format!(r#"{{"version":"{}"}}"#, env!("CARGO_PKG_VERSION"));
                    write!(stream, "HTTP/1.1 200 OK\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{body}", body.len()).unwrap();
                }
            }
        });
        let mut checked = checked_at(true, 100);
        assert_eq!(checked, Some(100));
        let failed = latest_app(&url);
        assert!(failed.is_err(), "a dropped connection must fail: {failed:?}");
        checked = checked_at(failed.is_ok(), 200);
        assert_eq!(checked, None);
        let recovered = latest_app(&url);
        assert!(matches!(recovered, Ok(None)));
        checked = checked_at(recovered.is_ok(), 300);
        assert_eq!(checked, Some(300));
        server.join().unwrap();
    }

    // Volta (#6217): one build serves the maintainer's machines and the beta testers.
    #[test]
    fn app_channel_env_wins_then_arturo_json_then_build() {
        let work = std::env::temp_dir().join(format!("volta-channel-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&work);
        std::fs::create_dir_all(&work).unwrap();
        let config = work.join("arturo.json");
        assert_eq!(app_channel(None, &config), VOLTA_RELEASES, "no file: the build's channel");
        std::fs::write(&config, r#"{"app_canale":" file:///tmp/canale/ ","ripresa":false}"#).unwrap();
        assert_eq!(app_channel(None, &config), "file:///tmp/canale");
        assert_eq!(app_channel(Some("http://env".into()), &config), "http://env");
        for broken in ["", "{", "[]", r#"{"ripresa":true}"#, r#"{"app_canale":""}"#, r#"{"app_canale":"  "}"#, r#"{"app_canale":7}"#] {
            std::fs::write(&config, broken).unwrap();
            assert_eq!(app_channel(None, &config), VOLTA_RELEASES, "{broken}");
        }
        std::fs::remove_dir_all(work).unwrap();
    }

    // Volta (#6902)
    #[test]
    fn downloads_only_from_https_a_mirror_or_this_machine() {
        assert_eq!(origin("https://GitHub.com/o/r"), Ok(("https", "github.com".into())));
        assert_eq!(origin("file:///tmp/canale"), Ok(("file", String::new())));
        assert_eq!(origin("http://127.0.0.1:8080/x"), Ok(("http", "127.0.0.1:8080".into())));
        for bad in [
            "http://github.com/o/r", "http://127.0.0.1", "http://127.0.0.1:80@evil.example/x", "http://127.0.0.1:1.evil.example/",
            "ftp://github.com/x", "file://host/share", "https:///x", "-K/tmp/config", "--output=/tmp/x", "github.com/x", "",
        ] {
            assert!(origin(bad).is_err(), "{bad}");
            assert!(curl(bad, "1").is_err(), "{bad}");
        }
        assert_ne!(origin("https://github.com@evil.example/x").unwrap(), origin("https://github.com/x").unwrap());
        let command = curl("https://github.com/x", "1").unwrap();
        let args: Vec<_> = command.get_args().map(|a| a.to_string_lossy().into_owned()).collect();
        for pair in [["--proto", "=https"], ["--proto-redir", "=https"], ["--url", "https://github.com/x"]] {
            assert!(args.windows(2).any(|w| w == pair), "{pair:?} in {args:?}");
        }
    }

    #[cfg(unix)]
    #[test]
    fn a_package_off_the_channel_s_host_is_refused() {
        let work = std::env::temp_dir().join(format!("volta-host-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&work);
        std::fs::create_dir_all(work.join("app")).unwrap();
        let channel = format!("file://{}", work.display());
        let offer = |url: &str| {
            let manifest = serde_json::json!({ "version": "99.0.0", "targets": { (target()): { "url": url, "sha256": "0" } } });
            std::fs::write(work.join("app/latest.json"), manifest.to_string()).unwrap();
            latest_app(&channel)
        };
        assert!(matches!(offer("file:///tmp/app.tar.gz"), Ok(Some(_))));
        for url in ["https://evil.example/app.tar.gz", "http://evil.example/app.tar.gz", "-K/tmp/config"] {
            assert!(offer(url).is_err(), "{url}");
        }
        std::fs::remove_dir_all(work).unwrap();
    }

    // Volta F7: the public channel is GitHub Releases, flat per tag; a private channel and the mirrors keep app/.
    #[test]
    fn channel_url_maps_github_releases_and_app_folders() {
        let github = "https://github.com/stellakamikaze/volta/releases/latest/download";
        assert_eq!(channel_url(github, "latest.json", ""), format!("{github}/latest.json"));
        assert_eq!(channel_url(github, "changelog.md", "0.2.0.5"), "https://github.com/stellakamikaze/volta/releases/download/v0.2.0.5/changelog.md");
        for base in ["https://canale.example/volta", "file:///tmp/canale"] {
            assert_eq!(channel_url(base, "latest.json", ""), format!("{base}/app/latest.json"));
            assert_eq!(channel_url(base, "changelog.md", "0.2.0.5"), format!("{base}/app/0.2.0.5/changelog.md"));
        }
        assert!(VOLTA_RELEASES.ends_with(GITHUB_LATEST) || option_env!("VOLTA_RELEASES_URL").is_some(), "the build's channel is the public repo");
    }

    #[test]
    fn check_from_reads_a_github_channel() {
        use std::io::{Read, Write};
        use std::net::TcpListener;

        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let base = format!("http://{}/o/r/releases/latest/download", listener.local_addr().unwrap());
        let server = std::thread::spawn(move || {
            let (mut stream, _) = listener.accept().unwrap();
            stream.set_read_timeout(Some(Duration::from_secs(5))).unwrap();
            let mut request = Vec::new();
            while !request.ends_with(b"\r\n\r\n") {
                let mut byte = [0];
                stream.read_exact(&mut byte).unwrap();
                request.push(byte[0]);
            }
            let found = request.starts_with(b"GET /o/r/releases/latest/download/latest.json HTTP/1.1\r\n");
            let body = format!(r#"{{"version":"{}"}}"#, env!("VOLTA_VERSIONE"));
            if found {
                write!(stream, "HTTP/1.1 200 OK\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{body}", body.len()).unwrap();
            } else {
                write!(stream, "HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\nConnection: close\r\n\r\n").unwrap();
            }
            String::from_utf8_lossy(&request).lines().next().unwrap_or_default().to_owned()
        });
        let checked = latest_app(&base);
        let request = server.join().unwrap();
        assert_eq!(checked, Ok(None), "asked for {request}");
    }

    #[cfg(unix)]
    #[test]
    fn check_from_reads_a_file_channel() {
        let work = std::env::temp_dir().join(format!("volta-file-channel-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&work);
        let mirror = work.join("canale");
        std::fs::create_dir_all(mirror.join("app")).unwrap();
        let config = work.join("arturo.json");
        std::fs::write(&config, serde_json::json!({ "app_canale": format!("file://{}", mirror.display()) }).to_string()).unwrap();
        let channel = app_channel(None, &config);
        // No manifest yet: the check fails, so it did look in the mirror.
        assert!(latest_app(&channel).is_err());
        std::fs::write(mirror.join("app/latest.json"), r#"{"generation":1}"#).unwrap();
        assert_eq!(latest_app(&channel), Err("app/latest.json: no version".into()));
        std::fs::write(mirror.join("app/latest.json"), serde_json::json!({ "version": env!("VOLTA_VERSIONE") }).to_string()).unwrap();
        assert_eq!(latest_app(&channel), Ok(None));
        std::fs::remove_dir_all(work).unwrap();
    }

    #[test]
    fn startup_applies_only_a_newer_version_and_never_relaunches_twice() {
        assert_eq!(startup_target("0.1.7", Some("0.1.8"), None), Some("0.1.8"));
        for staged in [None, Some("0.1.6"), Some("0.1.7")] {
            assert_eq!(startup_target("0.1.7", staged, None), None);
        }
        for expected in ["0.1.7", "0.1.8", "0.1.9"] {
            assert_eq!(startup_target("0.1.7", Some("0.1.8"), Some(expected)), None);
        }
    }

    #[cfg(unix)]
    #[test]
    fn stages_need_a_receipt_and_a_matching_executable() {
        let work = std::env::temp_dir().join(format!("herdr-update-{}", std::process::id()));
        let root = work.join(PACKED);
        let staged = beside(&root, ".new");
        let receipt = beside(&root, ".new.json");
        let exe = exe_in(&staged);
        std::fs::create_dir_all(exe.parent().unwrap()).unwrap();
        write_version_script(&exe, "0.1.8");
        assert_eq!(staged_version(&root), None);
        assert!(staged.is_dir()); // Legacy stages are left for the checker.
        std::fs::write(&receipt, r#"{"version":"0.1.8"}"#).unwrap();
        assert_eq!(staged_version(&root).as_deref(), Some("0.1.8"));
        std::fs::write(&receipt, r#"{"version":"0.1.9"}"#).unwrap();
        assert_eq!(staged_version(&root), None);
        assert!(!staged.exists());
        assert!(!receipt.exists());
        std::fs::create_dir_all(exe.parent().unwrap()).unwrap();
        std::fs::write(&exe, "corrupt").unwrap();
        std::fs::write(&receipt, r#"{"version":"0.1.8"}"#).unwrap();
        assert_eq!(staged_version(&root), None);
        assert!(!staged.exists());
        std::fs::remove_dir_all(work).unwrap();
    }

    // Windows' remove_dir_all deletes the file blocker, so the swap goes through there.
    #[cfg(unix)]
    #[test]
    fn failed_swap_keeps_the_download_and_reports_the_os_error() {
        let work = std::env::temp_dir().join(format!("herdr-update-blocked-{}", std::process::id()));
        let root = work.join(PACKED);
        let staged = beside(&root, ".new");
        let receipt = beside(&root, ".new.json");
        let old = beside(&root, ".old");
        std::fs::create_dir_all(&root).unwrap();
        std::fs::create_dir_all(&staged).unwrap();
        std::fs::write(&receipt, r#"{"version":"9.9.9"}"#).unwrap();
        // A file at the backup path blocks renaming the installed folder.
        std::fs::write(&old, "blocker").unwrap();
        let error = swap(&root).unwrap_err();
        assert!(error.raw_os_error().is_some(), "{error}");
        assert!(root.is_dir());
        assert!(staged.is_dir());
        assert!(receipt.is_file());
        assert_eq!(std::fs::read_to_string(&old).unwrap(), "blocker");
        std::fs::remove_dir_all(work).unwrap();
    }

    #[test]
    fn failed_install_restores_the_previous_version() {
        let work = std::env::temp_dir().join(format!("herdr-update-rollback-{}", std::process::id()));
        let root = work.join(PACKED);
        std::fs::create_dir_all(&root).unwrap();
        std::fs::write(root.join("previous"), "keep me").unwrap();
        // The missing stage fails only after the installed folder was moved.
        let error = swap(&root).unwrap_err();
        assert_eq!(error.kind(), std::io::ErrorKind::NotFound);
        assert_eq!(std::fs::read_to_string(root.join("previous")).unwrap(), "keep me");
        assert!(!beside(&root, ".old").exists());
        std::fs::remove_dir_all(work).unwrap();
    }

    #[cfg(target_os = "macos")]
    #[test]
    fn reads_both_bundle_names() {
        // Volta: a release from before 12/11/2026 is `Volta Celeste.app`, a new one `Volta.app`.
        let work = std::env::temp_dir().join(format!("volta-names-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&work);
        let old = work.join(PACKED_OLD);
        std::fs::create_dir_all(old.join("Contents/MacOS")).unwrap();
        std::fs::write(old.join(MACOS_EXE_OLD), "").unwrap();
        assert_eq!(packed_in(&work), old);
        assert_eq!(exe_in(&old), old.join(MACOS_EXE_OLD));
        // The new executable inside the old folder (an install updated in place) wins.
        std::fs::write(old.join(MACOS_EXE), "").unwrap();
        assert_eq!(exe_in(&old), old.join(MACOS_EXE));
        let new = work.join(PACKED);
        std::fs::create_dir_all(new.join("Contents/MacOS")).unwrap();
        assert_eq!(packed_in(&work), new);
        assert_eq!(exe_in(&new), new.join(MACOS_EXE));
        std::fs::remove_dir_all(work).unwrap();
    }

    #[test]
    fn the_requirement_names_volta_s_certificate_by_fingerprint() {
        // The one copy, arturo/firme/volta-app.requisito, read whole: identifier and leaf fingerprint.
        assert_eq!(APP_REQUIREMENT, include_str!("../arturo/firme/volta-app.requisito").trim());
        let fingerprint = APP_REQUIREMENT.strip_prefix("identifier \"org.stellakamikaze.volta-celeste\" and certificate leaf = H\"").and_then(|rest| rest.strip_suffix('"'));
        assert!(fingerprint.is_some_and(|f| f.len() == 40 && f.chars().all(|c| c.is_ascii_hexdigit())), "{APP_REQUIREMENT}");
        let command = verify_command(Path::new("/x/Volta.app"));
        let args: Vec<_> = command.get_args().map(|a| a.to_string_lossy().into_owned()).collect();
        assert_eq!(command.get_program(), "/usr/bin/codesign");
        assert_eq!(args, ["--verify", "--deep", "--strict", &format!("-R={APP_REQUIREMENT}"), "/x/Volta.app"]);
    }

    #[cfg(unix)]
    fn output(code: i32, stderr: &str) -> std::process::Output {
        use std::os::unix::process::ExitStatusExt;
        std::process::Output { status: std::process::ExitStatus::from_raw(code << 8), stdout: Vec::new(), stderr: stderr.as_bytes().to_vec() }
    }

    #[cfg(unix)]
    #[test]
    fn a_release_takes_only_volta_s_signature_and_never_re_signs() {
        let work = std::env::temp_dir().join(format!("herdr-release-signature-{}", std::process::id()));
        let plist = work.join("Contents/Info.plist");
        std::fs::create_dir_all(plist.parent().unwrap()).unwrap();
        std::fs::write(&plist, "unchanged plist").unwrap();
        let never = || -> Result<std::process::Output, String> { panic!("a release doesn't look at the signature's name") };
        for release in [true, false] {
            assert_eq!(prepare_macos_bundle(&work, release, &output(0, ""), never), Ok(()));
        }
        // The right name with another fingerprint, ad hoc, unsigned: codesign -R refuses them all.
        for refused in [(3, "Volta.app: test-requirement: code failed to satisfy specified code requirement(s)"), (1, "Volta.app: code object is not signed at all")] {
            let err = prepare_macos_bundle(&work, true, &output(refused.0, refused.1), never).unwrap_err();
            assert_eq!(err, format!("the download isn't signed with Volta's certificate: {}", refused.1));
        }
        // A dev build refuses a signature it doesn't know, unchanged too.
        let unknown = || Ok(output(1, "codesign: internal error"));
        assert_eq!(prepare_macos_bundle(&work, false, &output(3, "refused"), unknown), Err("cannot determine app signature: codesign: internal error".into()));
        assert_eq!(std::fs::read_to_string(plist).unwrap(), "unchanged plist");
        assert_eq!(std::fs::read_dir(work.join("Contents")).unwrap().count(), 1);
        std::fs::remove_dir_all(work).unwrap();
    }

    #[test]
    fn a_dev_build_re_signs_only_ad_hoc_or_unsigned() {
        let release = include_str!("../scripts/fixtures/codesign/developer-id.txt");
        let adhoc = include_str!("../scripts/fixtures/codesign/adhoc.txt");
        let unsigned = include_str!("../scripts/fixtures/codesign/unsigned.txt");
        let local = "Executable=/x\nIdentifier=org.stellakamikaze.volta-celeste\nAuthority=Arturo firma locale\nSignature size=1234";
        assert_eq!(dev_signature(true, adhoc), Ok(()));
        assert_eq!(dev_signature(false, unsigned), Ok(()));
        for (success, output) in [(true, release), (true, local), (false, release), (false, adhoc), (true, unsigned), (true, ""), (false, "codesign: internal error"), (true, "Authority=Apple Development: Someone")] {
            assert!(dev_signature(success, output).unwrap_err().starts_with("cannot determine app signature:"));
        }
    }

    #[test]
    fn archive_paths_stay_inside_the_app() {
        let ok = format!("{PACKED}/\n{PACKED}/Contents/\n./{PACKED}/Contents/Info.plist\r\n./\n");
        assert_eq!(archive_paths(&ok), Ok(()));
        for bad in ["/etc/passwd".to_owned(), "../x".to_owned(), format!("{PACKED}/../../x"), format!("{PACKED}\\..\\x"), format!("{PACKED}/\nbeside"), format!("{PACKED}x/a"), format!("./../{PACKED}/a"), "C:/x".to_owned()] {
            assert!(archive_paths(&bad).unwrap_err().starts_with("the download has a path outside the app:"), "{bad}");
        }
        assert_eq!(archive_paths(""), Err("the download is empty".into()));
        assert_eq!(archive_paths("./\n"), Err("the download is empty".into()));
    }

    #[cfg(unix)]
    #[test]
    fn a_package_with_a_link_is_refused_before_unpacking() {
        let work = std::env::temp_dir().join(format!("herdr-archive-links-{}", std::process::id()));
        for kind in ["symlink", "hardlink"] {
            let from = work.join(kind).join("from");
            let to = work.join(kind).join("to");
            std::fs::create_dir_all(from.join(PACKED)).unwrap();
            std::fs::create_dir_all(&to).unwrap();
            std::fs::write(from.join(PACKED).join("a"), "a").unwrap();
            let link = from.join(PACKED).join("b");
            if kind == "symlink" { std::os::unix::fs::symlink("/tmp", link).unwrap() } else { std::fs::hard_link(from.join(PACKED).join("a"), link).unwrap() }
            let archive = work.join(kind).join("x.tar.gz");
            run(Command::new("tar").arg("-czf").arg(&archive).arg("-C").arg(&from).arg(PACKED)).unwrap();
            let sha = sha256(&std::fs::read(&archive).unwrap());
            let err = unpack(&format!("file://{}", archive.display()), &sha, &to, true).unwrap_err();
            assert!(err.starts_with("the download has a link:"), "{kind}: {err}");
            assert!(!to.join(PACKED).exists(), "{kind}: unpacked");
        }
        std::fs::remove_dir_all(work).unwrap();
    }

    #[cfg(target_os = "macos")]
    #[test]
    fn a_release_never_runs_a_stage_volta_did_not_sign() {
        let work = std::env::temp_dir().join(format!("herdr-stage-signature-{}", std::process::id()));
        let root = work.join(PACKED);
        let staged = beside(&root, ".new");
        let receipt = beside(&root, ".new.json");
        let ran = work.join("ran");
        std::fs::create_dir_all(exe_in(&staged).parent().unwrap()).unwrap();
        write_version_script(&exe_in(&staged), "9.9.9");
        // In a child, like write_version_script.
        run(Command::new("sh").args(["-c", "printf \"touch '%s'\\n\" \"$2\" >> \"$1\"", "sh"]).arg(exe_in(&staged)).arg(&ran)).unwrap();
        std::fs::write(&receipt, r#"{"version":"9.9.9"}"#).unwrap();
        assert_eq!(staged_in(&root, false).as_deref(), Some("9.9.9"));
        assert!(ran.exists());
        std::fs::remove_file(&ran).unwrap();
        assert_eq!(staged_in(&root, true), None);
        assert!(!ran.exists(), "an unsigned stage ran");
        assert!(!staged.exists() && !receipt.exists());
        std::fs::remove_dir_all(work).unwrap();
    }

    #[cfg(target_os = "macos")]
    #[test]
    fn real_codesign_refuses_an_ad_hoc_bundle_with_the_requirement() {
        // A bundle of /usr/bin/true, signed ad hoc: its signature holds, the requirement refuses it.
        let work = std::env::temp_dir().join(format!("herdr-adhoc-requirement-{}", std::process::id()));
        let app = work.join("Prova.app");
        std::fs::create_dir_all(app.join("Contents/MacOS")).unwrap();
        std::fs::write(app.join("Contents/Info.plist"), r#"<?xml version="1.0" encoding="UTF-8"?><plist version="1.0"><dict><key>CFBundleIdentifier</key><string>org.stellakamikaze.volta-celeste</string><key>CFBundleExecutable</key><string>Volta</string></dict></plist>"#).unwrap();
        std::fs::copy("/usr/bin/true", app.join("Contents/MacOS/Volta")).unwrap();
        run(Command::new("/usr/bin/codesign").args(["--force", "--sign", "-", "--identifier", "org.stellakamikaze.volta-celeste"]).arg(&app)).unwrap();
        run(Command::new("/usr/bin/codesign").args(["--verify", "--deep", "--strict"]).arg(&app)).unwrap();
        let verified = verify_command(&app).output().unwrap();
        assert_eq!(verified.status.code(), Some(3), "{}", String::from_utf8_lossy(&verified.stderr));
        let never = || -> Result<std::process::Output, String> { panic!("a release doesn't look at the signature's name") };
        assert!(prepare_macos_bundle(&app, true, &verified, never).unwrap_err().starts_with("the download isn't signed with Volta's certificate:"));
        std::fs::remove_dir_all(work).unwrap();
    }

    #[cfg(target_os = "macos")]
    #[test]
    #[ignore = "downloads the current release; runs real codesign on isolated bundles"]
    fn macos_unpack_preserves_release_signature_and_prepares_dev_builds() {
        let version = env!("CARGO_PKG_VERSION");
        let manifest: serde_json::Value = serde_json::from_str(&curl_text(&format!("{}/app/{version}/manifest.json", app_releases())).unwrap()).unwrap();
        let work = std::env::temp_dir().join(format!("herdr-signature-test-{}", std::process::id()));
        let signed = work.join("signed");
        let reference = work.join("reference");
        std::fs::create_dir_all(&signed).unwrap();
        std::fs::create_dir_all(&reference).unwrap();
        let entry = &manifest["targets"][target()];
        let app = unpack(entry["url"].as_str().unwrap(), entry["sha256"].as_str().unwrap(), &signed, true).unwrap();
        run(&mut verify_command(&app)).unwrap();
        // The same build against another fingerprint: the name alone never passes.
        let last = APP_REQUIREMENT.len() - 2;
        let other = format!("{}{}\"", &APP_REQUIREMENT[..last], if &APP_REQUIREMENT[last..=last] == "0" { "1" } else { "0" });
        assert_ne!(other, APP_REQUIREMENT);
        let refused = Command::new("/usr/bin/codesign").args(["--verify", "--deep", "--strict"]).arg(format!("-R={other}")).arg(&app).output().unwrap();
        assert_eq!(refused.status.code(), Some(3), "{}", String::from_utf8_lossy(&refused.stderr));
        run(Command::new("tar").arg("-xzf").arg(signed.join("app.tar.gz")).arg("-C").arg(&reference)).unwrap();
        for file in ["Contents/Info.plist", MACOS_EXE, "Contents/_CodeSignature/CodeResources"] {
            assert_eq!(std::fs::read(app.join(file)).unwrap(), std::fs::read(reference.join(PACKED).join(file)).unwrap(), "{file} was modified");
        }
        for kind in ["adhoc", "unsigned"] {
            let source = reference.join(PACKED);
            let mut codesign = Command::new("/usr/bin/codesign");
            if kind == "adhoc" {
                codesign.args(["--force", "--sign", "-"]);
            } else {
                codesign.arg("--remove-signature");
            }
            run(codesign.arg(&source)).unwrap();
            let archive = work.join(format!("{kind}.tar.gz"));
            run(Command::new("tar").arg("-czf").arg(&archive).arg("-C").arg(&reference).arg(PACKED)).unwrap();
            let dev = work.join(kind);
            std::fs::create_dir_all(&dev).unwrap();
            let sha = sha256(&std::fs::read(&archive).unwrap());
            let url = format!("file://{}", archive.display());
            let release = work.join(format!("{kind}-release"));
            std::fs::create_dir_all(&release).unwrap();
            let err = unpack(&url, &sha, &release, true).unwrap_err();
            assert!(err.starts_with("the download isn't signed with Volta's certificate:"), "{kind}: {err}");
            let app = unpack(&url, &sha, &dev, false).unwrap();
            let signature = Command::new("/usr/bin/codesign").arg("-dvv").arg(&app).output().unwrap();
            assert!(signature.status.success());
            let signature = String::from_utf8_lossy(&signature.stderr);
            assert!(signature.lines().any(|line| line == "Signature=adhoc"));
            run(Command::new("/usr/bin/codesign").args(["--verify", "--deep", "--strict"]).arg(&app)).unwrap();
            let path = Command::new("/usr/libexec/PlistBuddy").args(["-c", "Print :LSEnvironment:PATH"]).arg(app.join("Contents/Info.plist")).output().unwrap();
            assert!(path.status.success());
            assert!(String::from_utf8_lossy(&path.stdout).contains("/opt/homebrew/bin"));
        }
        std::fs::remove_dir_all(work).unwrap();
    }

    #[test]
    fn versions_compare_like_semver() {
        assert!(newer("0.2.0", "0.1.9"));
        assert!(newer("0.10.0", "0.9.0"));
        assert!(newer("1.0.0", "1.0.0-rc.1"));
        assert!(!newer("1.0.0-rc.1", "1.0.0"));
        assert!(!newer("0.1.0", "0.1.0"));
        assert!(!newer("0.0.9", "0.1.0"));
    }

    // Volta (#5631): a build of the same Herdr tag carries a fourth number, VOLTA_BUILD from volta-sync.sh.
    #[test]
    fn volta_builds_of_one_tag_are_ordered_and_the_next_tag_wins() {
        assert!(newer("0.1.15.1201", "0.1.15"), "an app without a build number does not take the first Volta build");
        assert!(newer("0.1.15.1201", "0.1.15.1199"), "a later Volta build of the same tag is not newer");
        assert!(!newer("0.1.15.1199", "0.1.15.1201"));
        assert!(!newer("0.1.15.1201", "0.1.15.1201"));
        assert!(newer("0.1.16", "0.1.15.1201"), "the next Herdr tag does not win over a Volta build");
        assert!(!newer("0.1.15", "0.1.15.1201"), "a plain build replaces a Volta build of its own tag");
    }

    #[test]
    fn after_app_update_targets_latest_only_in_our_generation() {
        let release = |version: &str, generation| CoreRelease { version: version.into(), generation };
        let latest = release("0.1.13", Some(1));
        assert_eq!(after_update_target("0.1.12", Some(&latest), 1, "0.1.11"), Some("0.1.13"));
        for have in ["0.1.13", "0.1.14"] {
            assert_eq!(after_update_target(have, Some(&latest), 1, "0.1.11"), Some("0.1.11"));
        }
        for latest in [None, Some(release("0.2.0", Some(2))), Some(release("0.1.13", None))] {
            assert_eq!(after_update_target("0.1.12", latest.as_ref(), 1, "0.1.11"), Some("0.1.11"));
            assert_eq!(after_update_target("0.1.4", latest.as_ref(), 1, "0.1.11"), None);
        }
        assert_eq!(after_update_target("0.1.4", Some(&latest), 1, "0.1.11"), None);
        assert_eq!(after_update_target("0.1.5", Some(&latest), 1, "0.1.11"), Some("0.1.13"));
        assert_eq!(after_update_target("0.1.5", None, 1, "0.1.11"), Some("0.1.11"));
    }

    #[test]
    fn sha256_is_hex() {
        assert_eq!(sha256(b"abc"), "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad");
    }
}
