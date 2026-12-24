//! Volta: the app's own log on file, with rotation (step 7 of the review, 18/11/2026).
//!
//! Until now `tracing` wrote only to stderr: from the Dock (and always on Windows, a window app)
//! that goes nowhere, so a warning before a crash was lost. Every line now also lands in
//! `volta.log`, in the system's log folder:
//!   macOS    ~/Library/Logs/Volta/
//!   Windows  %LOCALAPPDATA%\Volta\Logs\
//!   others   $XDG_STATE_HOME/volta/ (else ~/.local/state/volta/)
//! A test home (`HERDR_APP_HOME`) logs in `<home>/logs`, `VOLTA_LOG_DIR` wins over both.
//! Past `MAX` bytes the file moves to `volta.1.log` (the older ones up to `volta.<KEPT>.log`) and a
//! new one starts: at most (KEPT + 1) × MAX bytes on disk. `volta_mod.py diagnosi` reads the same
//! folder, with the same rules. Only the standard library: the tracing glue stays in main.rs.

use std::fs::{File, OpenOptions};
use std::io::{self, Write};
use std::path::{Path, PathBuf};
use std::sync::{Mutex, OnceLock};

pub const NAME: &str = "volta.log";
pub const MAX: u64 = 2 * 1024 * 1024;
pub const KEPT: usize = 4;

/// The log folder. `test_home` is the app's home when `HERDR_APP_HOME` picks one.
pub fn dir(test_home: Option<PathBuf>) -> Option<PathBuf> {
    if let Some(d) = std::env::var_os("VOLTA_LOG_DIR").filter(|d| !d.is_empty()) {
        return Some(PathBuf::from(d));
    }
    if let Some(h) = test_home {
        return Some(h.join("logs"));
    }
    let var = |k: &str| std::env::var_os(k).filter(|v| !v.is_empty()).map(PathBuf::from);
    if cfg!(windows) {
        var("LOCALAPPDATA").map(|l| l.join("Volta").join("Logs"))
    } else if cfg!(target_os = "macos") {
        var("HOME").map(|h| h.join("Library").join("Logs").join("Volta"))
    } else {
        var("XDG_STATE_HOME").or_else(|| var("HOME").map(|h| h.join(".local").join("state"))).map(|s| s.join("volta"))
    }
}

/// `volta.log`, `volta.1.log`, … : the n-th file of the rotation.
pub fn nth(dir: &Path, n: usize) -> PathBuf {
    if n == 0 { dir.join(NAME) } else { dir.join(format!("volta.{n}.log")) }
}

pub struct Log {
    dir: PathBuf,
    max: u64,
    file: Option<File>,
    len: u64,
    /// After a refused rotation: the length to pass before trying again.
    retry: u64,
}

impl Log {
    /// Opens (and creates) the log; a file already past `max` rotates first.
    pub fn open(dir: PathBuf, max: u64) -> io::Result<Log> {
        std::fs::create_dir_all(&dir)?;
        let mut log = Log { dir, max, file: None, len: 0, retry: 0 };
        let len = std::fs::metadata(nth(&log.dir, 0)).map(|m| m.len()).unwrap_or(0);
        if len >= max {
            log.rotate();
        }
        log.reopen()?;
        Ok(log)
    }

    fn reopen(&mut self) -> io::Result<()> {
        let f = OpenOptions::new().create(true).append(true).open(nth(&self.dir, 0))?;
        self.len = f.metadata().map(|m| m.len()).unwrap_or(0);
        self.file = Some(f);
        Ok(())
    }

    /// volta.log → volta.1.log → … → volta.KEPT.log, the oldest dropped. Never fails: a rename the
    /// system refuses leaves the files as they are, and writing goes on in the same file. The live file
    /// moves first: on Windows another program may hold it, and every line would then drop an old file
    /// and shift the others for nothing (#7081). The next try comes after another tenth of `max`.
    fn rotate(&mut self) {
        self.file = None; // Windows does not rename an open file
        let (live, aside) = (nth(&self.dir, 0), self.dir.join("volta.rotating.log"));
        if std::fs::rename(&live, &aside).is_err() {
            let len = std::fs::metadata(&live).map(|m| m.len()).unwrap_or(0);
            self.retry = len + self.max / 10;
            return;
        }
        self.retry = 0;
        let _ = std::fs::remove_file(nth(&self.dir, KEPT));
        for n in (1..KEPT).rev() {
            let from = nth(&self.dir, n);
            if from.exists() {
                let _ = std::fs::rename(&from, nth(&self.dir, n + 1));
            }
        }
        let _ = std::fs::rename(&aside, nth(&self.dir, 1));
    }

