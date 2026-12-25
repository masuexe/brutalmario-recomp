/* Controlled bus and scheduler shared by generated-leaf differential probes. */
CpuState g_cpu;
Snes machine, *g_snes = &machine;
const char *g_last_recomp_func;
int g_recomp_stack_top;
int snes_frame_counter;
uint16_t g_cpu_entry_s[128];
uint8_t g_memsel;
static uint8_t ram[0x20000];
static uint64_t deadline, last_sync;
static uint32_t yielded;
static int refresh_at, refreshed;
static unsigned transfers;
static uint64_t bus_master;

enum { DEFAULT_STACK_S = 0x1ed, FIXTURE_RETURN_PC = 0x9234 };

#ifdef NESTED_CALL_FIXTURE
static uint16_t stop_pc = FIXTURE_RETURN_PC;
static int unwind_parents;
typedef struct { uint32_t address; uint8_t value; } Write;
static Write writes[BUS_WRITE_CAPACITY];
static unsigned write_count;
#endif

static void FinishCpuSetup(uint8_t status) {
    g_cpu.P = status;
    cpu_p_to_mirrors(&g_cpu);
    g_cpu.host_return_valid = 2; /* Two-byte JSR return frame. */
    g_cpu.ram = ram;
}

static void SeedReturnFrame(uint16_t stack_s) {
    /* RTS increments the saved PC. Guard probes may stop before reaching it. */
    const uint16_t saved_pc = FIXTURE_RETURN_PC - 1;
    ram[(uint16_t)(stack_s + 1)] = (uint8_t)saved_pc;
    ram[(uint16_t)(stack_s + 2)] = (uint8_t)(saved_pc >> 8);
}

static void ResetBusTracking(void) {
    yielded = 0;
    last_sync = 0;
    refreshed = 0;
    g_recomp_stack_top = 0;
#ifdef NESTED_CALL_FIXTURE
    write_count = 0;
    unwind_parents = 0;
#endif
}

#ifdef NESTED_CALL_FIXTURE
/* Keep snapshots in static storage because each owns a full WRAM image. */
typedef struct {
    CpuState cpu;
    uint8_t memory[sizeof(ram)];
    Write writes[BUS_WRITE_CAPACITY];
    unsigned write_count;
} BusSnapshot;

static void CaptureBusSnapshot(BusSnapshot *snapshot) {
    snapshot->cpu = g_cpu;
    memcpy(snapshot->memory, ram, sizeof(ram));
    snapshot->write_count = write_count;
    memcpy(snapshot->writes, writes, write_count * sizeof(writes[0]));
}

static void RecordBusWrite(uint32_t address, uint8_t value) {
    assert(write_count < BUS_WRITE_CAPACITY);
    writes[write_count++] = (Write){address, value};
}

static int AccumulatorFlagsAndClocksMatch(const CpuState *expected) {
    return g_cpu.A == expected->A && g_cpu.P == expected->P &&
           g_cpu.cycles == expected->cycles && g_cpu.master_cycles == expected->master_cycles;
}

/* Keep the failing harness and field in assert diagnostics after its case-specific checks. */
#define ASSERT_BUS_STATE(snapshot) do { \
    const BusSnapshot *const bus_snapshot = (snapshot); \
    const CpuState *const bus_expected = &bus_snapshot->cpu; \
    assert(g_cpu.X == bus_expected->X); \
    assert(g_cpu.Y == bus_expected->Y); \
    assert(g_cpu.S == bus_expected->S); \
    assert(g_cpu.D == bus_expected->D); \
    assert(g_cpu.DB == bus_expected->DB); \
    assert(g_cpu.PB == bus_expected->PB); \
    assert(g_cpu.m_flag == bus_expected->m_flag); \
    assert(g_cpu.x_flag == bus_expected->x_flag); \
    assert(!memcmp(ram, bus_snapshot->memory, sizeof(ram))); \
    assert(!g_recomp_stack_top); \
    assert(last_sync == g_cpu.master_cycles); \
    assert(BusWritesMatch(bus_snapshot->writes, bus_snapshot->write_count)); \
} while (0)

static int BusWritesMatch(const Write *expected, unsigned count) {
    if (write_count != count) {
        fprintf(stderr, "write count: AOT %u interp %u\n", write_count, count);
        return 0;
    }
    for (unsigned i = 0; i < count; ++i) {
        if (writes[i].address != expected[i].address || writes[i].value != expected[i].value) {
            fprintf(stderr, "write %u: AOT %06x=%02x interp %06x=%02x\n", i,
                    writes[i].address, writes[i].value, expected[i].address, expected[i].value);
            return 0;
        }
    }
    return 1;
}

