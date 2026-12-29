//! Volta (#6757, #7024): the space bar held for the microphone. Held down, it opens the bridge of
//! `volta_microfono.py`; the repeated spaces wait for the audio, or the bridge types them on the other
//! machine (#6659). Kept out of terminal.rs so a new tag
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
    /// `bridge` whether the bridge's socket exists, `ready` whether audio flows, `paced` whether the
    /// bridge types the repeats on the other machine (#6659): none leaves from here then.
    pub(crate) fn step(&mut self, ev: SpaceEvent, bytes: &[u8], bridge: bool, ready: bool, paced: bool, now: Instant) -> SpaceStep {
        let mut step = SpaceStep::default();
        match ev {
            SpaceEvent::Down { held: true } if bridge && paced => {
                self.held = true;
                self.since.get_or_insert(now);
                self.queued.clear();
                step.signal = Some(b"1");
            }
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

/// What the bridge does for one terminal.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub(crate) struct Microphone<'a> {
    /// The bridge listens for this terminal.
    pub(crate) bridge: bool,
    /// Its capture sends audio.
    pub(crate) ready: bool,
    /// The terminal's id on the other machine, when the bridge types the repeated spaces there (#6659).
    pub(crate) paced: Option<&'a str>,
}

/// Volta (#6757): whether the bridge listens for the terminal at `address`, whether its capture
/// sends audio, and whether it types the repeats itself. The bridge serves one terminal, the one that attaches the session of the other
/// machine (`terminale` in shared `arturo.microfono`, written by volta.js): a space held in any other
/// terminal types as before and does not open the microphone (revisione del 5/12/2026).
pub(crate) fn microphone_state(address: &str) -> Microphone<'_> {
    if !cfg!(any(unix, windows)) || !serves(crate::mods::shared("arturo.microfono").as_ref(), address) {
        return Microphone::default();
    }
    state_in(&microphone_dir(), address)
}

/// `microfono.ritmo` is there while the other machine answers. Only a terminal of that machine's core
/// ("studio/t21") can be typed into from there.
fn state_in<'a>(dir: &std::path::Path, address: &'a str) -> Microphone<'a> {
    let bridge = listens(dir);
    let paced = address.split_once('/').map(|(_, id)| id).filter(|_| bridge && dir.join("microfono.ritmo").exists());
    Microphone { bridge, ready: dir.join("microfono.pronto").exists(), paced }
}

/// The message for the bridge: a repeat names the terminal when the bridge types there (#6659).
pub(crate) fn message(signal: &[u8], paced: Option<&str>) -> Vec<u8> {
    match paced {
        Some(id) if signal == b"1" => [b"1 ", id.as_bytes()].concat(),
        _ => signal.to_vec(),
    }
}

/// Volta (#7081): whether a program listens on the socket. A bridge that dies leaves its file behind, and
/// with `exists()` every held space waited a second and a half for it. `connect` sends nothing.
/// On Windows the bridge listens on a local UDP port written in `microfono.porta` (#7996): the system
/// removes that file when the bridge ends, however it ends, so the file alone says it is alive.
fn listens(_dir: &std::path::Path) -> bool {
    #[cfg(unix)]
    return std::os::unix::net::UnixDatagram::unbound().is_ok_and(|s| s.connect(_dir.join("microfono.sock")).is_ok());
    #[cfg(windows)]
    return port_in(_dir).is_some();
    #[cfg(not(any(unix, windows)))]
    false
}

/// Volta (#7996): the port and the key in `microfono.porta`, `<port> <key>`.
#[cfg(any(windows, test))]
fn port(text: &str) -> Option<(u16, &str)> {
    let (port, key) = text.trim_end().split_once(' ')?;
    let port = port.parse().ok().filter(|p| *p != 0)?;
    (!key.is_empty() && key.bytes().all(|b| b.is_ascii_hexdigit())).then_some((port, key))
}

#[cfg(windows)]
fn port_in(dir: &std::path::Path) -> Option<(u16, String)> {
    let text = std::fs::read_to_string(dir.join("microfono.porta")).ok()?;
    port(&text).map(|(p, key)| (p, key.to_owned()))
}

/// Volta (#7996): the message to the port of the bridge in `dir`, with its key in front: without it any
/// program of this machine could open the microphone.
#[cfg(windows)]
fn send_to_port(dir: &std::path::Path, msg: &[u8]) {
    if let Some((port, key)) = port_in(dir)
        && let Ok(s) = std::net::UdpSocket::bind(("127.0.0.1", 0))
        && s.set_nonblocking(true).is_ok()
    {
        let _ = s.send_to(&[key.as_bytes(), b" ", msg].concat(), ("127.0.0.1", port));
    }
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
    #[cfg(windows)]
    send_to_port(&microphone_dir(), _msg);
}

#[cfg(test)]
mod tests {
    use gpui::Keystroke;

