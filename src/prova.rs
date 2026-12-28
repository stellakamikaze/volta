//! VOLTA: `herdr-app prova <elements|key|hold|type|click|drag>`: keys and clicks from
//! inside the window, for a test window only.
//!
//! A test cannot press keys from outside: the system refuses synthetic input
//! to a process without the Accessibility permission, and nobody is there to
//! grant it. So the input enters where a real one would land in GPUI
//! (`Window::dispatch_event`, `Window::dispatch_keystroke`), one event per
//! window update, like the `simulate_*` helpers of the tests.
//!
//! The window answers only when all three hold, read at every request:
//! `HERDR_PROVA=1`, a `HERDR_APP_HOME` that is not the person's home, and an
//! `HC_SESSION` of its own. The person's window never fakes input.
//!
//! Elements are found by the `id` a mod gave them (`herdr_shell::element_registry`):
//! a `div`, `h_flex` or `v_flex` with an id of its own, not a component's id
//! and not the rows of a virtual list. Give the target's `div` an id.

use crate::mods;
use gpui::{
    App, AsyncWindowContext, KeyDownEvent, KeyUpEvent, Keystroke, Modifiers, MouseButton, MouseDownEvent, MouseMoveEvent, MouseUpEvent, Pixels,
    PlatformInput, Point, Window, point, px,
};
use herdr_shell::element_registry::{self, Found};
use serde_json::{Value, json};
use std::io::{BufRead, BufReader, Write};
#[cfg(unix)]
use std::os::unix::net::UnixStream;
use std::path::{Path, PathBuf};
use std::time::Duration;
#[cfg(windows)]
use uds_windows::UnixStream;

/// One request carries at most this many keys: the window answers within 5 s.
pub const MAX_KEYS: usize = 20;
/// `hold` keeps a key down at most this long: past it, the person's bench is stuck, not testing.
pub const MAX_HOLD: u64 = 30_000;
/// The key repeat of a Mac set to the fastest: the first repeat, and the ones after.
const REPEAT_AFTER: u64 = 225;
const REPEAT_EVERY: u64 = 30;
/// One request types at most this many characters; the caller splits a longer text.
pub const MAX_CHARS: usize = 200;
/// A drag crosses the way in this many moves, each on a frame of its own, like a hand.
const DRAG_STEPS: u8 = 8;

const HELP: &str = "\
herdr-app prova: keys and clicks inside a TEST window. The window answers only with
HERDR_PROVA=1, a HERDR_APP_HOME that is not ~/.config/herdr-app, and an HC_SESSION.

  herdr-app prova elements [--id ID | --prefix P]   the elements with an id, and where they are
  herdr-app prova key <key>...                      keys as in keys.json: cmd-n down enter cmd-enter escape
  herdr-app prova hold <key> <ms>                   keep a key down: press, repeats, release (30000 ms at most)
  herdr-app prova type <text>                       type into the focused field, at most 200 characters
  herdr-app prova click --id ID [--right]           click the middle of that element
  herdr-app prova click <x> <y> [--right]           click a point, in window pixels
  herdr-app prova drag --id ID --to ID [--hold]     press on the first element, move to the second, let go
                                                    (--hold: stay pressed there, for a `shot`; `prova drop` lets go)

An element is a div, h_flex or v_flex with an id of its own. Every answer is JSON;
an `error` exits 1. `herdr-app shot` after any of these shows the result.
";

/// Whether this window may fake input: `Err` names what is missing.
pub fn consentito(env: impl Fn(&str) -> Option<String>, casa: &Path, casa_di_serie: &Path) -> Result<(), String> {
    let set = |k: &str| env(k).filter(|v| !v.is_empty());
    if set("HERDR_PROVA").as_deref() != Some("1") {
        return Err("prova: this window was not started with HERDR_PROVA=1".into());
    }
    if set("HERDR_APP_HOME").is_none() {
        return Err("prova: HERDR_APP_HOME is not set: this is the person's window".into());
    }
    let same = |a: &Path, b: &Path| a == b || matches!((a.canonicalize(), b.canonicalize()), (Ok(a), Ok(b)) if a == b);
    if same(casa, casa_di_serie) {
        return Err(format!("prova: {} is the person's home, not a test home", casa.display()));
    }
    if set("HC_SESSION").is_none() {
        return Err("prova: HC_SESSION is not set: this window talks to the person's core".into());
    }
    Ok(())
}

