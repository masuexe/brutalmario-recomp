/* Real nested caller: complete state, ordered writes and deadline continuation. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "cpu_state.h"
#include "common_cpu_infra.h"
#include "snes/snes.h"
#include "snes/interp816.h"

#ifdef BANK15_FIXTURE
#define CODE_BANK 0x15
#define CODE_PC 0xa023
#define CALLEE_PC 0xa032
#define JSR_PC 0xa02a
#define LAST_DP 0x1fff
#define bank_13_F1C2_M1X1 bank_15_A032_M1X1
#define bank_13_F1C2_M0X0 bank_15_A032_M0X0
#define bank_13_F1C2_M0X1 bank_15_A032_M0X1
#define bank_13_F1C2_M1X0 bank_15_A032_M1X0
#else
#define CODE_BANK 0x13
#define CODE_PC 0xf1a7
#define CALLEE_PC 0xf1c2
#define JSR_PC 0xf1ae
#define LAST_DP 0x1ffc
#endif
#define NESTED_CALL_FIXTURE 1
#define BUS_WRITE_CAPACITY 32
static const uint8_t code[] = {
0x8a,0x18,0x69,0x10,0xaa,0xa0,0x02,0x20,
#ifdef BANK15_FIXTURE
0x32,0xa0,0xae,0xde,0x0d,0xa0,0x00,
#else
0xc2,0xf1,0xae,0xde,0x0d,
0xa5,0x02,0x38,0xfd,0x55,0x0e,0x85,0x02,0xb0,0x02,0xc6,0x03,0xa0,0x00,
#endif
0xbd,0x65,0x0e,0xeb,0xbd,0x35,0x0e,0xc2,0x20,0x38,0xf9,0x1a,0x00,
0x99,0x00,0x00,0xe2,0x20,0x60};
#include "aot_nested_call_test_support.h"
RecompReturn Caller_M1X1(CpuState *cpu);
RecompReturn Callee_M1X1(CpuState *cpu);
RecompReturn bank_13_F1C2_M1X1(CpuState *cpu) { return Callee_M1X1(cpu); }
RecompReturn bank_13_F1C2_M0X0(CpuState *cpu) { (void)cpu; assert(0); return 0; }
RecompReturn bank_13_F1C2_M0X1(CpuState *cpu) { (void)cpu; assert(0); return 0; }
RecompReturn bank_13_F1C2_M1X0(CpuState *cpu) { (void)cpu; assert(0); return 0; }
RecompReturn interp_tier_run_call_frame(CpuState *cpu,uint32_t target,uint32_t site,
                                      uint8_t size,uint32_t *out) {
    (void)cpu; (void)target; (void)site; (void)size; (void)out; assert(0); return 0;
}
static uint32_t interpret(uint32_t pc) {
    return InterpretSynced(pc, stop_pc, 64, g_cpu.emulation);
}
static void initialize(void) {
    uint8_t *bank = BeginNestedSetup(false);
    FinishNestedSetup(bank);
}
int main(void) {
    const unsigned banks[] = {0, 0x3f, 0x80, 0xbf, 0x7e, 0x7f};
    refresh_at = 100;
    unsigned cases = CheckNestedContexts(Caller_M1X1, banks, countof(banks), LAST_DP);
    cases += CheckNestedDeadlines(Caller_M1X1, 1000, 1);

    const NestedGuard guards[] = {
        {.stack = 0, .pc = JSR_PC},
        {.stack = 1, .pc = CALLEE_PC},
        {.stack = DEFAULT_STACK_S, .db = 0x40, .pc = CALLEE_PC},
        {.stack = DEFAULT_STACK_S, .dp = LAST_DP + 1, .pc = CODE_PC},
    };
    for (size_t i = 0; i < countof(guards); ++i)
        cases += CheckNestedGuard(Caller_M1X1, guards[i]);
    printf("Nested coordinate caller $%02X%04X -> $%02X%04X: "
           "%u state/write-order/clock/continuation cases passed\n",
           CODE_BANK, CODE_PC, CODE_BANK, CALLEE_PC, cases);
    return 0;
}
