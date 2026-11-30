/* Volta Core (#6466, 25/11/2026): l'aiutante firmato che l'agente org.stellakamikaze.volta.core lancia.
 *
 * Da launchd macOS nega a python3 la scrittura nel bundle di Herdr Core (protezione Gestione app), e
 * `hc update` rifiuta con "update herdr-core the way it was installed". Il permesso Gestione app va al
 * processo responsabile, cioè al programma che launchd lancia: questo, firmato "Arturo firma locale". I figli
 * (python3 e hc update) girano col suo permesso.
 *
 * Lancia sempre e solo `/usr/bin/env python3 <app_home>/volta_mod.py core-aggiorna`, ignorando i suoi
 * argomenti, con VOLTA_CORE_AIUTANTE=1 nell'ambiente: volta_mod.py sa così che il giro passa da qui. app_home è la cartella che contiene "Volta Core.app": il percorso reale di questo eseguibile
 * meno Contents/MacOS/volta-core e il bundle. Esce col codice del figlio. */
#include <errno.h>
#include <limits.h>
#include <mach-o/dyld.h>
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>

extern char **environ;

/* Toglie l'ultimo componente di `p`; 0 se non c'è più niente da togliere. */
static int su(char *p) {
  char *b = strrchr(p, '/');
  if (!b || b == p) return 0;
  *b = '\0';
  return 1;
}

int main(void) {
  char grezzo[PATH_MAX], casa[PATH_MAX], script[PATH_MAX + 32];
  uint32_t n = sizeof grezzo;
  if (_NSGetExecutablePath(grezzo, &n) != 0 || !realpath(grezzo, casa)) {
    fprintf(stderr, "volta-core: non trovo il mio percorso\n");
    return 70;
  }
  /* .../<app_home>/Volta Core.app/Contents/MacOS/volta-core */
  for (int i = 0; i < 4; i++) {
    if (!su(casa)) {
      fprintf(stderr, "volta-core: percorso fuori posto: %s\n", grezzo);
      return 70;
    }
  }
  snprintf(script, sizeof script, "%s/volta_mod.py", casa);
  char *argv[] = {"/usr/bin/env", "python3", script, "core-aggiorna", NULL};
  /* Il segno per volta_mod.py (chi_lancia_core): questo giro passa dall'aiutante, col suo permesso. */
  if (setenv("VOLTA_CORE_AIUTANTE", "1", 1) != 0) {
    fprintf(stderr, "volta-core: setenv: %s\n", strerror(errno));
    return 70;
  }
  pid_t pid;
  int e = posix_spawn(&pid, argv[0], NULL, NULL, argv, environ);
  if (e != 0) {
    fprintf(stderr, "volta-core: %s non parte: %s\n", argv[0], strerror(e));
    return 71;
  }
  int st;
  /* Riprova solo su EINTR: con ECHILD o altro il ciclo girerebbe al 100% di CPU. */
  while (waitpid(pid, &st, 0) < 0) {
    if (errno != EINTR) {
      fprintf(stderr, "volta-core: waitpid: %s\n", strerror(errno));
      return 72;
    }
  }
  if (WIFEXITED(st)) return WEXITSTATUS(st);
  return 128 + (WIFSIGNALED(st) ? WTERMSIG(st) : 0);
}
