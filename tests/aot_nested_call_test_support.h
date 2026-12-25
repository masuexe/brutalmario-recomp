/* Nested coordinate callers and sprite loops share the same unwind contract. */
#include "aot_bus_test_support.h"

static unsigned current_x, current_y, current_db, current_dp, current_pb, current_flags;
static unsigned current_a, current_b, current_s = DEFAULT_STACK_S;

static void initialize(void);
static uint32_t interpret(uint32_t pc);

static uint8_t *BeginNestedSetup(bool uniform_coordinates) {
    memset(ram, (current_a ^ current_b) & 255, sizeof(ram));
    memset(&g_cpu, 0, sizeof(g_cpu));
    g_cpu.A = current_a ^ 0x8037;
    g_cpu.X = current_x;
    g_cpu.Y = current_y;
    g_cpu.S = current_s;
    g_cpu.D = current_dp;
    g_cpu.DB = current_db;
    g_cpu.PB = current_pb;
    FinishCpuSetup(CPU_P_M | CPU_P_X | current_flags);

    uint8_t *bank = ram + (current_db == 0x7f ? 0x10000 : 0);
    /* These ranges overlap. Keep the three writes interleaved. */
    for (unsigned i = 0; i < 256; ++i) {
        const unsigned value = current_a + (uniform_coordinates ? 0 : i);
        bank[0xe65 + i] = value >> 8;
        bank[0xe35 + i] = value & 255;
        bank[0xe55 + i] = current_b & 255;
    }
    return bank;
}

static void FinishNestedSetup(uint8_t *bank) {
    bank[0xdde] = current_y;
    bank[0xe65 + current_x] = current_a >> 8;
    bank[0xe35 + current_x] = current_a & 255;
    bank[0x1a + current_y] = current_b & 255;
    bank[0x1b + current_y] = current_b >> 8;
    bank[0x1a] = current_b & 255;
    bank[0x1b] = current_b >> 8;
    bank[0x1c] = current_b & 255;
    bank[0x1d] = current_b >> 8;
    /* Guard cases vary the live stack independently of the return frame. */
    SeedReturnFrame(DEFAULT_STACK_S);
    ResetBusTracking();
}

static void CompareNestedState(const BusSnapshot *snapshot) {
    const CpuState *expected = &snapshot->cpu;
    cpu_mirrors_to_p(&g_cpu);
    if (!AccumulatorFlagsAndClocksMatch(expected)) {
        fprintf(stderr,"coordinate mismatch a=%04X b=%04X P=%02X X=%02X Y=%02X DB=%02X deadline=%llu: A=%04X/%04X P=%02X/%02X clocks=%llu/%llu cycles=%llu/%llu\n",
                current_a,current_b,current_flags,current_x,current_y,current_db,
                (unsigned long long)deadline,g_cpu.A,expected->A,g_cpu.P,expected->P,
                (unsigned long long)g_cpu.master_cycles,(unsigned long long)expected->master_cycles,
                (unsigned long long)g_cpu.cycles,(unsigned long long)expected->cycles);
        assert(0);
    }
    ASSERT_BUS_STATE(snapshot);
}

static unsigned CheckNestedCase(RecompReturn (*probe)(CpuState *)) {
    static BusSnapshot expected, resumed;
    const uint64_t cutoff = deadline;

    initialize();
    const uint32_t pc = interpret((current_pb << 16) | CODE_PC);
    CaptureBusSnapshot(&expected);
    const bool has_continuation = (pc & 0xffff) != stop_pc;
    if (has_continuation) {
        deadline = 0;
        interpret(pc);
        CaptureBusSnapshot(&resumed);
    }

    deadline = cutoff;
    initialize();
    const RecompReturn result = probe(&g_cpu);
    CompareNestedState(&expected);
    assert(result == (yielded ? (RecompReturn)(RECOMP_RETURN_LLE_UNWIND_BASE - unwind_parents)
                              : RECOMP_RETURN_NORMAL));
    assert((!yielded && pc == ((current_pb << 16) | FIXTURE_RETURN_PC)) || pc == yielded);
    if (yielded) {
        assert(has_continuation);
        deadline = 0;
        interpret(yielded);
        assert(g_cpu.S == DEFAULT_STACK_S + 2 && g_cpu.m_flag == 1);
        CompareNestedState(&resumed);
    }
    return 1;
}

/* Stop before the unsafe instruction, preserving any child frame already pushed. */
static void CheckNestedGuard(RecompReturn (*probe)(CpuState *), uint16_t guard_pc) {
    static BusSnapshot expected;
    deadline = 0;
    stop_pc = guard_pc;
    initialize();
    interpret((current_pb << 16) | CODE_PC);
    CaptureBusSnapshot(&expected);

    initialize();
    const RecompReturn result = probe(&g_cpu);
    CompareNestedState(&expected);
    assert(yielded == ((current_pb << 16) | stop_pc));
    assert(result == (RecompReturn)(RECOMP_RETURN_LLE_UNWIND_BASE - unwind_parents));
}
