/* Private observational hook for Genesis Plus GX. No emulated state writes. */
#include "../core/debug/cpuhook.h"
#pragma push_macro("fprintf")
#undef fprintf

static unsigned trace_frame;
static unsigned trace_pc;
static unsigned char health_reads[0x180000];
static unsigned char cape_reads[0x180000];
static unsigned char graphics_writes[0x10000];
static unsigned short tile_y[80];
static unsigned char tile_width[80];
static unsigned char tile_height[80];
static unsigned max_hud_band_sprites;
static unsigned max_hud_band_pixels;
static unsigned last_pattern_bank_level;
static unsigned last_pattern_bank_writes;
static unsigned observed_meter_tiles[88];
static unsigned native_glyph_trace_count;
static unsigned labeled_meter_found;
static unsigned seeded_bonus_entry;
static unsigned heart_pickup_sampled;

static unsigned trace_word(const unsigned char *data)
{
  uint16 result;
  memcpy(&result, data, sizeof(result));
  return result;
}

static int graphics_frame(unsigned frame)
{
  return frame == 1501 || frame == 1601 || frame == 1951 || frame == 2041 || frame == 2186;
}

static void boogerman_trace(hook_type_t type, int width, unsigned address, unsigned value)
{
  unsigned slot;
  unsigned level;
  int health;
  int cape;
  if (getenv("REDONE_AMMO_AUDIT") && type == HOOK_M68K_W && address >= 0xFF023C &&
      address <= 0xFF023F && trace_word(work_ram + 0x0254) == 8)
    fprintf(stderr, "ANT_AMMO_WRITE,%u,%06X,%06X,%d,%08X,%u,%u\n", trace_frame, trace_pc,
      address, width, value, trace_word(work_ram + 0x1A3E), trace_word(work_ram + 0x0248));
  if (getenv("REDONE_METER_AUDIT") && type == HOOK_VRAM_W && address == 0xDAA0 &&
      trace_word(work_ram + 0x0254) >= 6 && native_glyph_trace_count++ < 10)
  {
    unsigned sp = m68k_get_reg(M68K_REG_SP) & 0xFFFF;
    fprintf(stderr, "HUD_GLYPH_LOAD,%u,%06X,VDP1=%02X,A0=%08X,RETURN=%04X%04X,STACK=%04X%04X%04X%04X%04X%04X%04X%04X\n",
      trace_frame, trace_pc, reg[1], m68k_get_reg(M68K_REG_A0),
      trace_word(work_ram + ((sp + 36) & 0xFFFF)), trace_word(work_ram + ((sp + 38) & 0xFFFF)),
      trace_word(work_ram + sp), trace_word(work_ram + ((sp + 2) & 0xFFFF)),
      trace_word(work_ram + ((sp + 4) & 0xFFFF)), trace_word(work_ram + ((sp + 6) & 0xFFFF)),
      trace_word(work_ram + ((sp + 8) & 0xFFFF)), trace_word(work_ram + ((sp + 10) & 0xFFFF)),
      trace_word(work_ram + ((sp + 12) & 0xFFFF)), trace_word(work_ram + ((sp + 14) & 0xFFFF)));
  }
  if (type == HOOK_VRAM_W && address >= 0xB500 && address < 0xB5A0)
  {
    level = trace_word(work_ram + 0x0254);
    if (last_pattern_bank_level != level)
    {
      last_pattern_bank_level = level;
      last_pattern_bank_writes = 0;
    }
    if (last_pattern_bank_writes++ < 3)
      fprintf(stderr, "METER_PATTERN_WRITE,%u,%u,%06X,%04X,%04X\n",
        trace_frame, level, trace_pc, address, value);
  }
  if ((type == HOOK_M68K_E || type == HOOK_M68K_R) &&
      (address & 0xFFFFFF) < 0x2F1400 && (address & 0xFFFFFF) + (width > 0 ? width : 1) > 0x2F1000)
    fprintf(stderr, "ROM_CAVE_ACCESS,%u,%06X,%06X,%d\n", trace_frame, trace_pc, address, width);
  if (type == HOOK_M68K_E)
  {
    if ((address == 0x0036BA || address == 0x0036F4) &&
        trace_word(work_ram + 0x0254) == 8 && getenv("REDONE_ANT_CONTACT_AUDIT"))
    {
      unsigned sp = m68k_get_reg(M68K_REG_SP) & 0xFFFF;
      fprintf(stderr, "ANT68K_CONTACT,%u,%06X,%04X%04X,%06X,%u,%u,%u\n",
        trace_frame, address, trace_word(work_ram + sp),
        trace_word(work_ram + ((sp + 2) & 0xFFFF)),
        m68k_get_reg(M68K_REG_A4) & 0xFFFFFF, trace_word(work_ram + 0x1A3E),
        trace_word(work_ram + 0x1A96), trace_word(work_ram + 0x0248));
    }
    if (address == (vdp_pal ? 0x01946E : 0x019438) &&
        trace_word(work_ram + 0x0254) == 8 && getenv("REDONE_ANT_CONTACT_AUDIT"))
    {
      unsigned actor = m68k_get_reg(M68K_REG_A4) & 0xFFFF;
      if (actor <= 0xFFD8)
        fprintf(stderr, "ANT68K_RISE,%u,%06X,%04X,%u,%u,%u,%u,%u\n",
          trace_frame, address, actor, trace_word(work_ram + 0x1A3E),
          trace_word(work_ram + 0x1A2E), trace_word(work_ram + 0x1A30),
          trace_word(work_ram + actor + 0x20), trace_word(work_ram + actor + 0x22));
    }
    if (!seeded_bonus_entry && getenv("REDONE_ENTRY_BONUS") && trace_word(work_ram + 0x0254) == 16 &&
        (address == 0x007FCC || address == 0x008002))
    {
      WRITE_BYTE(work_ram, 0x024A, 0xFE);
      seeded_bonus_entry = 1;
      fprintf(stderr, "ENTRY_BONUS_FIXTURE,%u,%06X\n", trace_frame, address);
    }
    if ((address == 0x004FD0 || address == 0x004FD8) && !(reg[1] & 0x40) &&
        trace_word(work_ram + 0x0254) >= 6)
    {
      unsigned sp = m68k_get_reg(M68K_REG_SP) & 0xFFFF;
      fprintf(stderr, "BLANK_DMA_CALL,%u,%u,%06X,%04X%04X,A0=%08X\n",
        trace_frame, trace_word(work_ram + 0x0254), address,
        trace_word(work_ram + sp), trace_word(work_ram + ((sp + 2) & 0xFFFF)),
        m68k_get_reg(M68K_REG_A0));
    }
    if ((address == 0x004FD0 || address == 0x004FD8) && trace_frame >= 1450 && trace_frame <= 1955)
    {
      unsigned a0 = m68k_get_reg(M68K_REG_A0);
      unsigned sp = m68k_get_reg(M68K_REG_SP) & 0xFFFF;
      if (a0 >= 0xFF0000 && a0 <= 0xFFFFF0 &&
          trace_word(work_ram + (a0 & 0xFFFF) + 6) == 0x977F &&
          trace_word(work_ram + (a0 & 0xFFFF) + 8) == 0x968A)
        fprintf(stderr, "SAT_UPLOAD_CALL,%u,%08X,%04X%04X,%04X\n", trace_frame, a0,
          trace_word(work_ram + sp), trace_word(work_ram + ((sp + 2) & 0xFFFF)),
          trace_word(work_ram + 0x0516));
    }
    if (trace_frame == 1950 && address >= 0x2F1000 && address < 0x2F1100)
      fprintf(stderr, "HUD_HOOK_STATE,%u,%06X,D2=%08X,D3=%08X,A1=%08X\n", trace_frame, address,
        m68k_get_reg(M68K_REG_D2), m68k_get_reg(M68K_REG_D3), m68k_get_reg(M68K_REG_A1));
    trace_pc = address;
    return;
  }
  if (type == HOOK_CRAM_W && trace_frame >= 1400 && trace_frame <= 2200 &&
      trace_pc < 0x20000 && address < 128 && !graphics_writes[(trace_pc >> 1)])
  {
    graphics_writes[trace_pc >> 1] = 1;
    fprintf(stderr, "CRAM68K,%u,%06X,%04X,%04X\n", trace_frame, trace_pc, address, value);
  }
  if (type != HOOK_M68K_R && type != HOOK_M68K_W) return;
  address &= 0xFFFFFF;
  if ((trace_frame == 1600 || trace_frame == 1950 || trace_frame == 2186) &&
      type == HOOK_M68K_W && address >= 0xFF146E && address < 0xFF1520)
    fprintf(stderr, "SAT_SOURCE,%u,%06X,%06X,%d,%08X\n",
      trace_frame, trace_pc, address, width, value);
  if (trace_frame == 1950 && type == HOOK_M68K_W && trace_pc >= 0x2F1000 && trace_pc < 0x2F1100)
    fprintf(stderr, "HUD_HOOK_STORE,%u,%06X,%06X,%d,%08X\n",
      trace_frame, trace_pc, address, width, value);
  if (type == HOOK_M68K_W && trace_frame >= 1400 && trace_frame <= 2170 &&
      ((address <= 0xFF23A7 && address + width > 0xFF23A4) ||
       (address <= 0xFF2327 && address + width > 0xFF2324)) &&
      (trace_frame % 2 == 0 || value != 0))
  {
    unsigned sp = m68k_get_reg(M68K_REG_SP) & 0xFFFF;
    fprintf(stderr, "CAPE_SOURCE,%u,%06X,%06X,%d,%08X,%08X,%08X,%04X%04X\n",
      trace_frame, trace_pc, address, width, value, m68k_get_reg(M68K_REG_A0),
      m68k_get_reg(M68K_REG_A1), trace_word(work_ram + sp), trace_word(work_ram + ((sp + 2) & 0xFFFF)));
  }
  if (graphics_frame(trace_frame) && type == HOOK_M68K_W &&
      address >= 0xC00004 && address <= 0xC00007)
  {
    unsigned sp = m68k_get_reg(M68K_REG_SP) & 0xFFFF;
    fprintf(stderr, "VDPPORT,%u,%06X,%06X,%d,%08X,%04X%04X,%04X%04X\n",
      trace_frame, trace_pc, address, width, value,
      trace_word(work_ram + sp), trace_word(work_ram + ((sp + 2) & 0xFFFF)),
      trace_word(work_ram + ((sp + 4) & 0xFFFF)), trace_word(work_ram + ((sp + 6) & 0xFFFF)));
  }
  /* Normalize mirrored main RAM. Cross-boundary stores are logged with width. */
  if (address >= 0xE00000) address |= 0xFF0000;
  level = trace_word(work_ram + 0x0254);
  if (type == HOOK_M68K_W && level >= 6 && level <= 10 &&
      ((address >= 0xFF1A3E && address <= 0xFF1BF7 && (address - 0xFF1A3E) % 0x58 <= 1) ||
       (address >= 0xFF023C && address <= 0xFF023F)))
    fprintf(stderr, "BOSS68K,%u,%u,%06X,%06X,%d,%08X,%06X,%06X\n",
      trace_frame, level, trace_pc, address, width, value,
      m68k_get_reg(M68K_REG_A0), m68k_get_reg(M68K_REG_A4));
  health = address <= 0xFF1A3F && address + width > 0xFF1A3E;
  cape = address <= 0xFF024A && address + width > 0xFF024A;
  if (!health && !cape) return;
  if (type == HOOK_M68K_R)
  {
    unsigned char *seen = health ? health_reads : cape_reads;
    slot = trace_pc >> 1;
    if (slot >= sizeof(health_reads) / sizeof(health_reads[0])) return;
    if (seen[slot]) return;
    seen[slot] = 1;
  }
  if (cape && trace_frame < 1000) return;
  fprintf(stderr, "TRACE68K,%c,%u,%06X,%06X,%d,%08X,%08X,%08X,%08X\n",
    type == HOOK_M68K_W ? 'W' : 'R', trace_frame, trace_pc, address, width, value,
    m68k_get_reg(M68K_REG_A0), m68k_get_reg(M68K_REG_A4), m68k_get_reg(M68K_REG_D0));
}

