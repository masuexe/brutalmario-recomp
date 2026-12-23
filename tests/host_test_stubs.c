/* Guest and platform dependencies for standalone desktop host tests. */
#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>

typedef struct Snes Snes;
typedef struct Ppu Ppu;

Snes *g_snes = NULL;
uint8_t g_ram[0x20000];
Ppu *g_ppu = NULL;
void *g_cpu = NULL;
const char *g_last_recomp_func = "";
char g_rtl_game_info[256];
bool dsp_available = false;
int snes_frame_counter = 0;

void FrameDump_Init(void) {}
void FrameDump_Ppu(void) {}
void FrameDump_Present(void) {}
void OpenGLRenderer_Create(void *f) { (void)f; }
void OpenGLRenderer_RequestScreenshot(void) {}
void PpuBeginDrawing(void) {}
void PpuSetExtraSpace(void) {}
void RecompStackDump(void) {}
void RtlAudioSetFastForward(void) {}
uint32_t RtlAudioTrimBacklog(void) { return 0; }
void RtlEnableExtendedFrameTiming(void) {}
void RtlLastFramePeriods(void) {}
void RtlLoadSnapshot(void) {}
int RtlPlayerCount(void) { return 1; }
void RtlReadSram(void) {}
void RtlRegisterGame(void) {}
void RtlRenderAudio(void) {}
void RtlReset(void) {}
void RtlRunFrame(void) {}
bool RtlSaveLoad(void) { return false; }
void RtlSetAudioBufferTarget(void) {}
void RtlSetAudioOutputRate(void) {}
void RtlSetPadState(void) {}
uint64_t RtlStateGeneration(void) { return 0; }
void RtlWidescreenPresent(void) {}
void RtlWriteSram(void) {}
Snes *SnesInit(void) { return NULL; }
void audio_trace_get_stats(void) {}
void audio_trace_on_output_underflow(void) {}
uint32_t crc32_compute(void) { return 0; }
uint32_t crc32_update(void) { return 0; }
void host_report_breadcrumb(void) {}
void host_report_crash_test_tick(void) {}
void host_report_fatal(void) {}
void host_report_init(void) {}
void keybinds_init(void) {}
uint32_t keybinds_read_player_runner(void) { return 0; }
void msu1_set_rom_path(void) {}
void recomp_post_mortem_dump(void) {}
double snes_host_clock_alpha(void) { return 0.0; }
double snes_host_clock_next_deadline(void) { return 0.0; }
void snes_host_clock_presentation_done(void) {}
bool snes_host_clock_presentation_due(void) { return false; }
void snes_host_clock_reset(void) {}
void snes_host_clock_simulation_done(void) {}
bool snes_host_clock_simulation_due(void) { return false; }
const uint32_t *snes_osd_image(int *w, int *h) { *w=0;*h=0; return NULL; }
void snes_osd_note_frame(void) {}
void snes_osd_note_volume(void) {}
void snes_osd_present_done(void) {}
void snes_osd_set_fps_visible(void) {}
void snes_osd_set_turbo(void) {}
void snes_osd_toggle_fps(void) {}
const uint32_t *snes_osd_volume_image(int *w, int *h) { *w=0;*h=0; return NULL; }
void snes_rewind_close(void) {}
void snes_rewind_commit(void) {}
void snes_rewind_configure(void) {}
bool snes_rewind_is_open(void) { return false; }
void snes_rewind_note_frame(void) {}
void snes_rewind_note_framebuffer(void) {}
bool snes_rewind_open(void) { return false; }
bool snes_rewind_overlay_image(const uint32_t **o, int *w, int *h) { (void)o;*w=0;*h=0; return false; }
void snes_rewind_set_defaults(void) {}
void snes_rewind_shutdown(void) {}
void snes_rewind_step(void) {}
void snes_runahead_configure(void) {}
void snes_runahead_run_frame(void) {}
void snes_runahead_set_capture(void) {}
void snes_runahead_set_frames(void) {}
void snes_runahead_shutdown(void) {}
void snes_savestate_menu_close(void) {}
uint32_t snes_savestate_menu_filter_guest_input(uint32_t i) { return i; }
void snes_savestate_menu_handle_key(void) {}
bool snes_savestate_menu_is_open(void) { return false; }
void snes_savestate_menu_note_frame(void) {}
bool snes_savestate_menu_overlay_image(const uint32_t **o, int *w, int *h) { (void)o;*w=0;*h=0; return false; }
void snes_savestate_menu_poll_nav(void) {}
void snes_savestate_menu_poll_open(void) {}
void snes_savestate_menu_set_compose(void) {}
void snes_state_dump(void) {}
int snesrecomp_anchor_to_exe_dir(void) { return 0; }
int snesrecomp_exe_dir_path(void) { return 0; }
void snesrecomp_host_args_parse(void) {}
bool snesrecomp_host_args_reject_unknown(void) { return true; }
void snesrecomp_host_args_usage(void) {}
void snesrecomp_host_relaunch(void) {}
bool snesrecomp_launcher_resolve_rom_sha256(void) { return false; }
void snesrecomp_opengl_set_viewport(void) {}
void snesrecomp_opengl_set_vsync(void) {}
uint64_t interp816_page_insns(unsigned p) { (void)p; return 0; }
void tier2_capture_configure(void) {}