    pub fn write_line(&mut self, buf: &[u8]) -> io::Result<()> {
        if self.len > 0 && self.len + buf.len() as u64 > self.max.max(self.retry) {
            self.rotate();
            self.reopen()?;
        }
        if self.file.is_none() {
            self.reopen()?;
        }
        if let Some(f) = self.file.as_mut() {
            f.write_all(buf)?;
            self.len += buf.len() as u64;
        }
        Ok(())
    }
}

static LOG: OnceLock<Mutex<Log>> = OnceLock::new();

/// Opens the app's log once; `Err` leaves only stderr (the app starts anyway).
pub fn init(dir: PathBuf) -> io::Result<PathBuf> {
    let log = Log::open(dir.clone(), MAX)?;
    let _ = LOG.set(Mutex::new(log));
    Ok(nth(&dir, 0))
}

/// What `tracing_subscriber` writes into: the file (when open) and stderr.
pub struct Writer;

impl Write for Writer {
    fn write(&mut self, buf: &[u8]) -> io::Result<usize> {
        if let Some(log) = LOG.get() {
            let mut log = log.lock().unwrap_or_else(|p| p.into_inner());
            let _ = log.write_line(buf); // a full disk must not stop the app
        }
        let _ = io::stderr().write_all(buf);
        Ok(buf.len())
    }

    fn flush(&mut self) -> io::Result<()> {
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn tmp(name: &str) -> PathBuf {
        let d = std::env::temp_dir().join(format!("volta-applog-{name}-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&d);
        d
    }

    #[test]
    fn rotates_past_max_and_keeps_kept_files() {
        let d = tmp("ruota");
        let mut log = Log::open(d.clone(), 100).unwrap();
        for i in 0..40 {
            log.write_line(format!("riga {i:02} ..............\n").as_bytes()).unwrap();
        }
        // every file stays within max, the newest line is in volta.log, at most KEPT old files
        for n in 0..=KEPT {
            let len = std::fs::metadata(nth(&d, n)).unwrap().len();
            assert!(len <= 100, "{} is {len} bytes", nth(&d, n).display());
        }
        assert!(!nth(&d, KEPT + 1).exists());
        assert!(std::fs::read_to_string(nth(&d, 0)).unwrap().contains("riga 39"));
        assert!(std::fs::read_to_string(nth(&d, 1)).unwrap().contains("riga 3"));
        let _ = std::fs::remove_dir_all(&d);
    }

    /// #7081: a live file that cannot move costs no old file, and rotation starts again when it can.
    #[test]
    fn a_refused_rotation_keeps_the_old_files() {
        let d = tmp("rifiuta");
        let mut log = Log::open(d.clone(), 100).unwrap();
        for n in 1..=KEPT {
            std::fs::write(nth(&d, n), format!("vecchio {n}")).unwrap();
        }
        // a folder with a file in it, where the live file would go: the rename is refused on every system
        let wall = d.join("volta.rotating.log");
        std::fs::create_dir_all(wall.join("x")).unwrap();
        for i in 0..40 {
            log.write_line(format!("riga {i:02} ..............\n").as_bytes()).unwrap();
        }
        for n in 1..=KEPT {
            assert_eq!(std::fs::read_to_string(nth(&d, n)).unwrap(), format!("vecchio {n}"));
        }
        assert_eq!(std::fs::read_to_string(nth(&d, 0)).unwrap().lines().count(), 40, "no line is lost");
        std::fs::remove_dir_all(&wall).unwrap();
        log.write_line(b"dopo\n").unwrap();
        assert_eq!(std::fs::read_to_string(nth(&d, 0)).unwrap(), "dopo\n");
        assert_eq!(std::fs::read_to_string(nth(&d, 2)).unwrap(), "vecchio 1");
        let _ = std::fs::remove_dir_all(&d);
    }

    #[test]
    fn a_full_file_rotates_at_open() {
        let d = tmp("apre");
        std::fs::create_dir_all(&d).unwrap();
        std::fs::write(nth(&d, 0), vec![b'x'; 150]).unwrap();
        let mut log = Log::open(d.clone(), 100).unwrap();
        log.write_line(b"nuova\n").unwrap();
        assert_eq!(std::fs::read_to_string(nth(&d, 0)).unwrap(), "nuova\n");
        assert_eq!(std::fs::metadata(nth(&d, 1)).unwrap().len(), 150);
        let _ = std::fs::remove_dir_all(&d);
    }

    #[test]
    fn dir_rules() {
        // VOLTA_LOG_DIR is not set by cargo test; the test home wins over the system folder
        if std::env::var_os("VOLTA_LOG_DIR").is_none() {
            assert_eq!(dir(Some(PathBuf::from("/prova"))), Some(PathBuf::from("/prova/logs")));
            let d = dir(None).unwrap();
            if cfg!(target_os = "macos") {
                assert!(d.ends_with("Library/Logs/Volta"), "{}", d.display());
            }
        }
    }
}