fn casa_di_serie() -> PathBuf {
    mods::home().join(".config").join("herdr-app")
}

/// A window to act on, one update at a time: effects flush between two calls.
pub trait Finestra {
    fn con<R>(&mut self, f: impl FnOnce(&mut Window, &mut App) -> R) -> Result<R, String>;
}

impl Finestra for AsyncWindowContext {
    fn con<R>(&mut self, f: impl FnOnce(&mut Window, &mut App) -> R) -> Result<R, String> {
        self.update(f).map_err(|e| format!("prova: the window is gone: {e}"))
    }
}

/// Answers one `{ "prova": ... }` request of the control socket.
pub fn serve(cmd: &Value, cx: &mut AsyncWindowContext) -> Value {
    if let Err(error) = consentito(|k| std::env::var(k).ok(), &mods::app_dir(), &casa_di_serie()) {
        return json!({ "error": error });
    }
    if cmd.get("verbo").and_then(Value::as_str) == Some("hold") {
        return tieni(cmd, cx).unwrap_or_else(|error| json!({ "error": error }));
    }
    esegui(cmd, cx).unwrap_or_else(|error| json!({ "error": error }))
}

/// A key as keys.json writes it. Keystroke::parse wants a static string since v0.1.20: dynamic input
/// goes through parse_with_os.
fn tasto(key: &str) -> Result<Keystroke, String> {
    let os = if cfg!(target_os = "macos") {
        gpui::OperatingSystem::Mac
    } else if cfg!(target_os = "windows") {
        gpui::OperatingSystem::Windows
    } else {
        gpui::OperatingSystem::Linux
    };
    Keystroke::parse_with_os(key, os).map_err(|e| format!("prova key: {key:?} is not a key: {e}"))
}

/// The events of a key kept down for `ms`: (when, press or release).
fn tenuta(key: &str, ms: u64) -> Result<Vec<(u64, PlatformInput)>, String> {
    if ms == 0 || ms > MAX_HOLD {
        return Err(format!("prova hold: between 1 and {MAX_HOLD} ms, got {ms}"));
    }
    let mut keystroke = tasto(key)?;
    if keystroke.key == "space" && !keystroke.modifiers.modified() {
        keystroke.key_char = Some(" ".into());
    }
    let down = |is_held| PlatformInput::KeyDown(KeyDownEvent { keystroke: keystroke.clone(), is_held, prefer_character_input: false });
    let mut eventi = vec![(0, down(false))];
    eventi.extend((REPEAT_AFTER..ms).step_by(REPEAT_EVERY as usize).map(|at| (at, down(true))));
    eventi.push((ms, PlatformInput::KeyUp(KeyUpEvent { keystroke: keystroke.clone() })));
    Ok(eventi)
}

/// Keeps a key down with the timing of a keyboard. The answer comes at once, before the release: a
/// request is served within 5 s and the window must not stop for it.
fn tieni(cmd: &Value, cx: &mut AsyncWindowContext) -> Result<Value, String> {
    let key = cmd.get("key").and_then(Value::as_str).unwrap_or_default();
    let ms = cmd.get("ms").and_then(Value::as_u64).unwrap_or_default();
    let eventi = tenuta(key, ms)?;
    let repeats = eventi.len() - 2;
    ridisegna(cx)?;
    cx.spawn(async move |cx| {
        let start = std::time::Instant::now();
        for (at, evento) in eventi {
            let wait = Duration::from_millis(at).saturating_sub(start.elapsed());
            if !wait.is_zero() {
                cx.background_executor().timer(wait).await;
            }
            if cx.update(|window, cx| window.dispatch_event(evento, cx)).is_err() {
                return;
            }
        }
    })
    .detach();
    Ok(json!({ "key": key, "ms": ms, "repeats": repeats }))
}

/// Forgets what closed views left in the registry, then draws: the frame the
/// mouse is hit-tested against and the rectangles are those of now.
fn ridisegna(f: &mut impl Finestra) -> Result<(), String> {
    f.con(|window, cx| {
        element_registry::set_tracking(window, cx, false);
        element_registry::set_tracking(window, cx, true);
        window.refresh();
        window.draw(cx).clear(cx);
    })
}

