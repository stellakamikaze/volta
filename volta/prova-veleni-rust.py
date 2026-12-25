#!/usr/bin/env python3
"""Veleni dei test Rust di Volta: ogni rottura deve far rosso il suo test.

  python3 volta/prova-veleni-rust.py            tutti i file
  python3 volta/prova-veleni-rust.py update     solo src/update.rs (o prova)

Gira nel clone di build, sul ramo di prova: prima `bash volta/prova-build.sh entra <commit>`, alla fine `esci`.
Il file buono è quello del worktree che contiene questo script; il veleno va nella copia del clone.

src/prova.rs, il verbo `herdr-app prova`: il ridisegno prima del clic non ha un veleno, perché la finestra dei
test disegna da sola e quella vera in secondo piano no. Lo copre la prova dal vero (volta/prova-dal-vero.py).
src/update.rs, la firma dell'app per impronta e i percorsi dell'archivio (#6244, 21/11/2026).
scheduler.rs di herdr-shell, la riga "stranded" del registro solo per i reload veri (#7300, 25/12/2026).
src/volta_microfono.rs, la barra tenuta che apre il microfono e trattiene gli spazi finché l'audio non arriva (#6757, 27/11/2026).
"""
import subprocess, sys
from pathlib import Path
import os
W = Path(__file__).resolve().parents[1]
R = Path(os.environ.get("VOLTA_REPO") or Path.home() / "src" / "volta-celeste")
B = str(Path(__file__).with_name("prova-build.sh"))
FILE = {
    "prova": ("src/prova.rs", "prova::", [
        ("azzeramento", "        element_registry::set_tracking(window, cx, false);\n", "", "elements_are_those_of_now"),
        ("guardia", '    let set = |k: &str| env(k).filter(|v| !v.is_empty());\n', '    let set = |k: &str| env(k).filter(|v| !v.is_empty());\n    if true { return Ok(()); }\n', "the_guard_wants_all_three"),
        ("destro", "if right { MouseButton::Right } else { MouseButton::Left })?;", "MouseButton::Left)?;", "a_click_is_the_button_it_says"),
        ("testo", "                if f.con(move |window, cx| window.dispatch_keystroke(tasto_di(c), cx))? {", "                if f.con(move |window, cx| window.dispatch_keystroke(tasto_di(c.to_ascii_lowercase()), cx))? {", "keys_and_text_arrive"),
    ]),
    "update": ("src/update.rs", "update::", [
        ("requisito", '.arg(format!("-R={APP_REQUIREMENT}"))', "", ("real_codesign_refuses_an_ad_hoc_bundle_with_the_requirement", "the_requirement_names_volta_s_certificate_by_fingerprint")),
        ("rifirma", "    if release {\n        return Err(format!(\"the download isn't signed", "    if false {\n        return Err(format!(\"the download isn't signed", "a_release_takes_only_volta_s_signature_and_never_re_signs"),
        ("nome", "    if verified.status.success() {\n        return Ok(());\n    }\n    if release", "    if verified.status.success() || release {\n        return Ok(());\n    }\n    if release", "a_release_takes_only_volta_s_signature_and_never_re_signs"),
        ("percorsi", "        if !ours || parts.any(|part| part == \"..\") {", "        if !ours {", "archive_paths_stay_inside_the_app"),
        ("cartella", "        let ours = top == PACKED || (cfg!(target_os = \"macos\") && top == PACKED_OLD);", "        let ours = true;", "archive_paths_stay_inside_the_app"),
        ("vuoto", "    if paths == 0 {", "    if false {", "archive_paths_stay_inside_the_app"),
        ("legami", 'line.starts_with([\'l\', \'h\'])', 'line.starts_with([\'l\'])', "a_package_with_a_link_is_refused_before_unpacking"),
        ("elenco dei legami", ', ("-tvzf", archive_links)]', ']', "a_package_with_a_link_is_refused_before_unpacking"),
        ("pronta", "    if !signed || version_of(", "    if version_of(", "a_release_never_runs_a_stage_volta_did_not_sign"),
        ("sviluppo", "    if (success && signature.lines().any(|line| line == \"Signature=adhoc\"))\n        || (!success", "    if success\n        || (!success", "a_dev_build_re_signs_only_ad_hoc_or_unsigned"),
    ]),
    "ricarico": ("crates/herdr-shell/src/engine/quickjs/scheduler.rs", "only_a_reload_reports", [
        ("chiusura", " && generation.close_deadline.get().is_none() {", " {", "only_a_reload_reports_the_tasks_it_drops"),
        ("muto", "    if !stranded.is_empty() && generation", "    if false && generation", "only_a_reload_reports_the_tasks_it_drops"),
    ]),
    "terminale": ("src/volta_microfono.rs", "volta_microfono::tests::held_space", [
        ("attesa", "                if bridge && !ready && now.saturating_duration_since(since) < SPACE_WAIT_MAX {", "                if false {", "held_space_waits_for_the_microphone_then_types_every_space"),
        ("segnale", "                    step.signal = Some(b\"1\");\n", "", "held_space_waits_for_the_microphone_then_types_every_space"),
        ("scadenza", "(ready || waited || !bridge)", "(ready || !bridge)", "held_space_stops_waiting_after_a_second_and_a_half"),
        ("rilascio", "                    step.signal = Some(b\"0\");\n                }\n                *self = HeldSpace::default();\n", "                    step.signal = Some(b\"0\");\n                }\n", "held_space_released_before_the_audio_drops_its_spaces"),
        ("modificatori", "    k.key == \"space\" && !k.modifiers.modified()", "    k.key == \"space\"", "held_space_without_the_bridge_types_as_before"),
    ]),
}
scelti = sys.argv[1:] or list(FILE)
esito = 0
for chiave in scelti:
    percorso, filtro, veleni = FILE[chiave]
    buono = (W / percorso).read_text(encoding="utf-8")
    try:
        for nome, a, b, test in veleni:
            if buono.count(a) != 1:
                print(f"INERTE {chiave}/{nome}: il punto compare {buono.count(a)} volte"); esito = 1; continue
            (R / percorso).write_text(buono.replace(a, b), encoding="utf-8")
            r = subprocess.run(["bash", B, "cargo", "test", "--locked", filtro], capture_output=True, text=True)
            rossi = [l.split()[1].split("::")[-1] for l in r.stdout.splitlines() if l.startswith("test ") and l.rstrip().endswith("FAILED")]
            compila = "could not compile" in r.stderr
            attesi = (test,) if isinstance(test, str) else test
            ok = all(x in rossi for x in attesi) and not compila
            print(f"{'ROSSO ' if ok else 'INERTE'} {chiave}/{nome}: rossi={rossi}{' NON COMPILA' if compila else ''}")
            if not ok:
                esito = 1
                if compila: print(r.stderr[-800:])
    finally:
        (R / percorso).write_text(buono, encoding="utf-8")
sys.exit(esito)