static void boogerman_preview_filled_capes(void)
{
  /* Preview-only graphics write. Sample the stock 3x3 pickup from VRAM. */
  const unsigned columns[] = {0, 1, 1, 0, 0, 0, 1, 0, 1, 2};
  for (unsigned tile = 0; tile < 10; tile++)
  {
    unsigned variant = columns[tile];
    unsigned destination = 0xBC00 + tile * 32;
    for (unsigned row = 0; row < 8; row++)
    {
      for (unsigned pair = 0; pair < 4; pair++)
      {
        unsigned packed = 0;
        for (unsigned half = 0; half < 2; half++)
        {
          unsigned column = pair * 2 + half;
          unsigned pixel = 0;
          if (variant && row < 7 && column < 7)
          {
            unsigned x = 5 + ((2 * column + 1) * 20) / 14;
            unsigned y = 2 + ((2 * row + 1) * 20) / 14;
            unsigned source = 0xF280 + ((x >> 3) * 3 + (y >> 3)) * 32 + (y & 7) * 4 + ((x & 7) >> 1);
            pixel = (vram[source ^ 1] >> ((x & 1) ? 0 : 4)) & 15;
            if (variant == 2 && pixel == 12) pixel = 10;
            else if (variant == 2 && pixel == 3) pixel = 11;
          }
          if (variant == 2 && column == 7 && row == 1) pixel = 13;
          packed = (packed << 4) | pixel;
        }
        vram[(destination + row * 4 + pair) ^ 1] = packed;
      }
    }
    unsigned pattern = destination >> 5;
    if (!bg_name_dirty[pattern]) bg_name_list[bg_list_index++] = pattern;
    bg_name_dirty[pattern] = 255;
  }
}