fn trovati(f: &mut impl Finestra) -> Result<Vec<Found>, String> {
    f.con(|window, _| element_registry::elements(window, None))
}

fn voce(e: &Found) -> Value {
    json!({
        "id": e.id.to_string(),
        "x": f32::from(e.bounds.origin.x), "y": f32::from(e.bounds.origin.y),
        "width": f32::from(e.bounds.size.width), "height": f32::from(e.bounds.size.height),
        "order": e.order,
    })
}

/// The keystroke that types `c`: the key a keyboard would report, and the character itself.
fn tasto_di(c: char) -> Keystroke {
    let key = match c {
        ' ' => "space".to_string(),
        '\n' => "enter".to_string(),
        '\t' => "tab".to_string(),
        c => c.to_lowercase().to_string(),
    };
    Keystroke {
        modifiers: Modifiers { shift: c.is_uppercase(), ..Default::default() },
        key,
        key_char: Some(c.to_string()),
        ..Default::default()
    }
}

/// The work of one request, without the guard: what the tests drive.
pub fn esegui(cmd: &Value, f: &mut impl Finestra) -> Result<Value, String> {
    let verbo = cmd.get("verbo").and_then(Value::as_str).unwrap_or_default();
    let fatto = match verbo {
        "elements" => {
            ridisegna(f)?;
            let id = cmd.get("id").and_then(Value::as_str);
            let prefix = cmd.get("prefix").and_then(Value::as_str);
            let elements: Vec<Value> = trovati(f)?
                .iter()
                .filter(|e| id.is_none_or(|id| e.id.as_ref() == id) && prefix.is_none_or(|p| e.id.starts_with(p)))
                .map(voce)
                .collect();
            json!({ "elements": elements })
        }
        "key" => {
            let keys: Vec<&str> = cmd.get("keys").and_then(Value::as_array).map(|a| a.iter().filter_map(Value::as_str).collect()).unwrap_or_default();
            if keys.is_empty() || keys.len() > MAX_KEYS {
                return Err(format!("prova key: between 1 and {MAX_KEYS} keys, got {}", keys.len()));
            }
            let mut parsed = Vec::new();
            for key in &keys {
                parsed.push(tasto(key)?);
            }
            ridisegna(f)?;
            let mut handled = Vec::new();
            for keystroke in parsed {
                handled.push(f.con(move |window, cx| window.dispatch_keystroke(keystroke, cx))?);
            }
            json!({ "keys": keys, "handled": handled })
        }
        "type" => {
            let text = cmd.get("text").and_then(Value::as_str).unwrap_or_default();
            let count = text.chars().count();
            if count == 0 || count > MAX_CHARS {
                return Err(format!("prova type: between 1 and {MAX_CHARS} characters, got {count}"));
            }
            // The platform gets the focused field's input handler at the end of a draw.
            ridisegna(f)?;
            let mut typed = 0;
            for c in text.chars() {
                if f.con(move |window, cx| window.dispatch_keystroke(tasto_di(c), cx))? {
                    typed += 1;
                }
            }
            if typed == 0 {
                return Err("prova type: nothing took the text: no field has the focus".into());
            }
            json!({ "typed": typed, "of": count })
        }
        "click" => {
            let right = cmd.get("right").and_then(Value::as_bool).unwrap_or(false);
            ridisegna(f)?;
            let all = trovati(f)?;
            let (at, target) = match cmd.get("id").and_then(Value::as_str) {
                Some(id) => {
                    let Some(target) = all.iter().filter(|e| e.id.as_ref() == id).max_by_key(|e| e.order) else {
                        return Err(format!("prova click: {id} is not visible"));
                    };
                    (target.bounds.center(), Some(target.clone()))
                }
                None => {
                    let n = |k: &str| cmd.get(k).and_then(Value::as_f64).map(|v| px(v as f32));
                    match (n("x"), n("y")) {
                        (Some(x), Some(y)) => (point(x, y), None),
                        _ => return Err("prova click: --id ID, or x and y".into()),
                    }
                }
            };
            let under: Vec<&Found> = all.iter().filter(|e| e.bounds.contains(&at)).collect();
            if let Some(target) = &target {
                // Drawn after the target, over the point, and not inside the target: it takes the click.
                let inside = |e: &Found| target.bounds.contains(&e.bounds.origin) && target.bounds.contains(&e.bounds.bottom_right());
                if let Some(cover) = under.iter().filter(|e| e.order > target.order && !inside(e)).max_by_key(|e| e.order) {
                    return Err(format!("prova click: {} is covered by {}", target.id, cover.id));
                }
            }
            let under: Vec<String> = under.iter().map(|e| e.id.to_string()).collect();
            clic(f, at, if right { MouseButton::Right } else { MouseButton::Left })?;
            json!({ "x": f32::from(at.x), "y": f32::from(at.y), "under": under, "button": if right { "right" } else { "left" } })
        }
        "drag" => {
            ridisegna(f)?;
            let all = trovati(f)?;
            let centro = |k: &str| {
                let id = cmd.get(k).and_then(Value::as_str).unwrap_or_default();
                all.iter().filter(|e| e.id.as_ref() == id).max_by_key(|e| e.order).map(|e| e.bounds.center()).ok_or(format!("prova drag: {id} is not visible"))
            };
            let (from, to) = (centro("id")?, centro("to")?);
            muovi(f, from, None)?;
            premi(f, from)?;
            for i in 1..=DRAG_STEPS {
                let part = f32::from(i) / f32::from(DRAG_STEPS);
                muovi(f, point(from.x + (to.x - from.x) * part, from.y + (to.y - from.y) * part), Some(MouseButton::Left))?;
                ridisegna(f)?;
            }
            // The rows may have moved under the pointer: one more move tells the element that is there now.
            muovi(f, to, Some(MouseButton::Left))?;
            if !cmd.get("hold").and_then(Value::as_bool).unwrap_or(false) {
                lascia(f, to)?;
            }
            json!({ "from": [f32::from(from.x), f32::from(from.y)], "to": [f32::from(to.x), f32::from(to.y)] })
        }
        "drop" => {
            let at = f.con(|window, _| window.mouse_position())?;
            ridisegna(f)?;
            lascia(f, at)?;
            json!({ "x": f32::from(at.x), "y": f32::from(at.y) })
        }
        other => return Err(format!("prova: expected elements, key, hold, type, click, drag or drop, got {other:?}")),
    };
    // Dirty on the way out: the next frame, and the next `shot`, show the result.
    f.con(|window, _| window.refresh())?;
    Ok(fatto)
}

