// "Dove tieni i tuoi progetti?" nel benvenuto (#6976): alla prima installazione installa-herdr.sh segna
// base_da_scegliere in arturo.json, e il benvenuto propone la cartella già scritta lì. Un sì, o un altro percorso, toglie
// il segno. Chi non risponde lavora in quella proposta. Chi ha già Volta non ha il segno e non vede niente.

import { div, svg } from "gpui-kit";
import { v_flex, h_flex, InputState, Input } from "gpui-base";
import { exec, appHome, home, notify, run } from "herdr";
import { config } from "./config.js";
import { ICONA, pulsante } from "./comuni.js";
import { COMANDO_RILEGGI_PROGETTI } from "./progetti-logica.js";
import { tettoDi } from "./tetti.js";
import { SPAZIO, RAGGIO, TESTO, PULSANTE, ICONA_MISURA } from "./misure.js";

// argv: volta_mod.py e la cartella. La crea, poi volta_mod.py config la scrive: è l'unico che scrive arturo.json (#7026).
// Il percorso scelto sull'uscita, il motivo di un rifiuto sull'errore.
export const SCEGLI_BASE = [
  "import json, os, subprocess, sys",
  "p = os.path.expanduser(sys.argv[2].strip())",
  "if not os.path.isabs(p): sys.exit('Scrivi il percorso intero, per esempio ~/Progetti.')",
  "p = os.path.normpath(p)",
  "if p in (os.path.normpath(os.path.expanduser('~')), os.path.dirname(p)): sys.exit('Scegli una cartella dentro la tua, per esempio ~/Progetti.')",
  "try: os.makedirs(p, exist_ok=True)",
  "except OSError as e: sys.exit('Non riesco a creare la cartella: %s.' % (e.strerror or e))",
  "p = p.replace(os.sep, '/')",
  "r = subprocess.run([sys.executable, sys.argv[1], 'config'], input=json.dumps({'metti': {'base': p}, 'togli': ['base_da_scegliere']}).encode('ascii'),",
  "                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=0x08000000 if os.name == 'nt' else 0)",
  "if r.returncode: sys.exit('Non riesco a salvare la scelta: ' + (r.stdout.decode('utf-8', 'replace').strip().splitlines() or [''])[-1][:160])",
  "print(json.dumps(p))",
].join("\n");

const breve = (p) => (p.startsWith(`${home()}/`) ? `~${p.slice(home().length)}` : p);

export class SceltaBase {
  init(cx) {
    this.chiede = false;
    this.corso = false;
    this.errore = "";
    this.input = InputState.new({ placeholder: "~/Progetti" });
    this.input.on("change", (_e, cx) => { this.errore = ""; cx.notify(); });
    this.input.on("submit", (_e, cx) => this.usa(cx));
    cx.spawn(async (cx) => {
      const c = await config();
      if (!c.baseDaScegliere) return;
      this.py = c.python;
      this.input.set_value(breve(c.base));
      this.chiede = true;
      cx.notify();
    });
  }

  usa(cx) {
    if (this.corso) return;
    this.corso = true;
    this.errore = "";
    cx.notify();
    cx.spawn(async (cx) => {
      let r = null;
      try { r = await exec(this.py, ["-c", SCEGLI_BASE, `${appHome()}/volta_mod.py`, String(this.input.value() ?? "")], { timeout: tettoDi("cartella_base") }); } catch { /* sotto */ }
      this.corso = false;
      if (r?.code === 0) {
        this.chiede = false;
        notify({ title: "Cartella dei progetti scelta", body: `Le sessioni nuove nascono in ${breve(JSON.parse(r.stdout))}.`, level: "success", timeout: 5000 });
        run(COMANDO_RILEGGI_PROGETTI);
      } else this.errore = String(r?.stderr ?? "").trim().split("\n").pop() || "Non riesco a salvare la scelta: riprova.";
      cx.notify();
    });
  }

  // null quando non c'è niente da chiedere
  render(t) {
    if (!this.chiede) return null;
    return v_flex().id("benvenuto-base").w_full().p(SPAZIO.l).gap(SPAZIO.m).rounded(RAGGIO.riquadro).border_1().border_color(t.accent).bg(t.raised)
      .child(div().text_size(TESTO.riga).font_semibold().text_color(t.foreground).child("Dove tieni i tuoi progetti?"))
      .child(div().w_full().whitespace_normal().text_size(TESTO.etichetta).text_color(t.muted)
        .child("Una sottocartella per progetto. Le sessioni nuove nascono qui. Tieni questa cartella, o scrivine un'altra."))
      .child(h_flex().w_full().gap(SPAZIO.m).items_center()
        .child(h_flex().id("base-campo").flex_1().min_w(0).h(PULSANTE.grande).px(SPAZIO.l).gap(SPAZIO.m).items_center().rounded(RAGGIO.riga).border_1().border_color(t.border).bg(t.background)
          .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
          .child(svg(ICONA("folder")).size(ICONA_MISURA.grande).text_color(t.muted))
          .child(Input.new(this.input).flex_1().h_full().text_size(TESTO.riga).text_color(t.foreground)))
        .child(pulsante("base-usa", null, this.corso ? "Salvo…" : "Usa questa", (_e, cx) => this.usa(cx), true)))
      .when(Boolean(this.errore), (el) => el.child(div().id("base-errore").w_full().whitespace_normal().text_size(TESTO.etichetta).text_color(t.blocked).child(this.errore)));
  }
}
