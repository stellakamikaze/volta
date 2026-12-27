//! Volta (#7024): the name and the words the window shows, in Italian. Kept out of window.rs so a new
//! tag of Herdr merges there with only the hooks: one call or one constant where Herdr has its text.

/// The name the user sees: the window's title.
pub(crate) const NAME: &str = "Volta";

/// The empty window (#6918).
pub(crate) const NO_SPACE: &str = "Nessuno spazio aperto";
/// The pill's buttons.
pub(crate) const RESTART: &str = "Riavvia";
pub(crate) const WHAT_CHANGED: &str = "Cosa cambia";
pub(crate) const OPEN_UPDATES: &str = "Apri Aggiornamenti";

/// Answers of `app.update` and `app.restart`, read by mods and `hc`: in English, like every other one.
pub(crate) const CANNOT_RESTART: &str = "cannot restart Volta; close and reopen it to switch";

pub(crate) fn cannot_replace(error: &str) -> String {
    let reason = format!("Couldn't replace Volta's files: {error}.");
    if cfg!(windows) { format!("Close Volta's terminals (or restart Windows) and try again. {reason}") } else { reason }
}

/// Under `NO_SPACE`: the key that opens a space, or what a space is when no key does.
pub(crate) fn empty_hint(key: Option<&str>) -> String {
    match key {
        Some(key) => format!("Premi {key} per aprire uno spazio."),
        None => "Uno spazio tiene insieme una cartella, i suoi terminali e i suoi agenti.".into(),
    }
}

pub(crate) fn core_update_failed(error: &str) -> String {
    format!("Aggiornamento del core di Volta non riuscito: {error} · {OPEN_UPDATES}")
}

/// The turn of `volta_turno.rs` never came: the hourly round of the mod is still updating.
pub(crate) const CORE_BUSY: &str = "un altro aggiornamento è in corso su questo computer, riprova fra qualche minuto";

/// The toast of an agent that needs the person, or finished (#7822).
pub(crate) const AN_AGENT: &str = "Un agente";

pub(crate) fn needs_you(name: &str) -> String {
    format!("{name} ti aspetta")
}

pub(crate) fn finished(name: &str) -> String {
    format!("{name} ha finito")
}

/// After an update. Volta's own version, not Herdr's (`CARGO_PKG_VERSION`).
pub(crate) fn updated() -> String {
    format!("Volta aggiornata alla {}", env!("VOLTA_VERSIONE"))
}

/// What's waiting: the app ready to restart, the app to download, the core.
/// Herdr's core is "the core of Volta".
pub(crate) fn update_label(ready: Option<String>, available: Option<String>, core: Option<String>) -> Option<String> {
    match (ready, available, core) {
        (Some(a), _, Some(c)) => Some(format!("Volta {a} è pronta · il core {c} è disponibile")),
        (Some(a), _, None) => Some(format!("Volta {a} è pronta")),
        (None, Some(a), Some(c)) => Some(format!("Volta {a} e il core {c} sono disponibili")),
        (None, Some(a), None) => Some(format!("Volta {a} è disponibile")),
        (None, None, Some(c)) => Some(format!("Core di Volta {c} disponibile")),
        (None, None, None) => None,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_pill_says_what_waits() {
        let label = |ready: &str, available: &str, core: &str| {
            let some = |v: &str| (!v.is_empty()).then(|| v.to_string());
            update_label(some(ready), some(available), some(core))
        };
        assert_eq!(label("0.2.0", "", "0.1.9").as_deref(), Some("Volta 0.2.0 è pronta · il core 0.1.9 è disponibile"));
        assert_eq!(label("0.2.0", "0.3.0", "").as_deref(), Some("Volta 0.2.0 è pronta"), "the one already downloaded wins");
        assert_eq!(label("", "0.3.0", "0.1.9").as_deref(), Some("Volta 0.3.0 e il core 0.1.9 sono disponibili"));
        assert_eq!(label("", "0.3.0", "").as_deref(), Some("Volta 0.3.0 è disponibile"));
        assert_eq!(label("", "", "0.1.9").as_deref(), Some("Core di Volta 0.1.9 disponibile"));
        assert_eq!(label("", "", ""), None);
    }

    #[test]
    fn no_text_names_herdr() {
        let texts = [
            NAME.into(), NO_SPACE.into(), RESTART.into(), WHAT_CHANGED.into(), OPEN_UPDATES.into(), CANNOT_RESTART.into(),
            cannot_replace("x"), empty_hint(None), empty_hint(Some("⌘N")), core_update_failed("x"), CORE_BUSY.into(), updated(),
            needs_you(AN_AGENT), finished(AN_AGENT),
        ];
        for text in texts {
            assert!(!text.to_lowercase().contains("herdr"), "{text}");
        }
        assert_eq!((needs_you("Claude Code"), finished("Claude Code")), ("Claude Code ti aspetta".into(), "Claude Code ha finito".into()));
        assert_eq!(empty_hint(Some("⌘N")), "Premi ⌘N per aprire uno spazio.");
    }
}
