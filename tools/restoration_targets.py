"""Names shared by isolated restoration builders, captures and practice launchers."""

ACTIVE_PRODUCT = 'demo11-native-product-r52'


def add_product_target(parser):
    parser.add_argument('--target', default=ACTIVE_PRODUCT, help='product target (default %(default)s)')


RESTORATIONS = {
    'demo11-native-mazo-progress-v1': {
        'binary': 'BrutalMarioDemo11NativeMazoProgressV1SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Mazo Progress V1',
    },
    'demo11-native-mazo-primary-entry-v3': {
        'binary': 'BrutalMarioDemo11NativeMazoPrimaryEntryV3SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Mazo Primary Entry V3',
    },
    'demo11-native-mazo-primary-control-v1': {
        'binary': 'BrutalMarioDemo11NativeMazoPrimaryControlV1SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Mazo Primary Control V1',
    },
    'demo11-native-mazo-primary-entry-v2': {
        'binary': 'BrutalMarioDemo11NativeMazoPrimaryEntryV2SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Mazo Primary Entry V2',
    },
    'demo11-native-mazo-primary-entry-v1': {
        'binary': 'BrutalMarioDemo11NativeMazoPrimaryEntryV1SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Mazo Primary Entry V1',
    },
    'demo11-native-mazo-messages-v2': {
        'binary': 'BrutalMarioDemo11NativeMazoMessagesV2SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Mazo Messages V2',
    },
    'demo11-native-mazo-messages-v1': {
        'binary': 'BrutalMarioDemo11NativeMazoMessagesV1SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Mazo Messages V1',
    },
    'demo11-native-mazo-cumulative-v1': {
        'binary': 'BrutalMarioDemo11NativeMazoCumulativeV1SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Mazo Cumulative V1',
    },
    'demo11-native-mazo-gfx282-v1': {
        'binary': 'BrutalMarioDemo11NativeMazoGfx282V1SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Mazo Gfx282 V1',
    },
    'demo11-native-modern-sprites-v2': {
        'binary': 'BrutalMarioDemo11NativeModernSpritesV2SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Modern Sprites V2',
    },
    'demo11-native-modern-sprites-v1': {
        'binary': 'BrutalMarioDemo11NativeModernSpritesV1SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Modern Sprites V1',
    },
    'demo11-native-sprite-product-v1': {
        'binary': 'BrutalMarioDemo11NativeSpriteProductV1SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Sprite Product V1',
    },
    'demo11-native-seven-product-v1': {
        'binary': 'BrutalMarioDemo11NativeSevenProductV1SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Seven Product V1',
    },
    'demo11-native-type3-c2-v2': {
        'binary': 'BrutalMarioDemo11NativeType3C2V2SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Type3 C2 V2',
    },
    'demo11-native-type3-shooters-v1': {
        'binary': 'BrutalMarioNativeType3ShootersV1SNESRecomp',
        'title': 'Brutal Mario Native Type3 Shooters V1',
    },
    'demo11-native-product-r15': {
        'binary': 'BrutalMarioDemo11NativeProductR15SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Product R15',
    },
    'demo11-native-product-r24': {
        'binary': 'BrutalMarioDemo11ProductR24SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R24',
    },
    'demo11-native-product-r52': {
        'binary': 'BrutalMarioDemo11ProductR52SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R52',
    },
    'demo11-native-product-r51': {
        'binary': 'BrutalMarioDemo11ProductR51SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R51',
    },
    'demo11-native-product-r50': {
        'binary': 'BrutalMarioDemo11ProductR50SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R50',
    },
    'demo11-native-product-r49': {
        'binary': 'BrutalMarioDemo11ProductR49SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R49',
    },
    'demo11-native-product-r48': {
        'binary': 'BrutalMarioDemo11ProductR48SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R48',
    },
    'demo11-native-product-r47': {
        'binary': 'BrutalMarioDemo11ProductR47SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R47',
    },
    'demo11-native-product-r46': {
        'binary': 'BrutalMarioDemo11ProductR46SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R46',
    },
    'demo11-native-product-r45': {
        'binary': 'BrutalMarioDemo11ProductR45SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R45',
    },
    'demo11-native-product-r44': {
        'binary': 'BrutalMarioDemo11ProductR44SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R44',
    },
    'demo11-native-product-r43': {
        'binary': 'BrutalMarioDemo11ProductR43SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R43',
    },
    'demo11-native-product-r42': {
        'binary': 'BrutalMarioDemo11ProductR42SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R42',
    },
    'demo11-native-product-r41': {
        'binary': 'BrutalMarioDemo11ProductR41SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R41',
    },
    'demo11-native-product-r40': {
        'binary': 'BrutalMarioDemo11ProductR40SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R40',
    },
    'demo11-native-product-r39': {
        'binary': 'BrutalMarioDemo11ProductR39SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R39',
    },
    'demo11-native-product-r38': {
        'binary': 'BrutalMarioDemo11ProductR38SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R38',
    },
    'demo11-native-product-r37': {
        'binary': 'BrutalMarioDemo11ProductR37SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R37',
    },
    'demo11-native-product-r36': {
        'binary': 'BrutalMarioDemo11ProductR36SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R36',
    },
    'demo11-native-product-r35': {
        'binary': 'BrutalMarioDemo11ProductR35SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R35',
    },
    'demo11-native-product-r34': {
        'binary': 'BrutalMarioDemo11ProductR34SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R34',
    },
    'demo11-native-product-r33': {
        'binary': 'BrutalMarioDemo11ProductR33SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R33',
    },
    'demo11-native-product-r32': {
        'binary': 'BrutalMarioDemo11ProductR32SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R32',
    },
    'demo11-native-product-r31': {
        'binary': 'BrutalMarioDemo11ProductR31SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R31',
    },
    'demo11-native-product-r30': {
        'binary': 'BrutalMarioDemo11ProductR30SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R30',
    },
    'demo11-native-product-r29': {
        'binary': 'BrutalMarioDemo11ProductR29SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R29',
    },
    'demo11-native-product-r28': {
        'binary': 'BrutalMarioDemo11ProductR28SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R28',
    },
    'demo11-native-product-r27': {
        'binary': 'BrutalMarioDemo11ProductR27SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R27',
    },
    'demo11-native-product-r26': {
        'binary': 'BrutalMarioDemo11ProductR26SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R26',
    },
    'demo11-native-product-r25': {
        'binary': 'BrutalMarioDemo11ProductR25SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R25',
    },
    'demo11-native-product-r22': {
        'binary': 'BrutalMarioDemo11ProductR22SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R22',
    },
    'demo11-native-product-r21': {
        'binary': 'BrutalMarioDemo11ProductR21SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R21',
    },
    'demo11-native-product-r20': {
        'binary': 'BrutalMarioDemo11ProductR20SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R20',
    },
    'demo11-native-product-r19': {
        'binary': 'BrutalMarioDemo11ProductR19SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R19',
    },
    'demo11-native-product-r18': {
        'binary': 'BrutalMarioDemo11ProductR18SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R18',
    },
    'demo11-native-product-r17': {
        'binary': 'BrutalMarioDemo11ProductR17SNESRecomp',
        'title': 'Brutal Mario Demo11 Product R17',
    },
    'demo11-native-product-r16': {
        'binary': 'BrutalMarioDemo11NativeProductR16SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Product R16',
    },
    'demo11-native-lowmirror95-v1': {
        'binary': 'BrutalMarioDemo11NativeLowmirror95V1SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Lowmirror95 V1',
    },
    'demo11-native-lowmirror-v1': {
        'binary': 'BrutalMarioDemo11NativeLowmirrorV1SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Lowmirror V1',
    },
    'demo11-native-product-r14': {
        'binary': 'BrutalMarioDemo11NativeProductR14SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Product R14',
    },
    'demo11-native-forest-a2-v3': {
        'binary': 'BrutalMarioDemo11NativeForestA2V3SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Forest A2 V3',
    },
    'demo11-native-sprite-full': {
        'binary': 'BrutalMarioDemo11NativeFullSpriteGapsSNESRecomp',
        'title': 'Brutal Mario Demo11 Native Full Sprite Gaps',
    },
    'demo11-native-sprite80-spawn': {
        'binary': 'BrutalMarioDemo11NativeSprite80SpawnSNESRecomp',
        'title': 'Brutal Mario Demo11 Native Sprite 80 Spawn',
    },
    'demo11-native-sprite80': {
        'binary': 'BrutalMarioDemo11NativeSprite80SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Sprite 80',
    },
    'demo11-native-sprite9c-probe': {
        'binary': 'BrutalMarioDemo11NativeSprite9CProbeSNESRecomp',
        'title': 'Brutal Mario Demo11 Native Sprite 9C Probe',
    },
    'demo11-native-sprite9c-a2-probe': {
        'binary': 'BrutalMarioDemo11NativeSprite9CA2ProbeSNESRecomp',
        'title': 'Brutal Mario Demo11 Native Sprite 9C A2 Probe',
    },
    'demo11-native-sprite9c-e0-probe': {
        'binary': 'BrutalMarioDemo11NativeSprite9CE0ProbeSNESRecomp',
        'title': 'Brutal Mario Demo11 Native Sprite 9C E0 Probe',
    },
    'demo11-native-sprite9b-9e-probe': {
        'binary': 'BrutalMarioDemo11NativeSprite9B9EProbeSNESRecomp',
        'title': 'Brutal Mario Demo11 Native Sprite 9B 9E Probe',
    },
    'demo11-native-sprite9c-9f-probe': {
        'binary': 'BrutalMarioDemo11NativeSprite9C9FProbeSNESRecomp',
        'title': 'Brutal Mario Demo11 Native Sprite 9C 9F Probe',
    },
    'demo11-native-r190gfx': {
        'binary': 'BrutalMarioDemo11NativeR190GfxSNESRecomp',
        'title': 'Brutal Mario Demo11 Native R190 Gfx',
    },
    'demo11-native-r190fix': {
        'binary': 'BrutalMarioDemo11NativeR190FixSNESRecomp',
        'title': 'Brutal Mario Demo11 Native R190 Fix',
    },
    'demo11-native-gfx28mazo': {
        'binary': 'BrutalMarioDemo11NativeGfx28MazoSNESRecomp',
        'title': 'Brutal Mario Demo11 Native Gfx28Mazo',
    },
    'demo11-native-gfx4bpp': {
        'binary': 'BrutalMarioDemo11NativeGfx4BppSNESRecomp',
        'title': 'Brutal Mario Demo11 Native Gfx4bpp',
    },
    'demo11-native-m16probe': {
        'binary': 'BrutalMarioDemo11NativeM16ProbeSNESRecomp',
        'title': 'Brutal Mario Demo11 Native M16 Probe',
    },
    'demo11-native-extgfx': {
        'binary': 'BrutalMarioDemo11NativeExtgfxSNESRecomp',
        'title': 'Brutal Mario Demo11 Native ExtGfx',
    },
    'demo11-native-slots': {
        'binary': 'BrutalMarioDemo11NativeSlotsSNESRecomp',
        'title': 'Brutal Mario Demo11 Native Slots',
    },
    'demo11-native-gfx1e6': {
        'binary': 'BrutalMarioDemo11NativeGfx1E6SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Gfx1E6',
    },
    'demo11-native-gfx1e6b': {
        'binary': 'BrutalMarioDemo11NativeGfx1E6BSNESRecomp',
        'title': 'Brutal Mario Demo11 Native Gfx1E6B',
    },
    'demo11-native-allgfx': {
        'binary': 'BrutalMarioDemo11NativeAllgfxSNESRecomp',
        'title': 'Brutal Mario Demo11 Native Allgfx',
    },
    'demo11-native-roomcopy': {
        'binary': 'BrutalMarioDemo11NativeRoomcopySNESRecomp',
        'title': 'Brutal Mario Demo11 Native Roomcopy',
    },
    'demo11-native-l3blk': {
        'binary': 'BrutalMarioDemo11NativeL3BlkSNESRecomp',
        'title': 'Brutal Mario Demo11 Native L3Blk',
    },
    'demo11-native-rtprobe': {
        'binary': 'BrutalMarioDemo11NativeRtprobeSNESRecomp',
        'title': 'Brutal Mario Demo11 Native Rtprobe',
    },
    'demo11-native-holes': {
        'binary': 'BrutalMarioDemo11NativeHolesSNESRecomp',
        'title': 'Brutal Mario Demo11 Native Holes',
    },
    'demo11-native-product-r13': {
        'binary': 'BrutalMarioDemo11NativeProductR13SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Product R13',
    },
    'demo11-native-product-r12': {
        'binary': 'BrutalMarioDemo11NativeProductR12SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Product R12',
    },
    'demo11-native-product-r11': {
        'binary': 'BrutalMarioDemo11NativeProductR11SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Product R11',
    },
    'demo11-native-product-r10': {
        'binary': 'BrutalMarioDemo11NativeProductR10SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Product R10',
    },
    'demo11-native-product-r9': {
        'binary': 'BrutalMarioDemo11NativeProductR9SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Product R9',
    },
    'demo11-native-product-r8': {
        'binary': 'BrutalMarioDemo11NativeProductR8SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Product R8',
    },
    'demo11-native-product-r7': {
        'binary': 'BrutalMarioDemo11NativeProductR7SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Product R7',
    },
    'demo11-native-product-r6': {
        'binary': 'BrutalMarioDemo11NativeProductR6SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Product R6',
    },
    'demo11-native-product-r5': {
        'binary': 'BrutalMarioDemo11NativeProductR5SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Product R5',
    },
    'demo11-native-product-r3': {
        'binary': 'BrutalMarioDemo11NativeProductR3SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Product R3',
    },
    'demo11-native-product-r2': {
        'binary': 'BrutalMarioDemo11NativeProductR2SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Product R2',
    },
    'demo11-native-room10c2': {
        'binary': 'BrutalMarioDemo11NativeRoom10C2SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Room10C2',
    },
    'demo11-native-product': {
        'binary': 'BrutalMarioDemo11NativeProductSNESRecomp',
        'title': 'Brutal Mario Demo11 Native Product',
    },
    'demo11-native-type3b': {
        'binary': 'BrutalMarioDemo11NativeType3RecordsSNESRecomp',
        'title': 'Brutal Mario Demo11 Native Type 3 Records',
    },
    'demo11-native-type3': {
        'binary': 'BrutalMarioDemo11NativeType3SpritesSNESRecomp',
        'title': 'Brutal Mario Demo11 Native Type 3 Sprites',
    },
    'demo11-native-sprite-all': {
        'binary': 'BrutalMarioDemo11NativeAllSpriteGapsSNESRecomp',
        'title': 'Brutal Mario Demo11 Native All Sprite Gaps',
    },
    'demo11-native-sprite12': {
        'binary': 'BrutalMarioDemo11NativeSprite12SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Sprite 12',
    },
    'demo11-native-sprite10-14': {
        'binary': 'BrutalMarioDemo11NativeSprites10To14SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Sprites 10 to 14',
    },
    'demo11-native-sprite11': {
        'binary': 'BrutalMarioDemo11NativeSprite11SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Sprite 11',
    },
    'demo11-native-sprite2a': {
        'binary': 'BrutalMarioDemo11NativeSprite2ASNESRecomp',
        'title': 'Brutal Mario Demo11 Native Sprite 2A',
    },
    'demo11-native-sprite25': {
        'binary': 'BrutalMarioDemo11NativeSprite25SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Sprite 25',
    },
    'demo11-native-sprite33': {
        'binary': 'BrutalMarioDemo11NativeSprite33SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Sprite 33',
    },
    'demo11-native-sprite94': {
        'binary': 'BrutalMarioDemo11NativeSprite94SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Sprite 94',
    },
    'demo11-native-sprite10': {
        'binary': 'BrutalMarioDemo11NativeSprite10SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Sprite 10',
    },
    'demo11-native-sprite95': {
        'binary': 'BrutalMarioDemo11NativeSprite95SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Sprite 95',
    },
    'demo11-native-mazo-b0': {
        'binary': 'BrutalMarioDemo11NativeMazoB0SNESRecomp',
        'title': 'Brutal Mario Demo11 Native Mazo B0',
    },
    'demo11-native-mazo-9b': {
        'binary': 'BrutalMarioDemo11NativeMazo9BSNESRecomp',
        'title': 'Brutal Mario Demo11 Native Mazo 9B',
    },
    'demo11-native-mazo-9c': {
        'binary': 'BrutalMarioDemo11NativeMazo9CSNESRecomp',
        'title': 'Brutal Mario Demo11 Native Mazo 9C',
    },
    'demo11-native-seven-ending-1up': {
        'binary': 'BrutalMarioDemo11NativeSevenEnding1UpSNESRecomp',
        'title': 'Brutal Mario Demo11 Native Seven Ending 1up',
    },
    'demo11-native-seven-ending-tiles': {
        'binary': 'BrutalMarioDemo11NativeSevenEndingTilesSNESRecomp',
        'title': 'Brutal Mario Demo11 Native Seven Ending Tiles',
    },
    'demo11-native-seven-ending-test': {
        'binary': 'BrutalMarioDemo11NativeSevenEndingTestSNESRecomp',
        'title': 'Brutal Mario Demo11 Native Seven Ending Test',
    },
    'demo11-native-seven-ending-stop': {
        'binary': 'BrutalMarioDemo11NativeSevenEndingStopSNESRecomp',
        'title': 'Brutal Mario Demo11 Native Seven Ending Stop',
    },
    'demo11-native-seven-child-fight-music': {
        'binary': 'BrutalMarioDemo11NativeSevenChildFightMusicSNESRecomp',
        'title': 'Brutal Mario Demo11 Native Seven Child Fight Music',
    },
    'demo11-native-seven-child-font-cycle': {
        'binary': 'BrutalMarioDemo11NativeSevenChildFontCycleSNESRecomp',
        'title': 'Brutal Mario Demo11 Native Seven Child Font Cycle',
    },
    'demo11-native-seven-font-entry': {
        'binary': 'BrutalMarioDemo11NativeSevenFontEntrySNESRecomp',
        'title': 'Brutal Mario Demo11 Native Seven Font Entry',
    },
    'demo11-native-seven-entry': {
        'binary': 'BrutalMarioDemo11NativeSevenEntrySNESRecomp',
        'title': 'Brutal Mario Demo11 Native Seven Entry',
    },
    'demo11-native-sprite9e': {
        'binary': 'BrutalMarioDemo11NativeSprite9ESNESRecomp',
        'title': 'Brutal Mario Demo11 Native Sprite9E',
    },
    'demo11-music-pack': {
        'binary': 'BrutalMarioDemo11MusicPackSNESRecomp',
        'title': 'Brutal Mario Demo11 Music Pack',
    },
    'demo11-native-pack-pilot': {
        'binary': 'BrutalMarioDemo11NativePackPilotSNESRecomp',
        'title': 'Brutal Mario Demo11 Native Pack Pilot',
    },
    'demo11-sprites-orphan-cleanup': {
        'binary': 'BrutalMarioDemo11SpritesOrphanCleanupSNESRecomp',
        'title': 'Brutal Mario Demo11 Sprites Orphan Cleanup',
    },

    'demo11-sprites-room8f-boss': {
        'binary': 'BrutalMarioDemo11SpritesRoom8FBossSNESRecomp',
        'title': 'Brutal Mario Demo11 Sprites Room8F Boss',
    },

    'demo11-sprites-native-records': {
        'binary': 'BrutalMarioDemo11NativeRecordsSNESRecomp',
        'title': 'Brutal Mario Demo11 Native Records',
    },


    'demo11-sprites-blocked-four': {
        'binary': 'BrutalMarioDemo11SpritesBlockedFourSNESRecomp',
        'title': 'Brutal Mario Demo11 Sprites Blocked Four',
    },

    'demo11-sprites-blocked-three': {
        'binary': 'BrutalMarioDemo11SpritesBlockedThreeSNESRecomp',
        'title': 'Brutal Mario Demo11 Sprites Blocked Three',
    },

    'demo11-sprites-blocked-two': {
        'binary': 'BrutalMarioDemo11SpritesBlockedTwoSNESRecomp',
        'title': 'Brutal Mario Demo11 Sprites Blocked Two',
    },

    'demo11-sprites-blocked-one': {
        'binary': 'BrutalMarioDemo11SpritesBlockedOneSNESRecomp',
        'title': 'Brutal Mario Demo11 Sprites Blocked One',
    },

    'demo11-sprites-free-two': {
        'binary': 'BrutalMarioDemo11SpritesFreeTwoSNESRecomp',
        'title': 'Brutal Mario Demo11 Sprites Free Two',
    },

    'demo11-sprites-snowflake': {
        'binary': 'BrutalMarioDemo11SpritesSnowflakeSNESRecomp',
        'title': 'Brutal Mario Demo11 Sprites Snowflake',
    },

    'demo11-sprites-fireball': {
        'binary': 'BrutalMarioDemo11SpritesFireballSNESRecomp',
        'title': 'Brutal Mario Demo11 Sprites Fireball',
    },

    'demo11-hp-roomcf': {
        'binary': 'BrutalMarioDemo11HpRoomCfSNESRecomp',
        'title': 'Brutal Mario Demo11 HP Room CF',
    },


    'demo11-sprites-remaining-free': {
        'binary': 'BrutalMarioDemo11SpritesRemainingFreeSNESRecomp',
        'title': 'Brutal Mario Demo11 Sprites Remaining Free',
    },

    'demo11-sprites-cc-lobby-full': {
        'binary': 'BrutalMarioDemo11SpritesCcLobbyFullSNESRecomp',
        'title': 'Brutal Mario Demo11 Sprites CC Lobby Full',
    },

    'demo11-sprites-cc-lobby': {
        'binary': 'BrutalMarioDemo11SpritesCcLobbySNESRecomp',
        'title': 'Brutal Mario Demo11 Sprites CC Lobby',
    },

    'demo11-hp-room146': {
        'binary': 'BrutalMarioDemo11HpRoom146SNESRecomp',
        'title': 'Brutal Mario Demo11 HP Room146',
    },

    'demo11-hp-room128': {
        'binary': 'BrutalMarioDemo11HpRoom128SNESRecomp',
        'title': 'Brutal Mario Demo11 HP Room128',
    },

    'demo11-sprites-cc': {
        'binary': 'BrutalMarioDemo11SpritesCcSNESRecomp',
        'title': 'Brutal Mario Demo11 Sprites CC',
    },

    'demo11-hp-bars': {
        'binary': 'BrutalMarioDemo11HpBarsSNESRecomp',
        'title': 'Brutal Mario Demo11 HP Bars',
    },
    'demo11-boss-room-music-a9': {
        'binary': 'BrutalMarioDemo11BossRoomMusicA9SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Room Music A9',
    },


    'demo11-boss-room-sprites': {
        'binary': 'BrutalMarioDemo11BossChain0SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 0',
    },
    'demo11-gfx-boss1': {
        'binary': 'BrutalMarioDemo11BossChain1SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 1',
    },
    'demo11-gfx-boss2': {
        'binary': 'BrutalMarioDemo11BossChain2SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 2',
    },
    'demo11-gfx-boss3': {
        'binary': 'BrutalMarioDemo11BossChain3SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 3',
    },
    'demo11-gfx-boss4': {
        'binary': 'BrutalMarioDemo11BossChain4SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 4',
    },
    'demo11-gfx-boss5': {
        'binary': 'BrutalMarioDemo11BossChain5SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 5',
    },
    'demo11-gfx-boss6': {
        'binary': 'BrutalMarioDemo11BossChain6SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 6',
    },
    'demo11-gfx-boss7': {
        'binary': 'BrutalMarioDemo11BossChain7SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 7',
    },
    'demo11-gfx-boss8': {
        'binary': 'BrutalMarioDemo11BossChain8SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 8',
    },
    'demo11-gfx-boss9': {
        'binary': 'BrutalMarioDemo11BossChain9SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 9',
    },
    'demo11-gfx-boss10': {
        'binary': 'BrutalMarioDemo11BossChain10SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 10',
    },
    'demo11-gfx-boss11': {
        'binary': 'BrutalMarioDemo11BossChain11SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 11',
    },
    'demo11-gfx-boss12': {
        'binary': 'BrutalMarioDemo11BossChain12SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 12',
    },
    'demo11-gfx-boss13': {
        'binary': 'BrutalMarioDemo11BossChain13SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 13',
    },
    'demo11-gfx-boss14': {
        'binary': 'BrutalMarioDemo11BossChain14SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 14',
    },
    'demo11-gfx-boss15': {
        'binary': 'BrutalMarioDemo11BossChain15SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 15',
    },
    'demo11-gfx-boss16': {
        'binary': 'BrutalMarioDemo11BossChain16SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 16',
    },
    'demo11-gfx-boss17': {
        'binary': 'BrutalMarioDemo11BossChain17SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 17',
    },
    'demo11-gfx-boss18': {
        'binary': 'BrutalMarioDemo11BossChain18SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 18',
    },
    'demo11-gfx-boss19': {
        'binary': 'BrutalMarioDemo11BossChain19SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 19',
    },
    'demo11-gfx-boss20': {
        'binary': 'BrutalMarioDemo11BossChain20SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 20',
    },
    'demo11-gfx-boss21': {
        'binary': 'BrutalMarioDemo11BossChain21SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 21',
    },
    'demo11-gfx-boss22': {
        'binary': 'BrutalMarioDemo11BossChain22SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 22',
    },
    'demo11-gfx-boss23': {
        'binary': 'BrutalMarioDemo11BossChain23SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 23',
    },
    'demo11-gfx-boss24': {
        'binary': 'BrutalMarioDemo11BossChain24SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 24',
    },
    'demo11-gfx-boss25': {
        'binary': 'BrutalMarioDemo11BossChain25SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 25',
    },
    'demo11-gfx-boss26': {
        'binary': 'BrutalMarioDemo11BossChain26SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 26',
    },
    'demo11-gfx-boss27': {
        'binary': 'BrutalMarioDemo11BossChain27SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 27',
    },
    'demo11-gfx-boss28': {
        'binary': 'BrutalMarioDemo11BossChain28SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 28',
    },
    'demo11-gfx-boss29': {
        'binary': 'BrutalMarioDemo11BossChain29SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 29',
    },
    'demo11-gfx-boss30': {
        'binary': 'BrutalMarioDemo11BossChain30SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 30',
    },
    'demo11-gfx-boss31': {
        'binary': 'BrutalMarioDemo11BossChain31SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 31',
    },
    'demo11-gfx-boss32': {
        'binary': 'BrutalMarioDemo11BossChain32SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 32',
    },
    'demo11-gfx-boss33': {
        'binary': 'BrutalMarioDemo11BossChain33SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 33',
    },
    'demo11-gfx-boss34': {
        'binary': 'BrutalMarioDemo11BossChain34SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 34',
    },
    'demo11-gfx-boss35': {
        'binary': 'BrutalMarioDemo11BossChain35SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 35',
    },
    'demo11-gfx-boss36': {
        'binary': 'BrutalMarioDemo11BossChain36SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 36',
    },
    'demo11-gfx-boss37': {
        'binary': 'BrutalMarioDemo11BossChain37SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 37',
    },
    'demo11-gfx-boss38': {
        'binary': 'BrutalMarioDemo11BossChain38SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 38',
    },
    'demo11-gfx-boss39': {
        'binary': 'BrutalMarioDemo11BossChain39SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 39',
    },
    'demo11-gfx-boss40': {
        'binary': 'BrutalMarioDemo11BossChain40SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 40',
    },
    'demo11-gfx-boss41': {
        'binary': 'BrutalMarioDemo11BossChain41SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 41',
    },
    'demo11-gfx-boss42': {
        'binary': 'BrutalMarioDemo11BossChain42SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 42',
    },
    'demo11-gfx-boss43': {
        'binary': 'BrutalMarioDemo11BossChain43SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 43',
    },
    'demo11-gfx-boss44': {
        'binary': 'BrutalMarioDemo11BossChain44SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 44',
    },
    'demo11-gfx-boss45': {
        'binary': 'BrutalMarioDemo11BossChain45SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 45',
    },
    'demo11-gfx-boss46': {
        'binary': 'BrutalMarioDemo11BossChain46SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 46',
    },
    'demo11-gfx-boss47': {
        'binary': 'BrutalMarioDemo11BossChain47SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 47',
    },
    'demo11-gfx-boss48': {
        'binary': 'BrutalMarioDemo11BossChain48SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 48',
    },
    'demo11-gfx-boss49': {
        'binary': 'BrutalMarioDemo11BossChain49SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 49',
    },
    'demo11-gfx-boss50': {
        'binary': 'BrutalMarioDemo11BossChain50SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 50',
    },
    'demo11-gfx-boss51': {
        'binary': 'BrutalMarioDemo11BossChain51SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 51',
    },
    'demo11-gfx-boss52': {
        'binary': 'BrutalMarioDemo11BossChain52SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 52',
    },
    'demo11-gfx-boss53': {
        'binary': 'BrutalMarioDemo11BossChain53SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 53',
    },
    'demo11-gfx-boss54': {
        'binary': 'BrutalMarioDemo11BossChain54SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 54',
    },
    'demo11-gfx-boss55': {
        'binary': 'BrutalMarioDemo11BossChain55SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 55',
    },
    'demo11-gfx-boss56': {
        'binary': 'BrutalMarioDemo11BossChain56SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 56',
    },
    'demo11-gfx-boss57': {
        'binary': 'BrutalMarioDemo11BossChain57SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 57',
    },
    'demo11-gfx-boss58': {
        'binary': 'BrutalMarioDemo11BossChain58SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 58',
    },
    'demo11-gfx-boss59': {
        'binary': 'BrutalMarioDemo11BossChain59SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 59',
    },
    'demo11-gfx-boss60': {
        'binary': 'BrutalMarioDemo11BossChain60SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 60',
    },
    'demo11-gfx-boss61': {
        'binary': 'BrutalMarioDemo11BossChain61SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 61',
    },
    'demo11-gfx-boss62': {
        'binary': 'BrutalMarioDemo11BossChain62SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 62',
    },
    'demo11-gfx-boss63': {
        'binary': 'BrutalMarioDemo11BossChain63SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 63',
    },
    'demo11-gfx-boss64': {
        'binary': 'BrutalMarioDemo11BossChain64SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 64',
    },
    'demo11-gfx-boss65': {
        'binary': 'BrutalMarioDemo11BossChain65SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 65',
    },
    'demo11-gfx-boss66': {
        'binary': 'BrutalMarioDemo11BossChain66SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 66',
    },
    'demo11-gfx-boss67': {
        'binary': 'BrutalMarioDemo11BossChain67SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 67',
    },
    'demo11-gfx-boss68': {
        'binary': 'BrutalMarioDemo11BossChain68SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 68',
    },
    'demo11-gfx-boss69': {
        'binary': 'BrutalMarioDemo11BossChain69SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 69',
    },
    'demo11-gfx-boss70': {
        'binary': 'BrutalMarioDemo11BossChain70SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 70',
    },
    'demo11-gfx-boss71': {
        'binary': 'BrutalMarioDemo11BossChain71SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 71',
    },
    'demo11-gfx-boss72': {
        'binary': 'BrutalMarioDemo11BossChain72SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 72',
    },
    'demo11-gfx-boss73': {
        'binary': 'BrutalMarioDemo11BossChain73SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 73',
    },
    'demo11-gfx-boss74': {
        'binary': 'BrutalMarioDemo11BossChain74SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 74',
    },
    'demo11-gfx-boss75': {
        'binary': 'BrutalMarioDemo11BossChain75SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 75',
    },
    'demo11-gfx-boss76': {
        'binary': 'BrutalMarioDemo11BossChain76SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 76',
    },
    'demo11-gfx-boss77': {
        'binary': 'BrutalMarioDemo11BossChain77SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 77',
    },
    'demo11-gfx-boss78': {
        'binary': 'BrutalMarioDemo11BossChain78SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 78',
    },
    'demo11-gfx-boss79': {
        'binary': 'BrutalMarioDemo11BossChain79SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 79',
    },
    'demo11-gfx-boss80': {
        'binary': 'BrutalMarioDemo11BossChain80SNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Chain 80',
    },

    'demo11-music-109-49': {
        'binary': 'BrutalMarioDemo11Music10949SNESRecomp',
        'title': 'Brutal Mario Demo11 Music 109 49',
    },

    'demo11-sprite-room49': {
        'binary': 'BrutalMarioDemo11SpriteRoom49SNESRecomp',
        'title': 'Brutal Mario Demo11 Sprite Room49',
    },

    'demo11-boss-music-retarget': {
        'binary': 'BrutalMarioDemo11BossMusicRetargetSNESRecomp',
        'title': 'Brutal Mario Demo11 Boss Music Retarget',
    },

    'demo11-sprites-level1': {
        'binary': 'BrutalMarioDemo11SpritesLevel1SNESRecomp',
        'title': 'Brutal Mario Demo11 Sprites Level 1',
    },

    'demo11-gfx-global13': {
        'binary': 'BrutalMarioDemo11GfxGlobal13SNESRecomp',
        'title': 'Brutal Mario Demo11 Gfx Global 13',
    },

    'demo11-gfx-global12': {
        'binary': 'BrutalMarioDemo11GfxGlobal12SNESRecomp',
        'title': 'Brutal Mario Demo11 Gfx Global 12',
    },

    'demo11-gfx-global11': {
        'binary': 'BrutalMarioDemo11GfxGlobal11SNESRecomp',
        'title': 'Brutal Mario Demo11 Gfx Global 11',
    },

    'demo11-gfx-global10': {
        'binary': 'BrutalMarioDemo11GfxGlobal10SNESRecomp',
        'title': 'Brutal Mario Demo11 Gfx Global 10',
    },

    'demo11-gfx-global9': {
        'binary': 'BrutalMarioDemo11GfxGlobal9SNESRecomp',
        'title': 'Brutal Mario Demo11 Gfx Global 9',
    },

    'demo11-gfx-global8': {
        'binary': 'BrutalMarioDemo11GfxGlobal8SNESRecomp',
        'title': 'Brutal Mario Demo11 Gfx Global 8',
    },

    'demo11-gfx-global7': {
        'binary': 'BrutalMarioDemo11GfxGlobal7SNESRecomp',
        'title': 'Brutal Mario Demo11 Gfx Global 7',
    },

    'demo11-gfx-global6': {
        'binary': 'BrutalMarioDemo11GfxGlobal6SNESRecomp',
        'title': 'Brutal Mario Demo11 Gfx Global 6',
    },

    'demo11-gfx-global5': {
        'binary': 'BrutalMarioDemo11GfxGlobal5SNESRecomp',
        'title': 'Brutal Mario Demo11 Gfx Global 5',
    },

    'demo11-gfx-global4': {
        'binary': 'BrutalMarioDemo11GfxGlobal4SNESRecomp',
        'title': 'Brutal Mario Demo11 Gfx Global 4',
    },

    'demo11-gfx-global3': {
        'binary': 'BrutalMarioDemo11GfxGlobal3SNESRecomp',
        'title': 'Brutal Mario Demo11 Gfx Global 3',
    },

    'demo11-gfx-global2': {
        'binary': 'BrutalMarioDemo11GfxGlobal2SNESRecomp',
        'title': 'Brutal Mario Demo11 Gfx Global 2',
    },

    'demo11-gfx-global1': {
        'binary': 'BrutalMarioDemo11GfxGlobal1SNESRecomp',
        'title': 'Brutal Mario Demo11 Gfx Global 1',
    },

    'demo11-sprite-final': {
        'binary': 'BrutalMarioDemo11SpriteFinalSNESRecomp',
        'title': 'Brutal Mario Demo11 Sprite Final',
    },

    'demo11-sprite-windows': {
        'binary': 'BrutalMarioDemo11SpriteWindowsSNESRecomp',
        'title': 'Brutal Mario Demo11 Sprite Windows',
    },

    'demo11-sprites-cheap-demo': {
        'binary': 'BrutalMarioDemo11SpritesW234SNESRecomp',
        'title': 'Brutal Mario Demo11 Sprites W234',
    },

    'demo11-gfx-world8c': {
        'binary': 'BrutalMarioDemo11GfxWorld8CSNESRecomp',
        'title': 'Brutal Mario Demo11 Gfx World 8C',
    },

    'demo11-gfx-world8b': {
        'binary': 'BrutalMarioDemo11GfxWorld8BSNESRecomp',
        'title': 'Brutal Mario Demo11 Gfx World 8B',
    },

    'demo11-gfx-world8a': {
        'binary': 'BrutalMarioDemo11GfxWorld8ASNESRecomp',
        'title': 'Brutal Mario Demo11 Gfx World 8A',
    },

    'demo11-gfx-world7': {
        'binary': 'BrutalMarioDemo11GfxWorld7SNESRecomp',
        'title': 'Brutal Mario Demo11 Gfx World 7',
    },

    'demo11-gfx-world6': {
        'binary': 'BrutalMarioDemo11GfxWorld6SNESRecomp',
        'title': 'Brutal Mario Demo11 Gfx World 6',
    },

    'demo11-gfx-world5': {
        'binary': 'BrutalMarioDemo11GfxWorld5SNESRecomp',
        'title': 'Brutal Mario Demo11 Gfx World 5',
    },

    'demo11-gfx-world4b': {
        'binary': 'BrutalMarioDemo11GfxWorld4BSNESRecomp',
        'title': 'Brutal Mario Demo11 Gfx World 4B',
    },

    'demo11-gfx-world4a': {
        'binary': 'BrutalMarioDemo11GfxWorld4ASNESRecomp',
        'title': 'Brutal Mario Demo11 Gfx World 4A',
    },

    'demo11-gfx-world23': {
        'binary': 'BrutalMarioDemo11GfxWorld23SNESRecomp',
        'title': 'Brutal Mario Demo11 Gfx World 2-3',
    },

    'world1-room138-audio': {
        'binary': 'BrutalMarioWorld1Room138AudioSNESRecomp',
        'title': 'Brutal Mario World1 Room138 Audio',
    },
    'world1-room138': {
        'binary': 'BrutalMarioWorld1Room138SNESRecomp',
        'title': 'Brutal Mario World1 Room138',
    },
    'world1-next-course': {
        'binary': 'BrutalMarioWorld1NextCourseSNESRecomp',
        'title': 'Brutal Mario World 1 Next Course',
    },
    'world1-room106': {
        'binary': 'BrutalMarioWorld1Room106SNESRecomp',
        'title': 'Brutal Mario World 1 Room 106',
    },
    'star-world-forest': {
        'binary': 'BrutalMarioForestStarSNESRecomp',
        'title': 'Brutal Mario Forest Star',
    },
    'star-world-lower-inner': {
        'binary': 'BrutalMarioStarWorldLowerInnerSNESRecomp',
        'title': 'Brutal Mario Star World Lower Inner',
    },
    'star-world-1': {
        'binary': 'BrutalMarioStarWorld1SNESRecomp',
        'title': 'Brutal Mario Star World1',
    },
    'star-world-upper-left': {
        'binary': 'BrutalMarioStarWorldUpperLeftSNESRecomp',
        'title': 'Brutal Mario Star World Upper Left',
    },
    'star-world-lower-right': {
        'binary': 'BrutalMarioStarWorldLowerRightSNESRecomp',
        'title': 'Brutal Mario Star World Lower Right',
    },
    'star-world-center': {
        'binary': 'BrutalMarioStarWorldCenterSNESRecomp',
        'title': 'Brutal Mario Star World Center',
    },
    'star-world-middle-right': {
        'binary': 'BrutalMarioStarWorldMiddleRightSNESRecomp',
        'title': 'Brutal Mario Star World Middle Right',
    },
    'star-world-upper-right': {
        'binary': 'BrutalMarioStarWorldUpperRightSNESRecomp',
        'title': 'Brutal Mario Star World Upper Right',
    },
    'star-world-middle-left': {
        'binary': 'BrutalMarioStarWorldMiddleLeftSNESRecomp',
        'title': 'Brutal Mario Star World Middle Left',
    },
    'star-world-upper-inner': {
        'binary': 'BrutalMarioStarWorldUpperInnerSNESRecomp',
        'title': 'Brutal Mario Star World Upper Inner',
    },
    'world1-room138-sprite': {
        'binary': 'BrutalMarioWorld1Room138SpriteSNESRecomp',
        'title': 'Brutal Mario World1 Room138 Sprite',
    },
    'world1-room0cb-gfx': {
        'binary': 'BrutalMarioWorld1Room0CbGraphicsSNESRecomp',
        'title': 'Brutal Mario World1 Room0CB Graphics',
    },
    'demo11-extra-graphics': {
        'binary': 'BrutalMarioDemo11ExtraGraphicsSNESRecomp',
        'title': 'Brutal Mario Demo11 Extra Graphics',
    },
    'demo11-room105': {
        'binary': 'BrutalMarioDemo11Room105SNESRecomp',
        'title': 'Brutal Mario Demo11 Room105',
    },
    'demo11-base': {
        'binary': 'BrutalMarioDemo11BaseSNESRecomp',
        'title': 'Brutal Mario Demo11 Base',
    },
    'demo11-room106': {
        'binary': 'BrutalMarioDemo11Room106SNESRecomp',
        'title': 'Brutal Mario Demo11 Room106',
    },
    'demo11-room010-gfx': {
        'binary': 'BrutalMarioDemo11Room010GraphicsSNESRecomp',
        'title': 'Brutal Mario Demo11 Room010 Graphics',
    },
    'demo11-room010-music': {
        'binary': 'BrutalMarioDemo11Room010MusicSNESRecomp',
        'title': 'Brutal Mario Demo11 Room010 Music',
    },
    'demo11-room138-audio': {
        'binary': 'BrutalMarioDemo11Room138AudioSNESRecomp',
        'title': 'Brutal Mario Demo11 Room138 Audio',
    },
    'demo11-room0cb-gfx': {
        'binary': 'BrutalMarioDemo11Room0CbGraphicsSNESRecomp',
        'title': 'Brutal Mario Demo11 Room0Cb Graphics',
    },
    'demo11-sprite8d': {
        'binary': 'BrutalMarioDemo11Sprite8DSNESRecomp',
        'title': 'Brutal Mario Demo11 Sprite8D',
    },
    'demo11-sprite0b': {
        'binary': 'BrutalMarioDemo11Sprite0BSNESRecomp',
        'title': 'Brutal Mario Demo11 Sprite0B',
    },
    'demo11-world1-route': {
        'binary': 'BrutalMarioDemo11World1RouteSNESRecomp',
        'title': 'Brutal Mario Demo11 World1 Route',
    },
    'demo11-room106-music': {
        'binary': 'BrutalMarioDemo11Room106MusicSNESRecomp',
        'title': 'Brutal Mario Demo11 Room106 Music',
    },
    'demo11-castle-sprite06': {
        'binary': 'BrutalMarioDemo11CastleSprite06SNESRecomp',
        'title': 'Brutal Mario Demo11 Castle Sprite06',
    },
    'demo11-yoshihouse-sprite': {
        'binary': 'BrutalMarioDemo11YoshiHouseSpriteSNESRecomp',
        'title': 'Brutal Mario Demo11 Yoshi House Sprite',
    },
    'demo11-star1-gfx': {
        'binary': 'BrutalMarioDemo11Star1GraphicsSNESRecomp',
        'title': 'Brutal Mario Demo11 Star1 Graphics',
    },
    'demo11-star-gfx-batch': {
        'binary': 'BrutalMarioDemo11StarGraphicsBatchSNESRecomp',
        'title': 'Brutal Mario Demo11 Star Graphics Batch',
    },
    'demo11-star-music': {
        'binary': 'BrutalMarioDemo11StarMusicSNESRecomp',
        'title': 'Brutal Mario Demo11 Star Music',
    },
    'demo11-star-music-2': {
        'binary': 'BrutalMarioDemo11StarMusic2SNESRecomp',
        'title': 'Brutal Mario Demo11 Star Music 2',
    },
    'demo11-star-sprites': {
        'binary': 'BrutalMarioDemo11StarSpritesSNESRecomp',
        'title': 'Brutal Mario Demo11 Star Sprites',
    },
    'demo11-star-sprites-safe': {
        'binary': 'BrutalMarioDemo11StarSpritesSafeSNESRecomp',
        'title': 'Brutal Mario Demo11 Star Sprites Safe',
    },
    'demo11-lower-inner-music': {
        'binary': 'BrutalMarioDemo11LowerInnerMusicSNESRecomp',
        'title': 'Brutal Mario Demo11 Lower Inner Music',
    },
    'demo11-star-visuals': {
        'binary': 'BrutalMarioDemo11StarVisualsSNESRecomp',
        'title': 'Brutal Mario Demo11 Star Visuals',
    },
    'demo11-star-visuals-flame': {
        'binary': 'BrutalMarioDemo11StarVisualsFlameSNESRecomp',
        'title': 'Brutal Mario Demo11 Star Visuals Flame',
    },
    'demo11-center-route': {
        'binary': 'BrutalMarioDemo11CenterRouteSNESRecomp',
        'title': 'Brutal Mario Demo11 Center Route',
    },
    'demo11-star-forest': {
        'binary': 'BrutalMarioDemo11ForestStarSNESRecomp',
        'title': 'Brutal Mario Demo11 Forest Star',
    },
    'demo11-node-music': {
        'binary': 'BrutalMarioDemo11NodeMusicSNESRecomp',
        'title': 'Brutal Mario Demo11 Node Music',
    },
    'demo11-star-bgm': {
        'binary': 'BrutalMarioDemo11StarWorldBgmSNESRecomp',
        'title': 'Brutal Mario Demo11 Star World BGM',
    },
    'demo11-course-music-retarget': {
        'binary': 'BrutalMarioDemo11CourseMusicRetargetSNESRecomp',
        'title': 'Brutal Mario Demo11 Course Music Retarget',
    },
    'demo11-music-57': {
        'binary': 'BrutalMarioDemo11Music57SNESRecomp',
        'title': 'Brutal Mario Demo11 Music 57',
    },
    'demo11-course-gfx-a': {
        'binary': 'BrutalMarioDemo11CourseGfxASNESRecomp',
        'title': 'Brutal Mario Demo11 Course Gfx A',
    },    'demo11-music-batch-a': {
        'binary': 'BrutalMarioDemo11MusicBatchASNESRecomp',
        'title': 'Brutal Mario Demo11 Music Batch A',
    },
    'demo11-fix-batch-b': {
        'binary': 'BrutalMarioDemo11FixBatchBSNESRecomp',
        'title': 'Brutal Mario Demo11 Fix Batch B',
    },    'demo11-music-batch-c': {
        'binary': 'BrutalMarioDemo11MusicBatchCSNESRecomp',
        'title': 'Brutal Mario Demo11 Music Batch C',
    },
    'demo11-fix-batch-d': {
        'binary': 'BrutalMarioDemo11FixBatchDSNESRecomp',
        'title': 'Brutal Mario Demo11 Fix Batch D',
    },    'demo11-fix-batch-e': {
        'binary': 'BrutalMarioDemo11FixBatchESNESRecomp',
        'title': 'Brutal Mario Demo11 Fix Batch E',
    },
    'demo11-fix-batch-f': {
        'binary': 'BrutalMarioDemo11FixBatchFSNESRecomp',
        'title': 'Brutal Mario Demo11 Fix Batch F',
    },    'demo11-music-batch-g': {
        'binary': 'BrutalMarioDemo11MusicBatchGSNESRecomp',
        'title': 'Brutal Mario Demo11 Music Batch G',
    },    'demo11-fix-batch-h': {
        'binary': 'BrutalMarioDemo11FixBatchHSNESRecomp',
        'title': 'Brutal Mario Demo11 Fix Batch H',
    },
    'demo11-fix-batch-i': {
        'binary': 'BrutalMarioDemo11FixBatchISNESRecomp',
        'title': 'Brutal Mario Demo11 Fix Batch I',
    },    'demo11-music-batch-j': {
        'binary': 'BrutalMarioDemo11MusicBatchJSNESRecomp',
        'title': 'Brutal Mario Demo11 Music Batch J',
    },
    'demo11-fix-batch-k1': {
        'binary': 'BrutalMarioDemo11FixBatchK1SNESRecomp',
        'title': 'Brutal Mario Demo11 Fix Batch K1',
    },
    'demo11-fix-batch-k2': {
        'binary': 'BrutalMarioDemo11FixBatchK2SNESRecomp',
        'title': 'Brutal Mario Demo11 Fix Batch K2',
    },
    'demo11-fix-batch-l': {
        'binary': 'BrutalMarioDemo11FixBatchLSNESRecomp',
        'title': 'Brutal Mario Demo11 Fix Batch L',
    },
    'demo11-fix-batch-m': {
        'binary': 'BrutalMarioDemo11FixBatchMSNESRecomp',
        'title': 'Brutal Mario Demo11 Fix Batch M',
    },    'demo11-music-batch-n': {
        'binary': 'BrutalMarioDemo11MusicBatchNSNESRecomp',
        'title': 'Brutal Mario Demo11 Music Batch N',
    },
    'demo11-fix-batch-o1': {
        'binary': 'BrutalMarioDemo11FixBatchO1SNESRecomp',
        'title': 'Brutal Mario Demo11 Fix Batch O1',
    },
    'demo11-fix-batch-o2': {
        'binary': 'BrutalMarioDemo11FixBatchO2SNESRecomp',
        'title': 'Brutal Mario Demo11 Fix Batch O2',
    },    'demo11-fix-batch-p': {
        'binary': 'BrutalMarioDemo11FixBatchPSNESRecomp',
        'title': 'Brutal Mario Demo11 Fix Batch P',
    },
    'demo11-music-retarget': {
        'binary': 'BrutalMarioDemo11MusicRetargetSNESRecomp',
        'title': 'Brutal Mario Demo11 Music Retarget',
    },
    'demo11-overworld-music': {
        'binary': 'BrutalMarioDemo11OverworldMusicSNESRecomp',
        'title': 'BrutalMario Demo11 Overworld Music',
    },
}