/// Move, down, up: each in its own update. The move puts the window back in
/// mouse modality, without which nothing under the pointer counts as hovered.
fn clic(f: &mut impl Finestra, position: Point<Pixels>, button: MouseButton) -> Result<(), String> {
    f.con(move |window, cx| {
        window.dispatch_event(PlatformInput::MouseMove(MouseMoveEvent { position, pressed_button: None, modifiers: Modifiers::default() }), cx);
    })?;
    f.con(move |window, cx| {
        window.dispatch_event(
            PlatformInput::MouseDown(MouseDownEvent { button, position, modifiers: Modifiers::default(), click_count: 1, first_mouse: false }),
            cx,
        );
    })?;
    f.con(move |window, cx| {
        window.dispatch_event(PlatformInput::MouseUp(MouseUpEvent { button, position, modifiers: Modifiers::default(), click_count: 1 }), cx);
    })
}

fn muovi(f: &mut impl Finestra, position: Point<Pixels>, pressed_button: Option<MouseButton>) -> Result<(), String> {
    f.con(move |window, cx| {
        window.dispatch_event(PlatformInput::MouseMove(MouseMoveEvent { position, pressed_button, modifiers: Modifiers::default() }), cx);
    })
}

fn premi(f: &mut impl Finestra, position: Point<Pixels>) -> Result<(), String> {
    f.con(move |window, cx| {
        window.dispatch_event(
            PlatformInput::MouseDown(MouseDownEvent { button: MouseButton::Left, position, modifiers: Modifiers::default(), click_count: 1, first_mouse: false }),
            cx,
        );
    })
}

fn lascia(f: &mut impl Finestra, position: Point<Pixels>) -> Result<(), String> {
    f.con(move |window, cx| {
        window.dispatch_event(
            PlatformInput::MouseUp(MouseUpEvent { button: MouseButton::Left, position, modifiers: Modifiers::default(), click_count: 1 }),
            cx,
        );
    })
}

