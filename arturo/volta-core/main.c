/* Volta Core: il solo programma col permesso Gestione app (#6466, 25/11/2026; senza Python dal 25/12/2026, #7847).
 *
 * macOS dà quel permesso al processo responsabile, cioè al programma che launchd lancia, e i figli lo ereditano.
 * Prima questo aiutante lanciava python3 con volta_mod.py: chi cambiava lo script, o un modulo che python3 carica,
 * aveva il permesso di riscrivere le app del Mac. Ora l'aiutante fa una cosa sola:
 *
 *   1. legge ~/.cache/volta/core-ora.txt, scritto da `volta_mod.py core-aggiorna`: una versione e niente altro;
 *   2. fa nascere hc fermo, controlla che quel processo sia firmato da Herdr, e solo allora lo lascia partire con
 *      `update --version <versione> --json` e un ambiente scritto qui;
 *   3. scrive in core-esito.txt l'uscita di hc e, in fondo, `volta-core <codice> <versione>`.
 *
 * Ignora argomenti e ambiente. Chi scrive una richiesta falsa ottiene solo un hc di Herdr più nuovo: `hc update`
 * senza --force non torna indietro. Quando aggiornare lo decide volta_mod.py, che tiene il turno e aspetta l'esito.
 *
 * Il banco (VM127) compila questo file con un'altra casa e un altro requisito: VOLTA_CASA, VOLTA_REQUISITO_HC,
 * VOLTA_TETTO_S. costruisci.sh non li definisce, e il binario firmato non li legge da nessuna parte. */
#include <CoreFoundation/CoreFoundation.h>
#include <Security/Security.h>
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <pwd.h>
#include <signal.h>
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#ifndef VOLTA_REQUISITO_HC
#define VOLTA_REQUISITO_HC                                                                          \
  "identifier \"dev.herdr.core\" and anchor apple generic"                                          \
  " and certificate 1[field.1.2.840.113635.100.6.2.6] and certificate leaf[field.1.2.840.113635.100.6.1.13]" \
  " and certificate leaf[subject.OU] = \"2W9652Q7QR\""
#endif
#ifndef VOLTA_TETTO_S
#define VOLTA_TETTO_S 300 /* secondi concessi a hc update */
#endif

#define RICHIESTA "core-ora.txt"
#define ESITO "core-esito.txt"
#define ESITO_NUOVO "core-esito.txt.nuovo"
#define VERSIONE_MAX 32
#define RICHIESTA_VECCHIA_S 600 /* una richiesta rimasta da ieri non vale: l'ora e il computer fermo sono di allora */

/* Numeri separati da un punto, al più 32 caratteri: 0.1.24. */
static int versione_buona(const char *v) {
  size_t n = strlen(v);
  if (n == 0 || n > VERSIONE_MAX) return 0;
  int cifra = 0; /* 1 se il carattere prima è una cifra */
  for (; *v; v++) {
    if (*v >= '0' && *v <= '9') cifra = 1;
    else if (*v == '.' && cifra) cifra = 0;
    else return 0;
  }
  return cifra;
}

/* La versione chiesta in `v`; 1 se c'è, 0 se non c'è nessuna richiesta, -1 se è da rifiutare. La richiesta si toglie
 * in ogni caso: launchd riparte quando il file cambia, e la stessa richiesta non deve valere due volte. */
static int leggi_richiesta(int cache, char *v, size_t spazio) {
  int fd = openat(cache, RICHIESTA, O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC);
  if (fd < 0 && errno == ENOENT) return 0;
  struct stat s;
  ssize_t n = -1;
  char testo[VERSIONE_MAX + 3];
  if (fd >= 0 && fstat(fd, &s) == 0 && S_ISREG(s.st_mode)) n = read(fd, testo, sizeof testo - 1);
  if (fd >= 0) close(fd);
  unlinkat(cache, RICHIESTA, 0);
  if (n <= 0) {
    fprintf(stderr, "volta-core: la richiesta non si legge\n");
    return -1;
  }
  if (memchr(testo, '\0', (size_t)n)) {
    fprintf(stderr, "volta-core: la richiesta non è una versione\n");
    return -1;
  }
  testo[n] = '\0';
  if (testo[n - 1] == '\n') testo[n - 1] = '\0';
  if (!versione_buona(testo)) {
    fprintf(stderr, "volta-core: la richiesta non è una versione\n");
    return -1;
  }
  time_t eta = time(NULL) - s.st_mtime;
  if (eta > RICHIESTA_VECCHIA_S || eta < -RICHIESTA_VECCHIA_S) {
    fprintf(stderr, "volta-core: la richiesta è vecchia\n");
    return -1;
  }
  strlcpy(v, testo, spazio);
  return 1;
}

