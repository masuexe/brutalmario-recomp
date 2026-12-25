/* Nested coordinate callers and sprite loops share the same unwind contract. */
#include "aot_bus_test_support.h"

typedef RecompReturn (*NestedProbe)(CpuState *);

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

static unsigned CheckNestedCase(NestedProbe probe) {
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

static const unsigned nested_values[] = {0, 1, 0x7fff, 0x8000, 0xffff, 0x9999};

static unsigned CheckNestedContexts(NestedProbe probe, const unsigned *banks,
                                    size_t bank_count, unsigned last_dp) {
    const unsigned indices[] = {0, 1, 0xef, 0xf0, 0xff};
    const unsigned pages[] = {0, 0x101, last_dp};
    const unsigned n = countof(nested_values);
    unsigned cases = 0;
    /* The case ordinal selects the operand pair, so loop order matters. */
    for (unsigned fast = 0; fast < 2; ++fast)
    for (unsigned mirror = 0; mirror < 2; ++mirror)
    for (size_t di = 0; di < bank_count; ++di)
    for (unsigned xi = 0; xi < countof(indices); ++xi)
    for (unsigned yi = 0; yi < countof(indices); ++yi)
    for (unsigned decimal = 0; decimal < 2; ++decimal)
    for (unsigned dpi = 0; dpi < countof(pages); ++dpi) {
        current_a = nested_values[cases % n];
        current_b = nested_values[(cases / n) % n];
        current_flags = 0xc7 | decimal * 8;
        current_pb = CODE_BANK | (mirror << 7);
        current_db = banks[di];
        current_dp = pages[dpi];
        current_x = indices[xi];
        current_y = indices[yi];
        g_memsel = fast;
        deadline = 0;
        cases += CheckNestedCase(probe);
    }
    return cases;
}

static unsigned CheckNestedDeadlines(NestedProbe probe, unsigned limit, unsigned step) {
    assert(step > 0);
    const unsigned n = countof(nested_values);
    unsigned cases = 0;
    current_pb = CODE_BANK | 0x80;
    current_db = 0;
    current_dp = 0x101;
    current_x = 0xff;
    current_y = 0xf0;
    for (unsigned fast = 0; fast < 2; ++fast)
    for (unsigned decimal = 0; decimal < 2; ++decimal)
    for (unsigned vi = 0; vi < n; ++vi)
    for (uint64_t cut = 1; cut <= limit; cut += step) {
        current_a = nested_values[vi];
        current_b = nested_values[(vi + 3) % n];
        current_flags = 0xc7 | decimal * 8;
        g_memsel = fast;
        deadline = cut;
        cases += CheckNestedCase(probe);
    }
    return cases;
}

typedef struct {
    uint16_t stack, dp, pc;
    uint8_t db;
} NestedGuard;

/* Stop before the unsafe instruction, preserving any child frame already pushed. */
static unsigned CheckNestedGuard(NestedProbe probe, NestedGuard guard) {
    static BusSnapshot expected;
    current_s = guard.stack;
    current_db = guard.db;
    current_dp = guard.dp;
    deadline = 0;
    stop_pc = guard.pc;
    initialize();
    interpret((current_pb << 16) | CODE_PC);
    CaptureBusSnapshot(&expected);

    initialize();
    const RecompReturn result = probe(&g_cpu);
    CompareNestedState(&expected);
    assert(yielded == ((current_pb << 16) | stop_pc));
    assert(result == (RecompReturn)(RECOMP_RETURN_LLE_UNWIND_BASE - unwind_parents));
    return 1;
}