    /// Volta (#6757): a held space bar, step by step: `at` is ms from the first press.
    fn space(h: &mut super::HeldSpace, ev: super::SpaceEvent, bridge: bool, ready: bool, t0: std::time::Instant, at: u64) -> super::SpaceStep {
        let bytes: &[u8] = if matches!(ev, super::SpaceEvent::Down { .. }) { b" " } else { b"" };
        h.step(ev, bytes, bridge, ready, false, t0 + std::time::Duration::from_millis(at))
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
        let dir = std::env::temp_dir().join(format!("volta-mic-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let socket = dir.join("microfono.sock");
        assert!(!super::listens(&dir), "no file");
        let bridge = std::os::unix::net::UnixDatagram::bind(&socket).unwrap();
        assert!(super::listens(&dir));
        drop(bridge);
        assert!(socket.exists(), "the file stays");
        // Another test that starts a program holds a copy of the descriptor between fork and exec: on 25/12/2026
        // the socket still answered right after the drop, in CI. Nobody may read it once those copies are gone.
        let end = std::time::Instant::now() + std::time::Duration::from_secs(5);
        while super::listens(&dir) && std::time::Instant::now() < end {
            std::thread::sleep(std::time::Duration::from_millis(10));
        }
        assert!(!super::listens(&dir), "and nobody reads it");
        std::fs::remove_dir_all(&dir).unwrap();
    }

    #[test]
    fn held_space_reads_the_port_and_the_key_of_the_bridge() {
        assert_eq!(super::port("50123 00ff12ab\n"), Some((50123, "00ff12ab")));
        for wrong in ["", "50123", "50123 ", "0 00ff", "70000 00ff", "50123 altro", "x 00ff"] {
            assert_eq!(super::port(wrong), None, "{wrong:?}");
        }
    }

    /// #7996: on Windows the bridge listens on a local port, and the held space reaches it with the key.
    #[cfg(windows)]
    #[test]
    fn held_space_reaches_the_bridge_on_windows() {
        let dir = std::env::temp_dir().join(format!("volta-mic-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        assert_eq!(super::state_in(&dir, "studio/t21"), super::Microphone::default(), "no bridge");
        let bridge = std::net::UdpSocket::bind(("127.0.0.1", 0)).unwrap();
        bridge.set_read_timeout(Some(std::time::Duration::from_secs(5))).unwrap();
        std::fs::write(dir.join("microfono.porta"), format!("{} 00ff12ab\n", bridge.local_addr().unwrap().port())).unwrap();
        std::fs::write(dir.join("microfono.ritmo"), "").unwrap();
        assert_eq!(super::state_in(&dir, "studio/t21"), super::Microphone { bridge: true, ready: false, paced: Some("t21") });
        super::send_to_port(&dir, &super::message(b"1", Some("t21")));
        let mut buf = [0u8; 64];
        let n = bridge.recv(&mut buf).unwrap();
        assert_eq!(&buf[..n], b"00ff12ab 1 t21");
        std::fs::remove_dir_all(&dir).unwrap();
    }

    /// #6659: over a Wi-Fi the repeats came with gaps of 200 ms, and Claude Code stopped listening mid-sentence.
    #[test]
    fn held_space_paced_by_the_bridge_sends_no_repeat() {
        use super::SpaceEvent::{Down, Tick, Up};
        let t0 = std::time::Instant::now();
        let at = |ms| t0 + std::time::Duration::from_millis(ms);
        let mut h = super::HeldSpace::default();
        assert_eq!(h.step(Down { held: false }, b" ", true, false, true, at(0)).send, vec![b" ".to_vec()], "the first space still goes at once");
        for ms in [225, 255, 1900] {
            let r = h.step(Down { held: true }, b" ", true, false, true, at(ms));
            assert_eq!((r.signal, r.send.len(), h.waiting()), (Some(&b"1"[..]), 0, false), "a repeat at {ms} ms only tells the bridge");
        }
        let r = h.step(Down { held: true }, b" ", true, true, false, at(1930));
        assert_eq!((r.signal, r.send.len()), (Some(&b"1"[..]), 1), "the other machine stopped answering: the repeats go from here again");
        assert_eq!(h.step(Up, b"", true, true, true, at(1960)).signal, Some(&b"0"[..]));
        assert!(h.step(Tick, b"", true, true, true, at(1990)).send.is_empty());
        assert_eq!(super::message(b"1", Some("t21")), b"1 t21");
        assert_eq!(super::message(b"0", Some("t21")), b"0");
        assert_eq!(super::message(b"1", None), b"1");
    }

    #[cfg(unix)]
    #[test]
    fn held_space_is_paced_only_in_a_terminal_of_the_other_machine() {
        let dir = std::env::temp_dir().join(format!("volta-mic-ritmo-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        std::fs::write(dir.join("microfono.ritmo"), "").unwrap();
        assert_eq!(super::state_in(&dir, "studio/t21").paced, None, "a bridge that died left its file: nobody types there");
        let _bridge = std::os::unix::net::UnixDatagram::bind(dir.join("microfono.sock")).unwrap();
        assert_eq!(super::state_in(&dir, "studio/t21").paced, Some("t21"));
        assert_eq!(super::state_in(&dir, "t3").paced, None, "a local terminal that attaches with ssh is not in the other core");
        std::fs::remove_file(dir.join("microfono.ritmo")).unwrap();
        assert_eq!(super::state_in(&dir, "studio/t21"), super::Microphone { bridge: true, ready: false, paced: None });
        std::fs::remove_dir_all(&dir).unwrap();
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