/* 0 se il processo `pid`, ancora fermo, è un hc firmato da Herdr. Guarda il processo e non il file: fra un
 * controllo sul file e il lancio qualcuno potrebbe cambiarlo. */
static OSStatus firma_di(pid_t pid) {
  OSStatus e = errSecParam;
  SecRequirementRef requisito = NULL;
  SecCodeRef codice = NULL;
  CFNumberRef numero = CFNumberCreate(NULL, kCFNumberIntType, &pid);
  const void *chiavi[] = {kSecGuestAttributePid}, *valori[] = {numero};
  CFDictionaryRef chi = CFDictionaryCreate(NULL, chiavi, valori, 1, &kCFTypeDictionaryKeyCallBacks,
                                           &kCFTypeDictionaryValueCallBacks);
  if (chi) e = SecRequirementCreateWithString(CFSTR(VOLTA_REQUISITO_HC), kSecCSDefaultFlags, &requisito);
  if (e == errSecSuccess) e = SecCodeCopyGuestWithAttributes(NULL, chi, kSecCSDefaultFlags, &codice);
  if (e == errSecSuccess) e = SecCodeCheckValidity(codice, kSecCSDefaultFlags, requisito);
  if (codice) CFRelease(codice);
  if (requisito) CFRelease(requisito);
  if (chi) CFRelease(chi);
  if (numero) CFRelease(numero);
  return e;
}

/* Aspetta `pid` fino a VOLTA_TETTO_S secondi, poi lo ferma. Il codice come lo dà una shell; 124 oltre il tetto. */
static int aspetta(pid_t pid) {
  int st;
  for (long giri = 0;; giri++) {
    pid_t p = waitpid(pid, &st, WNOHANG);
    if (p == pid) return WIFEXITED(st) ? WEXITSTATUS(st) : 128 + (WIFSIGNALED(st) ? WTERMSIG(st) : 0);
    if (p < 0 && errno != EINTR) return 72; /* ECHILD: senza uscita il ciclo girerebbe per niente */
    if (giri >= VOLTA_TETTO_S * 10L) {
      kill(pid, SIGKILL);
      while (waitpid(pid, &st, 0) < 0 && errno == EINTR) {}
      return 124;
    }
    usleep(100000);
  }
}

