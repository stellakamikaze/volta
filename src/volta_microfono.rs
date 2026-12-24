//! Volta (#6757, #7024): the space bar held for the microphone. Held down, it opens the bridge of
//! `volta_microfono.py`; the repeated spaces wait for the audio. Kept out of terminal.rs so a new tag
//! of Herdr merges there with only the hooks: two fields, the space branch of key_down, key_up and
//! space_step.

use gpui::Keystroke;
use std::path::PathBuf;
use std::time::{Duration, Instant};

/// Volta (#6757): the longest wait of the repeated spaces for the microphone.
const SPACE_WAIT_MAX: Duration = Duration::from_millis(1500);
/// Volta (#6757): how often the waiting spaces check for the microphone.
pub(crate) const SPACE_WAIT_TICK: Duration = Duration::from_millis(30);

/// Volta (#6757): the space bar held down opens the microphone bridge of
/// `volta_microfono.py`, which otherwise sends silence and keeps the webcam
/// light off. Each repeat says `1` on its socket, the release `0`. While the
/// capture opens (no `microfono.pronto` yet) the repeated spaces wait here:
/// Claude Code starts listening after a few repeats, and audio that does not
/// flow yet would lose the first words. The first space always goes at once.
#[derive(Default)]
pub(crate) struct HeldSpace {
    /// A repeat came since the press: the release tells the bridge.
    held: bool,
    /// When the first repeat of this press came.
    since: Option<Instant>,
    /// Repeated spaces waiting for the capture, one entry per key.
    queued: Vec<Vec<u8>>,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) enum SpaceEvent {
    /// A space without modifiers; `held` is the OS key repeat.
    Down { held: bool },
    Up,
    Tick,
}

/// What a space event does: what to tell the bridge and the keys that go to the program.
#[derive(Debug, Default, PartialEq)]
pub(crate) struct SpaceStep {
    pub(crate) signal: Option<&'static [u8]>,
    pub(crate) send: Vec<Vec<u8>>,
}

impl HeldSpace {
    /// `bytes` is what the key sends to the program (empty for Up and Tick),
    /// `bridge` whether the bridge's socket exists, `ready` whether audio flows.
    pub(crate) fn step(&mut self, ev: SpaceEvent, bytes: &[u8], bridge: bool, ready: bool, now: Instant) -> SpaceStep {
        let mut step = SpaceStep::default();
        match ev {
            SpaceEvent::Down { held: false } => {
                *self = HeldSpace::default();
                step.send = vec![bytes.to_vec()];
            }
            SpaceEvent::Down { held: true } => {
                self.held = true;
                let since = *self.since.get_or_insert(now);
                if bridge {
                    step.signal = Some(b"1");
                }
                if bridge && !ready && now.saturating_duration_since(since) < SPACE_WAIT_MAX {
                    self.queued.push(bytes.to_vec());
                } else {
                    step.send = std::mem::take(&mut self.queued);
                    step.send.push(bytes.to_vec());
                }
            }
            SpaceEvent::Up => {
                if self.held {
                    step.signal = Some(b"0");
                }
                *self = HeldSpace::default();
            }
            SpaceEvent::Tick => {
                let waited = self.since.is_some_and(|s| now.saturating_duration_since(s) >= SPACE_WAIT_MAX);
                if !self.queued.is_empty() && (ready || waited || !bridge) {
                    step.send = std::mem::take(&mut self.queued);
                }
            }
        }
        step
    }

    pub(crate) fn waiting(&self) -> bool {
        !self.queued.is_empty()
    }
}

/// Volta (#6757): the space bar alone, the key that holds the microphone open.
pub(crate) fn is_bare_space(k: &Keystroke) -> bool {
    k.key == "space" && !k.modifiers.modified()
}

/// Volta (#6757): the folder of the microphone bridge's files, as `cache()` in
/// `volta_microfono.py`: `VOLTA_CACHE`, else `<HERDR_APP_HOME>/cache/volta` for a
/// test window, else `~/.cache/volta`.
fn microphone_dir() -> PathBuf {
    let env = |k: &str| std::env::var_os(k).filter(|v| !v.is_empty()).map(PathBuf::from);
    if let Some(dir) = env("VOLTA_CACHE") {
        return dir;
    }
    let home = crate::mods::home();
    let standard = home.join(".config").join("herdr-app");
    match env("HERDR_APP_HOME") {
        Some(app) if app != standard => app.join("cache").join("volta"),
        _ => home.join(".cache").join("volta"),
    }
}

