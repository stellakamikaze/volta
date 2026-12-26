//! Volta (#7025): one `hc update` at a time on this machine. Two programs start it: this app (the person's
//! click, the first start after an update, the screen for a core too old) and the hourly round of
//! `volta_mod.py`, both between 2 and 6 in the morning. The turn is the folder the round already takes,
//! `programmi.lucchetto` in Volta's cache: who makes the folder has the turn and renews its date until done.
//! Who comes second waits, then finds the core up to date and changes nothing.

use std::fs::{File, create_dir, create_dir_all, metadata, remove_dir};
use std::path::{Path, PathBuf};
use std::sync::mpsc::{RecvTimeoutError, Sender, channel};
use std::time::{Duration, Instant, SystemTime};

/// The same times as `volta_mod.py`: VOLTA_CORE_ATTESA, the pause of core-aggiorna, LUCCHETTO_BATTE, PROGRAMMI_VECCHIO.
struct Pace {
    wait: Duration,
    step: Duration,
    beat: Duration,
    old: Duration,
}

const PACE: Pace = Pace {
    wait: Duration::from_secs(600),
    step: Duration::from_secs(5),
    beat: Duration::from_secs(10),
    old: Duration::from_secs(60 * 60),
};

/// The turn, given back when dropped.
pub(crate) struct Turn {
    folder: PathBuf,
    _renewing: Sender<()>,
}

impl Drop for Turn {
    fn drop(&mut self) {
        let _ = remove_dir(&self.folder);
    }
}

/// Waits for the turn. Err: what to tell the person when another update never ends.
pub(crate) fn take() -> Result<Turn, String> {
    take_in(&cache().join("programmi.lucchetto"), PACE)
}

/// Volta's cache, as `cache()` of `volta_mod.py` finds it.
fn cache() -> PathBuf {
    let env = |k: &str| std::env::var_os(k).filter(|v| !v.is_empty()).map(PathBuf::from);
    let home = std::env::home_dir().unwrap_or_else(|| "/".into());
    cache_in(env("VOLTA_CACHE"), env("HERDR_APP_HOME"), &home)
}

fn cache_in(cache: Option<PathBuf>, app: Option<PathBuf>, home: &Path) -> PathBuf {
    match (cache, app) {
        (Some(cache), _) => cache,
        (None, Some(app)) if app != home.join(".config/herdr-app") => app.join("cache/volta"),
        _ => home.join(".cache/volta"),
    }
}

fn take_in(folder: &Path, pace: Pace) -> Result<Turn, String> {
    take_with(folder, pace, std::thread::sleep)
}

/// `second_look`: the pause between the two looks at an old turn. A test waits there for the fact, not for the clock.
fn take_with(folder: &Path, pace: Pace, second_look: impl Fn(Duration)) -> Result<Turn, String> {
    if let Some(cache) = folder.parent() {
        create_dir_all(cache).map_err(|e| e.to_string())?;
    }
    let deadline = Instant::now() + pace.wait;
    while let Err(error) = create_dir(folder) {
        if error.kind() != std::io::ErrorKind::AlreadyExists {
            return Err(error.to_string());
        }
        if stale(folder, pace.old) {
            // After a sleep of the Mac its owner renews it within a beat: look twice before taking it away.
            second_look(pace.beat.mul_f32(1.5));
            if stale(folder, pace.old) {
                let _ = remove_dir(folder);
                continue;
            }
        }
        if Instant::now() >= deadline {
            return Err(crate::volta_marchio::CORE_BUSY.into());
        }
        std::thread::sleep(pace.step);
    }
    let (renewing, done) = channel();
    let mine = folder.to_path_buf();
    std::thread::spawn(move || {
        while done.recv_timeout(pace.beat) == Err(RecvTimeoutError::Timeout) {
            if renew(&mine).is_err() {
                return; // Windows doesn't open a folder: there the turn lasts `old`, longer than any update.
            }
        }
    });
    Ok(Turn { folder: folder.to_path_buf(), _renewing: renewing })
}

fn renew(folder: &Path) -> std::io::Result<()> {
    File::open(folder)?.set_modified(SystemTime::now())
}

fn stale(folder: &Path, old: Duration) -> bool {
    metadata(folder).and_then(|m| m.modified()).is_ok_and(|at| at.elapsed().is_ok_and(|age| age > old))
}