/* A rejected entry must hand back the original PC before executing any instruction. */
#define CHECK_ENTRY_GUARD(probe, entry_pc) do { \
    static BusSnapshot before; \
    const uint32_t expected_pc = (entry_pc); \
    CaptureBusSnapshot(&before); \
    const RecompReturn result = (probe)(&g_cpu); \
    assert(result == (RecompReturn)RECOMP_RETURN_LLE_UNWIND_BASE); \
    assert(yielded == expected_pc); \
    assert(!g_cpu.cycles); \
    assert(!g_cpu.master_cycles); \
    assert(!write_count); \
    assert(g_cpu.A == before.cpu.A); \
    assert(g_cpu.P == before.cpu.P); \
    assert(g_cpu.emulation == before.cpu.emulation); \
    ASSERT_BUS_STATE(&before); \
} while (0)
#endif

uint8_t cpu_read8(CpuState *cpu, uint8_t bank, uint16_t addr) {
    (void)cpu;
    int32_t offset = cpu_wram_offset(bank, addr);
    if (offset >= 0) return ram[offset];
    if ((bank == CODE_BANK || bank == (CODE_BANK | 0x80)) && addr >= CODE_PC && addr < CODE_PC + sizeof(code))
        return code[addr - CODE_PC];
#ifdef INDEXED_FIXTURE
    if ((bank == 0 || bank == 0x80) && addr >= 0xf800 && addr < 0xfa00)
        return table[addr - 0xf800];
#endif
#if defined(PALETTE_LOOP_FIXTURE) || defined(SPRITE_LOOP_FIXTURE) || defined(HELPER_TABLE_FIXTURE)
    return FixtureRead(bank, addr);
#endif
    return ((uint32_t)bank * 19 + addr * 17 + (addr >> 8)) & 255;
}
uint16_t cpu_read16(CpuState *cpu, uint8_t bank, uint16_t addr) {
    return cpu_read8(cpu, bank, addr) | (cpu_read8(cpu, bank, addr + 1) << 8);
}
void cpu_write8(CpuState *cpu, uint8_t bank, uint16_t addr, uint8_t value) {
    (void)cpu; int32_t offset = cpu_wram_offset(bank, addr);
#ifdef NESTED_CALL_FIXTURE
    RecordBusWrite(((uint32_t)bank << 16) | addr, value);
#endif
#ifdef MMIO_EVENT_FIXTURE
    if (offset < 0) {
        RecordMmioEvent(cpu, ((uint32_t)bank << 16) | addr, value);
        return;
    }
#endif
    assert(offset >= 0); ram[offset] = value;
}
void cpu_write16(CpuState *cpu, uint8_t bank, uint16_t addr, uint16_t value) {
    cpu_write8(cpu, bank, addr, value); cpu_write8(cpu, bank, addr + 1, value >> 8);
}
static uint8_t read_bus(void *ctx, uint32_t addr) {
    ++transfers; bus_master += cpu_region_speed(addr);
    return cpu_read8(ctx, addr >> 16, addr);
}
static void write_bus(void *ctx, uint32_t addr, uint8_t value) {
    ++transfers; bus_master += cpu_region_speed(addr);
    cpu_write8(ctx, addr >> 16, addr, value);
}
void snes_refresh_charge(void) {
    if (refresh_at && !refreshed && g_cpu.master_cycles >= (unsigned)refresh_at) {
        g_cpu.master_cycles += 40; refreshed = 1;
    }
}
void snes_sync_master_clock(Snes *s, uint64_t master) { (void)s; last_sync = master; }

static inline Interp816 LoadInterpreter(uint32_t pc, bool emulation) {
    Interp816 in = {
        .mem = &g_cpu, .read = read_bus, .write = write_bus,
        .a = g_cpu.A, .x = g_cpu.X, .y = g_cpu.Y, .sp = g_cpu.S,
        .dp = g_cpu.D, .db = g_cpu.DB, .k = g_cpu.PB, .pc = (uint16_t)pc,
        .e = emulation,
    };
    /* Setting P applies the mode's stack and index width rules. */
    interp816_setFlags(&in, g_cpu.P);
    return in;
}

static inline void RunBusOpcode(Interp816 *in) {
    transfers = 0;
    bus_master = 0;
    int cycles = interp816_runOpcode(in);
    assert((unsigned)cycles >= transfers);
    g_cpu.cycles += cycles;
    /* Bus callbacks count clocks by address. Add six clocks per internal cycle. */
    g_cpu.master_cycles += bus_master + 6 * (cycles - transfers);
    snes_refresh_charge();
}

