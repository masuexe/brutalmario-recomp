/* Real indexed sprite loop: complete state, ordered writes and deadline continuation. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "cpu_state.h"
#include "common_cpu_infra.h"
#include "snes/snes.h"
#include "snes/interp816.h"

#define SPRITE_LOOP_FIXTURE 1
#define NESTED_CALL_FIXTURE 1
#define BUS_WRITE_CAPACITY 512
#include "sprite_fixture.h"
#define MIRROR_BANK (CODE_BANK | 0x80)

static uint8_t FixtureRead(uint8_t bank,uint16_t addr) {
    if((bank==CODE_BANK || bank==MIRROR_BANK) && addr>=TABLE_BASE && addr<CODE_PC)
        return table_bytes[addr-TABLE_BASE];
    return ((uint32_t)bank*19+addr*17+(addr>>8))&255;
}
#include "aot_nested_call_test_support.h"
RecompReturn Sprite_M1X1(CpuState *cpu);
RecompReturn Caller_M1X1(CpuState *cpu);
RecompReturn bank_13_F1A7_M1X1(CpuState *cpu) { return Caller_M1X1(cpu); }
RecompReturn bank_13_F1A7_M0X0(CpuState *cpu) { (void)cpu; assert(0); return 0; }
RecompReturn bank_13_F1A7_M0X1(CpuState *cpu) { (void)cpu; assert(0); return 0; }
RecompReturn bank_13_F1A7_M1X0(CpuState *cpu) { (void)cpu; assert(0); return 0; }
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
    return InterpretSynced(pc, stop_pc, 1500, g_cpu.emulation);
}
static int visible_fixture;
static void initialize(void) {
    memset(ram,(current_a^current_b)&255,sizeof(ram));
    memset(&g_cpu,0,sizeof(g_cpu));
    g_cpu.A=current_a^0x8037; g_cpu.X=current_x; g_cpu.Y=current_y; g_cpu.S=current_s;
    g_cpu.D=current_dp; g_cpu.DB=current_db; g_cpu.PB=current_pb;
    FinishCpuSetup(CPU_P_M | CPU_P_X | current_flags);
    unsigned base=current_db==0x7f?0x10000:0;
    for (unsigned i=0;i<256;++i) {
        ram[base+0xe65+i]=(current_a+(visible_fixture?0:i))>>8;
        ram[base+0xe35+i]=(current_a+(visible_fixture?0:i))&255;
        ram[base+0xe55+i]=current_b&255;
    }
    if(current_db==0x7e || current_db==0x7f) {
        /* Zero offsets force visible paths when the coordinate pair is zero;
           mixed offsets exercise clipping and ADC page-crossing paths. */
        for(unsigned i=0;i<sizeof(table_bytes);++i)
            ram[base+TABLE_BASE+i]=current_a==0?0:table_bytes[i];
    }
    ram[base+0xdde]=current_y;
    ram[base+0xe65+current_x]=current_a>>8;
    ram[base+0xe35+current_x]=current_a&255;
    ram[base+0x1a+current_y]=current_b&255;
    ram[base+0x1b+current_y]=current_b>>8;
    ram[base+0x1a]=current_b; ram[base+0x1b]=current_b>>8;
    ram[base+0x1c]=current_b; ram[base+0x1d]=current_b>>8;
    SeedReturnFrame(DEFAULT_STACK_S);
    ResetBusTracking();
}
int main(void) {
    unsigned cases=0;
    const unsigned indices[]={0,1,0xef,0xf0,0xff};
    const unsigned dbs[]={0,0x3f,0x80,0xbf,0x7e,0x7f,CODE_BANK,MIRROR_BANK};
    const unsigned dps[]={0,0x101,0x1ff0};
    const unsigned values[]={0,1,0x7fff,0x8000,0xffff,0x9999};
    refresh_at=100;
    for(unsigned fast=0;fast<2;++fast) for(unsigned mirror=0;mirror<2;++mirror)
    for(unsigned di=0;di<8;++di) for(unsigned xi=0;xi<5;++xi)
    for(unsigned yi=0;yi<5;++yi) for(unsigned decimal=0;decimal<2;++decimal)
    for(unsigned dpi=0;dpi<3;++dpi) {
        current_a=values[cases%6]; current_b=values[(cases/6)%6];
        current_flags=0xc7|decimal*8;
        current_pb=mirror?MIRROR_BANK:CODE_BANK; current_db=dbs[di]; current_dp=dps[dpi];
        current_x=indices[xi]; current_y=indices[yi]; g_memsel=fast;
        deadline=0; cases += CheckNestedCase(Sprite_M1X1);
    }
    current_pb=MIRROR_BANK; current_db=0; current_dp=0x101;
    current_x=0xff; current_y=0xf0;
    for(unsigned fast=0;fast<2;++fast) for(unsigned decimal=0;decimal<2;++decimal)
    for(unsigned vi=0;vi<6;++vi) for(unsigned cut=1;cut<=18000;cut+=7) {
        current_a=values[vi]; current_b=values[(vi+3)%6];
        current_flags=0xc7|decimal*8; g_memsel=fast;
        deadline=cut; cases += CheckNestedCase(Sprite_M1X1);
    }
    /* Force every candidate through output writes, including unaligned Y
       and wrapping Y for the append loop. Y arithmetic wraps at eight bits;
       absolute indexed store addresses still include the full operand. */
    const unsigned starts[]={0,1,0xef,0xf0,0xfc,0xff};
    visible_fixture=1; current_a=current_b=current_x=current_dp=0;
    current_db=0x7e;
    for(unsigned si=0;si<(SAVED_Y?6:1);++si)
    for(unsigned fast=0;fast<2;++fast) for(unsigned decimal=0;decimal<2;++decimal) {
        current_y=starts[si]; g_memsel=fast; current_flags=decimal*8;
        deadline=0; cases += CheckNestedCase(Sprite_M1X1);
        assert(g_cpu.Y==((current_y+LOOP_COUNT*4)&255));
        assert(write_count==9+SAVED_Y+LOOP_COUNT*8);
        for(unsigned i=0;i<LOOP_COUNT;++i) {
            unsigned y=(current_y+i*4)&255;
            assert(ram[0x300+y]==0 && ram[0x301+y]==0);
            assert(ram[0x302+y]==0 && ram[0x303+y]==0x30);
            assert(ram[0x460+(y>>2)]==2);
        }
        for(unsigned cut=1;cut<=18000;++cut) {
            deadline=cut; cases += CheckNestedCase(Sprite_M1X1);
        }
    }
    visible_fixture=0;
#if SAVED_Y
    const unsigned stacks[]={0,1,2,DEFAULT_STACK_S,DEFAULT_STACK_S};
    const unsigned guard_pc[]={0xf13e,0xf13e,0xf1a7,0xf1c2,0xf13d};
#else
    const unsigned stacks[]={0,1,DEFAULT_STACK_S,DEFAULT_STACK_S};
    const unsigned guard_pc[]={0xf06f,0xf1a7,0xf1c2,0xf06f};
#endif
    for(unsigned i=0;i<sizeof(stacks)/sizeof(stacks[0]);++i) {
        current_s=stacks[i]; current_db=i==(SAVED_Y?3:2)?0x40:0;
        current_dp=i==(SAVED_Y?4:3)?0x1ff1:0;
        CheckNestedGuard(Sprite_M1X1, guard_pc[i]);
        ++cases;
    }
    printf("Indexed sprite loop (%s): %u state/write-order/clock/continuation cases passed\n",SAVED_Y?"saved Y":"reset Y",cases);
    return 0;
}