#[cfg(all(test, unix))]
mod tests {
    use super::*;

    fn pace(wait: u64) -> Pace {
        let ms = Duration::from_millis;
        Pace { wait: ms(wait), step: ms(10), beat: ms(100), old: Duration::from_secs(60) }
    }

    fn folder(name: &str) -> PathBuf {
        let cache = std::env::temp_dir().join(format!("volta-turno-{name}-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&cache);
        cache.join("programmi.lucchetto")
    }

    fn age(folder: &Path) {
        File::open(folder).unwrap().set_modified(SystemTime::now() - Duration::from_secs(3600)).unwrap();
    }

    #[test]
    fn a_second_update_waits_for_the_first() {
        let folder = folder("attesa");
        let first = take_in(&folder, pace(0)).unwrap();
        assert_eq!(take_in(&folder, pace(50)).err().as_deref(), Some(crate::volta_marchio::CORE_BUSY));
        assert!(folder.is_dir(), "giving up takes nothing away");
        let other = folder.clone();
        let second = std::thread::spawn(move || take_in(&other, pace(5000)).map(drop));
        std::thread::sleep(Duration::from_millis(50));
        drop(first);
        second.join().unwrap().unwrap();
        assert!(!folder.exists(), "the turn is given back");
    }

    #[test]
    fn only_a_turn_nobody_renews_is_taken_away() {
        let folder = folder("vecchio");
        let slept = take_in(&folder, pace(0)).unwrap();
        age(&folder);
        // The pause lasts until the owner renews, however late a busy computer wakes it (#7865).
        let renewed = |_| {
            let limit = Instant::now() + Duration::from_secs(30);
            while stale(&folder, pace(0).old) && Instant::now() < limit {
                std::thread::sleep(Duration::from_millis(5));
            }
        };
        assert!(take_with(&folder, pace(50), renewed).is_err(), "its owner is alive: it renews after the sleep");
        drop(slept);
        std::fs::create_dir_all(&folder).unwrap();
        age(&folder);
        assert!(take_in(&folder, pace(50)).is_ok(), "nobody renews it");
    }

    #[test]
    fn a_core_update_runs_inside_the_turn() {
        const CHILD: &str = "VOLTA_TEST_TURNO";
        if let Some(core) = std::env::var_os(CHILD) {
            crate::core_bin::use_core(core.into());
            assert_eq!(crate::core_bin::update_to(None).as_deref(), Ok("hc 9.9.9"));
            assert!(!cache().join("programmi.lucchetto").exists(), "the turn is given back");
            return;
        }
        // The core in use belongs to the whole process: the test runs again in one of its own.
        use std::os::unix::fs::PermissionsExt;
        let cache = folder("core").parent().unwrap().to_path_buf();
        create_dir_all(&cache).unwrap();
        let core = cache.join("hc");
        std::fs::write(&core, "#!/bin/sh\n[ -d \"$VOLTA_CACHE/programmi.lucchetto\" ] || { echo senza turno >&2; exit 1; }\necho '{\"now\":\"hc 9.9.9\"}'\n").unwrap();
        std::fs::set_permissions(&core, std::fs::Permissions::from_mode(0o755)).unwrap();
        let out = std::process::Command::new(std::env::current_exe().unwrap())
            .args(["--exact", "volta_turno::tests::a_core_update_runs_inside_the_turn", "--nocapture"])
            .env(CHILD, &core).env("VOLTA_CACHE", &cache).output().unwrap();
        assert!(out.status.success(), "{}\n{}", String::from_utf8_lossy(&out.stdout), String::from_utf8_lossy(&out.stderr));
    }

    #[test]
    fn the_turn_is_the_folder_of_volta_mod() {
        let home = Path::new("/casa");
        let find = |cache: Option<&str>, app: Option<&str>| cache_in(cache.map(Into::into), app.map(Into::into), home);
        assert_eq!(find(None, None), Path::new("/casa/.cache/volta"));
        assert_eq!(find(None, Some("/casa/.config/herdr-app")), Path::new("/casa/.cache/volta"));
        assert_eq!(find(None, Some("/prova")), Path::new("/prova/cache/volta"));
        assert_eq!(find(Some("/c"), Some("/prova")), Path::new("/c"));
    }
}