static inline uint32_t StoreInterpreterResult(Interp816 *in) {
    g_cpu.A = in->a;
    g_cpu.X = in->x;
    g_cpu.Y = in->y;
    g_cpu.S = in->sp;
    g_cpu.P = interp816_getFlags(in);
    return ((uint32_t)in->k << 16) | in->pc;
}

/* Coordinate and nested-call probes synchronize flag mirrors and host clocks. */
static inline Interp816 BeginInterpreter(uint32_t pc, bool emulation) {
    cpu_mirrors_to_p(&g_cpu);
    return LoadInterpreter(pc, emulation);
}

static inline void StepInterpreter(Interp816 *in) {
    RunBusOpcode(in);
    g_cpu.coprocessor_master_cycles = g_cpu.master_cycles;
    snes_sync_master_clock(g_snes, g_cpu.master_cycles);
}

static inline uint32_t FinishInterpreter(Interp816 *in) {
    uint32_t pc = StoreInterpreterResult(in);
    cpu_p_to_mirrors(&g_cpu);
    return pc;
}

/* A nonzero guard PC stops before the guarded instruction, even on a deadline run. */
static inline uint32_t InterpretSyncedWithGuard(uint32_t pc, uint16_t stop_pc, unsigned step_limit,
                                               bool emulation, unsigned guard_pc) {
    Interp816 in = BeginInterpreter(pc, emulation);
    unsigned steps = 0;
    while (in.pc != stop_pc && !(guard_pc && in.pc == guard_pc) &&
           !(deadline && g_cpu.master_cycles >= deadline)) {
        assert(++steps < step_limit);
        StepInterpreter(&in);
    }
    return FinishInterpreter(&in);
}

static inline uint32_t InterpretSynced(uint32_t pc, uint16_t stop_pc, unsigned step_limit,
                                       bool emulation) {
    return InterpretSyncedWithGuard(pc, stop_pc, step_limit, emulation, 0);
}

/* Pointer, indexed and WRAM probes use packed P and leave host clocks untouched. */
static inline uint32_t InterpretLeaf(uint32_t pc, uint16_t stop_pc, unsigned step_limit) {
    Interp816 in = LoadInterpreter(pc, false);
    unsigned steps = 0;
    while (in.pc != stop_pc && !(deadline && g_cpu.master_cycles >= deadline)) {
        assert(++steps < step_limit);
        RunBusOpcode(&in);
    }
    return StoreInterpreterResult(&in);
}

void WatchdogCheck(void) { snes_refresh_charge(); }
void RecompStackPush(const char *name) { (void)name; ++g_recomp_stack_top; }
void RecompStackPop(void) { assert(g_recomp_stack_top > 0); --g_recomp_stack_top; }
void RecompStackPopYield(void) { RecompStackPop(); }
void cpu_dbg_funcname(const char *name) { (void)name; }
int cpu_take_tailcall_return_context(uint16_t *s, uint8_t *hrv) { (void)s; (void)hrv; return 0; }
int cpu_resolve_ancestor_skip(uint16_t s) { (void)s; return -1; }
int interp_bridge_lle_master_deadline_reached(const CpuState *cpu) {
    return deadline && cpu->master_cycles >= deadline;
}
RecompReturn interp_bridge_lle_yield_unwind(CpuState *cpu, uint32_t pc) {
    (void)cpu; yielded = pc;
#ifdef NESTED_CALL_FIXTURE
    unwind_parents = g_recomp_stack_top;
    return (RecompReturn)RECOMP_RETURN_LLE_UNWIND_BASE;
#else
    return RECOMP_RETURN_SKIP_1;
#endif
}
int interp_bridge_return_targets_owner(uint16_t a, uint16_t b) { (void)a; (void)b; return 0; }
int interp_bridge_has_direct_paired_bounce(void) { return 0; }
int cpu_dispatch_has_entry(CpuState *cpu, uint32_t pc) { (void)cpu; (void)pc; return 0; }
RecompReturn cpu_dispatch_pc_from(CpuState *cpu,uint32_t pc,uint16_t s,uint32_t site) {
    (void)cpu; (void)pc; (void)s; (void)site; assert(0); return 0;
}
RecompReturn interp_tier_dispatch_popped_return(CpuState *cpu,uint32_t pc,uint32_t site,uint16_t s) {
    (void)cpu; (void)pc; (void)s; (void)site; assert(0); return 0;
}
RecompReturn interp_tier_dispatch_rewritten_return(CpuState *cpu,uint32_t pc,uint32_t site) {
    (void)cpu; (void)pc; (void)site; assert(0); return 0;
}
void dbg_rts_trace(CpuState *cpu,uint32_t pc,uint16_t a,uint16_t b,uint32_t c,uint8_t d) {
    (void)cpu; (void)pc; (void)a; (void)b; (void)c; (void)d;
}

