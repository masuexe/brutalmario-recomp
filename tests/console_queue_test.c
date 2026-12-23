// Exercise the patched command parser and scheduler without a guest clearing WRAM.
#define _POSIX_C_SOURCE 200809L
#define main host_orig_main
#include "host_main.c"
#undef main

static uint8_t expected[0x20000];

static void command(const char *text) {
  snprintf(g_cheat_input, sizeof(g_cheat_input), "%s", text);
  CheatExecute();
}

static void check_ram(const char *stage) {
  for (size_t i = 0; i < sizeof(expected); ++i) {
    if (g_ram[i] != expected[i]) {
      fprintf(stderr, "%s: WRAM %05zx expected %02x, got %02x\n",
              stage, i, expected[i], g_ram[i]);
      exit(1);
    }
  }
}

static void tick(int frames) {
  for (int i = 0; i < frames; ++i) {
    if (TickScript() || g_script_quit || g_script_failed) {
      fprintf(stderr, "unexpected input or stopped script\n");
      exit(1);
    }
  }
}

static void check_completion(void) {
  tick(1);
  memset(expected + 0x1ea2, 0x9f, 96);
  check_ram("first completion tick");

  // Seven one-frame writes, each followed by an advance, then wait 240.
  tick(13);
  memset(expected + 0x1f02, 0xff, 15);
  memset(expected + 0x1f27, 1, 4);
  memcpy(expected + 0x1f11, "\x06\x06", 2);
  memcpy(expected + 0x1f17, "\x28\x01\xe8\x01", 4);
  memcpy(expected + 0x1f1f, "\x12\x00\x1e\x00", 4);
  expected[0x100] = 0x0b;
  check_ram("completion map reload");
  tick(241);
  if (g_script_index != g_script_count) {
    fprintf(stderr, "completion did not finish\n");
    exit(1);
  }
  check_ram("completion finished");
}

static void seed_ram(void) {
  memset(g_ram, 0xa5, sizeof(expected));
  memset(expected, 0xa5, sizeof(expected));
}

int main(void) {
  // Start from both a fresh queue and a previously drained one.
  for (int pass = 0; pass < 2; ++pass) {
    seed_ram();
    command("complete");
    check_ram("queued");
    check_completion();
  }

  // Appending during a map transfer must preserve its writes and wait.
  seed_ram();
  command("map 3 32 64");
  tick(1);
  memset(expected + 0x1f11, 3, 2);
  check_ram("first map tick");
  command("complete");
  check_ram("queued during map");
  tick(248);  // Remaining ticks of four writes and the 240-frame wait.
  memcpy(expected + 0x1f17, "\x20\x00\x40\x00", 4);
  memcpy(expected + 0x1f1f, "\x02\x00\x04\x00", 4);
  expected[0x100] = 0x0b;
  check_ram("previous map finished");
  check_completion();
  return 0;
}