/* Lancia hc e torna il suo codice; `uscita` riceve quello che scrive, e il motivo quando non parte. */
static int aggiorna(const char *casa, const struct passwd *io, const char *versione, int uscita) {
  char suo[PATH_MAX + 32];
  snprintf(suo, sizeof suo, "%s/.local/bin/hc", casa);
  char *dove[] = {suo, "/opt/homebrew/bin/hc", "/usr/local/bin/hc"}, *hc = NULL;
  for (size_t i = 0; i < sizeof dove / sizeof *dove && !hc; i++)
    if (access(dove[i], X_OK) == 0) hc = dove[i];
  if (!hc) {
    dprintf(uscita, "hc non c'è\n");
    return 69;
  }

  char vcasa[PATH_MAX + 8], vpath[PATH_MAX + 96], vutente[300], vlogin[300], vshell[PATH_MAX + 8], vtmp[PATH_MAX + 8];
  char temporanei[PATH_MAX] = "/tmp/";
  confstr(_CS_DARWIN_USER_TEMP_DIR, temporanei, sizeof temporanei);
  snprintf(vcasa, sizeof vcasa, "HOME=%s", casa);
  snprintf(vpath, sizeof vpath, "PATH=%s/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin", casa);
  snprintf(vutente, sizeof vutente, "USER=%s", io->pw_name);
  snprintf(vlogin, sizeof vlogin, "LOGNAME=%s", io->pw_name);
  snprintf(vshell, sizeof vshell, "SHELL=%s", io->pw_shell);
  snprintf(vtmp, sizeof vtmp, "TMPDIR=%s", temporanei);
  /* HC_RECONNECT_MS è LINEA_RIPROVA_MS di volta_mod.py, come nei plist. */
  char *ambiente[] = {vcasa, vpath, vutente, vlogin, vshell, vtmp, "HC_RECONNECT_MS=2000", NULL};
  char *argv[] = {hc, "update", "--version", (char *)versione, "--json", NULL};

  posix_spawn_file_actions_t file;
  posix_spawnattr_t come;
  posix_spawn_file_actions_init(&file);
  posix_spawn_file_actions_addopen(&file, 0, "/dev/null", O_RDONLY, 0);
  posix_spawn_file_actions_adddup2(&file, uscita, 1);
  posix_spawn_file_actions_adddup2(&file, uscita, 2);
  posix_spawnattr_init(&come);
  posix_spawnattr_setflags(&come, POSIX_SPAWN_START_SUSPENDED | POSIX_SPAWN_CLOEXEC_DEFAULT);
  pid_t pid;
  int e = posix_spawn(&pid, hc, &file, &come, argv, ambiente);
  posix_spawn_file_actions_destroy(&file);
  posix_spawnattr_destroy(&come);
  if (e != 0) {
    dprintf(uscita, "hc non parte: %s\n", strerror(e));
    return 71;
  }
  OSStatus firma = firma_di(pid);
  if (firma != errSecSuccess) {
    kill(pid, SIGKILL); /* è ancora fermo: non ha eseguito niente */
    aspetta(pid);
    dprintf(uscita, "hc non è firmato da Herdr (%d): non lo lancio\n", (int)firma);
    return 77;
  }
  kill(pid, SIGCONT);
  int rc = aspetta(pid);
  if (rc == 124) dprintf(uscita, "hc non ha risposto in %d s\n", VOLTA_TETTO_S);
  return rc;
}

int main(void) {
  /* La casa viene dal sistema e non da HOME, che chi lancia l'aiutante sceglie. */
  const struct passwd *io = getpwuid(getuid());
  char casa[PATH_MAX], cartella[PATH_MAX + 32];
#ifdef VOLTA_CASA
  const char *scritta = VOLTA_CASA;
#else
  const char *scritta = io ? io->pw_dir : NULL;
#endif
  if (!io || !scritta || !realpath(scritta, casa)) {
    fprintf(stderr, "volta-core: non trovo la cartella della persona\n");
    return 70;
  }
  /* Nessun collegamento fra la casa e i file: col permesso in mano, un ~/.cache/volta che porta dentro un'app
   * farebbe scrivere l'esito là. */
  snprintf(cartella, sizeof cartella, "%s/.cache/volta", casa);
  int cache = open(cartella, O_RDONLY | O_DIRECTORY | O_NOFOLLOW_ANY | O_CLOEXEC);
  if (cache < 0) {
    if (errno == ENOENT) return 0; /* Volta non ha ancora lavorato qui */
    fprintf(stderr, "volta-core: %s: %s\n", cartella, strerror(errno));
    return 70;
  }
  char versione[VERSIONE_MAX + 1];
  int c = leggi_richiesta(cache, versione, sizeof versione);
  if (c == 0) return 0; /* anche il giro che launchd fa quando la richiesta sparisce */
  if (c < 0) return 65;

  unlinkat(cache, ESITO_NUOVO, 0);
  int uscita = openat(cache, ESITO_NUOVO, O_WRONLY | O_CREAT | O_EXCL | O_APPEND | O_NOFOLLOW | O_CLOEXEC, 0600);
  if (uscita < 0) {
    fprintf(stderr, "volta-core: " ESITO_NUOVO ": %s\n", strerror(errno));
    return 73;
  }
  int rc = aggiorna(casa, io, versione, uscita);
  dprintf(uscita, "\nvolta-core %d %s\n", rc, versione);
  close(uscita);
  if (renameat(cache, ESITO_NUOVO, cache, ESITO) != 0) {
    fprintf(stderr, "volta-core: " ESITO ": %s\n", strerror(errno));
    return 73;
  }
  printf("volta-core: hc update --version %s, codice %d\n", versione, rc);
  return rc;
}
