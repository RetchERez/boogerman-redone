local frame = 0
local probe_options = PROBE_OPTIONS
local trace_canary = __TRACE_CANARY__
local cape_canary = __CAPE_CANARY__
local bonus_fixture = __BONUS_FIXTURE__
local capacity_fixture = __CAPACITY_FIXTURE__
local native_cape_test = __NATIVE_CAPE_TEST__
local plus_two_pickup = __PLUS_TWO_PICKUP__
local meter_audit = __METER_AUDIT__
local last_meter_event
local top_hud_test = __TOP_HUD_TEST__
local entry_bonus_test = __ENTRY_BONUS_TEST__
local canary_vram = 0xF62C
local canary_shadow = 0x7E4A2C
local toggle_button = 'TOGGLE_BUTTON'
local mem = emu.memType.snesMemory
local function word(address)
    return emu.read(address, mem) + 256 * emu.read(address + 1, mem)
end

if entry_bonus_test > 0 then
    local armed = false
    emu.addMemoryCallback(function()
        if armed or frame < 1400 then return end
        if emu.getState()['cpu.x'] ~= 0 then return end
        armed = true
        emu.write(0x7E023A, 0xFE, mem)
        emu.write(0x7E023B, 0xFF, mem)
        print('ENTRY_BONUS_FIXTURE,' .. frame)
    end, emu.callbackType.exec, 0xC10044, 0xC10044, emu.cpuType.snes, mem)

    emu.addMemoryCallback(function()
        if not armed then return end
        local hp = word(0x7E0EF8)
        print('ENTRY_BONUS_HP,' .. hp)
        assert(hp == entry_bonus_test, 'unexpected SNES bonus-entry HP')
        emu.stop(0)
    end, emu.callbackType.exec, 0xC10063, 0xC10063, emu.cpuType.snes, mem)
end

if native_cape_test > 0 then
    local inputs = {0x0EF8, 0x023A, 0x0238, 0x0346}
    local saved
    local next_hp = 1
    local function writeWord(address, value)
        emu.write(address, value & 0xFF, mem)
        emu.write(address + 1, value >> 8, mem)
    end

    -- Invoke the exact stock helper from an isolated native-mode stack fixture.
    -- This executes the pickup effect without collecting a world object.
    emu.addMemoryCallback(function()
        if frame < 1600 or saved or next_hp > native_cape_test + 1 then return end
        local cpu = emu.getState()
        local sp = cpu['cpu.sp']
        saved = {a = cpu['cpu.a'], ps = cpu['cpu.ps'], words = {}}
        for index, address in ipairs(inputs) do saved.words[index] = word(address) end
        writeWord(inputs[1], next_hp)
        writeWord(inputs[2], 1)
        writeWord(inputs[3], 0x20)
        writeWord(inputs[4], 0x0201)
        emu.write(sp, 0xC0, mem)
        emu.write(sp - 1, 0x81, mem)
        emu.write(sp - 2, 0x70, mem)
        cpu['cpu.sp'] = sp - 3
        cpu['cpu.pc'] = 0x10C4
        emu.setState(cpu)
    end, emu.callbackType.exec, 0xC08171, 0xC08171, emu.cpuType.snes, mem)

    emu.addMemoryCallback(function()
        if not saved then return end
        local extra = next_hp >= native_cape_test
        local expected_hp = native_cape_test + (extra and 1 or 0)
        if plus_two_pickup and not extra then expected_hp = math.min(native_cape_test, next_hp + 2) end
        local hp, color, timer, palette = word(inputs[1]), word(inputs[2]), word(inputs[3]), word(inputs[4])
        print(string.format('CAPE_CPU_TEST,%d,%d,%04X,%04X,%04X', next_hp, hp, color, timer, palette))
        assert(hp == expected_hp and color == (extra and 0xFFFE or 0) and timer == 0
            and palette == (extra and 0x0201 or 0x0200), 'Unexpected native pickup effect')
        for index, address in ipairs(inputs) do writeWord(address, saved.words[index]) end
        local cpu = emu.getState()
        cpu['cpu.a'] = saved.a
        cpu['cpu.ps'] = saved.ps
        emu.setState(cpu)
        saved = nil
        next_hp = next_hp + 1
        if next_hp > native_cape_test + 1 then
            print('NATIVE_CAPE_TEST_DONE')
            emu.stop(0)
        end
    end, emu.callbackType.exec, 0xC010F8, 0xC010F8, emu.cpuType.snes, mem)