/// Volta (#6757): whether the bridge listens for the terminal at `address` and whether its capture
/// sends audio. The bridge serves one terminal, the one that attaches the session of the other
/// machine (`terminale` in shared `arturo.microfono`, written by volta.js): a space held in any other
/// terminal types as before and does not open the microphone (revisione del 5/12/2026).
pub(crate) fn microphone_state(address: &str) -> (bool, bool) {
    if !cfg!(unix) || !serves(crate::mods::shared("arturo.microfono").as_ref(), address) {
        return (false, false);
    }
    let dir = microphone_dir();
    (listens(&dir.join("microfono.sock")), dir.join("microfono.pronto").exists())
}

/// Volta (#7081): whether a program listens on the socket. A bridge that dies leaves its file behind, and
/// with `exists()` every held space waited a second and a half for it. `connect` sends nothing.
fn listens(_socket: &std::path::Path) -> bool {
    #[cfg(unix)]
    return std::os::unix::net::UnixDatagram::unbound().is_ok_and(|s| s.connect(_socket).is_ok());
    #[cfg(not(unix))]
    false
}

/// Volta: whether the bridge described by `m` (shared `arturo.microfono`) serves the terminal at `address`.
fn serves(m: Option<&serde_json::Value>, address: &str) -> bool {
    m.and_then(|m| m.get("terminale")).and_then(|t| t.as_str()) == Some(address)
}

/// Volta (#6757): one message to the bridge. Without a bridge there is no socket: the error is ignored.
/// Never blocks: a bridge that stopped reading fills its queue, and the window would hang (#7081).
pub(crate) fn microphone_signal(_msg: &[u8]) {
    #[cfg(unix)]
    if let Ok(s) = std::os::unix::net::UnixDatagram::unbound()
        && s.set_nonblocking(true).is_ok()
    {
        let _ = s.send_to(_msg, microphone_dir().join("microfono.sock"));
    }
}

#[cfg(test)]
mod tests {
    use gpui::Keystroke;

    /// Volta (#6757): a held space bar, step by step: `at` is ms from the first press.
    fn space(h: &mut super::HeldSpace, ev: super::SpaceEvent, bridge: bool, ready: bool, t0: std::time::Instant, at: u64) -> super::SpaceStep {
        let bytes: &[u8] = if matches!(ev, super::SpaceEvent::Down { .. }) { b" " } else { b"" };
        h.step(ev, bytes, bridge, ready, t0 + std::time::Duration::from_millis(at))
    }

    #[test]
    fn held_space_waits_for_the_microphone_then_types_every_space() {
        use super::SpaceEvent::{Down, Tick, Up};
        let t0 = std::time::Instant::now();
        let mut h = super::HeldSpace::default();
        let first = space(&mut h, Down { held: false }, true, false, t0, 0);
        assert_eq!((first.signal, first.send.concat()), (None, b" ".to_vec()), "the first space goes at once");
        for at in [225, 255, 285] {
            let r = space(&mut h, Down { held: true }, true, false, t0, at);
            assert_eq!((r.signal, r.send.concat()), (Some(&b"1"[..]), b"".to_vec()), "a repeat at {at} ms waits for the audio");
        }
        assert!(h.waiting());
        assert!(space(&mut h, Tick, true, false, t0, 300).send.is_empty(), "no audio yet: the spaces still wait");
        assert_eq!(space(&mut h, Tick, true, true, t0, 330).send, vec![b" ".to_vec(); 3], "audio flows: the waiting spaces go, all of them, one key each");
        assert!(!h.waiting());
        let r = space(&mut h, Down { held: true }, true, true, t0, 345);
        assert_eq!((r.signal, r.send.concat()), (Some(&b"1"[..]), b" ".to_vec()), "with audio a repeat goes at once");
        assert_eq!(space(&mut h, Up, true, true, t0, 400).signal, Some(&b"0"[..]), "the release tells the bridge");
    }