/// `["click", "--id", "x", "--right"]` as the request the window reads.
pub fn richiesta(args: &[String]) -> Result<Value, String> {
    let flag = |name: &str| args.iter().any(|a| a == name);
    let value = |name: &str| args.iter().position(|a| a == name).and_then(|i| args.get(i + 1)).cloned();
    let Some(verbo) = args.first().map(String::as_str) else {
        return Err("prova: expected elements, key, hold, type, click, drag or drop".into());
    };
    Ok(match verbo {
        "elements" => json!({ "verbo": "elements", "id": value("--id"), "prefix": value("--prefix") }),
        "key" if args.len() > 1 => json!({ "verbo": "key", "keys": &args[1..] }),
        "hold" if args.len() == 3 => match args[2].parse::<u64>() {
            Ok(ms) => json!({ "verbo": "hold", "key": args[1], "ms": ms }),
            Err(_) => return Err("prova hold: <key> <ms>".into()),
        },
        "type" if args.len() == 2 => json!({ "verbo": "type", "text": args[1] }),
        "click" => {
            let rest: Vec<&String> = args[1..].iter().filter(|a| *a != "--right").collect();
            let right = flag("--right");
            match (value("--id"), rest.as_slice()) {
                (Some(id), [_, _]) => json!({ "verbo": "click", "id": id, "right": right }),
                (None, [x, y]) => match (x.parse::<f64>(), y.parse::<f64>()) {
                    (Ok(x), Ok(y)) => json!({ "verbo": "click", "x": x, "y": y, "right": right }),
                    _ => return Err("prova click: x and y are numbers".into()),
                },
                _ => return Err("prova click: --id ID [--right], or <x> <y> [--right]".into()),
            }
        }
        "drag" => match (value("--id"), value("--to")) {
            (Some(id), Some(to)) => json!({ "verbo": "drag", "id": id, "to": to, "hold": flag("--hold") }),
            _ => return Err("prova drag: --id ID --to ID [--hold]".into()),
        },
        "drop" if args.len() == 1 => json!({ "verbo": "drop" }),
        _ => return Err(format!("prova: cannot read {args:?}; herdr-app prova --help")),
    })
}

/// `herdr-app prova ...` from a shell: one JSON line each way on the home's socket.
pub fn client(args: &[String]) -> i32 {
    if args.is_empty() || args.iter().any(|a| a == "--help" || a == "-h") {
        print!("{HELP}");
        return 0;
    }
    let fail = |message: &str| {
        eprintln!("{message}");
        2
    };
    let cmd = match richiesta(args) {
        Ok(prova) => json!({ "prova": prova }),
        Err(error) => return fail(&error),
    };
    let socket = mods::app_dir().join("herdr-app.sock");
    let Ok(mut stream) = UnixStream::connect(&socket) else {
        return fail(&format!("no Herdr window at {}", socket.display()));
    };
    let _ = stream.set_read_timeout(Some(Duration::from_secs(10)));
    let mut line = String::new();
    if stream.write_all(format!("{cmd}\n").as_bytes()).is_err() || BufReader::new(&stream).read_line(&mut line).is_err() {
        return fail("the window hung up");
    }
    let reply: Value = serde_json::from_str(&line).unwrap_or_else(|_| json!({ "error": "the window sent no answer" }));
    println!("{reply}");
    if reply.get("error").is_some() { 1 } else { 0 }
}

#[cfg(test)]
mod tests {
    use super::*;
    use gpui::{IntoElement, ParentElement as _, Render, Styled as _, TestAppContext, VisualTestContext};
    use herdr_shell::{HostModule, HostValue, ShellRoot, ShellRuntime, policy::Policy};
    use std::{cell::RefCell, ops::Deref, rc::Rc};

    impl Finestra for VisualTestContext {
        fn con<R>(&mut self, f: impl FnOnce(&mut Window, &mut App) -> R) -> Result<R, String> {
            let fatto = self.update(f);
            self.run_until_parked();
            Ok(fatto)
        }
    }

    // The mod under test, and a second one that can close: a view of its own.
    struct Mounted(gpui::Entity<ShellRoot>, Option<gpui::Entity<ShellRoot>>);
    impl Render for Mounted {
        fn render(&mut self, _: &mut Window, _: &mut gpui::Context<Self>) -> impl IntoElement {
            gpui::div().flex().size_full().child(gpui::div().w(px(400.)).h_full().child(self.0.clone())).child(gpui::div().w(px(100.)).h_full().children(self.1.clone()))
        }
    }