end

if cape_canary then
    -- Replace just the inputs to the two native palette stores after recovery.
    -- Execute the original routine in full, including the 0346 bookkeeping.
    for pc, red in pairs({[0xC000C5] = 0x001C, [0xC000CC] = 0x0015}) do
        emu.addMemoryCallback(function()
            if frame < 1503 or word(0x7E0EF8) ~= 1 or word(0x7E0238) ~= 0 then return end
            local cpu = emu.getState()
            if frame % 60 < 2 then
                print(string.format('CAPE_CANARY,%d,%06X,%04X,%04X', frame, pc, cpu['cpu.a'], red))
            end
            cpu['cpu.a'] = red
            emu.setState(cpu)
        end, emu.callbackType.exec, pc, pc, emu.cpuType.snes, mem)
    end
end

local function snapshot(frame, suffix, memtype, length)
    local output = assert(io.open(string.format('SCREEN_PREFIX%d.%s', frame, suffix), 'wb'))
    local buffer = {}
    for address = 0, length - 1 do
        buffer[#buffer + 1] = string.char(emu.read(address, memtype))
        if #buffer == 1024 then
            output:write(table.concat(buffer))
            buffer = {}
        end
    end
    output:write(table.concat(buffer))
    output:close()
end

local function location()
    local state = emu.getState()
    return string.format('%02X:%04X P=%02X DB=%02X X=%04X Y=%04X',
        state['cpu.k'], state['cpu.pc'], state['cpu.ps'], state['cpu.db'] or 0,
        state['cpu.x'], state['cpu.y'])
end

for _, region in ipairs({0x000000, 0x7E0000}) do
    emu.addMemoryCallback(function(address, value)
        print(string.format('HP_BUS_WRITE,%d,%06X,%02X,%s', frame, address, value, location()))
    end, emu.callbackType.write, region + 0x0EF8, region + 0x0EF9, emu.cpuType.snes, mem)
end

for _, pc in ipairs({0xC01147, 0xC01178, 0xC11CA2, 0xC11CAA, 0xC11CD6}) do
    emu.addMemoryCallback(function()
        print(string.format('EXEC,%d,%06X,%04X,%04X,%s',
            frame, pc, word(0x7E0EF8), word(0x7E0238), location()))
    end, emu.callbackType.exec, pc, pc, emu.cpuType.snes, mem)
end

local capes_seen = {}
emu.addMemoryCallback(function()
    local x = emu.getState()['cpu.x']
    if capes_seen[x] then return end
    capes_seen[x] = true
    print(string.format('CAPE_ACTOR,%d,%04X,%04X,%04X,%04X,%04X,%04X', frame, x,
        word(0x7E0CC8 + x), word(0x7E0DB8 + x), word(0x7E0DE0 + x),
        word(0x7E0E08 + x), word(0x7E0E30 + x)))
end, emu.callbackType.exec, 0xC18979, 0xC18979, emu.cpuType.snes, mem)

emu.addMemoryCallback(function()
    print(string.format('NATIVE_CAPE,%d,%04X,%04X,%s', frame, word(0x7E0EF8),
        word(0x7E0238), location()))
end, emu.callbackType.exec, 0xC010C4, 0xC010C4, emu.cpuType.snes, mem)

local palette_reads = {}
local status_reads = {}
for _, region in ipairs({0x000000, 0x7E0000}) do
    emu.addMemoryCallback(function(address, value)
        local pc = location()
        local site = pc:sub(1, 7)
        if frame >= 1502 and not palette_reads[site] then
            palette_reads[site] = true
            print(string.format('CAPE_STATE_READ,%d,%06X,%02X,%s', frame, address, value, pc))
        end
    end, emu.callbackType.read, region + 0x023A, region + 0x023A, emu.cpuType.snes, mem)
    emu.addMemoryCallback(function(address, value)
        local pc = location()
        local site = pc:sub(1, 7)
        if frame >= 1502 and not status_reads[site] then
            status_reads[site] = true
            print(string.format('STATUS_READ,%d,%06X,%02X,%s', frame, address, value, pc))
        end
    end, emu.callbackType.read, region + 0x0230, region + 0x0230, emu.cpuType.snes, mem)
    emu.addMemoryCallback(function(address, value)
        print(string.format('STATUS_WRITE,%d,%06X,%02X,%s', frame, address, value, location()))
    end, emu.callbackType.write, region + 0x0230, region + 0x0231, emu.cpuType.snes, mem)
end

if trace_canary then
    -- Probe the existing shadow map with one native score tile for a single game update.
    -- It is deliberately restricted to this known boot route and must never ship.
    local applied = false
    -- Row 24, column 22 is the first blank cell immediately right of the score.
    emu.addMemoryCallback(function()
        if applied or frame < 1945 or frame >= 1950 then return end
        if word(0x7E0230) ~= 1 or word(canary_shadow) ~= 0 then return end
        applied = true
        emu.write(canary_shadow, 1, mem)
        emu.write(canary_shadow + 1, 0x20, mem)
        print(string.format('CANARY_WRITE,%d,%06X,%04X', frame, canary_shadow, word(canary_shadow)))
    end, emu.callbackType.exec, 0xC05190, 0xC05190, emu.cpuType.snes, mem)
    local seen_vram = {}
    emu.addMemoryCallback(function(address, value)
        local site = location()
        local key = site:sub(1, 7) .. string.format(':%04X', address)
        if not seen_vram[key] then
            seen_vram[key] = true
            print(string.format('HUD_VRAM_WRITE,%d,%04X,%02X,%s', frame, address, value, site))
        end
    end, emu.callbackType.write, 0xC740, 0xC77F, emu.cpuType.snes, emu.memType.snesVideoRam)
    local ppu = {}
    local cave_access = 0
    for _, bank in ipairs({0x000000, 0x400000, 0x800000, 0xC00000}) do
        for _, kind in ipairs({emu.callbackType.exec, emu.callbackType.read}) do
            emu.addMemoryCallback(function(address)
                cave_access = cave_access + 1
                if cave_access <= 10 then
                    print(string.format('CAVE_ACCESS,%d,%06X,%s', frame, address, location()))
                end
            end, kind, bank + 0x9000, bank + 0x93FF, emu.cpuType.snes, mem)
        end
    end
    local ppu_transfers = {}
    local current_word = 0
    emu.addMemoryCallback(function(address, value)
        ppu[address] = value
        if address == 0x2116 then
            current_word = (current_word & 0xFF00) | value
        elseif address == 0x2117 then
            current_word = (current_word & 0x00FF) | (value << 8)
        elseif address == 0x2118 or address == 0x2119 then
            if current_word >= 0x6000 and current_word < 0x6800 then
                local site = location()
                local key = site:sub(1, 7)
                local span = ppu_transfers[key]
                if not span then
                    span = {frame, current_word, current_word, 0}
                    ppu_transfers[key] = span
                    local state = emu.getState()
                    local stack = {}
                    for offset = 1, 28 do
                        stack[#stack + 1] = string.format('%02X', emu.read((state['cpu.sp'] + offset) & 0xFFFF, mem))
                    end
                    print(string.format('HUD_LOADER,%d,%s,S=%04X,blank=%s,%s', frame, site,
                        state['cpu.sp'], tostring(state['ppu.forcedBlank']), table.concat(stack)))
                end
                span[2] = math.min(span[2], current_word)
                span[3] = math.max(span[3], current_word)
                span[4] = span[4] + 1
            end
            local increment = (ppu[0x2115] or 0) & 0x80
            if (increment == 0 and address == 0x2118) or (increment ~= 0 and address == 0x2119) then
                local sizes = {1, 32, 128, 128}
                current_word = (current_word + sizes[((ppu[0x2115] or 0) & 3) + 1]) & 0xFFFF
            end
        end
    end, emu.callbackType.write, 0x2115, 0x2119, emu.cpuType.snes, mem)
    emu.addMemoryCallback(function(_, mask)
        local dest = (ppu[0x2116] or 0) + (ppu[0x2117] or 0) * 256
        for channel = 0, 7 do
            if (mask & (1 << channel)) ~= 0 then
                local base = 0x4300 + channel * 16
                local mode, reg = emu.read(base, mem), emu.read(base + 1, mem)
                if reg == 0x18 or reg == 0x19 then
                    local cpu = location()
                    local src = word(base + 2) + emu.read(base + 4, mem) * 65536
                    local bytes = word(base + 5)
                    if (frame >= 1945 and frame <= 1952) or (dest >= 0x6000 and dest < 0x6600) then
                        print(string.format('HUD_DMA,%d,%d,%02X,%02X,%04X,%06X,%04X,%s',
                            frame, channel, mode, reg, dest, src, bytes, cpu))
                    end
                end
            end
        end
    end, emu.callbackType.write, 0x420B, 0x420B, emu.cpuType.snes, mem)
    emu.addEventCallback(function()
        if frame ~= 2759 then return end
        print(string.format('CAVE_ACCESS_COUNT,%d', cave_access))
        for pc, span in pairs(ppu_transfers) do
            print(string.format('HUD_CPU_TRANSFER,%s,%d,%04X,%04X,%d', pc,
                span[1], span[2], span[3], span[4]))
        end
    end, emu.eventType.endFrame)
end

emu.addEventCallback(function()
    local input = {}
    if frame >= 690 and frame < 1000 then
        input.left = frame < 720
        input.start = frame % 60 < 3
        input.b = frame % 60 >= 25 and frame % 60 < 28
        input.down = frame % 60 >= 45 and frame % 60 < 48
    elseif frame >= 1000 and frame < 1340 then
        input.start = frame % 68 < 3
        input.b = frame % 68 >= 30 and frame % 68 < 33
    elseif frame >= 1380 and (not probe_options or frame < 1990) then
        input.right = frame % 180 < 125
        input.left = frame % 180 >= 155
        input.b = frame % 88 < 10
    elseif frame == 2010 then
        input.start = true
    elseif frame == 2050 then
        input.b = true
    elseif (frame >= 2100 and frame < 2105) or (frame >= 2120 and frame < 2125)
        or (frame >= 2140 and frame < 2145) then
        input.right = true
    elseif frame >= 2160 and frame < 2168 then
        input[toggle_button] = true
    elseif frame >= 2220 and frame < 2226 then
        input.b = true
    elseif frame >= 2290 and frame < 2296 then
        input.start = true
    elseif frame >= 2420 and frame < 2428 then
        input.start = true
    elseif frame >= 2460 and frame < 2468 then
        input.b = true
    elseif frame >= 2550 and frame < 2558 then
        input[toggle_button] = true
    elseif frame >= 2640 and frame < 2648 then
        input.start = true
    end
    emu.setInput(input, 0)
end, emu.eventType.inputPolled)

local previous
local previous_timer = 0
if bonus_fixture then
    local writers = {}
    emu.addMemoryCallback(function(address, value)
        if frame < 1600 or frame > 1620 then return end
        local pc = location()
        local key = string.format('%06X,%02X,%s', address, value, pc:sub(1, 7))
        if writers[key] then return end
        writers[key] = true
        print('BONUS_PALETTE_WRITE,' .. frame .. ',' .. key)
    end, emu.callbackType.write, 0x7E3300, 0x7E330F, emu.cpuType.snes, mem)
end
emu.addEventCallback(function()
    frame = frame + 1
    if bonus_fixture and frame == 1600 then
        local hp = capacity_fixture and 4 or 2
        assert(word(0x7E0EF8) == hp)
        assert(word(0x7E0238) == 0)
        -- The stock bonus effect is mirrored here. The capacity fixture uses 5
        -- for presentation testing only, without executing a cape pickup.
        emu.write(0x7E0EF8, hp + 1, mem)
        emu.write(0x7E023A, 0xFE, mem)
        emu.write(0x7E023B, 0xFF, mem)
        emu.write(0x7E0346, word(0x7E0346) & 0xFF | 1, mem)
        print('BONUS_FIXTURE_APPLIED')
    end
    local hp = word(0x7E0EF8)
    local timer = word(0x7E0238)
    if meter_audit > 0 and frame >= 1450 then
        local vram = emu.memType.snesVideoRam
        local base = (word(0x1309) + 0x2D) * 2
        local filled = 0
        local bonus = 0
        for i = 0, 5 do
            local address = base + i * 2
            local tile = emu.read(address, vram) + 256 * emu.read(address + 1, vram)
            if tile == 0x2477 then filled = filled + 1 end
            if tile == 0x3879 then bonus = bonus + 1 end
        end
        local mode = word(0x12FE)
        local status = word(0x0230)
        local queue = word(0x02BE)
        local event = string.format('%d,%d,%d,%d,%d', mode, status, hp, filled, bonus)
        if event ~= last_meter_event then
            print(string.format('METER_VISIBILITY,%d,%d,%s', frame, queue, event))
            last_meter_event = event
        end
    end
    if frame >= 1500 and frame % 8 == 0 then
        print(string.format('CAPE_OUTPUT,%d,%04X,%04X,%04X,%04X',
            frame, hp, timer, word(0x7E3302), word(0x7E3304)))
    end
    if capacity_fixture and (frame == 1632 or frame == 1952) then
        local vram = emu.memType.snesVideoRam
        local function cell(address)
            return emu.read(address, vram) + 256 * emu.read(address + 1, vram)
        end
        print(string.format('CAPACITY_HUD,%d,%04X,%04X,%04X,%04X',
            frame, hp, cell(0xF62C), cell(0xF62E), cell(0xF630)))
        local top = (word(0x1309) + 0x2D) * 2
        print(string.format('CAPACITY_TOP_HUD,%d,%04X,%04X,%04X,%04X,%04X,%04X,%04X', frame, hp,
            cell(top), cell(top + 2), cell(top + 4), cell(top + 6), cell(top + 8), cell(top + 10)))
        local score = (word(0x1309) + 0x316) * 2
        print(string.format('CAPACITY_SCORE_HUD,%d,%04X,%04X,%04X,%04X,%04X,%04X,%04X', frame, hp,
            cell(score), cell(score + 2), cell(score + 4), cell(score + 6), cell(score + 8), cell(score + 10)))
    end
    if top_hud_test and frame == 2000 then
        local top = 0xF09A -- BG3 word 784D, row 2 and column 13 in the observed map.
        local vram = emu.memType.snesVideoRam
        for index = 0, 5 do
            local address = top + 2 * index
            assert(emu.read(address, vram) == 0 and emu.read(address + 1, vram) == 0)
            emu.write(address, 0x78 + index % 3, vram)
            emu.write(address + 1, 0x3C, vram)
        end
        print('TOP_HUD_CANARY', frame)
    end
    if timer ~= previous_timer then
        print(string.format('TIMER,%d,%04X,%04X', frame, previous_timer, timer))
        previous_timer = timer
    end
    if hp ~= previous or frame % 60 == 0 then
        print(string.format('FRAME,%d,%04X,%04X,%04X,%04X',
            frame, hp, word(0x7E0238), word(0x7E0216), word(0x7E022D)))
        previous = hp
    end
    if frame == 1950 then
        for key, value in pairs(emu.memType) do
            if string.find(string.lower(key), 'snes') then print('MEMTYPE,' .. key .. ',' .. value) end
        end
        for key, value in pairs(emu.getState()) do
            if string.find(key, 'ppu') == 1 then print('PPU,' .. key .. ',' .. tostring(value)) end
        end
    end
    if frame == 1950 or frame == 2155 or frame == 2185 or frame == 2380 or frame == 2740 then
        snapshot(frame, 'oam', emu.memType.snesSpriteRam, 544)
        snapshot(frame, 'vram', emu.memType.snesVideoRam, 65536)
        snapshot(frame, 'wram', emu.memType.snesWorkRam, 131072)
        snapshot(frame, 'cgram', emu.memType.snesCgRam, 512)
    end
    if trace_canary and (frame == 1 or frame == 650 or frame == 1500 or frame == 2740) then
        snapshot(frame, 'vram', emu.memType.snesVideoRam, 65536)
    end
    if trace_canary and frame >= 1945 and frame <= 1955 then
        local vram = emu.memType.snesVideoRam
        local cell = emu.read(canary_vram, vram) + 256 * emu.read(canary_vram + 1, vram)
        print(string.format('CANARY_SAMPLE,%d,%04X,%04X', frame, word(canary_shadow), cell))
    end
    if frame == 650 or frame == 820 or frame == 1080 or frame == 1320 or frame == 1500
        or frame == 1610 or frame == 1630 or frame == 1950 or frame == 2040 or frame == 2060 or frame == 2140
        or frame == 2185 or frame == 2380 or frame == 2740 then
        local pixels = emu.getScreenBuffer()
        local output = assert(io.open(string.format('SCREEN_PREFIX%d.pixels', frame), 'wb'))
        local start = pixels[0] and 0 or 1
        for index = start, start + 256 * 224 - 1 do
            output:write(string.pack('<I4', (pixels[index] or 0) & 0xFFFFFFFF))
        end
        output:close()
    end
    if frame == 2760 then emu.stop(0) end
end, emu.eventType.endFrame)