    #[test]
    fn held_space_released_before_the_audio_drops_its_spaces() {
        use super::SpaceEvent::{Down, Tick, Up};
        let t0 = std::time::Instant::now();
        let mut h = super::HeldSpace::default();
        space(&mut h, Down { held: false }, true, false, t0, 0);
        space(&mut h, Down { held: true }, true, false, t0, 225);
        let r = space(&mut h, Up, true, false, t0, 240);
        assert_eq!((r.signal, r.send.concat()), (Some(&b"0"[..]), b"".to_vec()));
        assert!(!h.waiting());
        assert!(space(&mut h, Tick, true, true, t0, 270).send.is_empty(), "nothing left to type after the release");
        assert_eq!(space(&mut h, Up, true, true, t0, 300).signal, None, "a press without repeats says nothing to the bridge");
    }

    #[test]
    fn held_space_stops_waiting_after_a_second_and_a_half() {
        use super::SpaceEvent::{Down, Tick};
        let t0 = std::time::Instant::now();
        let mut h = super::HeldSpace::default();
        space(&mut h, Down { held: false }, true, false, t0, 0);
        space(&mut h, Down { held: true }, true, false, t0, 225);
        space(&mut h, Down { held: true }, true, false, t0, 255);
        assert!(space(&mut h, Tick, true, false, t0, 1700).send.is_empty(), "under 1.5 s from the first repeat it still waits");
        assert_eq!(space(&mut h, Tick, true, false, t0, 1725).send, vec![b" ".to_vec(); 2], "the microphone never came: the spaces go anyway");
        assert_eq!(space(&mut h, Down { held: true }, true, false, t0, 1755).send, vec![b" ".to_vec()], "and the later repeats do not wait again");
    }

    #[test]
    fn held_space_opens_the_bridge_only_in_the_terminal_it_serves() {
        let m = serde_json::json!({"stato": "attivo", "macchina": "studio", "terminale": "studio/t21"});
        assert!(super::serves(Some(&m), "studio/t21"), "the terminal of the session of the other machine");
        assert!(!super::serves(Some(&m), "t3"), "a local terminal (a shell, vim) types its spaces as before");
        assert!(!super::serves(Some(&serde_json::json!({"stato": "attivo", "macchina": "studio"})), "studio/t21"), "no terminal named: no one holds the bridge");
        assert!(!super::serves(None, "studio/t21"));
    }

    #[cfg(unix)]
    #[test]
    fn held_space_ignores_the_socket_of_a_dead_bridge() {
        let socket = std::env::temp_dir().join(format!("volta-mic-{}.sock", std::process::id()));
        let _ = std::fs::remove_file(&socket);
        assert!(!super::listens(&socket), "no file");
        let bridge = std::os::unix::net::UnixDatagram::bind(&socket).unwrap();
        assert!(super::listens(&socket));
        drop(bridge);
        assert!(socket.exists(), "the file stays");
        assert!(!super::listens(&socket), "and nobody reads it");
        std::fs::remove_file(&socket).unwrap();
    }

    #[test]
    fn held_space_without_the_bridge_types_as_before() {
        use super::SpaceEvent::{Down, Up};
        let t0 = std::time::Instant::now();
        let mut h = super::HeldSpace::default();
        for (i, at) in [0, 225, 255, 285].into_iter().enumerate() {
            let r = space(&mut h, Down { held: i > 0 }, false, false, t0, at);
            assert_eq!((r.signal, r.send.concat()), (None, b" ".to_vec()));
        }
        assert!(!h.waiting());
        assert_eq!(space(&mut h, Up, false, false, t0, 300).signal, Some(&b"0"[..]), "the release is sent anyway: the bridge may have gone");
        assert!(super::is_bare_space(&Keystroke::parse("space").unwrap()));
        assert!(!super::is_bare_space(&Keystroke::parse("shift-space").unwrap()));
        assert!(!super::is_bare_space(&Keystroke::parse("a").unwrap()));
    }
}