    const OSPITE: &str = r#"
import { View, div } from "gpui-kit";
export default class extends View {
  render() { return div().id("ospite").w(40).h(10); }
}"#;

    // A target with both buttons, a field, a key listener, and a part that closes.
    const SOURCE: &str = r#"
import { View, div } from "gpui-kit";
import { v_flex, InputState, Input } from "gpui-base";
import { note } from "fixture";
export default class extends View {
  init() { this.input = InputState.new({ value: "", placeholder: "x" }); this.aperto = true; }
  render() {
    return v_flex().id("radice").w_full().h(200).p(10).gap(10)
      .on_mouse_move(() => { if (this.preso) this.mosse = (this.mosse ?? 0) + 1; })
      .on_key_down((e, cx) => {
        if (e.key === "n" && e.modifiers?.platform) note("cmd-n");
        if (e.key === "down") note("down");
        if (e.key === "f9") note("testo:" + this.input.value());
        if (e.key === "f8") { this.aperto = false; cx.notify(); }
        if (e.key === "f7") { this.nuovo = true; cx.notify(); }
      })
      .child(div().id("bersaglio").w(120).h(30)
        .on_click(() => note("clic"))
        .on_mouse_down("left", () => { this.preso = true; })
        .on_mouse_down("right", () => note("destro")))
      .child(div().id("campo").w(300).h(30).child(Input.new(this.input).size_full()))
      .when(this.aperto, (el) => el.child(div().id("dialogo").w(80).h(20)
        .on_hover((h) => { if (h && this.preso) note("sopra"); })
        .on_mouse_up("left", () => { if (this.preso) note(this.mosse > 5 ? "lasciato" : "saltato"); this.preso = false; })))
      .when(Boolean(this.nuovo), (el) => el.child(div().id("nuovo").w(80).h(20).on_click(() => note("nuovo"))));
  }
}"#;

    type Aperta = (VisualTestContext, Rc<RefCell<Vec<String>>>, PathBuf, gpui::WindowHandle<Mounted>);

    fn apri(cx: &mut TestAppContext) -> Aperta {
        cx.update(herdr_shell::init);
        static NEXT: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
        let dir = crate::test_tmp().join(format!("herdr-prova-{}-{}", std::process::id(), NEXT.fetch_add(1, std::sync::atomic::Ordering::Relaxed)));
        std::fs::create_dir_all(dir.join("ospite")).unwrap();
        std::fs::write(dir.join("main.js"), SOURCE).unwrap();
        std::fs::write(dir.join("ospite").join("main.js"), OSPITE).unwrap();
        let notes = Rc::new(RefCell::new(Vec::new()));
        let calls = notes.clone();
        herdr_shell::policy::set_default(
            Policy::new()
                .with_host_module(HostModule::new("fixture").function("note", move |a| {
                    calls.borrow_mut().push(a.string(0)?.to_string());
                    Ok(HostValue::Null)
                }))
                .unwrap(),
        );
        let runtime = ShellRuntime::new_isolated().unwrap();
        let window = cx.add_window(|window, cx| {
            Mounted(runtime.try_load(&dir, window, cx).unwrap(), Some(runtime.try_load(&dir.join("ospite"), window, cx).unwrap()))
        });
        let mut visual = VisualTestContext::from_window(*window.deref(), cx);
        visual.simulate_resize(gpui::size(px(500.), px(300.)));
        visual.update(|window, cx| window.draw(cx).clear(cx));
        visual.run_until_parked();
        (visual, notes, dir, window)
    }

    fn ids(reply: &Value) -> Vec<String> {
        reply["elements"].as_array().unwrap().iter().map(|e| e["id"].as_str().unwrap().to_string()).collect()
    }

