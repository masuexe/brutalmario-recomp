// Consume files written by the terminal console with the real host scheduler.
#define _POSIX_C_SOURCE 200809L
#define main host_orig_main
#include "host_main.c"
#undef main

static void check(int condition, const char *message) {
  if (!condition) {
    fprintf(stderr, "live script: %s\n", message);
    exit(1);
  }
}

static void tick(int frames, uint32 buttons) {
  for (int i = 0; i < frames; ++i) {
    check(TickScript() == buttons, "wrong button mask or timing");
    check(!g_script_failed && !g_script_quit, "unexpected script termination");
  }
}

int main(int argc, char **argv) {
  check(argc == 2, "missing case");
  const int busy = !strcmp(argv[1], "busy");
  memset(g_ram, 0xa5, 0x20000);
  if (strcmp(argv[1], "fresh")) {
    LoadScript("startup");
    check(g_script_count == 1, "startup script did not load");
    tick(1, busy ? 0x80 : 0);
  }

  // Publish the batch after startup, without racing a running game.
  check(rename("incoming", "cheats.script") == 0, "publish commands");
  if (busy) {
    tick(2, 0x80);
    tick(1, 0);
    check(g_ram[0x0f48] == 0xa5, "interrupted startup");
  }
  tick(1, 0);
  check(g_ram[0x0f48] == 99, "skipped first stars write");
  check(g_ram[0x0dda] == 0x2a && g_ram[0x1dfb] == 0x2a, "music request");
  g_ram[0x0f48] = 7;
  g_ram[0x0dda] = 0;
  tick(2, 0);
  check(g_ram[0x1f11] == 6 && g_ram[0x1f12] == 6, "first map write");
  tick(7 + 241 + 2, 0);  // Remaining map ticks, wait, transition write.
  tick(2, 2);  // Y
  tick(1 + 241 + 10 + 181, 0);  // Advance, wait, five writes, final wait.
  check(g_ram[0x19b8] == 0x51 && g_ram[0x19d8] == 5, "room 151 exit tables");
  check(g_ram[0x71] == 6, "pipe action");
  check(g_script_index == g_script_count, "transfer queue did not drain");

  // A partial line must not execute. Complete it in a later append.
  FILE *file = fopen("cheats.script", "a");
  check(file != NULL, "open append");
  fputs("# ignored\n\nwait 2\npress y", file);
  check(fclose(file) == 0, "flush partial line");
  tick(1, 0);
  file = fopen("cheats.script", "a");
  check(file != NULL, "reopen append");
  fputs(" 2\n", file);
  // Cross the initial 64-entry capacity while the wait is in progress.
  for (int i = 0; i < 64; ++i)
    fprintf(file, "poke 0f48 %02x\n", i);
  check(fclose(file) == 0, "flush completed line");
  tick(2, 0);
  tick(2, 2);
  tick(1, 0);
  check(g_ram[0x0dda] == 0x2a, "music force stopped");
  check(g_ram[0x0f48] == 7, "replayed one-shot stars write");
  for (int i = 0; i < 64; ++i) {
    tick(2, 0);
    check(g_ram[0x0f48] == i, "lost or reordered command during growth");
  }
  check(g_script_index == g_script_count, "input queue did not drain");
  return 0;
}