static void boogerman_trace_next_frame(void)
{
  unsigned index;
  if (trace_frame == 0) set_cpu_hook(boogerman_trace);
  trace_frame++;
  if (getenv("REDONE_FILLED_CAPE_ART") && trace_frame >= 1450 &&
      trace_word(work_ram + 0x0254) >= 6 && trace_word(work_ram + 0x1A3E) <= 5)
    boogerman_preview_filled_capes();
  if (getenv("REDONE_HEART_PICKUP_AUDIT") && !heart_pickup_sampled && (reg[1] & 0x40) &&
      trace_word(work_ram + 0x0254) >= 6 && trace_word(work_ram + 0x1A3E) == 4)
  {
    unsigned digest = 2166136261u;
    for (unsigned offset = 0; offset < 9 * 32; offset++)
      digest = (digest ^ vram[0xBD40 + (offset ^ 1)]) * 16777619u;
    fprintf(stderr, "HEART_PICKUP_PATTERNS,%u,%u,%08X\n",
      trace_frame, trace_word(work_ram + 0x0254), digest);
    heart_pickup_sampled = 1;
  }
  if (getenv("REDONE_METER_FRAME_AUDIT") && trace_word(work_ram + 0x0254) >= 6)
  {
    unsigned mask = 0;
    index = 0;
    for (unsigned visit = 0; visit < 80; visit++)
    {
      const unsigned char *entry = &vram[satb + index * 8];
      unsigned tile = trace_word(entry + 4) & 0x7FF;
      unsigned x = trace_word(entry + 6) & 0x1FF;
      unsigned link = trace_word(entry + 2);
      unsigned width = ((link >> 10) & 3) + 1;
      if ((trace_word(entry) & 0x1FF) == 0x90 && tile >= 0x5E0 && tile <= 0x5E9 &&
          x >= 0x108 && x <= 0x130 && !(x & 7))
        mask |= ((1u << width) - 1) << ((x - 0x108) >> 3);
      index = link & 0x7F;
      if (!index || index >= 80) break;
    }
    fprintf(stderr, "METER_FRAME,%u,%u,%u,%u,%u,%u,%02X,%02X\n",
      trace_frame - 1, trace_word(work_ram + 0x0254), trace_word(work_ram + 0x1A3E),
      trace_word(work_ram + 0x0246), trace_word(work_ram + 0x0516),
      trace_word(work_ram + 0x0284), reg[1], mask);
  }
  if (getenv("REDONE_LABELED_AUDIT") && !labeled_meter_found &&
      trace_word(work_ram + 0x0254) >= 6 && trace_word(work_ram + 0x1A3E) == 2)
  {
    unsigned expected[] = {0x5E0, 0x5E2, 0x5E2, 0x5E3};
    unsigned slot_count = 0;
    for (index = 0; index < 80; index++)
    {
      const unsigned char *entry = &vram[satb + index * 8];
      unsigned x = trace_word(entry + 6) & 0x1FF;
      if ((trace_word(entry) & 0x1FF) != 0x90 || x < 0x110 || x > 0x128 || (x & 7)) continue;
      if ((trace_word(entry + 4) & 0x7FF) == expected[(x - 0x110) >> 3]) slot_count++;
    }
    if (slot_count == 4)
    {
      labeled_meter_found = 1;
      fprintf(stderr, "LABELED_METER_PRESENT,%u,%u\n", trace_frame, trace_word(work_ram + 0x0254));
      for (index = 0; index < 5; index++)
      {
        unsigned hash = 2166136261u;
        for (unsigned offset = 0; offset < 32; offset++)
          hash = (hash ^ vram[0xBC00 + index * 32 + (offset ^ 1)]) * 16777619u;
        fprintf(stderr, "LABELED_METER_PATTERN,%u,%08X\n", index, hash);
      }
    }
  }
  const char *grouped_audit = getenv("REDONE_GROUPED_AUDIT");
  if (grouped_audit && !labeled_meter_found && trace_word(work_ram + 0x0254) >= 6)
  {
    unsigned hp = *grouped_audit == '4' ? 4 : 2;
    unsigned expected[] = {0x5E0, hp == 4 ? 0x5E1 : 0x5E6, 0x5E6};
    unsigned count = hp == 4 ? 3 : 2;
    unsigned start_x = hp == 4 ? 0x108 : 0x110;
    unsigned slots = 0;
    if (trace_word(work_ram + 0x1A3E) == hp)
    {
      for (index = 0; index < 80; index++)
      {
        const unsigned char *entry = &vram[satb + index * 8];
        unsigned x = trace_word(entry + 6) & 0x1FF;
        if ((trace_word(entry) & 0x1FF) != 0x90 || x < start_x || x >= start_x + count * 16 ||
            ((x - start_x) & 15) || (trace_word(entry + 2) >> 8) != 4) continue;
        if ((trace_word(entry + 4) & 0x7FF) == expected[(x - start_x) >> 4]) slots++;
      }
    }
    if (slots == count)
    {
      labeled_meter_found = 1;
      fprintf(stderr, "LABELED_METER_PRESENT,%u,%u\n", trace_frame, trace_word(work_ram + 0x0254));
      for (index = 0; index < 10; index++)
      {
        unsigned hash = 2166136261u;
        for (unsigned offset = 0; offset < 32; offset++)
          hash = (hash ^ vram[0xBC00 + index * 32 + (offset ^ 1)]) * 16777619u;
        fprintf(stderr, "LABELED_METER_PATTERN,%u,%08X\n", index, hash);
      }
    }
  }
  if (getenv("REDONE_METER_AUDIT") && trace_word(work_ram + 0x0254) >= 6 &&
      trace_word(work_ram + 0x1A3E) > 0 && trace_word(work_ram + 0x1A3E) <= 5)
  {
    for (index = 0; index < 88; index++)
    {
      if (observed_meter_tiles[index]) continue;
      for (unsigned offset = 0; offset < 32; offset++)
      {
        if (vram[0xB500 + index * 32 + offset])
        {
          observed_meter_tiles[index] = 1;
          fprintf(stderr, "METER_TILE_USED,%u,%u,%03X\n", trace_frame,
            trace_word(work_ram + 0x0254), 0x5A8 + index);
          break;
        }
      }
    }
  }
  if (trace_frame == 1602 && trace_word(work_ram + 0x0254) == 16 &&
      trace_word(work_ram + 0x0248) == 0 &&
      ((getenv("REDONE_BONUS_FIXTURE") && trace_word(work_ram + 0x1A3E) == 2) ||
       (getenv("REDONE_CAPACITY_FIXTURE") && trace_word(work_ram + 0x1A3E) == 4)))
  {
    /* The stock fixture uses the native bonus state. The extra-capacity fixture
       substitutes 5 for presentation testing only. Neither plays a pickup. */
    uint16 hp = trace_word(work_ram + 0x1A3E) + 1;
    uint16 cycles = trace_word(work_ram + 0x05E2) | 1;
    memcpy(work_ram + 0x1A3E, &hp, sizeof(hp));
    WRITE_BYTE(work_ram, 0x024A, 0xFE);
    memcpy(work_ram + 0x05E2, &cycles, sizeof(cycles));
    fprintf(stderr, "GENESIS_BONUS_FIXTURE,%u,%u\n", trace_frame, hp);
  }
  if (trace_frame >= 1450 && trace_frame <= 2200 && trace_frame % 10 == 0 &&
      trace_word(work_ram + 0x0254) == 16)
  {
    fprintf(stderr, "PALETTE68K,%u,%u,%u", trace_frame - 1,
      trace_word(work_ram + 0x1A3E), trace_word(work_ram + 0x0248));
    for (index = 0; index < 64; index++) fprintf(stderr, ",%04X", trace_word(cram + index * 2));
    fprintf(stderr, "\n");
  }
  if (trace_word(work_ram + 0x0254) >= 6 && (reg[12] & 1))
  {
    unsigned sprites[8] = {0};
    unsigned pixels[8] = {0};
    index = 0;
    for (unsigned visit = 0; visit < 80; visit++)
    {
      const unsigned char *entry = &vram[satb + index * 8];
      unsigned y = trace_word(entry) & 0x1FF;
      unsigned size_link = trace_word(entry + 2);
      unsigned size = size_link >> 8;
      for (unsigned row = 0; row < 8; row++)
      {
        if (y > 0x84 + row || y + ((size & 3) + 1) * 8 <= 0x84 + row) continue;
        sprites[row]++;
        pixels[row] += (((size >> 2) & 3) + 1) * 8;
      }
      index = size_link & 0x7F;
      if (!index || index >= 80) break;
    }
    for (unsigned row = 0; row < 8; row++)
    {
      if (sprites[row] <= max_hud_band_sprites && pixels[row] <= max_hud_band_pixels) continue;
      if (sprites[row] > max_hud_band_sprites) max_hud_band_sprites = sprites[row];
      if (pixels[row] > max_hud_band_pixels) max_hud_band_pixels = pixels[row];
      fprintf(stderr, "HUD_BAND_PEAK,%u,%u,%u\n", trace_frame - 1,
        max_hud_band_sprites, max_hud_band_pixels);
    }
  }
  if (!graphics_frame(trace_frame)) return;
  fprintf(stderr, "VDPSTATE,%u,%d,%04X,%04X,%04X,%04X,%02X,%02X,%02X,%02X\n",
    trace_frame - 1, vdp_pal, satb, ntab, ntbb, ntwb, reg[1], reg[12], reg[17], reg[18]);
  index = 0;
  for (unsigned visit = 0; visit < 80; visit++)
  {
    const unsigned char *entry = &vram[satb + index * 8];
    unsigned link = trace_word(entry + 2);
    fprintf(stderr, "SAT,%u,%u,%04X,%04X,%04X,%04X\n", trace_frame - 1, index,
      trace_word(entry), link, trace_word(entry + 4), trace_word(entry + 6));
    index = link & 0x7F;
    if (!index || index >= 80) break;
  }
  for (index = 0; index < 0x10000; index += 32)
  {
    unsigned hash = 2166136261u;
    for (unsigned i = 0; i < 32; i++) hash = (hash ^ vram[index + i]) * 16777619u;
    fprintf(stderr, "VRAM_TILE,%u,%04X,%08X\n", trace_frame - 1, index >> 5, hash);
  }
  if (trace_frame == 1951)
  {
    for (index = 0x680; index < 0x700; index++)
    {
      fprintf(stderr, "HUD_CHR,%04X,", index);
      for (unsigned i = 0; i < 32; i++) fprintf(stderr, "%02X", vram[index * 32 + (i ^ 1)]);
      fprintf(stderr, "\n");
    }
  }
  for (index = 0; index < 80; index++)
  {
    const unsigned char *entry = &vram[satb + index * 8];
    unsigned size = trace_word(entry + 2) >> 8;
    tile_y[index] = trace_word(entry) & 0x1FF;
    tile_width[index] = ((size >> 2) & 3) + 1;
    tile_height[index] = (size & 3) + 1;
  }
  for (unsigned y = 128; y < 160; y++)
  {
    unsigned sprites = 0;
    unsigned pixels = 0;
    for (index = 0; index < 80; index++)
    {
      if (tile_y[index] <= y && y < tile_y[index] + tile_height[index] * 8)
      {
        sprites++;
        pixels += tile_width[index] * 8;
      }
    }
    fprintf(stderr, "SAT_LINE,%u,%u,%u,%u\n", trace_frame - 1, y - 128, sprites, pixels);
  }
}
#pragma pop_macro("fprintf")