    #[test]
    fn the_guard_wants_all_three() {
        let casa = Path::new("/tmp/prova-casa");
        let serie = Path::new("/home/x/.config/herdr-app");
        let env = |skip: &'static str| move |k: &str| (k != skip).then(|| match k {
            "HERDR_PROVA" => "1".to_string(),
            "HERDR_APP_HOME" => "/tmp/prova-casa".to_string(),
            _ => "hzp".to_string(),
        });
        assert!(consentito(env(""), casa, serie).is_ok());
        assert!(consentito(env("HERDR_PROVA"), casa, serie).unwrap_err().contains("HERDR_PROVA"));
        assert!(consentito(env("HERDR_APP_HOME"), casa, serie).unwrap_err().contains("HERDR_APP_HOME"));
        assert!(consentito(env("HC_SESSION"), casa, serie).unwrap_err().contains("HC_SESSION"));
        assert!(consentito(env(""), serie, serie).unwrap_err().contains("person's home"), "the person's home, even named in HERDR_APP_HOME");
        assert!(consentito(|k| (k == "HERDR_PROVA").then(|| "0".to_string()), casa, serie).is_err());
    }

    #[test]
    fn the_client_reads_its_arguments() {
        let s = |a: &[&str]| richiesta(&a.iter().map(|x| x.to_string()).collect::<Vec<_>>());
        assert_eq!(s(&["key", "cmd-n", "down"]).unwrap(), json!({ "verbo": "key", "keys": ["cmd-n", "down"] }));
        assert_eq!(s(&["click", "--id", "un-vai", "--right"]).unwrap(), json!({ "verbo": "click", "id": "un-vai", "right": true }));
        assert_eq!(s(&["click", "10", "20.5"]).unwrap(), json!({ "verbo": "click", "x": 10.0, "y": 20.5, "right": false }));
        assert_eq!(s(&["type", "ciao a tutti"]).unwrap()["text"], "ciao a tutti");
        assert!(s(&["click", "dieci", "20"]).is_err());
        assert_eq!(s(&["drag", "--id", "a", "--to", "b"]).unwrap(), json!({ "verbo": "drag", "id": "a", "to": "b", "hold": false }));
        assert!(s(&["drag", "--id", "a"]).is_err());
        assert!(s(&["key"]).is_err());
        assert_eq!(s(&["hold", "space", "3000"]).unwrap(), json!({ "verbo": "hold", "key": "space", "ms": 3000 }));
        assert!(s(&["hold", "space"]).is_err());
        assert!(s(&["quit"]).is_err());
    }

    #[test]
    fn a_held_key_presses_repeats_and_releases() {
        let eventi = tenuta("space", 300).unwrap();
        let visti: Vec<(u64, &str)> = eventi.iter().map(|(at, e)| (*at, match e {
            PlatformInput::KeyDown(e) if e.keystroke.key != "space" => "another key",
            PlatformInput::KeyDown(e) if e.is_held => "repeat",
            PlatformInput::KeyDown(_) => "press",
            PlatformInput::KeyUp(_) => "release",
            _ => "something else",
        })).collect();
        assert_eq!(visti, vec![(0, "press"), (225, "repeat"), (255, "repeat"), (285, "repeat"), (300, "release")]);
        assert!(tenuta("space", MAX_HOLD + 1).is_err() && tenuta("space", 0).is_err() && tenuta("non-un-tasto-x", 300).is_err());
    }

    #[gpui::test]
    fn elements_are_those_of_now(cx: &mut TestAppContext) {
        let (mut visual, _notes, dir, window) = apri(cx);
        let all = esegui(&json!({ "verbo": "elements" }), &mut visual).unwrap();
        assert!(ids(&all).contains(&"bersaglio".to_string()) && ids(&all).contains(&"dialogo".to_string()), "{all}");
        let one = esegui(&json!({ "verbo": "elements", "id": "bersaglio" }), &mut visual).unwrap();
        assert_eq!(one["elements"][0]["width"], 120.0);
        // The key listener hears only with the focus inside: the field takes it.
        esegui(&json!({ "verbo": "click", "id": "campo" }), &mut visual).unwrap();
        esegui(&json!({ "verbo": "key", "keys": ["f8"] }), &mut visual).unwrap();
        let after = esegui(&json!({ "verbo": "elements" }), &mut visual).unwrap();
        assert!(!ids(&after).contains(&"dialogo".to_string()), "a closed part must not stay: {after}");
        assert!(esegui(&json!({ "verbo": "click", "id": "dialogo" }), &mut visual).unwrap_err().contains("not visible"));
        // A whole view that closes: the registry keeps its entries until it is told to forget.
        assert!(ids(&after).contains(&"ospite".to_string()), "{after}");
        window.update(&mut visual, |mounted, _, cx| { mounted.1 = None; cx.notify(); }).unwrap();
        let gone = esegui(&json!({ "verbo": "elements" }), &mut visual).unwrap();
        assert!(!ids(&gone).contains(&"ospite".to_string()), "a closed view must not stay: {gone}");
        let _ = std::fs::remove_dir_all(dir);
    }

    #[gpui::test]
    fn a_click_is_the_button_it_says(cx: &mut TestAppContext) {
        let (mut visual, notes, dir, _window) = apri(cx);
        let reply = esegui(&json!({ "verbo": "click", "id": "bersaglio" }), &mut visual).unwrap();
        assert_eq!(*notes.borrow(), vec!["clic"], "{reply}");
        assert!(reply["under"].as_array().unwrap().contains(&json!("radice")));
        esegui(&json!({ "verbo": "click", "id": "bersaglio", "right": true }), &mut visual).unwrap();
        assert_eq!(*notes.borrow(), vec!["clic", "destro"]);
        // By coordinates, after a key: the keyboard modality must not make the click deaf.
        esegui(&json!({ "verbo": "click", "id": "campo" }), &mut visual).unwrap();
        esegui(&json!({ "verbo": "key", "keys": ["down"] }), &mut visual).unwrap();
        esegui(&json!({ "verbo": "click", "x": 20.0, "y": 20.0 }), &mut visual).unwrap();
        assert_eq!(*notes.borrow(), vec!["clic", "destro", "down", "clic"]);
        // An element born after the last frame: only a draw puts it where a click finds it.
        esegui(&json!({ "verbo": "click", "id": "campo" }), &mut visual).unwrap();
        esegui(&json!({ "verbo": "key", "keys": ["f7"] }), &mut visual).unwrap();
        esegui(&json!({ "verbo": "click", "id": "nuovo" }), &mut visual).unwrap();
        assert_eq!(notes.borrow().last().map(String::as_str), Some("nuovo"));
        let _ = std::fs::remove_dir_all(dir);
    }

    #[gpui::test]
    fn a_drag_presses_moves_and_lets_go(cx: &mut TestAppContext) {
        let (mut visual, notes, dir, _window) = apri(cx);
        esegui(&json!({ "verbo": "drag", "id": "bersaglio", "to": "dialogo" }), &mut visual).unwrap();
        assert_eq!(*notes.borrow(), vec!["sopra", "lasciato"]);
        notes.borrow_mut().clear();
        // Held: nothing is let go until `drop`.
        esegui(&json!({ "verbo": "drag", "id": "bersaglio", "to": "dialogo", "hold": true }), &mut visual).unwrap();
        assert_eq!(*notes.borrow(), vec!["sopra"]);
        esegui(&json!({ "verbo": "drop" }), &mut visual).unwrap();
        assert_eq!(*notes.borrow(), vec!["sopra", "lasciato"]);
        assert!(esegui(&json!({ "verbo": "drag", "id": "bersaglio", "to": "manca" }), &mut visual).unwrap_err().contains("not visible"));
        let _ = std::fs::remove_dir_all(dir);
    }

    #[gpui::test]
    fn keys_and_text_arrive(cx: &mut TestAppContext) {
        let (mut visual, notes, dir, _window) = apri(cx);
        assert!(esegui(&json!({ "verbo": "type", "text": "x" }), &mut visual).unwrap_err().contains("no field has the focus"));
        esegui(&json!({ "verbo": "click", "id": "campo" }), &mut visual).unwrap();
        let typed = esegui(&json!({ "verbo": "type", "text": "È-ok à, Sì" }), &mut visual).unwrap();
        assert_eq!(typed["typed"], 10, "{typed}");
        let keys = esegui(&json!({ "verbo": "key", "keys": ["cmd-n", "down", "f9"] }), &mut visual).unwrap();
        assert_eq!(keys["handled"].as_array().unwrap().len(), 3);
        assert_eq!(*notes.borrow(), vec!["cmd-n", "down", "testo:È-ok à, Sì"]);
        assert!(esegui(&json!({ "verbo": "key", "keys": [] }), &mut visual).is_err());
        assert!(esegui(&json!({ "verbo": "type", "text": "a".repeat(MAX_CHARS + 1) }), &mut visual).is_err());
        let _ = std::fs::remove_dir_all(dir);
    }
}
