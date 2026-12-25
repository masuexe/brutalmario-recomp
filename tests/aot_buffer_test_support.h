/* Shared interpreter and generated-code checks for the three buffer fixtures. */
#include "aot_bus_test_support.h"

static unsigned low, high, index_x, dp, db, pb, flags;
static unsigned guard_pc;

/* Each fixture supplies its own memory layout, step limit and diagnostics. */
static void initialize(void);
static uint32_t interpret(uint32_t pc);
static void compare(const BusSnapshot *snapshot);

static void InitializeBufferCpu(uint16_t stack, uint8_t widths) {
    memset(ram, low ^ high, sizeof(ram));
    memset(&g_cpu, 0, sizeof(g_cpu));
    g_cpu.A = 0xab37;
    g_cpu.X = index_x;
    g_cpu.Y = 0x73;
    g_cpu.S = stack;
    g_cpu.D = dp;
    g_cpu.DB = db;
    g_cpu.PB = pb;
    FinishCpuSetup(widths | flags);
}

static inline unsigned CheckBufferEntryGuards(RecompReturn (*probe)(CpuState *), uint16_t first_invalid_dp) {
    const struct { uint16_t direct_page, stack; bool emulation; } entries[] = {
        {first_invalid_dp, DEFAULT_STACK_S, false},
        {0x101, 0x1ffe, false},
        {0x101, DEFAULT_STACK_S, true},
    };
    const unsigned count = sizeof(entries) / sizeof(entries[0]);
    for (unsigned i = 0; i < count; ++i) {
        dp = entries[i].direct_page;
        initialize();
        /* Keep the seeded return frame in place when testing a rejected stack. */
        g_cpu.S = entries[i].stack;
        g_cpu.emulation = entries[i].emulation;
        CHECK_ENTRY_GUARD(probe, (pb << 16) | CODE_PC);
    }
    return count;
}

static void CheckBufferAccumulatorFlagsAndClocks(const BusSnapshot *snapshot) {
    const CpuState *expected = &snapshot->cpu;
    cpu_mirrors_to_p(&g_cpu);
    if (!AccumulatorFlagsAndClocksMatch(expected)) {
        fprintf(stderr,"helper %06x lo=%02x hi=%02x X=%02x DB=%02x D=%04x P=%02x cutoff=%llu: A=%04x/%04x P=%02x/%02x clocks=%llu/%llu cycles=%llu/%llu\n",
            (CODE_BANK<<16)|CODE_PC,low,high,index_x,db,dp,flags,(unsigned long long)deadline,
            g_cpu.A,expected->A,g_cpu.P,expected->P,
            (unsigned long long)g_cpu.master_cycles,(unsigned long long)expected->master_cycles,
            (unsigned long long)g_cpu.cycles,(unsigned long long)expected->cycles);
        assert(0);
    }
}

static void ResumeBuffer(uint32_t pc) {
    deadline = 0;
    guard_pc = 0;
    interpret(pc);
}

static void CheckBufferCase(RecompReturn (*probe)(CpuState *), bool skip_continuation) {
    static BusSnapshot expected, resumed;
    const uint64_t cutoff = deadline;
    const unsigned guard = guard_pc;

    initialize();
    const uint32_t pc = interpret((pb << 16) | CODE_PC);
    CaptureBusSnapshot(&expected);
    const bool has_continuation = !skip_continuation && (pc & 0xffff) != stop_pc;
    if (has_continuation) {
        ResumeBuffer(pc);
        CaptureBusSnapshot(&resumed);
    }

    /* Replay the same cutoff and guard before comparing the paused state. */
    deadline = cutoff;
    guard_pc = guard;
    initialize();
    const RecompReturn result = probe(&g_cpu);
    compare(&expected);
    assert(result == (yielded ? (RecompReturn)RECOMP_RETURN_LLE_UNWIND_BASE : RECOMP_RETURN_NORMAL));
    assert((!yielded && (pc & 0xffff) == FIXTURE_RETURN_PC) || yielded == pc);
    if (yielded && !skip_continuation) {
        assert(has_continuation);
        ResumeBuffer(yielded);
        compare(&resumed);
    }
    guard_pc = guard;
}
